--!strict
-- GATE BURST (batch GS2): the second look of the gate smash, used by client/GateSmash while Features.GateSmashV2 is on.
-- Picture only, on the kicker's device. On the frame the ball breaks the sign board (or a beam segment) the part is hidden by GateSmash and
-- this module puts a LATTICE OF BRICKS exactly where it was (2 x 4 and 2 x 2 stud bricks laid flat against the gate, in the colours of the
-- part itself), so for one frame the board looks built of bricks; then the lattice tears open from the crossing point:
--   * bricks within NEAR studs are carried along the ball direction (0.35 x ball speed, 60 .. 220) plus a spread of 20 .. 60;
--   * bricks farther away wait a moment (the tear travels outwards), then burst out and up (15 .. 45) and fall, spinning;
--   * life 1.8 s, the last 0.4 s they shrink (in 5 steps: few Size writes);
--   * a beam segment keeps a few crooked bricks at both ends of the gap until the beam comes back.
-- Crossing point: two thick shock rings growing to 30 studs and 10 solid streaks (VfxKit mesh WindStreak) in the trail colour, 0.2 s.
-- Everything comes from pools built once in init (two smashes can overlap); nothing is created while the ball flies. No physics.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local MapKit = require(KKE.MapKit)
local Lane = require(script.Parent.Lane)
local VfxKit = require(script.Parent.VfxKit)

local GateBurst = {}

local FAR = CFrame.new(0, -660, 0)
local G = 60
local BIG, SMALL = 64, 68 -- pool: 2 x 4 bricks and 2 x 2 bricks (one board = about 28 + 30, one beam segment = about 21 + 2)
local RINGS, RAYS = 4, 20 -- two rings and ten streaks per smash
local LIFE, SHRINK = 1.8, 0.4
local NEAR = 8
local TEAR = 160 -- studs per second: how fast the tear travels from the crossing point through the lattice
local RING_LIFE, RAY_LIFE = 0.32, 0.2
local FLAT = CFrame.Angles(-math.pi / 2, 0, 0) -- brick laid against the gate: studs towards the kicker, 4 (or 2) wide, 2 high, 1 deep
local NAVY = Color3.fromHex("1B2440")
local GOLD = Color3.fromHex("F2B632")
local WHITE = Color3.new(1, 1, 1)

type Brick = {
	part: MeshPart, base: Vector3, on: boolean, t: number, delay: number, life: number, step: number, stuck: boolean,
	x: number, y: number, z: number, vx: number, vy: number, vz: number, rot: CFrame, axis: Vector3, spin: number,
}
type Ring = { part: MeshPart, on: boolean, t: number, delay: number, x: number, y: number, z: number, rot: CFrame, d1: number }
type Ray = { part: BasePart, on: boolean, t: number, x: number, y: number, z: number, dir: Vector3, len: number }

local big: { Brick } = {}
local small: { Brick } = {}
local rings: { Ring } = {}
local rays: { Ray } = {}
local nextBig, nextSmall, nextRing, nextRay = 0, 0, 0, 0
local conn: RBXScriptConnection? = nil
local ready = false
local rng = Random.new()
local moveParts: { BasePart } = {}
local moveCFs: { CFrame } = {}

GateBurst.NAVY, GateBurst.GOLD = NAVY, GOLD

local function rnd(a: number, b: number): number
	return a + (b - a) * rng:NextNumber()
end

function GateBurst.ready(): boolean
	return ready
end

