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
local VirtualDistance = require(KKE.VirtualDistance)
local MapKit = require(KKE.MapKit)
local WallMesh = require(script.Parent.WallMesh)
local VfxKit = require(script.Parent.VfxKit)
local UIMotion = require(script.Parent.UIMotion)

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
	local model = Instance.new("Model")
	model.Name = if n == COUNT then "TheWall" else "Mark" .. n
	if n == COUNT then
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
		line.CFrame = CFrame.new(centerX, GROUND_Y + 0.56, rz)
		line.Parent = model
		local edge = line:Clone() -- white outline under the stripe so every club colour reads on the grass
		edge.Name = "LineEdge"
		edge.Color = Color3.fromRGB(250, 250, 250)
		edge.Size = line.Size + Vector3.new(0, -0.02, 1.2)
		edge.CFrame = line.CFrame - Vector3.new(0, 0.02, 0)
		edge.Parent = model
	end
	for _, side in ipairs({ -1, 1 }) do
		-- batch AC5 (lane banks): the mark posts (10.4 wide) are set into the bank slope, their lane-side face just clear of the lane edge;
		-- the two big posts of The Wall stand on top of the bank. Only the look moves: the mark distances are untouched.
		local o = if n == COUNT then MapKit.at(centerX + side * 64, rz, 0, BANK) else MapKit.at(centerX + side * 57.5, rz)
		MapKit.place("WallPillar", o, model, if n % 5 == 0 then GOLD else clubAccent)
		MapKit.sign(o, CFrame.new(0, 26.5, -2.25), Vector2.new(7.2, 4.4), Enum.NormalId.Front, label(n) .. "\n" .. club.name, model)
	end
	mark.model, mark.built = model, true
	model.Parent = markFolder
end

local function dropMark(n: number)
	local mark = Lane.marks[n]
	if mark and mark.built then
		if mark.model then
			mark.model:Destroy()
		end
		mark.built, mark.model, mark.parts = false, nil, nil
	end
end

-- call every frame with the ball's real z: builds the marks ahead, drops the ones far behind
function Lane.update(z: number)
	for n = 1, COUNT do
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
		Lane.marks[n] = { n = n, z = KickSim.wallZ(n), built = false }
	end
	Lane.update(0)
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
