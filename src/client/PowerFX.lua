--!strict
-- SPECIAL MOVE (Chi at 100, the x2 power is already in the server's numbers): the VISUAL part on the client. The server changes nothing.
-- Meshes made in Blender (ReplicatedStorage.KKE.PowerMeshes, blender/build_power_v1.py); the mesh's +Z lies along the ball's flight direction.
--   No Chi       FORCE KICK    faint white cone trailing the ball + a big shock ring released every 0.25 s
--   Wind Chi     GALE KICK     two spiral ribbons spinning around the flight axis at 2 turns / s + sharp shards flying along
--   Fire Chi     FIRE KICK     6 solid flame tongues hugging the ball, pulsing + embers dropping along the lane
--   Thunder Chi  THUNDER KICK  3 zigzag lightning ribbons wrapped around the flight axis, changing shape every 0.1 s (cycling 3 meshes); a broken wall gets a ring of sparks
--   Tiger Chi    TIGER KICK    solid tiger head wrapped around the front of the ball, opens its mouth on hitting a wall; 3 curved claw streaks trailing behind
--   Dragon Chi   DRAGON KICK   dragon head at the ball + 12 body segments coiling around the flight path, following with growing lag
--   Divine Chi   DIVINE KICK   a pair of wings flapping slowly behind the ball, a halo, solid feathers falling along the lane
-- Every mesh comes from a pool, Anchored, with CanCollide / CanQuery / CanTouch / CastShadow off; each move has one per-frame update function,
-- no Instance creation inside the loop (except the first time when the pool is short), at most 40 MeshParts per move.
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local PowerData = require(KKE:WaitForChild("PowerData"))
local VfxKit = require(script.Parent.VfxKit)
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local BallFlightVFX = require(script.Parent.BallFlightVFX)
local AuraView = require(script.Parent.AuraView)

local PowerFX = {}

-- colours by equipped Chi (main, secondary); also used to tint the charge-up wind around the foot (KickVFX)
PowerFX.AuraColor = {
	[0] = { Color3.fromRGB(255, 255, 255), Color3.fromRGB(205, 228, 255) },
	{ Color3.fromRGB(235, 250, 255), Color3.fromRGB(160, 222, 255) }, -- Wind: bluish white
	{ Color3.fromRGB(255, 132, 47), Color3.fromRGB(229, 56, 59) }, -- Fire: orange-red
	{ Color3.fromRGB(70, 170, 255), Color3.fromRGB(139, 108, 255) }, -- Thunder: blue-violet
	{ Color3.fromRGB(255, 122, 47), Color3.fromRGB(40, 36, 34) }, -- Tiger: orange and black
	{ Color3.fromRGB(47, 200, 176), Color3.fromRGB(255, 197, 49) }, -- Dragon: jade green with gold trim
	{ Color3.fromRGB(255, 224, 74), Color3.fromRGB(255, 255, 255) }, -- Divine: gold and white
}
PowerFX.Moves = { [0] = "FORCE KICK", "GALE KICK", "FIRE KICK", "THUNDER KICK", "TIGER KICK", "DRAGON KICK", "DIVINE KICK" }
local KIND = { [0] = "force", "wind", "fire", "thunder", "tiger", "dragon", "angel" }
local MAX_PARTS = 40
local FAR = CFrame.new(0, -700, 0)

function PowerFX.colors(aura: number): (Color3, Color3)
	local c = PowerFX.AuraColor[aura] or PowerFX.AuraColor[0]
	return c[1], c[2]
end

---------------------------------------------------------------- mesh pool
local pools: { [string]: { BasePart } } = {}
local root: Folder? = nil
local function take(name: string, color: Color3, neon: boolean, alpha: number): BasePart
	if not root or not root.Parent then
		local f = Instance.new("Folder")
		f.Name = "KKEPower"
		f.Parent = workspace
		root = f
		table.clear(pools)
	end
	local list = pools[name]
	if not list then
		list = {}
		pools[name] = list
	end
	local p = table.remove(list)
	if not p or not p.Parent then
		local fresh = (KKE:WaitForChild("PowerMeshes"):FindFirstChild(name) :: BasePart):Clone()
		pcall(function()
			(fresh :: any).DoubleSided = true -- cone and thin ribbons: draw both faces
		end)
		fresh.Parent = root
		p = fresh
	end
	local part = p :: BasePart
	part.Name = name
	part.Color = color
	part.Material = if neon then Enum.Material.Neon else Enum.Material.SmoothPlastic
	part.Transparency = alpha
	return part
end
local function give(p: BasePart)
	if p.Parent then
		p.CFrame = FAR
		p.Transparency = 1
		table.insert(pools[p.Name], p)
	end
end
-- place a mesh: the mesh ORIGIN at origin, scaled by scale
local function put(p: BasePart, origin: CFrame, scale: number)
	local info = PowerData.Items[p.Name]
	p.Size = info.size * scale
	p.CFrame = origin * CFrame.new(info.centre * scale)
end

---------------------------------------------------------------- ground-crack ring mesh (under the standing foot during charge-up when Chi is full)
function PowerFX.crack(at: Vector3, color: Color3, hold: number)
	local p = take("Power_Crack", color, true, 0)
	local t = 0
	local origin = CFrame.new(at) * CFrame.Angles(0, math.random() * math.pi * 2, 0)
	VfxKit.run(function(dt)
		t += dt
		local grow = math.min(t / 0.18, 1)
		put(p, origin, 0.5 + 0.7 * (1 - (1 - grow) ^ 3))
		p.Transparency = if t > hold then math.min((t - hold) / 0.4, 1) else 0
		if t > hold + 0.4 then
			give(p)
			return true
		end
		return false
	end)
end

---------------------------------------------------------------- move-name banner (UI) + scene dim
local band: Frame? = nil
local bandLabel: TextLabel? = nil
local cc: ColorCorrectionEffect? = nil
local function showBand(text: string, color: Color3)
	if not band then
		local gui = Instance.new("ScreenGui")
		gui.Name = "KKEPowerBand"
		gui.ResetOnSpawn = false
		gui.IgnoreGuiInset = true
		gui.DisplayOrder = 8
		gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
		UIStyle.autoScale(gui)
		local f = Instance.new("Frame")
		f.AnchorPoint = Vector2.new(0, 0.5)
		f.Size = UDim2.fromOffset(760, 96)
		f.BackgroundColor3 = UIStyle.C.ink
		f.BackgroundTransparency = 0.25
		f.BorderSizePixel = 0
		f.Parent = gui
		local l = UIStyle.text(f, "", 60, UIStyle.C.white)
		l.Size = UDim2.new(1, -40, 1, 0)
		l.Position = UDim2.fromOffset(30, 0)
		l.TextXAlignment = Enum.TextXAlignment.Left
		band, bandLabel = f, l
	end
	local f, l = band :: Frame, bandLabel :: TextLabel
	l.Text = text .. "!"
	l.TextColor3 = color
	f.Visible = true
	f.Position = UDim2.new(0, -800, 0.3, 0)
	TweenService:Create(f, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.new(0, 0, 0.3, 0) }):Play()
