-- Shared toolkit for client-side effects (KickVFX, BallFlightVFX, WallVFX): reusable Part store (pool), solid shock rings,
-- flashes, script-driven debris (no physics), dust/smoke via a default ParticleEmitter.
-- No instance creation per frame: every part comes from the pool, a single RenderStepped connection for all effects.
local RunService = game:GetService("RunService")
local Lighting = game:GetService("Lighting")

local VfxKit = {}

local root: Folder? = nil
local pool: { BasePart } = {}
local active: { any } = {} -- running effects: { update = function(dt): boolean (true = done) }
local conn: RBXScriptConnection? = nil
local MAX_ACTIVE = 400
local FAR = CFrame.new(0, -500, 0)

local function folder(): Folder
	if not root or not root.Parent then
		local f = Instance.new("Folder")
		f.Name = "KKEVfx"
		f.Parent = workspace
		root = f
		table.clear(pool)
	end
	return root :: Folder
end

-- MESHES MADE IN BLENDER (ReplicatedStorage.KKE.Meshes, exported with tools/export_game_meshes.py, asset 106383476695928):
-- ShockRing (thin torus of radius 1, Y axis), WindStreak (4-sided cone), WindCone (16-sided cone), DirtChunk (3-sided cone) — cones are 2 tall, apex +Y;
-- Core_xx / Rim_xx / CrackStar / SandPuff / DarkCore = the wall's "round break cluster" set. Each mesh name has its own pool.
local Meshes = game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("Meshes")
local meshPools: { [string]: { BasePart } } = {}
local poolName: { [BasePart]: string } = {}
VfxKit.Meshes = Meshes

function VfxKit.mesh(name: string, color: Color3, material: Enum.Material?, transparency: number?): BasePart
	if name == "WindStreak" and VfxKit.Style3 and Meshes:FindFirstChild("WindArc3") then
		name = "WindArc3" -- style v1: curved chunky wind streak instead of the thin cone (same size convention)
		material = Enum.Material.SmoothPlastic
	end
	local list = meshPools[name]
	if not list then
		list = {}
		meshPools[name] = list
	end
	local p = table.remove(list)
	if not p or not p.Parent then
		p = (Meshes:FindFirstChild(name) :: BasePart):Clone()
		p.Parent = folder()
		poolName[p] = name
	end
	local part = p :: BasePart
	part.Color = color
	part.Material = material or Enum.Material.Neon
	part.Transparency = transparency or 0
	return part
end

-- CFrame that puts the mesh's +Y axis (cone apex / torus axis) along dir
function VfxKit.alongY(pos: Vector3, dir: Vector3): CFrame
	local d = if dir.Magnitude > 1e-4 then dir.Unit else Vector3.yAxis
	local up = if math.abs(d.Y) > 0.99 then Vector3.xAxis else Vector3.yAxis
	return CFrame.lookAt(pos, pos + d, up) * CFrame.Angles(-math.pi / 2, 0, 0)
end

function VfxKit.free(p: BasePart)
	local name = poolName[p]
	if name then
		if p.Parent then
			p.CFrame = FAR
			p.Transparency = 1
			local list = meshPools[name]
			if #list < 60 then
				table.insert(list, p)
			else
				poolName[p] = nil
				p:Destroy()
			end
		else
			poolName[p] = nil
		end
		return
	end
	if p.Parent then
		p.CFrame = FAR
		p.Transparency = 1
		if #pool < 300 then
			table.insert(pool, p)
		else
			p:Destroy()
		end
	end
end

local function ensureLoop()
	if conn then
		return
	end
	conn = RunService.RenderStepped:Connect(function(dt)
		local slow = workspace:GetAttribute("KKE_Slow") -- /kk slow
		if typeof(slow) == "number" then
			dt *= math.clamp(slow, 0.1, 1)
		end
		for i = #active, 1, -1 do
			local ok, done = pcall(active[i].update, dt)
			if not ok or done then
				table.remove(active, i)
			end
		end
		if #active == 0 and conn then
			conn:Disconnect()
			conn = nil
		end
	end)
end