local function update(dt: number)
	local oz = Lane.originZ
	local floor = MapKit.GroundY + 0.5
	local n = 0
	local busy = false
	for pass = 1, 2 do
		local list: { Brick } = if pass == 1 then big else small
		for _, it in ipairs(list) do
			if it.on then
				it.t += dt
				local t = it.t - it.delay
				if it.t >= it.life then
					it.on = false
					if it.step ~= 0 then
						it.step = 0
						it.part.Size = it.base
					end
					n += 1
					moveParts[n], moveCFs[n] = it.part, FAR
				elseif t > 0 and not it.stuck then
					busy = true
					local left = it.life - it.t
					if left < SHRINK then
						local step = 5 - math.floor(left / SHRINK * 5) -- 1 .. 5
						if step ~= it.step then
							it.step = step
							it.part.Size = it.base * (1 - 0.18 * step)
						end
					end
					local y = math.max(it.y + it.vy * t - 0.5 * G * t * t, floor)
					n += 1
					moveParts[n] = it.part
					moveCFs[n] = CFrame.new(it.x + it.vx * t, y, it.z + it.vz * t - oz) * CFrame.fromAxisAngle(it.axis, it.spin * t) * it.rot
				else
					busy = true -- still in its place in the lattice (the tear has not reached it) or a crooked brick left on the beam
					n += 1
					moveParts[n], moveCFs[n] = it.part, CFrame.new(it.x, it.y, it.z - oz) * it.rot
				end
			end
		end
	end
	for _, r in ipairs(rings) do
		if r.on then
			r.t += dt
			local u = (r.t - r.delay) / RING_LIFE
			if u >= 1 then
				r.on = false
				r.part.Transparency = 1
				n += 1
				moveParts[n], moveCFs[n] = r.part, FAR
			else
				busy = true
				if u > 0 then
					local e = 1 - (1 - u) * (1 - u) * (1 - u)
					local d = 3 + (r.d1 - 3) * e
					r.part.Size = Vector3.new(d, 1.6 - 1.1 * e, d)
					r.part.Transparency = if u < 0.5 then 0 else (u - 0.5) * 2
					n += 1
					moveParts[n], moveCFs[n] = r.part, CFrame.new(r.x, r.y, r.z - oz) * r.rot
				end
			end
		end
	end
	for _, s in ipairs(rays) do
		if s.on then
			s.t += dt
			local u = s.t / RAY_LIFE
			if u >= 1 then
				s.on = false
				s.part.Transparency = 1
				n += 1
				moveParts[n], moveCFs[n] = s.part, FAR
			else
				busy = true
				local e = 1 - (1 - u) * (1 - u)
				local len = s.len * (0.35 + 0.65 * e)
				local w = 1.5 * (1 - 0.6 * u)
				s.part.Size = Vector3.new(w, len, w)
				s.part.Transparency = u * u
				local at = Vector3.new(s.x, s.y, s.z - oz) + s.dir * (1.5 + s.len * 0.9 * e + len / 2)
				n += 1
				moveParts[n], moveCFs[n] = s.part, VfxKit.alongY(at, s.dir)
			end
		end
	end
	for i = n + 1, #moveParts do
		moveParts[i], moveCFs[i] = nil, nil
	end
	if n > 0 then
		workspace:BulkMoveTo(moveParts, moveCFs, Enum.BulkMoveMode.FireCFrameChanged)
	end
	if not busy and conn then
		conn:Disconnect()
		conn = nil
	end
end

local function ensureLoop()
	if conn then
		return
	end
	conn = RunService.RenderStepped:Connect(function(dt: number)
		local slow = workspace:GetAttribute("KKE_Slow")
		update(if typeof(slow) == "number" then dt * math.clamp(slow, 0.1, 1) else dt)
	end)
end