end
local function hideBand()
	local f = band
	if f then
		local tw = TweenService:Create(f, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new(0, -800, 0.3, 0) })
		tw.Completed:Once(function()
			f.Visible = false
		end)
		tw:Play()
	end
end

-- t = 0 (on button release): slight scene dim, the move-name banner slides in, the Chi around the body scales up 1.6x, the ground-crack ring appears.
-- Returns impact(ballPos, dir), called on the exact ball-contact frame (t = 1.2): double-size star flash, three shock rings, FOV +12, the scene brightens again, the banner slides out.
function PowerFX.windup(character: Model, aura: number)
	local main, second = PowerFX.colors(aura)
	if not cc or not cc.Parent then
		local e = Instance.new("ColorCorrectionEffect")
		e.Name = "KKEPowerDim"
		e.Parent = Lighting
		cc = e
	end
	local e = cc :: ColorCorrectionEffect
	TweenService:Create(e, TweenInfo.new(0.15), { Brightness = -0.12, Contrast = 0.15, TintColor = Color3.new(1, 1, 1):Lerp(main, 0.18) }):Play()
	showBand(PowerFX.Moves[aura] or PowerFX.Moves[0], main)
	AuraView.Boost = 1.6
	local foot = character:FindFirstChild("LeftFoot") :: BasePart?
	if foot then
		PowerFX.crack(Vector3.new(foot.Position.X, 0.32, foot.Position.Z), main, 1.3)
	end
	local done = false
	local function restore()
		if done then
			return
		end
		done = true
		TweenService:Create(e, TweenInfo.new(0.3), { Brightness = 0, Contrast = 0, TintColor = Color3.new(1, 1, 1) }):Play()
		hideBand()
		AuraView.Boost = 1
	end
	task.delay(4, restore) -- fallback in case the kick is cancelled midway
	return function(ballPos: Vector3, dir: Vector3)
		restore()
		VfxKit.flash(ballPos, 11, 0.22, second)
		for i = 1, 3 do
			task.delay((i - 1) * 0.06, VfxKit.ring, ballPos + dir * (i - 1) * 2.5, dir, 1.2, 8 + i * 5, 0.5, if i == 2 then second else main, 0.3)
		end
		if not UIMotion.reduced then
			local camera = workspace.CurrentCamera
			local base = 70 -- batch AD3: fixed default (the value read from the camera could already be raised)
			camera.FieldOfView = base + 12
			TweenService:Create(camera, TweenInfo.new(0.4, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { FieldOfView = base }):Play()
		end
	end
end

---------------------------------------------------------------- the move's 3D shapes following the ball
-- Returns { update(pos, dir, speed, dt), wallBreak(pos, dir), finish() }. speed = the displayed speed (fast-forward already applied).
function PowerFX.attach(aura: number, sizeScale: number?)
	local kind = KIND[aura] or "force"
	local main, second = PowerFX.colors(aura)
	local S = sizeScale or 1
	local parts: { BasePart } = {}
	local function add(name: string, color: Color3, neon: boolean, alpha: number): BasePart
		local p = take(name, color, neon, alpha)
		if #parts < MAX_PARTS then
			table.insert(parts, p)
		end
		return p
	end
	local clock, ringT, emberT = 0, 0, 0
	local fade = 1 -- 1 = in flight; drops to 0 over 0.3 s when the ball stops
	local finishing, dead = false, false
	local last = { pos = Vector3.zero, dir = Vector3.zAxis }
	local fx = {}

	local cone: BasePart? = nil
	local wind: { BasePart } = {}
	local shards: { BasePart } = {}
	local flames: { BasePart } = {}
	local embers: { BasePart } = {}
	if kind == "force" then
		cone = add("Power_Cone", main, true, 0.7)
	elseif kind == "wind" then
		wind = { add("Power_Wind_A", main, true, 0.15), add("Power_Wind_B", second, true, 0.15) }
		for i = 1, 6 do
			shards[i] = add("Power_Shard", if i % 2 == 0 then main else second, true, 0.1)
		end
	else
		for i = 1, 6 do
			flames[i] = add("Power_Flame", Color3.new(1, 1, 1), true, 0.05)
		end
		for i = 1, 10 do
			embers[i] = add("Power_Ember", Color3.new(1, 1, 1), true, 1)
			embers[i].CFrame = FAR
		end
	end
	local emberNext = 1
	local dropName = "Power_Ember"
	-- batch K: the remaining four moves
	local bolts: { BasePart } = {}
	local tigerHead: BasePart?, tigerJaw: BasePart?, tigerClaw: BasePart? = nil, nil, nil
	local jawOpen = 0
	local dragonHead: BasePart? = nil
	local segs: { BasePart } = {}
	local hist: { Vector3 } = {}
	local wingL: BasePart?, wingR: BasePart?, halo: BasePart? = nil, nil, nil
	if kind == "thunder" then
		for i = 1, 3 do
			bolts[i] = add("Bolt_" .. i, if i == 2 then second else main, true, 1)
		end
	elseif kind == "tiger" then
		tigerHead = add("Tiger_Head", Color3.new(1, 1, 1), false, 0.2)
		tigerJaw = add("Tiger_Jaw", Color3.new(1, 1, 1), false, 0.2)
		tigerClaw = add("Tiger_Claw", Color3.new(1, 1, 1), true, 0.1)
	elseif kind == "dragon" then
		dragonHead = add("Dragon_Head", Color3.new(1, 1, 1), false, 0)
		for i = 1, 12 do
			segs[i] = add("Dragon_Seg", Color3.new(1, 1, 1), false, 0)
		end
	elseif kind == "angel" then
		wingL = add("Wing_L", Color3.new(1, 1, 1), true, 0.1)
		wingR = add("Wing_R", Color3.new(1, 1, 1), true, 0.1)
		halo = add("Angel_Halo", main, true, 0)
		dropName = "Feather"
		for i = 1, 10 do
			embers[i] = add("Feather", Color3.new(1, 1, 1), true, 1)
			embers[i].CFrame = FAR
		end
	end

	local function place(pos: Vector3, dir: Vector3, k: number)
		local base = CFrame.lookAt(pos, pos - dir) -- the mesh's +Z = flight direction
		local size = (0.55 + 0.95 * k) * S * fade
		if cone then
			put(cone, base, math.max(size, 0.01))
			cone.Transparency = 0.68 + 0.08 * math.sin(clock * 18) -- faint cone, does not hide the ball
		end
		for i, p in ipairs(wind) do -- spins around the flight axis at 2 turns per second
			put(p, base * CFrame.Angles(0, 0, clock * math.pi * 4 + (i - 1) * 0.4), math.max(size * 0.9, 0.01))
		end
		for i, p in ipairs(shards) do
			local ang = clock * 9 + i * 1.05
			local back = 2 + (i * 1.7 + clock * 14) % 10
			put(p, base * CFrame.Angles(0, 0, ang) * CFrame.new(2.4 * size, 0, -back * size) * CFrame.Angles(math.rad(90), 0, 0), math.max(size * 1.3, 0.01))
		end
		if #bolts > 0 then -- Thunder Kick: every 0.1 s switch to another lightning mesh, rotated randomly around the flight axis
			local show = math.floor(clock / 0.1) % 3 + 1
			for i, p in ipairs(bolts) do
				if i == show and fade > 0.05 then
					put(p, base * CFrame.Angles(0, 0, math.floor(clock / 0.1) * 2.1), math.max(size * 0.95, 0.01))
					p.Transparency = 0
				else
					p.Transparency = 1
				end
			end
		end
		if tigerHead and tigerJaw and tigerClaw then -- Tiger Kick: the ball sits in the tiger's mouth; the lower jaw opens on hitting a wall
			local s = math.max(size * 1.15, 0.01)
			put(tigerHead, base, s)
			local info = PowerData.Items.Tiger_Jaw
			tigerJaw.Size = info.size * s
			tigerJaw.CFrame = base * CFrame.new(Vector3.new(0, -0.1, -0.6) * s) * CFrame.Angles(0.12 + jawOpen * 0.65, 0, 0) * CFrame.new(info.centre * s)
			put(tigerClaw, base, s)
		end
		if dragonHead then -- Dragon Kick: dragon head at the ball, body segments take the ball's past positions (growing lag) + coil around the flight path
			put(dragonHead, base, math.max(size * 1.3, 0.01))
			local a, b = VfxKit.perp(dir)
			local prev = pos
			for i, p in ipairs(segs) do
				-- segment i sits a fixed distance behind the head (the body stays connected however fast the ball is), offset sideways towards where the ball has been (growing lag)
				local lag = hist[math.min(i, #hist)] or pos
				local side = lag - pos
				side -= dir * side:Dot(dir)
				if side.Magnitude > 3 then
					side = side.Unit * 3
				end
				local at = pos - dir * (0.8 + i * 1.45) * size + side
				local ph = clock * 7 - i * 0.75
				at += (a * math.cos(ph) + b * math.sin(ph)) * (1.1 * size * math.min(i / 3, 1))
				local toward = prev - at
				local sc = math.max(size * (1 - i * 0.045), 0.01)
				local info = PowerData.Items.Dragon_Seg
				p.Size = info.size * sc
				p.CFrame = (if toward.Magnitude > 0.05 then CFrame.lookAt(at, at - toward) else base.Rotation + at) * CFrame.new(info.centre * sc)
				prev = at
			end
		end
		if wingL and wingR and halo then -- Divine Kick: a pair of wings flapping slowly behind the ball + a halo
			local flap = math.sin(clock * 5) * 0.42
			local s = math.max(size * 1.25, 0.01)
			put(wingR, base * CFrame.new(0, 0, -0.6 * s) * CFrame.Angles(0, 0, -flap), s)
			put(wingL, base * CFrame.new(0, 0, -0.6 * s) * CFrame.Angles(0, 0, flap), s)
			put(halo, base * CFrame.new(0, 1.3 * s, -1.2 * s), math.max(size * 1.2, 0.01))
		end
		for i, p in ipairs(flames) do -- flame tongues hugging the ball, pulsing via scale
			local ang = i * math.pi * 2 / #flames + clock * 2.2
			local pulse = 1 + 0.22 * math.sin(clock * 16 + i * 1.9)
			put(p, base * CFrame.Angles(0, 0, ang) * CFrame.new(0, 0.85 * size, -0.2) * CFrame.Angles(math.rad(10), 0, 0), math.max(size * 1.25 * pulse, 0.01)) -- round end faces the flight direction, the tip trails behind, the flat side rests against the ball
		end
	end

	function fx.update(pos: Vector3, dir: Vector3, speed: number, dt: number)
		if dead then
			return
		end
		clock += dt
		jawOpen = math.max(jawOpen - dt * 2.5, 0)
		if dragonHead then -- remember the ball's path (render coordinates); if the floating origin shifts, drop the old stretch
			if hist[1] and (hist[1] - pos).Magnitude > 300 then
				table.clear(hist)
			end
			table.insert(hist, 1, pos)
			if #hist > 26 then
				table.remove(hist)
			end
		end
		last.pos, last.dir = pos, dir
		local k = BallFlightVFX.k(speed)
		place(pos, dir, k)
		if finishing then
			return
		end
		if kind == "force" then -- a big shock ring released along the flight path every 0.25 s, sized by speed
			ringT += dt
			if ringT >= 0.25 and k > 0.05 then
				ringT = 0
				VfxKit.ring(pos - dir * 1.5, dir, 0.8, (3 + 6 * k) * S, 0.45, main, 0.2)
			end
		elseif kind == "fire" or kind == "angel" then -- embers / feathers drop behind along the lane, then fade out
			emberT += dt
			if emberT >= 0.12 and k > 0.05 then
				emberT = 0
				local p = embers[emberNext]
				emberNext = emberNext % #embers + 1
				local t, vel = 0, Vector3.new((math.random() - 0.5) * 8, 4 + math.random() * 5, -6 * math.random())
				local at = pos
				local slowFall = if kind == "angel" then 0.3 else 1 -- feathers fall slowly
				p.Size = PowerData.Items[dropName].size * (0.8 + math.random() * 0.9) * S
				VfxKit.run(function(d)
					t += d
					vel += Vector3.new(0, -60 * d * slowFall, 0)
					at += vel * d
					if at.Y < 0.4 then
						at = Vector3.new(at.X, 0.4, at.Z)
						vel = Vector3.zero
					end
					p.CFrame = CFrame.new(at) * CFrame.Angles(t * 7, t * 5, 0)
					p.Transparency = math.clamp((t - 0.5) / 0.4, 0, 1)
					return t > 0.9 or dead
				end)
			end
		end
	end

	-- each wall broken during a Special Move kick: add 1 shock ring in the Chi colour
	function fx.wallBreak(pos: Vector3, dir: Vector3)
		VfxKit.ring(pos, dir, 1.5, 12 * S, 0.45, main, 0.28)
		jawOpen = 1 -- Tiger Kick: open the mouth on hitting a wall
		if kind == "thunder" then -- Thunder Kick: add an expanding ring of sparks
			local p = take("Bolt_Ring", second, true, 0)
			local t = 0
			local base = CFrame.lookAt(pos, pos - dir)
			VfxKit.run(function(d)
				t += d
				local u = math.min(t / 0.35, 1)
				put(p, base * CFrame.Angles(0, 0, t * 9), (2 + 9 * u) * S)
				p.Transparency = u * u
				if u >= 1 then
					give(p)
					return true
				end
				return false
			end)
		end
	end

	-- ball stopped: the shapes shrink and fade out over 0.3 s
	function fx.finish()
		if finishing then
			return
		end
		finishing = true
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			fade = math.max(1 - t / 0.3, 0)
			place(last.pos, last.dir, 0)
			if fade <= 0 then
				dead = true
				for _, p in ipairs(parts) do
					give(p)
				end
				return true
			end
			return false
		end)
	end
	return fx
end

---------------------------------------------------------------- BOSS takedown hit: 16 big mesh chunks flying along the ball's direction + gold shock rings
function PowerFX.bossBurst(centre: () -> Vector3, hit: Vector3, dir: Vector3, color: Color3, width: number, height: number)
	local gold = Color3.fromRGB(255, 197, 49)
	for i = 1, 16 do
		local name = ("Boss_Chunk_%d"):format((i - 1) % 6 + 1)
		local p = take(name, color:Lerp(Color3.new(0, 0, 0), math.random() * 0.2), false, 0)
		local scale = 1.1 + math.random() * 1.2
		p.Size = PowerData.Items[name].size * scale
		p.CFrame = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		local c = centre()
		local rel = Vector3.new(hit.X - c.X + (math.random() - 0.5) * width * 0.45, 2 + math.random() * (height - 4), 0.5)
		local vel = (dir + Vector3.new((math.random() - 0.5) * 1.1, 0.25 + math.random() * 0.6, 0)).Unit * (38 + math.random() * 46)
		local t = 0
		local base = c
		VfxKit.debris(p, function()
			t += 0
			return Vector3.new(centre().X, 0, centre().Z)
		end, Vector3.new(rel.X, rel.Y, rel.Z), vel, Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 7, 2.6, 0.2, true)
		local _ = base
	end
	for i = 1, 2 do
		task.delay((i - 1) * 0.08, VfxKit.ring, hit, Vector3.new(0, 0, -1), 2, 16 + i * 9, 0.6, gold, 0.4)
	end
	VfxKit.flash(hit, 9, 0.2, Color3.fromRGB(255, 240, 190))
end

return PowerFX