-- number of live effects and the cap for "light version" effects (passing through many walls): over the cap, light versions are skipped
VfxKit.Cap = 80
function VfxKit.live(): number
	return #active
end

-- run a per-frame effect; update(dt) returns true when done
function VfxKit.run(update: (number) -> boolean)
	if #active >= MAX_ACTIVE then
		return
	end
	table.insert(active, { update = update })
	ensureLoop()
end

-- two vectors perpendicular to dir
function VfxKit.perp(dir: Vector3): (Vector3, Vector3)
	local d = dir.Unit
	local a = d:Cross(Vector3.yAxis)
	a = if a.Magnitude > 1e-3 then a.Unit else Vector3.xAxis
	return a, d:Cross(a).Unit
end

-- 3D shock ring: n small parts arranged in a circle perpendicular to normal, expanding from r0 to r1, then fading.
-- getCentre: a function returning the current centre (so the ring follows the wall when the floating origin shifts), or a fixed Vector3.
function VfxKit.ring(centre: any, normal: Vector3, r0: number, r1: number, life: number, color: Color3, thick: number?, count: number?)
	local _ = count
	local th = thick or 0.18
	-- ONE torus mesh made in Blender (ShockRing), growing and fading exactly like the keyframes in Blender
	local p = VfxKit.mesh("ShockRing", color, Enum.Material.Neon, 0)
	local t = 0
	VfxKit.run(function(dt)
		t += dt
		local u = math.min(t / life, 1)
		local r = r0 + (r1 - r0) * (1 - (1 - u) ^ 2.2)
		local c = if typeof(centre) == "function" then centre() else centre
		p.Size = Vector3.new(r * 2.05, math.max(th * (1 - 0.6 * u), 0.03), r * 2.05)
		p.CFrame = VfxKit.alongY(c, normal)
		p.Transparency = u ^ 1.5
		if u >= 1 then
			VfxKit.free(p)
			return true
		end
		return false
	end)
end

-- flash: a Neon sphere that swells quickly, then fades out
function VfxKit.flash(pos: any, size: number, life: number, color: Color3?)
	-- 3D spiky star-flash mesh made in Blender (StarFlash), rotating slightly while it flares
	local p = VfxKit.mesh("StarFlash", color or Color3.new(1, 1, 1), Enum.Material.Neon, 0)
	local spin = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
	local t = 0
	VfxKit.run(function(dt)
		t += dt
		local u = math.min(t / life, 1)
		local s = size * (0.4 + 0.6 * math.sin(u * math.pi))
		p.Size = Vector3.one * s
		p.CFrame = CFrame.new(if typeof(pos) == "function" then pos() else pos) * spin * CFrame.Angles(0, u * 1.2, 0)
		p.Transparency = u ^ 2
		if u >= 1 then
			VfxKit.free(p)
			return true
		end
		return false
	end)
end