-- one brick of the lattice: centre (x, y above the world origin, real lane z), width 4 or 2; hit point and ball data for its flight
local function place(wide: boolean, x: number, y: number, z: number, color: Color3, hx: number, hy: number, dir: Vector3, carry: number, stuck: number?)
	local it: Brick
	if wide then
		nextBig = nextBig % #big + 1
		it = big[nextBig]
	else
		nextSmall = nextSmall % #small + 1
		it = small[nextSmall]
	end
	local ox, oy = x - hx, y - hy
	local dist = math.sqrt(ox * ox + oy * oy)
	if dist < 0.05 then
		ox, oy, dist = 0, 1, 0.05
	end
	local ux, uy = ox / dist, oy / dist
	it.on, it.t, it.life = true, 0, LIFE
	it.x, it.y, it.z = x, y, z
	it.rot = FLAT
	it.stuck = false
	it.axis = Vector3.new(rnd(-1, 1), rnd(-1, 1), rnd(-0.4, 0.4)).Unit
	it.spin = rnd(3, 10)
	if stuck then -- a crooked brick left at the end of the gap in the beam: it stays until the beam comes back
		it.stuck, it.life, it.delay = true, stuck, 0
		it.x, it.y = x + rnd(-0.5, 0.5), y + rnd(-0.35, 0.35)
		it.rot = CFrame.Angles(rnd(-0.25, 0.25), rnd(-0.3, 0.3), rnd(-0.35, 0.35)) * FLAT
		it.vx, it.vy, it.vz = 0, 0, 0
	elseif dist <= NEAR then
		local side = rnd(20, 60)
		it.delay = 0
		it.vx, it.vy, it.vz = dir.X * carry + ux * side, dir.Y * carry + uy * side + rnd(0, 14), dir.Z * carry + rnd(-10, 10)
	else
		local out = rnd(15, 45)
		it.delay = math.min((dist - NEAR) / TEAR, 0.22)
		it.life = LIFE + it.delay
		it.vx, it.vy, it.vz = ux * out, uy * out * 0.5 + rnd(15, 32), rnd(6, 26)
	end
	if it.step ~= 0 then
		it.step = 0
		it.part.Size = it.base
	end
	it.part.Color = color
end

-- kind "board" | "beam"; rectangle x0 .. x1 (world x) and y0 .. y1 (above the ground) of the part that was hidden; z = real lane z of its
-- face; hit point (hx, hy as drawn); dir and speed of the ball; main = club colour (beam); trail = colour of ring and streaks;
-- low = weak device (8 bricks around the hit, no ring, no streak); back = seconds until the part comes back. Returns the number of bricks.
function GateBurst.burst(kind: string, x0: number, x1: number, y0: number, y1: number, z: number, hx: number, hy: number, dir: Vector3, speed: number, main: Color3, trail: Color3, low: boolean, back: number): number
	if not ready then
		return 0
	end
	local gy = MapKit.GroundY
	local carry = math.clamp(0.35 * speed, 60, 220)
	local rows = math.max(1, math.round((y1 - y0) / 2))
	local rowH = (y1 - y0) / rows -- 2, or a little less: the rows then overlap by a hair instead of leaving a slit
	local count = 0
	local cx = math.clamp(hx, x0, x1)
	local cy = math.clamp(hy - gy, y0, y1)
	for row = 1, rows do
		local y = gy + y0 + rowH * (row - 0.5)
		local edge = row == 1 or row == rows
		-- running bond: every other row is shifted by half a brick
		local x = x0 - (if row % 2 == 0 then 0 elseif kind == "beam" then 2 else 1)
		local wide = row % 2 == 0
		local col = 0
		while x < x1 - 0.5 do
			col += 1
			local w = if wide or kind == "beam" then 4 else 2
			if x + w > x1 + 1 then
				w = 2 -- the last brick of a row does not stick out
			end
			local mid = x + w / 2
			if mid > x0 - 0.5 and mid < x1 + 0.5 then
				local color: Color3
				if kind == "beam" then
					color = if edge and col % 5 == 0 then GOLD else main
				elseif w == 2 and edge then
					color = GOLD -- the gold trims of the board
				elseif w == 2 and math.abs(mid - (x0 + x1) / 2) < 13 and rng:NextNumber() < 0.45 then
					color = WHITE -- the text
				else
					color = NAVY
				end
				local dx, dy = mid - cx, (y - gy) - cy
				local near = dx * dx + dy * dy
				if not low or near <= 30 then
					local atEnd = kind == "beam" and not low and (mid - x0 < 4.5 or x1 - mid < 4.5)
					place(w == 4, mid, y, z, color, cx, gy + cy, dir, carry, if atEnd and rng:NextNumber() < 0.6 then back else nil)
					count += 1
				end
			end
			x += w
			if kind ~= "beam" then
				wide = not wide
			end
		end
	end
	if not low then
		local rot = CFrame.lookAt(Vector3.zero, dir) * CFrame.Angles(math.pi / 2, 0, 0)
		for i = 1, 2 do
			nextRing = nextRing % #rings + 1
			local r = rings[nextRing]
			r.on, r.t, r.delay = true, 0, (i - 1) * 0.07
			r.x, r.y, r.z = hx, hy, z - 1
			r.rot = rot
			r.d1 = if i == 1 then 30 else 20
			r.part.Color = trail
		end
		local a, b = VfxKit.perp(dir)
		local turn = rnd(0, math.pi * 2)
		for i = 1, 10 do
			nextRay = nextRay % #rays + 1
			local s = rays[nextRay]
			local ang = turn + (i - 1) * math.pi * 2 / 10 + rnd(-0.15, 0.15)
			s.on, s.t = true, 0
			s.x, s.y, s.z = hx, hy, z - 1
			s.dir = (a * math.cos(ang) + b * math.sin(ang) + dir * 0.25).Unit
			s.len = rnd(7, 12)
			s.part.Color = trail
		end
	end
	ensureLoop()
	update(0) -- the lattice stands in place on this very frame (the part has just been hidden)
	return count
