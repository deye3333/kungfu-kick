--!strict
-- GATE SMASH (batch GS1). Client only, picture and sound on the kicker's device: the server knows nothing, the distance never changes.
-- When the drawn ball crosses the plane of a zone gate inside the SIGN BOARD or the BEAM (ball radius included), that part and its text
-- vanish on that very frame and brick pieces in the club colour and white burst out of it, with a solid shock ring in the trail colour and
-- a sound; two seconds later the part pops back. Under the board or over the gate: nothing happens.
--   * Detection: BallSim calls GateSmash.step with the drawn ball position every frame of a flight; the crossing point is interpolated
--     between two frames. Only gates ahead of the ball matter (the ball of a rebound flies back: ignored).
--   * Pieces: an OWN pool of 40 meshes (FXBrick2 / FXBrick1 / FXChip of ReplicatedStorage.KK_ImpactFX) and 2 rings (FXRing), cloned once at start,
--     parked far away, moved by code in one BulkMoveTo per frame; no physics, no Instance.new during a kick.
--   * The gate must be the split template of tools\BuildGateSmash.lua (meshes "..__board", "..__beamL/M/R"). With the old one-mesh gate
--     nothing can be hidden: pieces and ring still fly and the whole gate shakes (2 degrees, 0.3 s).
--   * Weak device (saved graphics level 3 or lower): the part hides for 0.5 s, 8 pieces at most, no ring.
--   * Off switch: Features.GateSmash. Dev: /kk gate <height> flies a picture-only ball through the nearest gate (GateSmash.demo).
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE.Econ)
local Features = require(KKE.Features)
local ItemKit = require(KKE.ItemKit)
local MapKit = require(KKE.MapKit)
local ZoneData = require(KKE.ZoneData)
local BallSim = require(script.Parent.BallSim)
local GateBurst = require(script.Parent.GateBurst)
local Lane = require(script.Parent.Lane)
local SFX = require(script.Parent.SFX)
local ZoneScenery = require(script.Parent.ZoneScenery)

local GateSmash = {}

local FAR = CFrame.new(0, -640, 0)
local G = 60 -- gravity of the pieces (studs/s^2), as client/ImpactFX
local KINDS: { { any } } = { { "FXBrick2", 16 }, { "FXBrick1", 12 }, { "FXChip", 12 } } -- 40 pieces, mixed in the pool order below
local PIECES = 40
local RINGS = 2
local LIFE, SHRINK_AT = 1.4, 1.0
local NEAR = 6 -- pieces this close to the crossing point are carried by the ball
local BACK_AFTER, BACK_AFTER_WEAK = 2, 0.5
local POP = 0.25 -- seconds of the pop when a part comes back: 0.6 -> 1.05 -> 1
local PLANE = -3.25 -- the board hangs this far in front of the gate centre (lane axis)
-- gate frame (x across, y above the ground): board with trims 21.5 .. 28.5 and |x| <= 20.5; hangers, gold strip and beam 28.5 .. 34, |x| <= 59
local BOARD_X, BOARD_Y0, BOARD_Y1 = 20.5, 21.5, 28.5
local BEAM_X, BEAM_Y1 = 59, 34
local WHITE = Color3.new(1, 1, 1)
local TRAIL = { Color3.fromRGB(255, 250, 235), Color3.fromRGB(57, 182, 255), Color3.fromRGB(255, 197, 49) } -- as client/BallTrail

type Piece = { part: MeshPart, base: Vector3, on: boolean, t: number, x: number, y: number, z: number, vx: number, vy: number, vz: number, yaw: CFrame, axis: Vector3, spin: number }
type Ring = { part: MeshPart, on: boolean, t: number, x: number, y: number, z: number, rot: CFrame, s1: number }
type Hidden = { model: Model, part: BasePart, rel: CFrame, base: Vector3, back: number, scale: boolean, gui: SurfaceGui? }

local pieces: { Piece } = {}
local rings: { Ring } = {}
local nextPiece, nextRing = 0, 0
local hidden: { Hidden } = {}
local shakes: { { model: Model, base: CFrame, origin: number, t: number } } = {}
local conn: RBXScriptConnection? = nil
local ready = false
local rng = Random.new()
local moveParts: { BasePart } = {}
local moveCFs: { CFrame } = {}
-- per kick
local kickSeen = -2
local prevX, prevY, prevZ, hasPrev = 0, 0, 0, false
local smashed = 0
local total = 0 -- smashes since the start (dev attribute)
local clock = 0 -- show time (slowed by /kk slow like the pieces); only runs while the loop runs

