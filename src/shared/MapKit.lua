--!strict
-- Places the MAP modules made in Blender (ReplicatedStorage.KKE.MapMeshes, asset 110920776693841, built by blender/build_map_v1.py).
-- LANE coordinates: x = sideways offset (negative is left), d = along the lane from the kick spot (the ball flies towards positive d), height = above the ground.
-- Each module is one MeshPart with vertex colours; the module origin is at the centre of its base. No shapes are built from Parts in Studio.
local MapData = require(script.Parent.MapData)

local MapKit = {}

MapKit.GroundY = 0.2 -- the game's ground level

local meshes: Instance? = nil
local function templates(): Instance
	if not meshes then
		meshes = script.Parent:WaitForChild("MapMeshes")
	end
	return meshes :: Instance
end

-- Origin CFrame of a module at (x, d), raised `up` studs, rotated `rot` degrees about the vertical axis (same direction as Blender)
function MapKit.at(x: number, d: number, rot: number?, up: number?): CFrame
	return CFrame.new(x, MapKit.GroundY + (up or 0), d) * CFrame.Angles(0, math.rad(rot or 0), 0)
end

-- INTERACTION SPOTS on the map (match MapBuilder). The client opens the panel when standing close (SpotOpen); the server rechecks the distance (SpotRange) on purchase.
MapKit.Spots = {
	coach = Vector3.new(-56.5, 0, -4), -- the UPGRADE pad in front of the Coach, who stands alone left of the kick zone
	shop = Vector3.new(80, 0, -4), -- in front of the Boots & Ball Shop
	temple = Vector3.new(-72, 0, 8), -- in front of the Belt Up Shrine
}
if not require(script.Parent.Features).Rebirth then
	(MapKit.Spots :: any).temple = nil -- batch AD1: Belt Up is parked: no spot, no ring, no marker, no panel
end
MapKit.SpotName = { coach = "Coach Dojo", shop = "EQUIPMENT", temple = "Belt Up Shrine" }
MapKit.SpotOpen = 5 -- studs: the panel opens by itself inside this range; the neon ring of the spot has exactly this radius
MapKit.SpotRange = 16 -- studs: range the server accepts on purchase (from the centre of the counter)
-- STYLE v1 (batch AC9): these map v1 modules were rebuilt with blender\kk3_kit.py (pack asset below, blender\build_style3.py). Their templates in
-- KKE.MapMeshes are replaced by the new single-sided meshes (tools\BuildPlace.lua); size and centre below replace the generated MapData values.
-- Old look: map v1 asset 110920776693841.
MapKit.Style3Asset = "85198268474395"
MapKit.Style3Lane = "77912792079644" -- rev b: the grass surface of GrassLane is at the module origin like the old tile (rev a 85498703090915 was 0.5 too high and hid the paving) -- also holds The Wall and its frame (shared\WallData.lua)
MapKit.Style3People = "83232947426926" -- rev b (batch AD1: low-poly spectator rows); rev a 76974448886735
MapKit.Style3Extra = "75099776560951" -- batch AD1: LaneFloor (also holds EquipSign for MapV2 and the effect mesh Pillar3)
MapKit.Style3Modules = {
	MiniPitch = { size = Vector3.new(47.010, 10.228, 50.121), centre = Vector3.new(-23.200, 5.006, 0.000) },
	MiniPitchLabel = { size = Vector3.new(2.810, 7.360, 51.210), centre = Vector3.new(-1.000, 6.175, 0.000) },
	PlayerPad = { size = Vector3.new(2.634, 0.181, 2.634), centre = Vector3.new(0, 0.058, 0) },
	UpgradePad = { size = Vector3.new(6.523, 0.483, 6.523), centre = Vector3.new(0, 0.180, 0) },
	-- batch AC10 (pack Style3Lane, blender\build_lane3.py): striped lane tile, stand, mark post
	GrassLane = { size = Vector3.new(300.000, 1.030, 40.000), centre = Vector3.new(0, -0.485, 0) },
	Stand = { size = Vector3.new(40.410, 11.910, 14.060), centre = Vector3.new(0, 5.850, 6.325) },
	WallPillar = { size = Vector3.new(10.200, 35.650, 4.980), centre = Vector3.new(0, 17.685, 0) },
	-- batch AC13 (pack Style3People, blender\build_people3.py): footballers on the pitches, spectator rows, hills
	PlayerTorso = { size = Vector3.new(2.079, 2.039, 1.099), centre = Vector3.new(0, 0, 0) },
	PlayerHead = { size = Vector3.new(1.299, 1.279, 1.374), centre = Vector3.new(0, 0.020, -0.008) },
	PlayerArmLeft = { size = Vector3.new(0.919, 1.859, 0.919), centre = Vector3.new(0, 0.090, 0) },
	PlayerArmRight = { size = Vector3.new(0.919, 1.859, 0.919), centre = Vector3.new(0, 0.090, 0) },
	PlayerLegLeft = { size = Vector3.new(0.979, 2.059, 1.299), centre = Vector3.new(0, 0, -0.010) },
	PlayerLegRight = { size = Vector3.new(0.979, 2.059, 1.299), centre = Vector3.new(0, 0, -0.010) },
	PitchBall = { size = Vector3.new(1.934, 2.170, 1.930), centre = Vector3.new(0, 0, 0) },
	Spectator_A = { size = Vector3.new(34.359, 3.120, 0.851), centre = Vector3.new(0, 1.560, 0) },
	Spectator_B = { size = Vector3.new(34.843, 3.155, 0.851), centre = Vector3.new(0, 1.577, 0) },
	Spectator_C = { size = Vector3.new(34.843, 3.155, 1.182), centre = Vector3.new(0, 1.577, -0.166) },
	-- batch AD1: one 2,000-stud lane floor piece (grass surface at the origin); client/Stands keeps three of them under the ball
	LaneFloor = { size = Vector3.new(300.000, 1.030, 2000.025), centre = Vector3.new(0, -0.485, -0.012) },
	MountainBackdrop = { size = Vector3.new(275.759, 58.800, 118.000), centre = Vector3.new(-10.924, 29.400, 13.000) },
}
for name, info in pairs(MapKit.Style3Modules) do
	local old = MapData.Modules[name]
	MapData.Modules[name] = { size = info.size, centre = info.centre, tris = if old then old.tris else 0 }
