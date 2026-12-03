--!strict
-- BRICK START AREA (batch B1b, art style v2 "Brick"): the static scenery of the start area built from the Brick templates in
-- ServerStorage.KKB (tools\BuildBrick.lua; meshes from blender\brick\build_b1.py). Used when Features.MapStyle == "Brick" and the templates
-- exist; otherwise server/MapBuilder builds the Cartoon start area as before.
-- Rules of the style: a brick mesh is never scaled and only turned in quarter turns; every piece stands on whole studs, at most half a stud
-- from the gameplay position it dresses. Brick meshes never collide: collision comes from invisible Parts (table Collide below).
-- Gameplay positions, zones and their colliders are untouched.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Features = require(KKE.Features)
local MapKit = require(KKE.MapKit)
local TeamConfig = require(KKE.TeamConfig)
local MapV2 = require(KKE.MapV2)

local BrickStart = {}

local G = MapKit.GroundY
BrickStart.BankHeight = 8 -- the cliffs around the plaza (StartArea piece)
BrickStart.PitchHalf = Vector2.new(20, 19) -- half size of the Pitch piece (40 x 38 studs)
BrickStart.SlabTop = 0.25 -- the pitch slab is this far above the ground
BrickStart.FormationDepth = 0.82 -- TeamConfig.Pads z (-19.5 keeper .. 14 strikers) times this = studs from the pitch centre towards the gate
BrickStart.PedestalUp = -0.7 -- the 2-stud display pedestal is sunk this much: its top is where the Cartoon pedestal top was
-- Cartoon pieces of MapV2.Layout that stay in Brick mode (they belong to the lane, which is not Brick yet)
-- (batch B2: with the Brick lane the bank ramp is the Brick piece BankEnd, so nothing of MapV2.Layout stays)
BrickStart.KeepCartoon = (if MapV2.brickLane() then {} else { LaneBankEnd = true }) :: { [string]: boolean }

function BrickStart.templates(): Instance?
	return ServerStorage:FindFirstChild("KKB")
end

function BrickStart.on(): boolean
	local f = BrickStart.templates()
	return Features.MapStyle == "Brick" and f ~= nil and f:FindFirstChild("KKB_StartArea") ~= nil
end

-- origin of a piece at world (x, z), `up` studs above the ground, turned `turns` quarter turns
function BrickStart.at(x: number, z: number, turns: number?, up: number?): CFrame
	return CFrame.new(x, G + (up or 0), z) * CFrame.Angles(0, math.rad(90 * (turns or 0)), 0)
end

-- batch B2c: pieces drawn with a newer piece when that one exists in ReplicatedStorage.KK_MapV2 (the lane kit): the clouds over the start
-- area use the plain white stud cloud of the lane (checker is for the ground only)
BrickStart.Swap = { Cloud30 = "CloudB30" } :: { [string]: string }

function BrickStart.place(name: string, origin: CFrame, parent: Instance): Model?
	local f = BrickStart.templates()
	local tpl = f and f:FindFirstChild("KKB_" .. name)
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local newer = if BrickStart.Swap[name] and kit then kit:FindFirstChild("KKB_" .. BrickStart.Swap[name]) else nil
	if newer then
		tpl = newer
	end
	if not tpl or not tpl:IsA("Model") then
		return nil
	end
	local m = tpl:Clone()
	m:PivotTo(origin)
	m.Parent = parent
	return m
end

-- a single-mesh piece as one MeshPart (slot tiles, display pedestals): its origin at `origin`
function BrickStart.part(name: string, origin: CFrame, parent: Instance): MeshPart?
	local f = BrickStart.templates()
	local tpl = f and f:FindFirstChild("KKB_" .. name)
	local src = tpl and tpl:FindFirstChildWhichIsA("MeshPart")
	if not tpl or not tpl:IsA("Model") or not src then
		return nil
	end
	local p = src:Clone()
	p.CFrame = origin * tpl:GetPivot():ToObjectSpace(src.CFrame)
	p.Parent = parent
	return p