local function rnd(a: number, b: number): number
	return a + (b - a) * rng:NextNumber()
end

local function weak(): boolean
	local forced = workspace:GetAttribute("KKE_GateWeak") -- dev: true / false overrides the device setting
	if typeof(forced) == "boolean" then
		return forced
	end
	local ok, q = pcall(function()
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel
	end)
	return ok and q ~= Enum.SavedQualitySetting.Automatic and q.Value <= 3
end

local function pop(u: number): number
	return if u < 0.6 then 0.6 + 0.45 * (u / 0.6) else 1.05 - 0.05 * ((u - 0.6) / 0.4)
end

local function update(dt: number)
	local oz = Lane.originZ
	local n = 0
	local busy = false
	for _, it in ipairs(pieces) do
		if it.on then
			it.t += dt
			local t = it.t
			if t >= LIFE then
				it.on = false
				it.part.Size = it.base
				n += 1
				moveParts[n], moveCFs[n] = it.part, FAR
			else
				busy = true
				local y = math.max(it.y + it.vy * t - 0.5 * G * t * t, MapKit.GroundY + 0.3)
				if t > SHRINK_AT then
					it.part.Size = it.base * math.max(1 - (t - SHRINK_AT) / (LIFE - SHRINK_AT), 0.05)
				end
				n += 1
				moveParts[n] = it.part
				moveCFs[n] = CFrame.new(it.x + it.vx * t, y, it.z + it.vz * t - oz) * it.yaw * CFrame.fromAxisAngle(it.axis, it.spin * t)
			end
		end
	end
	for _, r in ipairs(rings) do
		if r.on then
			r.t += dt
			local u = r.t / 0.25
			if u >= 1 then
				r.on = false
				r.part.Transparency = 1
				n += 1
				moveParts[n], moveCFs[n] = r.part, FAR
			else
				busy = true
				local e = 1 - (1 - u) * (1 - u) * (1 - u)
				local d = 2 + (r.s1 - 2) * e
				r.part.Size = Vector3.new(d, 0.1 + 0.5 * (1 - e), d)
				r.part.Transparency = 0.1 + 0.9 * u * u
				n += 1
				moveParts[n], moveCFs[n] = r.part, CFrame.new(r.x, r.y, r.z - oz) * r.rot
			end
		end
	end
	for i = n + 1, #moveParts do
		moveParts[i], moveCFs[i] = nil, nil
	end
	if n > 0 then
		workspace:BulkMoveTo(moveParts, moveCFs, Enum.BulkMoveMode.FireCFrameChanged)
	end
	-- parts that come back
	clock += dt
	local now = clock
	for i = #hidden, 1, -1 do
		local h = hidden[i]
		local since = now - h.back
		if since >= 0 then
			if not h.part.Parent or not h.model.Parent then
				table.remove(hidden, i)
			else
				local u = math.clamp(since / POP, 0, 1)
				local s = if u >= 1 then 1 else pop(u)
				h.part.Transparency = if h.part.Name == "SignCarrier" then 1 else 0
				if h.gui then
					h.gui.Enabled = true
				end
				local cf = h.model:GetPivot() * h.rel
				if h.scale then
					h.part.Size = h.base * s
					h.part.CFrame = cf
				else -- a stud mesh is never scaled: it drops back into place with a small overshoot
					h.part.CFrame = cf * CFrame.new(0, (1 - s) * 5, 0)
				end
				if u >= 1 then
					table.remove(hidden, i)
				else
					busy = true
				end
			end
		else
			busy = true
		end
	end
	for i = #shakes, 1, -1 do
		local s = shakes[i]
		s.t += dt
		if s.t >= 0.3 or s.origin ~= oz or not s.model.Parent then
			if s.origin == oz and s.model.Parent then
				s.model:PivotTo(s.base)
			end
			table.remove(shakes, i)
		else
			busy = true
			local k = 1 - s.t / 0.3
			s.model:PivotTo(s.base * CFrame.Angles(math.rad(2) * k * math.sin(s.t * 60), 0, 0))
		end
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