-- smoke rim spreading sideways around the axis (Blender's SmokeRing mesh): expands and turns transparent
function VfxKit.smokeRing(pos: Vector3, normal: Vector3, r0: number, r1: number, life: number, color: Color3)
	local p = VfxKit.mesh("SmokeRing", color, Enum.Material.SmoothPlastic, 0.3)
	local t = 0
	VfxKit.run(function(dt)
		t += dt
		local u = math.min(t / life, 1)
		local r = r0 + (r1 - r0) * (1 - (1 - u) ^ 3)
		p.Size = Vector3.new(2.48 * r, 0.63 * r * (0.6 + 0.6 * u), 2.48 * r)
		p.CFrame = VfxKit.alongY(pos, normal)
		p.Transparency = 0.3 + 0.7 * u ^ 1.3
		if u >= 1 then
			VfxKit.free(p)
			return true
		end
		return false
	end)
end

-- Script-driven debris: has gravity, spins, bounces once on the ground then rests, fades at end of life and returns to the pool.
-- base: a function returning the piece's Vector3 origin (to follow the floating origin), pos is relative to that origin.
function VfxKit.debris(part: BasePart, base: (() -> Vector3)?, rel: Vector3, vel: Vector3, spin: Vector3, life: number, groundY: number, owned: boolean?)
	local t, bounced = 0, false
	local rot = part.CFrame.Rotation
	local startT = part.Transparency
	VfxKit.run(function(dt)
		if not part.Parent then
			return true
		end
		t += dt
		vel += Vector3.new(0, -workspace.Gravity * 0.55 * dt, 0)
		rel += vel * dt
		local origin = if base then base() else Vector3.zero
		local half = math.min(part.Size.X, part.Size.Y, part.Size.Z) * 0.5
		if origin.Y + rel.Y < groundY + half then
			rel = Vector3.new(rel.X, groundY + half - origin.Y, rel.Z)
			if not bounced and vel.Y < -6 then
				bounced = true
				vel = Vector3.new(vel.X * 0.55, -vel.Y * 0.28, vel.Z * 0.55)
				spin *= 0.4
			else
				vel = Vector3.new(vel.X * 0.8, 0, vel.Z * 0.8)
				spin *= 0.6
			end
		end
		rot = CFrame.Angles(spin.X * dt, spin.Y * dt, spin.Z * dt) * rot
		part.CFrame = CFrame.new(origin + rel) * rot
		local u = t / life
		if u > 0.7 then
			part.Transparency = startT + (1 - startT) * ((u - 0.7) / 0.3)
		end
		if u >= 1 then
			if owned then
				part:Destroy()
			else
				VfxKit.free(part)
			end
			return true
		end
		return false
	end)
end

-- Thin sheet drifting down (paper): gravity is `grav` times that of normal debris, sways sideways as a sine of amplitude `sway` studs, rests on touching the ground,
-- fades at end of life and returns to the pool (reused).
function VfxKit.flutter(part: BasePart, base: (() -> Vector3)?, rel: Vector3, vel: Vector3, spin: Vector3, life: number, groundY: number, grav: number, sway: number)
	local t = 0
	local rot = part.CFrame.Rotation
	local startT = part.Transparency
	local phase, freq = math.random() * math.pi * 2, 2.2 + math.random() * 1.6
	local landed = false
	local side, tilt = 0, 0
	VfxKit.run(function(dt)
		if not part.Parent then
			return true
		end
		t += dt
		if not landed then
			vel = Vector3.new(vel.X * (1 - 2.2 * dt), vel.Y - workspace.Gravity * 0.55 * grav * dt, vel.Z * (1 - 2.2 * dt)) -- air drag: sideways momentum dies quickly
			vel = Vector3.new(vel.X, math.max(vel.Y, -9), vel.Z) -- slow, steady fall
			rel += vel * dt
			rot = CFrame.Angles(spin.X * dt, spin.Y * dt, spin.Z * dt) * rot
		end
		local origin = if base then base() else Vector3.zero
		if origin.Y + rel.Y < groundY + 0.05 then
			rel = Vector3.new(rel.X, groundY + 0.05 - origin.Y, rel.Z)
			landed = true
		end
		if not landed then
			side = math.sin(phase + t * freq) * sway
			tilt = math.cos(phase + t * freq) * 0.5
		end
		part.CFrame = CFrame.new(origin + rel + Vector3.new(side, 0, 0)) * rot * CFrame.Angles(0, 0, tilt)
		local u = t / life
		if u > 0.75 then
			part.Transparency = startT + (1 - startT) * ((u - 0.75) / 0.25)
		end
		if u >= 1 then
			VfxKit.free(part)
			return true
		end
		return false
	end)
end

-- dust / smoke: a default ParticleEmitter (no custom texture) bursting once along dir
function VfxKit.dust(pos: Vector3, dir: Vector3, count: number, speed: number, size: number, life: number, color: Color3, spread: number?)
	-- The billowing smoke puffs are Blender MESHES (PuffBurst_A / PuffBurst_B): burst fast along the axis then slow down, swell, turn transparent and vanish
	-- (same formula as muzzle_smoke / wfx_dust in Blender: distance = reach x (1 - (1 - u)^3), size = size x (0.35 + 0.65 x (1 - (1 - u)^2))).
	local d = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis
	local a, b = VfxKit.perp(d)
	if VfxKit.Style3 and Meshes:FindFirstChild("Puff3") then -- style v1: round 3D puffs only
		VfxKit.blobs(pos, d, count, speed, size, life, color, spread)
		return
	end
	VfxKit.puffs(pos, d, count, speed, size, life, color, spread) -- soft layer: flipbook particles baked from Blender smoke, covering the mesh core
	local n = math.clamp(math.round(count * 0.2), 2, 4) -- smoke mesh core: just a few puffs so the smoke is dense at the start
	local sp = math.tan(math.rad(spread or 32))
	for i = 1, n do
		local p = VfxKit.mesh(if i % 2 == 0 then "PuffBurst_A" else "PuffBurst_B", color, Enum.Material.SmoothPlastic, 0.3)
		local way = (d + (a * (math.random() * 2 - 1) + b * (math.random() * 2 - 1)) * sp).Unit
		local reach = speed * life * 0.22 * (0.35 + 0.65 * math.random())
		local sz = size * (0.7 + 0.55 * math.random())
		local lf = life * (0.75 + 0.35 * math.random())
		local rot = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		local t = -math.random() * 0.06
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / lf, 0, 1)
			local grow = sz * (0.35 + 0.65 * (1 - (1 - u) ^ 2)) * 1.6
			p.Size = Vector3.new(grow, grow * 0.9, grow)
			p.CFrame = CFrame.new(pos + way * (reach * (1 - (1 - u) ^ 3)) + Vector3.new(0, 0.8 * u, 0)) * rot
			p.Transparency = 0.3 + 0.7 * u ^ 1.2
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- slight background dim during the PERFECT / smash hit-stop
local cc: ColorCorrectionEffect? = nil
function VfxKit.dim(amount: number, seconds: number)
	if not cc or not cc.Parent then
		local e = Instance.new("ColorCorrectionEffect")
		e.Name = "KKEDim"
		e.Parent = Lighting
		cc = e
	end
	local e = cc :: ColorCorrectionEffect
	e.Brightness = -amount
	e.Contrast = amount * 0.6
	task.delay(seconds, function()
		e.Brightness, e.Contrast = 0, 0
	end)