end

-- puts every flying or crooked brick away on the next frame (the kick show was ended)
function GateBurst.clear()
	for pass = 1, 2 do
		local list: { Brick } = if pass == 1 then big else small
		for _, it in ipairs(list) do
			if it.on then
				it.t = it.life
			end
		end
	end
end

-- builds the pools once. Returns false if a template is missing (GateSmash then keeps its first look).
function GateBurst.init(): boolean
	if ready then
		return true
	end
	local templates = ReplicatedStorage:WaitForChild("KK_ImpactFX", 10)
	local tBig = templates and templates:FindFirstChild("FXBrick4")
	local tSmall = templates and templates:FindFirstChild("FXBrick2")
	local tRing = templates and templates:FindFirstChild("FXRing")
	if not (tBig and tBig:IsA("MeshPart") and tSmall and tSmall:IsA("MeshPart") and tRing and tRing:IsA("MeshPart")) then
		return false
	end
	local folder = Instance.new("Folder")
	folder.Name = "KKE_GateBurst"
	folder.Parent = workspace
	local function make(tpl: MeshPart, transparency: number): MeshPart
		local p = tpl:Clone()
		p.Anchored = true
		p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
		p.Transparency = transparency
		p.CFrame = FAR
		p.Parent = folder
		return p
	end
	local function brick(tpl: MeshPart): Brick
		local p = make(tpl, 0)
		return {
			part = p, base = p.Size, on = false, t = 0, delay = 0, life = LIFE, step = 0, stuck = false,
			x = 0, y = 0, z = 0, vx = 0, vy = 0, vz = 0, rot = FLAT, axis = Vector3.yAxis, spin = 0,
		}
	end
	for i = 1, BIG do
		big[i] = brick(tBig)
		if i % 20 == 0 then
			task.wait()
		end
	end
	for i = 1, SMALL do
		small[i] = brick(tSmall)
		if i % 20 == 0 then
			task.wait()
		end
	end
	for i = 1, RINGS do
		local p = make(tRing, 1)
		p.Material = Enum.Material.Neon
		rings[i] = { part = p, on = false, t = 0, delay = 0, x = 0, y = 0, z = 0, rot = CFrame.identity, d1 = 30 }
	end
	for i = 1, RAYS do -- streaks: VfxKit meshes taken once and kept for good (never handed back to its pool)
		local p = VfxKit.mesh("WindStreak", WHITE, Enum.Material.Neon, 1)
		p.CFrame = FAR
		rays[i] = { part = p, on = false, t = 0, x = 0, y = 0, z = 0, dir = Vector3.yAxis, len = 8 }
	end
	ready = true
	workspace:SetAttribute("KKE_GateBurstPool", #big + #small + #rings + #rays)
	return true
end

return GateBurst