end

function BrickStart.block(name: string, cf: CFrame, size: Vector3, parent: Instance): Part
	local c = Instance.new("Part")
	c.Name = name
	c.Anchored = true
	c.Transparency = 1
	c.CastShadow = false
	c.CanQuery, c.CanTouch = false, false
	c.Size = size
	c.CFrame = cf
	c.Parent = parent
	return c
end

-- where the Brick pitch of plot `index` stands: its gate row lies on the line of the old front fence
function BrickStart.pitchOrigin(index: number): CFrame?
	local c = TeamConfig.PlotCenters[index]
	if not c then
		return nil
	end
	return BrickStart.at(math.round(c.X), math.round(c.Z + TeamConfig.GateOffset) - BrickStart.PitchHalf.Y, 2)
end

-- { piece, x, z, quarter turns, up }. Trees, bamboo and some rocks stand on the cliff tops (up = BankHeight).
local B = BrickStart.BankHeight
BrickStart.Layout = {
	{ "StartArea", 0, 0, 0, 0 },
	{ "KickPad", 0, -3, 0, 0 },
	{ "CoachPad", -56, -4, 0, 0 },
	{ "Shop", 104, -4, 1, 0 }, -- front towards -X (the kick pad)
	{ "Dojo", -118, -2, -1, 0 }, -- front towards +X
	-- flags at the start of the lane (where the Cartoon flag pillars stood)
	{ "Flag_redA", -56.5, 24.5, 0, 0 }, { "Flag_gold", 56.5, 24.5, 2, 0 },
	-- lanterns: kick pad corners, the path between the pitches and the kick pad, in front of the shop and the dojo
	{ "Lantern6", -28.5, -7.5, 0, 0 }, { "Lantern6", 28.5, -7.5, 0, 0 }, { "Lantern6", -28.5, -0.5, 0, 0 }, { "Lantern6", 28.5, -0.5, 0, 0 },
	{ "Lantern6", -25.5, -20.5, 0, 0 }, { "Lantern6", 25.5, -20.5, 0, 0 }, { "Lantern6", -76.5, -20.5, 0, 0 }, { "Lantern6", 76.5, -20.5, 0, 0 },
	{ "Lantern6", 90.5, -18.5, 0, 0 }, { "Lantern6", 90.5, 10.5, 0, 0 }, { "Lantern6", -106.5, -14.5, 0, 0 }, { "Lantern6", -106.5, 10.5, 0, 0 },
	-- trees on the cliff tops: back row and both sides
	{ "Tree", -150, -106, 0, B }, { "Tree", -124, -112, 1, B }, { "Tree", -98, -104, 0, B }, { "Tree", -72, -116, 1, B }, { "Tree", -46, -106, 0, B },
	{ "Tree", -20, -114, 1, B }, { "Tree", 8, -104, 0, B }, { "Tree", 34, -116, 1, B }, { "Tree", 60, -106, 0, B }, { "Tree", 86, -112, 1, B },
	{ "Tree", 112, -104, 0, B }, { "Tree", 138, -114, 1, B }, { "Tree", 158, -102, 0, B },
	{ "Tree", -138, -84, 0, B }, { "Tree", -152, -58, 1, B }, { "Tree", -136, -30, 0, B }, { "Tree", -150, -6, 1, B },
	{ "Tree", 138, -80, 1, B }, { "Tree", 154, -52, 0, B }, { "Tree", 136, -26, 1, B }, { "Tree", 152, -4, 0, B },
	{ "Bamboo12", -132.5, -100.5, 0, B }, { "Bamboo12", 132.5, -100.5, 1, B }, { "Bamboo12", -146.5, -44.5, 2, B }, { "Bamboo12", 146.5, -44.5, 3, B },
	{ "Bamboo12", -60.5, -122.5, 0, B }, { "Bamboo12", 22.5, -124.5, 2, B },
	{ "Rock", -118, -88, 0, 0 }, { "Rock", 118, -88, 2, 0 }, { "Rock", -40, -90, 1, 0 }, { "Rock", 26, -90, 3, 0 },
	{ "Rock", -90, -110, 0, B }, { "Rock", 100, -122, 1, B }, { "Rock", 142, -66, 2, B }, { "Rock", -142, -16, 3, B },
	-- brick clouds, far and high
	{ "Cloud30", -260, -300, 0, 150 }, { "Cloud30", 40, -380, 2, 190 }, { "Cloud30", 300, -260, 0, 170 }, { "Cloud30", -380, -60, 2, 210 },
	{ "Cloud30", 400, 40, 0, 180 }, { "Cloud30", -220, 320, 2, 200 }, { "Cloud30", 200, 420, 0, 230 },
} :: { { any } }