end

-- FLIPBOOK SMOKE baked from Blender's own volumetric smoke (tools/render_smoke_flipbook.py, a 4 x 4 frame image in Assets.SmokeFlipbook).
-- Particles are emitted INSIDE A SPHERE VOLUME (not a flat sheet), receive scene lighting, each particle plays its 16 frames once then vanishes.
local Assets = require(script.Parent.Assets)
local MAX_PUFFS = 28 -- particle cap per burst

local function smokeEmitter(holder: BasePart, color: Color3, size: number, life: number, speed: number, spread: number): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	e.Texture = Assets.SmokeFlipbook
	e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
	e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
	e.Color = ColorSequence.new(color)
	e.LightEmission = 0
	e.LightInfluence = 1
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 1.1), NumberSequenceKeypoint.new(1, size * 2.6) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(0.7, 0.35), NumberSequenceKeypoint.new(1, 1) })
	e.Lifetime = NumberRange.new(life * 0.7, life * 1.1)
	e.Speed = NumberRange.new(speed * 0.3, speed)
	e.Drag = 4
	e.SpreadAngle = Vector2.new(spread, spread)
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-25, 25)
	e.Acceleration = Vector3.new(0, 1.5, 0)
	e.Parent = holder
	return e
end

local function holderPart(size: Vector3, cf: CFrame): BasePart
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
	p.Transparency = 1
	p.Size = size
	p.CFrame = cf
	p.Parent = folder()
	return p
end