local function throw(x: number, y: number, z: number, vx: number, vy: number, vz: number, color: Color3)
	nextPiece = nextPiece % #pieces + 1 -- the pool is mixed (big, small, chip in turn), so any run of it is a mix
	local it = pieces[nextPiece]
	it.on, it.t = true, 0
	it.x, it.y, it.z, it.vx, it.vy, it.vz = x, y, z, vx, vy, vz
	it.yaw = CFrame.Angles(0, math.rad(90 * rng:NextInteger(0, 3)), 0)
	it.axis = Vector3.new(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).Unit
	it.spin = rnd(4, 11)
	it.part.Size = it.base
	it.part.Color = color
end

-- the breakable parts of a gate under the crossing point: the board (with the text part) or the beam segment at x
local function partsAt(model: Model, kind: string, relX: number): ({ BasePart }, SurfaceGui?)
	local out: { BasePart } = {}
	local gui: SurfaceGui? = nil
	local pivot = model:GetPivot()
	for _, p in ipairs(model:GetChildren()) do
		if p:IsA("BasePart") then
			if kind == "board" then
				if string.find(p.Name, "__board", 1, true) then
					table.insert(out, p)
				elseif p.Name == "SignCarrier" then
					table.insert(out, p)
					gui = p:FindFirstChildOfClass("SurfaceGui")
				end
			elseif string.find(p.Name, "__beam", 1, true) then
				local c = pivot:PointToObjectSpace(p.Position)
				if math.abs(relX - c.X) <= p.Size.X / 2 + 0.01 then
					table.insert(out, p)
				end
			end
		end
	end
	return out, gui
end

local function isHidden(part: BasePart): boolean
	for _, h in ipairs(hidden) do
		if h.part == part then
			return true
		end
	end
	return false
end

