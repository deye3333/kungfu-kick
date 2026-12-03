--!strict
-- The player's own lane, built on the client (rule V3, batch V).
-- 19 distance marks (a pair of stone posts with a number board, plus a flat line across the grass) and ONE wall at mark 20:
-- The Wall. It has no HP and never breaks; a kick that reaches it slams into it and drops.
-- Floating origin: everything on the lane is drawn at (real z - Lane.originZ) so coordinates stay small however far the ball goes.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE.Econ)
local KickSim = require(KKE.KickSim)
local LaneRuler = require(KKE.LaneRuler)
local VirtualDistance = require(KKE.VirtualDistance)
local MapKit = require(KKE.MapKit)
local WallMesh = require(script.Parent.WallMesh)
local VfxKit = require(script.Parent.VfxKit)
local UIMotion = require(script.Parent.UIMotion)
local BrickLane = require(script.Parent.BrickLane)

local Lane = {}
Lane.marks = {} :: { any } -- 20 entries { n, z, built, model }; entry 20 is The Wall
Lane.root = nil :: Folder?
Lane.originZ = 0
Lane.world = 1

local COUNT = Econ.WallCount
local GROUND_Y = 0.2
local BUILD_AHEAD = 3600 -- marks are only built within this many studs of the ball (batch AD1: 7000 -> 3600, the lane is shown about 3,000 to 4,000 studs ahead)
local BUILD_BEHIND = 600
local CHUNK = 2048 -- floating origin step
local WALL = { Width = 120, Height = 64, Thick = 3, Mat = "Brick" } -- The Wall: brick, full lane width, twice the old wall height
local GOLD = Color3.fromRGB(255, 200, 40)
local centerX = 0
local markFolder: Folder? = nil
-- batch P1 (endless lane): a mark that falls behind the ball is not destroyed; its model is moved ahead and gets the number, the distance
-- and the colours of the next mark that is needed, so nothing is created while the ball flies.
local free: { any } = {}
Lane.WallHeight = WALL.Height

local function folder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local BANK = require(KKE:WaitForChild("MapV2")).BankHeight

local function label(n: number): string
	return ("%d\n%s"):format(n, VirtualDistance.fmt(KickSim.wallZ(n)))
end