end
-- SHADOWS: every map module casts a shadow, except flat slabs lying on the ground and the far-away mountains (no visible shadow, only a performance cost)
MapKit.NoShadow = { WallPillar = true, LaneFloor = true, GrassLane = true, Plaza = true, KickStage = true, UpgradePad = true, PlayerPad = true, MiniPitchLabel = true, MountainBackdrop = true }
-- clones a module and puts its origin at `origin`
function MapKit.place(name: string, origin: CFrame, parent: Instance?, color: Color3?): MeshPart
	local info = MapData.Modules[name]
	local p = (templates():FindFirstChild(name) :: MeshPart):Clone()
	p.Size = info.size
	p.CastShadow = not MapKit.NoShadow[name]
	p.CFrame = origin * CFrame.new(info.centre)
	if color then
		p.Color = color
	end
	p.Parent = parent
	return p
end

-- moves a placed module to a new origin
function MapKit.move(part: BasePart, name: string, origin: CFrame)
	part.CFrame = origin * CFrame.new(MapData.Modules[name].centre)
end

-- raw clone (not positioned), used for blocky characters that compute their own pose
function MapKit.clone(name: string, parent: Instance?): MeshPart
	local p = (templates():FindFirstChild(name) :: MeshPart):Clone()
	p.Size = MapData.Modules[name].size
	p.CastShadow = not MapKit.NoShadow[name]
	p.Parent = parent
	return p
end

-- Text sign attached to a module: a transparent carrier slab (not an image) + SurfaceGui, placed in the module's own coordinates.
function MapKit.sign(origin: CFrame, localCF: CFrame, size: Vector2, face: Enum.NormalId, text: string, parent: Instance, color: Color3?): TextLabel
	local carrier = Instance.new("Part")
	carrier.Name = "SignCarrier"
	carrier.Anchored = true
	carrier.CanCollide, carrier.CanQuery, carrier.CanTouch, carrier.CastShadow = false, false, false, false
	carrier.Transparency = 1
	carrier.Size = Vector3.new(size.X, size.Y, 0.2)
	carrier.CFrame = origin * localCF
	carrier.Parent = parent
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.CanvasSize = Vector2.new(size.X * 40, size.Y * 40)
	gui.LightInfluence = 0
	gui.Parent = carrier
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamBlack
	label.TextScaled = true
	label.TextColor3 = color or Color3.fromHex("FFC531")
	label.Text = text
	label.Parent = gui
	local pad = Instance.new("UIPadding")
	pad.PaddingTop, pad.PaddingBottom = UDim.new(0.12, 0), UDim.new(0.12, 0)
	pad.PaddingLeft, pad.PaddingRight = UDim.new(0.04, 0), UDim.new(0.04, 0)
	pad.Parent = label
	return label
end

return MapKit