-- invisible collision per piece, in the piece's own frame: { cx, cy, cz, sx, sy, sz }
BrickStart.Collide = {
	KickPad = { { 0, 0.125, 0, 34, 0.25, 6 } },
	Shop = { { 0, 7, 0, 24, 14, 16 } },
	Dojo = { { 0, 6, 0, 20, 12, 12 } },
	Lantern6 = { { 0, 4, 0, 1, 8, 1 } },
	Flag_redA = { { 0, 4.5, 0, 1, 9, 1 } },
	Flag_gold = { { 0, 4.5, 0, 1, 9, 1 } },
	Rock = { { 0, 1.2, 0, 4, 2.4, 4 } },
	BankEnd = {}, -- the bank steps at the start of the lane (d = 32 .. 40): filled below
	-- the foot of the three cliffs (the plaza runs x = -128 .. 128, z = -96 .. 0)
	StartArea = { { -129, 15, -48, 2, 30, 100 }, { 129, 15, -48, 2, 30, 100 }, { 0, 15, -97, 260, 30, 2 } },
} :: { [string]: { { number } } }
-- batch B2c: the four 2-stud steps of BankEnd can be walked up: the collision is eight 1-stud steps (a Humanoid does not climb 2 studs)
for i = 1, 8 do
	for _, side in ipairs({ 1, -1 }) do
		table.insert(BrickStart.Collide.BankEnd, { side * 114, i / 2, (i - 1 + 8) / 2, 108, i, 9 - i })
	end
end

local function collide(name: string, origin: CFrame, parent: Instance)
	for _, box in ipairs((BrickStart.Collide[name] or {}) :: { { number } }) do
		BrickStart.block("Collide", origin * CFrame.new(box[1], box[2], box[3]), Vector3.new(box[4], box[5], box[6]), parent)
	end
end

-- builds the Brick start area into workspace.KKEMap.Brick_StartArea; returns the number of pieces placed
function BrickStart.build(map: Instance): number
	local folder = Instance.new("Folder")
	folder.Name = "Brick_StartArea"
	local count = 0
	local function put(name: string, origin: CFrame)
		local m = BrickStart.place(name, origin, folder)
		if m then
			collide(name, origin, m)
			count += 1
		end
	end
	for _, row in ipairs(BrickStart.Layout) do
		put(row[1], BrickStart.at(row[2], row[3], row[4], row[5]))
	end
	if MapV2.brickLane() then -- batch B2: the ground beside the first 32 studs of the lane and the bank steps; the lane itself is drawn by the client
		put("LaneApron", BrickStart.at(0, 0))
		put("BankEnd", BrickStart.at(0, 32))
	end
	-- a flag at both front corners of every pitch: red on the left, gold on the right (cloth pointing away from the pitch)
	for i = 1, #TeamConfig.PlotCenters do
		local pitch = BrickStart.pitchOrigin(i)
		if pitch then
			local x, z = pitch.Position.X, pitch.Position.Z + BrickStart.PitchHalf.Y + 1.5
			put("Flag_redA", BrickStart.at(x - BrickStart.PitchHalf.X - 0.5, z, 0))
			put("Flag_gold", BrickStart.at(x + BrickStart.PitchHalf.X + 0.5, z, 2))
		end
	end
	folder.Parent = map
	return count
end

return BrickStart