local function buildMark(n: number)
	local mark = Lane.marks[n]
	if not mark or mark.built then
		return
	end
	local rz = mark.z - Lane.originZ
	local club = Econ.Clubs[Econ.clubOfMark(n)]
	local clubMain, clubAccent = Color3.fromHex(club.colors[1]), Color3.fromHex(club.colors[2])
	local old = if Econ.Endless then table.remove(free) else nil
	if old then
		local shift = Vector3.new(0, 0, rz - old.line.Position.Z)
		for _, p in ipairs(old.parts) do
			p.CFrame += shift
		end
		old.line.Color = clubMain
		local w = if n % 5 == 0 then 2.6 else 1.8
		old.line.Size = Vector3.new(old.line.Size.X, old.line.Size.Y, w)
		old.edge.Size = Vector3.new(old.edge.Size.X, old.edge.Size.Y, w + 1.2)
		for _, pillar in ipairs(old.pillars) do
			BrickLane.tint(pillar, if n % 5 == 0 then GOLD else clubAccent)
		end
		for _, l in ipairs(old.nums) do
			l.Text = tostring(n)
		end
		for _, l in ipairs(old.dists) do
			l.Text = VirtualDistance.fmt(KickSim.wallZ(n))
		end
		old.model.Name = "Mark" .. n
		mark.model, mark.built, mark.rec = old.model, true, old
		return
	end
	local rec: any = { pillars = {}, nums = {}, dists = {}, parts = {} }
	local model = Instance.new("Model")
	local isWall = n == COUNT and not Econ.Endless -- batch EL1b step 3: the endless lane has no wall, every mark is a pair of pillars
	model.Name = if isWall then "TheWall" else "Mark" .. n
	if isWall then
		-- The Wall: one full-wall mesh (brick) inside the big gold frame, both made in Blender, scaled up
		local wall = { n = n, z = mark.z, rz = rz, thick = WALL.Thick, boss = true }
		local info = { cx = centerX, groundY = GROUND_Y, width = WALL.Width, height = WALL.Height, mat = WALL.Mat }
		mark.parts = WallMesh.full(wall, model, info)
		WallMesh.frame(wall, model, info)
		for _, p in ipairs(model:GetChildren()) do
			if p:IsA("BasePart") then
				p.CastShadow = true
			end
		end
	else
		-- a flat line across the lane (simple ground marker) and a stone post on each edge with the mark number and distance
		local line = Instance.new("Part")
		line.Name = "Line"
		line.Anchored = true
		line.CanCollide, line.CanQuery, line.CanTouch, line.CastShadow = false, false, false, false
		line.Material = Enum.Material.SmoothPlastic
		line.Color = clubMain -- the ground stripe of each mark is painted in the colour of the club that owns the zone
		line.Size = Vector3.new(Balance.Wall.Width + 10, 0.06, if n % 5 == 0 then 2.6 else 1.8)
		line.CFrame = CFrame.new(centerX, GROUND_Y + (if BrickLane.on() then 0.05 else 0.56), rz) -- batch B2: flat on the Brick floor
		line.Parent = model
		rec.line = line
		local edge = line:Clone() -- white outline under the stripe so every club colour reads on the grass
		edge.Name = "LineEdge"
		edge.Color = Color3.fromRGB(250, 250, 250)
		edge.Size = line.Size + Vector3.new(0, -0.02, 1.2)
		edge.CFrame = line.CFrame - Vector3.new(0, 0.02, 0)
		edge.Parent = model
		rec.edge = edge
	end
	for _, side in ipairs({ -1, 1 }) do
		-- batch AC5 (lane banks): the mark posts (10.4 wide) are set into the bank slope, their lane-side face just clear of the lane edge;
		-- the two big posts of The Wall stand on top of the bank. Only the look moves: the mark distances are untouched.
		-- batch B2: Brick lane: the marks are Brick pillars (4 x 4 shaft, on the lane at x = +-55, clear of the ball strip); the number is written
		-- on the dark board inside the white neon frame. The two posts of The Wall stay Cartoon.
		local pillar = if not isWall and BrickLane.on() then BrickLane.model("MarkPillar", model) else nil
		if pillar then
			local at = MapKit.at(centerX + side * 55, rz)
			pillar:PivotTo(at)
			BrickLane.tint(pillar, if n % 5 == 0 then GOLD else clubAccent)
			-- batch B2c: big mark number on the upper part of the board, the distance below it (the club name is on the zone gate)
			local num = MapKit.sign(at, CFrame.new(0, 24.05, -2.82), Vector2.new(7.6, 3.5), Enum.NormalId.Front, tostring(n), model, Color3.new(1, 1, 1))
			local dist = MapKit.sign(at, CFrame.new(0, 21.25, -2.82), Vector2.new(7.6, 2.1), Enum.NormalId.Front, VirtualDistance.fmt(KickSim.wallZ(n)), model, Color3.new(1, 1, 1))
			table.insert(rec.pillars, pillar)
			table.insert(rec.nums, num)
			table.insert(rec.dists, dist)
			for _, l in ipairs({ num, dist }) do
				l.Font = Enum.Font.FredokaOne
				local pad = l:FindFirstChildOfClass("UIPadding")
				if pad then
					pad.PaddingTop, pad.PaddingBottom = UDim.new(0, 0), UDim.new(0.04, 0)
				end
				local gui = l.Parent
				if gui and gui:IsA("SurfaceGui") then
					gui.CanvasSize = gui.CanvasSize * 0.6 -- 24 px per stud: the number may be 100 px = 4 studs high
				end
			end
		else
			local o = if isWall then MapKit.at(centerX + side * 64, rz, 0, BANK) else MapKit.at(centerX + side * 57.5, rz)
			MapKit.place("WallPillar", o, model, if n % 5 == 0 then GOLD else clubAccent)
			MapKit.sign(o, CFrame.new(0, 26.5, -2.25), Vector2.new(7.2, 4.4), Enum.NormalId.Front, label(n) .. "\n" .. club.name, model)
		end
	end
	mark.model, mark.built = model, true
	if Econ.Endless and rec.line and #rec.pillars == 2 then -- a Brick mark: can be used again for a later mark
		rec.model = model
		for _, p in ipairs(model:GetDescendants()) do
			if p:IsA("BasePart") then
				table.insert(rec.parts, p)
			end
		end
		mark.rec = rec
	end
	model.Parent = markFolder
end

local function dropMark(n: number)
	local mark = Lane.marks[n]
	if mark and mark.built and mark.rec then -- endless lane: kept for the next mark ahead (it stays where it stands until then)
		table.insert(free, mark.rec)
		mark.built, mark.model, mark.parts, mark.rec = false, nil, nil, nil
		return
	end
	if mark and mark.built then
		if mark.model then
			mark.model:Destroy()
		end
		mark.built, mark.model, mark.parts = false, nil, nil
	end