-- kind "board" | "beam"; hit = crossing point (x, y as drawn, real lane z); dir = ball direction; speed in studs/s as shown
local function smash(zone: number, kind: string, hx: number, hy: number, hz: number, dir: Vector3, speed: number, trail: Color3)
	local low = weak()
	local model = ZoneScenery.gateModel(zone)
	local gy = MapKit.GroundY
	-- the rectangle the pieces come out of (gate frame): the board, or the beam segment that was hit (the whole beam on the one-mesh gate)
	local x0, x1, y0, y1 = -BOARD_X, BOARD_X, BOARD_Y0, BOARD_Y1
	if kind == "beam" then
		x0, x1, y0, y1 = math.max(hx - 20, -BEAM_X), math.min(hx + 20, BEAM_X), 30, BEAM_Y1
	end
	local split = false
	local wx0, wx1 = x0, x1 -- world x of the same rectangle (second look)
	if model then
		local parts, gui = partsAt(model, kind, hx)
		local pivot = model:GetPivot()
		for _, p in ipairs(parts) do
			split = split or p.Name ~= "SignCarrier"
			if not isHidden(p) then
				table.insert(hidden, {
					model = model,
					part = p,
					rel = pivot:ToObjectSpace(p.CFrame),
					base = p.Size,
					back = clock + (if low then BACK_AFTER_WEAK else BACK_AFTER),
					scale = kind == "board", -- the board and its text part have no studs; a beam segment is a stud mesh
					gui = if p.Name == "SignCarrier" then gui else nil,
				})
				p.Transparency = 1
				if p.Name == "SignCarrier" and gui then
					gui.Enabled = false
				end
			end
			if kind == "beam" then
				local c = pivot:PointToObjectSpace(p.Position)
				x0, x1 = c.X - p.Size.X / 2, c.X + p.Size.X / 2
				wx0, wx1 = p.Position.X - p.Size.X / 2, p.Position.X + p.Size.X / 2
			end
		end
		if not split and kind == "beam" then -- nothing to take out: the whole gate shakes
			table.insert(shakes, { model = model, base = pivot, origin = Lane.originZ, t = 0 })
		end
	end
	local club = Econ.Clubs[math.clamp(zone, 1, #Econ.Clubs)]
	local main = if club then Color3.fromHex(club.colors[1]) else WHITE
	local carry = math.clamp(0.35 * speed, 60, 220)
	local n = if low then 8 else PIECES
	local nearN = math.floor(n * 0.45)
	local cx, cy = math.clamp(hx, x0, x1), math.clamp(hy - gy, y0, y1)
	local v2 = Features.GateSmashV2 and GateBurst.ready() and split -- the one-mesh gate cannot hide a part: first look
	if v2 then -- batch GS2: a lattice of bricks stands where the part was, then tears open (client/GateBurst)
		if kind ~= "beam" then
			wx0, wx1 = x0, x1
		end
		n = GateBurst.burst(kind, wx0, wx1, y0, y1, if kind == "beam" then hz + 0.75 else hz, hx, hy, dir, speed, main, trail, low, if low then BACK_AFTER_WEAK else BACK_AFTER)
	end
	for i = 1, if v2 then 0 else n do
		local px, py
		if i <= nearN then
			local a, r = rnd(0, math.pi * 2), rnd(0, 4.5)
			px, py = math.clamp(cx + math.cos(a) * r, x0, x1), math.clamp(cy + math.sin(a) * r, y0, y1)
		else
			px, py = rnd(x0, x1), rnd(y0, y1)
		end
		local ox, oy = px - cx, py - cy
		local dist = math.sqrt(ox * ox + oy * oy)
		if dist < 0.05 then
			local a = rnd(0, math.pi * 2)
			ox, oy, dist = math.cos(a), math.sin(a), 1
		end
		ox, oy = ox / dist, oy / dist
		local vx, vy, vz
		if dist <= NEAR then
			local side = rnd(20, 60)
			vx, vy, vz = dir.X * carry + ox * side, dir.Y * carry + oy * side + rnd(0, 12), dir.Z * carry
		else
			local out = rnd(10, 30)
			vx, vy, vz = ox * out, oy * out + rnd(2, 10), rnd(4, 14)
		end
		throw(px, gy + py, hz, vx, vy, vz, if rng:NextNumber() < 0.6 then main else WHITE)
	end
	if not low and not v2 then
		nextRing = nextRing % RINGS + 1
		local r = rings[nextRing]
		r.on, r.t = true, 0
		r.x, r.y, r.z = hx, hy, hz
		r.rot = CFrame.lookAt(Vector3.zero, dir) * CFrame.Angles(math.pi / 2, 0, 0) -- the flat ring faces along the ball direction
		r.s1 = 18
		r.part.Color = trail
		r.part.Transparency = 0.1
	end
	smashed += 1
	total += 1
	-- sound on this frame: each further gate of the same kick 6% higher (at most +30%)
	local name = if SFX.loaded("impact_l3") then "impact_l3" else "crack_brick"
	SFX.play(name, { rate = 1 + 0.06 * math.min(smashed - 1, 5), wallFree = true })
	if v2 then -- a light shake on every broken gate (about 0.3 studs, gone in 0.15 s), weaker on the 2nd, 3rd ...; FOV bump on the first only
		BallSim.impulse(0.3 * 0.7 ^ math.min(smashed - 1, 4), if smashed == 1 then 2 else 0, 0)
	elseif smashed == 1 then
		BallSim.impulse(0, 2, 0) -- the field of view bumps by 2 degrees on the first gate of a kick only; no hit-stop
	end
	ensureLoop()
	workspace:SetAttribute("KKE_GateSmash", ("%d zone %d %s x=%.1f y=%.1f split=%s low=%s pieces=%d sound=%s v2=%s"):format(total, zone, kind, hx, hy - gy, tostring(split), tostring(low), n, name, tostring(v2)))
end

-- every frame of a flight: the drawn ball position (x, y; zr = real lane z), speed as shown, the kick counter and the trail colour
function GateSmash.step(x: number, y: number, zr: number, speed: number, kick: number, trail: Color3?)
	if not ready then
		return
	end
	if kick ~= kickSeen then
		kickSeen = kick
		hasPrev = false
		smashed = 0
	end
	if hasPrev and zr > prevZ then
		local world = Lane.world
		local r = Balance.Flight.BallRadius
		for zone = 1, #ZoneData.Zones do
			local plane = ZoneData.gateD(zone, world) + PLANE
			if prevZ < plane and zr >= plane then
				local u = (plane - prevZ) / (zr - prevZ)
				local hx, hy = prevX + (x - prevX) * u, prevY + (y - prevY) * u
				local gy = hy - MapKit.GroundY
				local kind: string? = nil
				if gy >= BOARD_Y0 - r and gy <= BOARD_Y1 + r and math.abs(hx) <= BOARD_X + r then
					kind = "board"
				elseif gy > BOARD_Y1 + r and gy <= BEAM_Y1 + r and math.abs(hx) <= BEAM_X then
					kind = "beam"
				end
				if kind then
					local step = Vector3.new(x - prevX, y - prevY, zr - prevZ)
					smash(zone, kind, hx, hy, plane, if step.Magnitude > 1e-4 then step.Unit else Vector3.zAxis, speed, trail or TRAIL[1])
				end
			end
		end
	end
	prevX, prevY, prevZ, hasPrev = x, y, zr, true
end

-- batch LV1: the kick show was ended (LEAVE): every hidden board / beam is back on the next frame, the flying bricks are put away
function GateSmash.restore()
	for _, h in ipairs(hidden) do
		h.back = math.min(h.back, clock - POP)
	end
	for _, it in ipairs(pieces) do
		if it.on then
			it.t = LIFE
		end
	end
	GateBurst.clear()
end

-- dev (/kk gate <height>): a picture-only ball flies through the nearest gate at this height above the ground. Not a kick.
local demoId = -10
function GateSmash.demo(height: number): string
	if not Features.GateBoards then
		return "Gate boards are off"
	end
	if not ready then
		return "gate smash is off or not ready"
	end
	if BallSim.Live.active then
		return "a kick is in flight"
	end
	local cam = workspace.CurrentCamera
	local at = (if cam then cam.Focus.Position.Z else 0) + Lane.originZ
	local best, bestD = 1, math.huge
	for zone = 1, #ZoneData.Zones do
		local d = math.abs(ZoneData.gateD(zone, Lane.world) - at)
		if d < bestD and ZoneScenery.gateModel(zone) then
			best, bestD = zone, d
		end
	end
	local gd = ZoneData.gateD(best, Lane.world)
	local y = MapKit.GroundY + math.clamp(height, 1, 200)
	demoId -= 1
	local id = demoId
	local ball = ItemKit.clone("Ball_0", nil)
	ball.Name = "KKEGateDemoBall"
	ball.Anchored = true
	ball.CanCollide, ball.CanQuery, ball.CanTouch = false, false, false
	ball.Parent = Lane.root
	task.spawn(function()
		local z = gd - 90
		local speed = 150
		while z < gd + 70 and ball.Parent do
			local dt = RunService.RenderStepped:Wait()
			local slow = workspace:GetAttribute("KKE_Slow")
			z += speed * dt * (if typeof(slow) == "number" then math.clamp(slow, 0.1, 1) else 1)
			ball.CFrame = CFrame.new(0, y, z - Lane.originZ) * CFrame.Angles(z / 2, 0, 0)
			GateSmash.step(0, y, z, speed, id, TRAIL[1])
		end
		ball:Destroy()
	end)
	return ("picture ball through the gate of zone %d at height %d"):format(best, height)
end

-- builds the pool once and hooks the ball. Does nothing while Features.GateSmash is off or the piece templates are missing.
function GateSmash.init()
	if not Features.GateSmash or not Features.GateBoards then
		return
	end
	task.spawn(function()
		local templates = ReplicatedStorage:WaitForChild("KK_ImpactFX", 10)
		local ring = templates and templates:FindFirstChild("FXRing")
		if not (templates and ring and ring:IsA("MeshPart")) then
			return
		end
		local order: { MeshPart } = {} -- big, small, chip in turn until every kind has given its count
		local left = { KINDS[1][2] :: number, KINDS[2][2] :: number, KINDS[3][2] :: number }
		while #order < PIECES do
			local before = #order
			for k = 1, 3 do
				local tpl = templates:FindFirstChild(KINDS[k][1] :: string)
				if left[k] > 0 and tpl and tpl:IsA("MeshPart") then
					left[k] -= 1
					table.insert(order, tpl)
				end
			end
			if #order == before then
				return -- a template is missing
			end
		end
		local folder = Instance.new("Folder")
		folder.Name = "KKE_GateSmash"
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
		for i = 1, PIECES do
			local p = make(order[i], 0)
			pieces[i] = { part = p, base = p.Size, on = false, t = 0, x = 0, y = 0, z = 0, vx = 0, vy = 0, vz = 0, yaw = CFrame.identity, axis = Vector3.yAxis, spin = 0 }
			if i % 20 == 0 then
				task.wait()
			end
		end
		for i = 1, RINGS do
			local p = make(ring, 1)
			p.Material = Enum.Material.Neon
			rings[i] = { part = p, on = false, t = 0, x = 0, y = 0, z = 0, rot = CFrame.identity, s1 = 18 }
		end
		if Features.GateSmashV2 then
			GateBurst.init() -- false (template missing): the first look stays
		end
		ready = true
		BallSim.onStep = GateSmash.step
		workspace:SetAttribute("KKE_GateSmashPool", #pieces + #rings)
	end)
end

return GateSmash