-- smoke jet bursting along dir
function VfxKit.puffs(pos: Vector3, dir: Vector3, count: number, speed: number, size: number, life: number, color: Color3, spread: number?)
	if VfxKit.Style3 and Meshes:FindFirstChild("Puff3") then -- style v1: round 3D puffs instead of flipbook particles
		VfxKit.blobs(pos, dir, count, speed, size, life, color, spread)
		return
	end
	if Assets.SmokeFlipbook == "" then
		return
	end
	local holder = holderPart(Vector3.one * math.max(size * 1.2, 0.5), CFrame.lookAt(pos, pos + dir))
	local e = smokeEmitter(holder, color, size, life, speed, spread or 32)
	e.EmissionDirection = Enum.NormalId.Front
	e.Shape = Enum.ParticleEmitterShape.Sphere
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	task.delay(0.04, function() -- particles can only be emitted after the emitter has been in the scene for one frame
		if e.Parent then
			e:Emit(math.min(count, MAX_PUFFS))
		end
	end)
	task.delay(life * 1.2 + 0.3, function()
		holder:Destroy()
	end)
end

-- smoke rim spreading sideways around the normal axis (replaces the rim mesh that looked like a round tube)
function VfxKit.puffRing(pos: Vector3, normal: Vector3, radius: number, speed: number, size: number, life: number, color: Color3)
	if Assets.SmokeFlipbook == "" then
		return
	end
	if VfxKit.Style3 and Meshes:FindFirstChild("Puff3") then
		VfxKit.blobRing(pos, normal, radius, speed, size, life, color)
		return
	end
	-- thin disc perpendicular to normal: particles spawn on the disc's rim and fly outward
	local holder = holderPart(Vector3.new(0.2, radius * 2, radius * 2), CFrame.lookAt(pos, pos + normal) * CFrame.Angles(0, math.pi / 2, 0))
	local e = smokeEmitter(holder, color, size, life, speed, 6)
	e.Shape = Enum.ParticleEmitterShape.Cylinder
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
	e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	e.EmissionDirection = Enum.NormalId.Right
	task.delay(0.04, function()
		if e.Parent then
			e:Emit(18)
		end
	end)
	task.delay(life * 1.2 + 0.3, function()
		holder:Destroy()
	end)
end

---------------------------------------------------------------- STYLE v1 effect layer (batch AC11)
-- Dust, smoke and sparkles are chunky 3D meshes made with blender\kk3_kit.py (pack VfxKit.Style3Asset: Puff3, Star3, WindArc3; white, tinted
-- through Color, ink outline as an inverted hull -> single-sided, SmoothPlastic). They pop out, hold and SHRINK away instead of fading, so
-- nothing flat or see-through is left in the scene. VfxKit.Style3 = false gives the old flipbook smoke back.
VfxKit.Style3 = true
VfxKit.Style3Asset = "115575133061263"
local UIMotion = require(script.Parent.UIMotion)
local CREAM, STAR_GOLD = Color3.fromHex("FFF8EA"), Color3.fromHex("FFC83D")

local function style3(): boolean
	return VfxKit.Style3 and Meshes:FindFirstChild("Puff3") ~= nil
end