end

-- call every frame with the ball's real z: builds the marks ahead, drops the ones far behind
function Lane.update(z: number)
	-- endless lane (2,000 marks, 160 studs apart after mark 5): only the marks that can be near are looked at
	local lo, hi = 1, COUNT
	if Econ.Endless then
		lo = math.max(math.floor(LaneRuler.markIndex(LaneRuler.toReal(math.max(z - BUILD_BEHIND, 0)))) - 12, 1)
		hi = math.min(math.ceil(LaneRuler.markIndex(LaneRuler.toReal(z + BUILD_AHEAD))) + 1, COUNT)
	end
	for n = lo, hi do
		local mark = Lane.marks[n]
		local ahead = mark.z - z
		if ahead <= BUILD_AHEAD and ahead >= -BUILD_BEHIND then
			buildMark(n)
		elseif mark.built and ahead < -BUILD_BEHIND then
			dropMark(n)
		end
	end
end

-- start of a kick (or standing at the kick spot): rebuild the lane for world w around the kick spot
function Lane.begin(cx: number, _seed: number?, _list: any, w: number?)
	if Lane.root then
		Lane.root:Destroy()
	end
	centerX = cx
	Lane.world = w or 1
	KickSim.world = Lane.world -- mark distances scale with the world (x1.3 per world)
	Lane.originZ = 0
	local root = folder("KKELane", workspace)
	Lane.root = root
	markFolder = folder("Marks", root)
	Lane.marks = {}
	for n = 1, COUNT do
		Lane.marks[n] = { n = n, z = LaneRuler.lane(KickSim.wallZ(n), KickSim.world), built = false } -- batch EL1b: lane position; the sign shows the real distance
	end
	free = {}
	Lane.update(0)
	if Econ.Endless then -- a few marks more than one view needs, so a far kick finds a spare model for every mark ahead
		Lane.update(BUILD_BEHIND + 320)
	end
end

-- floating origin: when the ball is far away, move the origin in steps of 2048 studs and shift everything drawn on the lane. True if it moved.
function Lane.rebase(z: number): boolean
	local want = math.max(math.floor(z / CHUNK) - 1, 0) * CHUNK
	if want == Lane.originZ then
		return false
	end
	local shift = Vector3.new(0, 0, Lane.originZ - want)
	Lane.originZ = want
	if markFolder then
		for _, p in ipairs(markFolder:GetDescendants()) do
			if p:IsA("BasePart") then
				p.CFrame += shift
			end
		end
	end
	return true
end

-- the ball slams into The Wall at `pos` (drawn position): the wall shakes, dust and chips burst out (3D meshes from VfxKit)
function Lane.wallImpact(pos: Vector3, power: number)
	local mark = Lane.marks[COUNT]
	if not mark or not mark.built or not mark.model then
		return
	end
	local model = mark.model :: Model
	local at = pos - Vector3.new(0, 0, 1.5)
	local dustColor = Color3.fromRGB(196, 150, 120)
	VfxKit.dust(at, -Vector3.zAxis, math.clamp(math.floor(10 + power * 10), 10, 24), 26, 2.4, 1.1, dustColor, 0.9)
	VfxKit.puffs(at, -Vector3.zAxis, 8, 14, 3.2, 1.4, dustColor, 0.7)
	VfxKit.smokeRing(at, -Vector3.zAxis, 2, 13, 0.6, Color3.fromRGB(235, 225, 210))
	if UIMotion.reduced then
		return
	end
	local parts, base = {}, {}
	for _, p in ipairs(model:GetChildren()) do
		if p:IsA("BasePart") and p.Name ~= "SignCarrier" then
			table.insert(parts, p)
			table.insert(base, p.CFrame)
		end
	end
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < 0.55 and model.Parent do
			local u = (os.clock() - t0) / 0.55
			local amp = (1 - u) * (1 - u) * 0.9
			local off = Vector3.new(math.noise(u * 40, 1) * amp, math.noise(u * 40, 7) * amp * 0.5, math.sin(u * 50) * amp)
			for i, p in ipairs(parts) do
				p.CFrame = base[i] + off
			end
			RunService.RenderStepped:Wait()
		end
		for i, p in ipairs(parts) do
			if p.Parent then
				p.CFrame = base[i]
			end
		end
	end)
end

function Lane.clearView(_camPos: Vector3, _ballPos: Vector3) end -- kept for callers: there is no debris on the lane any more

return Lane