-- round dust puffs bursting along dir: pop to full size in the first fifth of their life, drift, then shrink to nothing
function VfxKit.blobs(pos: Vector3, dir: Vector3, count: number, speed: number, size: number, life: number, color: Color3, spread: number?)
	local d = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis
	local a, b = VfxKit.perp(d)
	local n = math.clamp(math.round(count * 0.45), 3, if UIMotion.reduced then 4 else 9)
	local sp = math.tan(math.rad(spread or 32))
	for _ = 1, n do
		local p = VfxKit.mesh("Puff3", color:Lerp(CREAM, 0.35), Enum.Material.SmoothPlastic, 0)
		local way = (d + (a * (math.random() * 2 - 1) + b * (math.random() * 2 - 1)) * sp).Unit
		local reach = speed * life * 0.26 * (0.4 + 0.6 * math.random())
		local sz = size * (0.75 + 0.6 * math.random())
		local lf = life * (0.7 + 0.35 * math.random())
		local rot = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		local t = -math.random() * 0.05
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / lf, 0, 1)
			local g = if u < 0.2 then 0.3 + 3.5 * u else 1 - ((u - 0.2) / 0.8) ^ 2
			local s = math.max(sz * g, 0.02)
			p.Size = Vector3.new(s, s * 0.74, s)
			p.CFrame = CFrame.new(pos + way * (reach * (1 - (1 - u) ^ 3)) + Vector3.new(0, 0.6 * u, 0)) * rot
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- ring of puffs spreading sideways around normal
function VfxKit.blobRing(pos: Vector3, normal: Vector3, radius: number, speed: number, size: number, life: number, color: Color3)
	local a, b = VfxKit.perp(normal)
	local n = if UIMotion.reduced then 5 else 9
	for i = 1, n do
		local ang = (i + math.random() * 0.4) / n * math.pi * 2
		local way = a * math.cos(ang) + b * math.sin(ang)
		local p = VfxKit.mesh("Puff3", color:Lerp(CREAM, 0.35), Enum.Material.SmoothPlastic, 0)
		local reach = radius + speed * life * 0.22
		local sz = size * (0.8 + 0.4 * math.random())
		local rot = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / life, 0, 1)
			local g = if u < 0.2 then 0.3 + 3.5 * u else 1 - ((u - 0.2) / 0.8) ^ 2
			local s = math.max(sz * g, 0.02)
			p.Size = Vector3.new(s, s * 0.74, s)
			p.CFrame = CFrame.new(pos + way * (radius + (reach - radius) * (1 - (1 - u) ^ 3))) * rot
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- chunky five-point stars thrown up and outwards, spinning, falling a little, shrinking away
function VfxKit.stars(pos: Vector3, count: number, speed: number, size: number, life: number, color: Color3?)
	if not style3() then
		return
	end
	local n = if UIMotion.reduced then math.min(count, 3) else count
	for i = 1, n do
		local p = VfxKit.mesh("Star3", color or STAR_GOLD, Enum.Material.SmoothPlastic, 0)
		local ang = (i + math.random() * 0.5) / n * math.pi * 2
		local vel = Vector3.new(math.cos(ang) * 0.75, 0.9 + math.random() * 0.6, math.sin(ang) * 0.75) * speed * (0.7 + 0.3 * math.random())
		local spin = (math.random() - 0.5) * 10
		local sz = size * (0.8 + 0.4 * math.random())
		local lf = life * (0.8 + 0.3 * math.random())
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / lf, 0, 1)
			local g = if u < 0.15 then u / 0.15 * 1.2 elseif u < 0.65 then 1 else 1 - ((u - 0.65) / 0.35) ^ 2
			local s = math.max(sz * g, 0.02)
			p.Size = Vector3.new(s, s * 0.45, s)
			local at = pos + vel * t * (1 - 0.35 * u) + Vector3.new(0, -14 * t * t, 0)
			local cam = workspace.CurrentCamera
			p.CFrame = CFrame.lookAt(at, at + (if cam then cam.CFrame.LookVector else Vector3.zAxis)) * CFrame.Angles(math.pi / 2, 0, 0) * CFrame.Angles(0, spin * t, 0)
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- small celebration around the local character: "upgrade" (gold stars + dust ring), "sell" (green stars), "belt" (two waves, gold and red)
function VfxKit.celebrate(kind: string)
	if not style3() then
		return
	end
	local char = game:GetService("Players").LocalPlayer.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	local feet = root.Position - Vector3.new(0, 2.6, 0)
	if kind == "sell" then
		VfxKit.stars(root.Position, 3, 11, 0.7, 0.7, Color3.fromHex("7CF29A")) -- batch AD1: lighter (the big effects belong to kicks and new players)
	elseif kind == "belt" then
		VfxKit.blobRing(feet, Vector3.yAxis, 1.5, 16, 1.6, 0.8, CREAM)
		VfxKit.stars(root.Position, 10, 20, 1.2, 1.1, STAR_GOLD)
		task.delay(0.25, function()
			VfxKit.stars(root.Position + Vector3.new(0, 1, 0), 8, 15, 1.0, 1.0, Color3.fromHex("FF5A4E"))
		end)
	else
		VfxKit.stars(root.Position, 4, 12, 0.7, 0.7, STAR_GOLD) -- batch AD1: lighter
	end
end

return VfxKit
