--!strict
-- MAP VERSION 2 (batch U1): kung fu village buildings made in Blender (blender/map_v2), templates live in ReplicatedStorage.KK_MapV2.
-- Each piece is a Model "KK2_<name>" made of several MeshParts by material group (vertex colours). The piece origin is at the centre of its base, the FRONT faces the origin's -Z.
-- Layout table: { name, x, d, rot, scale, up }. x = sideways offset, d = along the lane (kick spot at d = 0, the ball flies towards positive d).
-- rot (degrees): 0 = front faces negative d; 180 = faces the kick spot; -90 = faces positive x; 90 = faces negative x.
-- Collision: decorative meshes do not collide; each piece has a few invisible Parts (Collide table, in the piece's own coordinates: { cx, cy, cz, sx, sy, sz }).
local MapKit = require(script.Parent.MapKit)

local Features = require(script.Parent.Features)
local MapV2 = {}

-- STYLE v1 "Stylized & Cartoon" (batch AC8): every start area piece was rebuilt with blender\kk3_kit.py (rounded shapes, ink outline as an
-- inverted hull inside the mesh, vertex colour gradient, SmoothPlastic) and now comes from the packs below. Same names, footprints and origins
-- as the map v2 pieces they replace, so Layout, Collide and every interaction area are unchanged.
MapV2.AssetId = {
	KickZone = "94747470949592", -- batch AD1: small pad 34 x 6 with five chalk rings (blender\build_kick_zone.py); the 100 x 10 strip was 96964716177835
}
-- map v2 assets replaced in batch AC8 (kept for reference / rollback; not loaded)
MapV2.OldAssetId = {
	LaneBank = "133299119916359", -- before the style v1 colours (batch AC10)
	Dojo = "103258617432824", VillageGate = "123082261440650", FlagPillar = "80253055187319", LampPost = "102466088203628",
	StoneLantern = "88323318959063", BigDrum = "127003146011846", TrainingDummy = "116046546222044", WeaponRack = "140576742391005",
	PineTree = "137529519994054", BlossomTree = "83271804397088", RoundTree = "136937167153141", BambooClump = "138997492650947",
	Rock = "73516980219914", Shop = "96686971806329", BeltShrine = "91224994282363", KickZone = "119676925458498",
	House0 = "76209386533688", House1 = "98702591011145", House2 = "77782533316862", StartArea = "104200948403007",
}

-- batch AC3: ONE asset holding several pieces (meshes named KK2_<piece>__<group>): the paved walkways of the start area and the sell kiosk.
-- The template builder splits it by mesh name; these pieces (and KickZone) take their pivot from the centre of the base of their bounding box.
-- batch AC4: LaneBank = the raised earth banks beside the lane (one repeatable 40-stud segment holding both banks + the start ramp)
-- batch AC8: Town = buildings, props, trees and clouds; StartKit = sell kiosk and pitch sign (both style v1, blender\build_style3.py);
-- StartArea = the paving only (sand path colours)
MapV2.Packs = { StartArea = "125769513915643", LaneBank = "112917253606378", Neon = "78956953675009", Town = "138763819622455", StartKit = "132520742419806", Extra = "75099776560951" } -- Extra (batch AD1): EquipSign, built with kk3_kit
-- (style v1.1, batch AC9: Town re-exported with outlines sized for the 0.55 placement and daytime windows; first version 133172937268742)
-- packs made with kk3_kit: their meshes carry the ink outline as an inverted hull, so they must be single-sided
MapV2.Style3 = { Town = true, StartKit = true, Extra = true }
-- pieces that never cast a shadow
MapV2.NoShadow = { StartPlaza = true, CloudA = true, CloudB = true, CloudC = true } -- Neon: ring, running arcs and bar of the interaction spot markers (client/NeonRings)
MapV2.BoxPivot = { EquipSign = true, KickZone = true, StartPlaza = true, SellKiosk = true, PitchSign = true, KickZoneEdge = true, LaneBank = true, LaneBankEnd = true }
-- BRICK LANE (batch B2): true while the lane is drawn in style v2: Features.BrickLane, Features.MapStyle == "Brick" and the lane templates
-- (tools\BuildBrick.lua) are in ReplicatedStorage.KK_MapV2. Read by server/MapBuilder, server/BrickStart and client/BrickLane.
function MapV2.brickLane(): boolean
	if not Features.BrickLane or Features.MapStyle ~= "Brick" then
		return false
	end
	local kit = script.Parent.Parent:WaitForChild("KK_MapV2", 10)
	return kit ~= nil and kit:FindFirstChild("KKB_LaneFloor2000") ~= nil and kit:FindFirstChild("KKB_Stand40") ~= nil and kit:FindFirstChild("KKB_MarkPillar") ~= nil
end
-- the banks rise 7 studs (Brick lane: 8, a whole row of bricks, as the cliffs of the Brick start area); stands, flags and club zone props
-- stand on top (the lane keeps its height)
MapV2.BankHeight = if MapV2.brickLane() then 8 else 7
MapV2.BankFrom = 40 -- the banks start here (after the Dojo and the Shop); the ramp LaneBankEnd covers d = 30 .. 40

-- Roblox material per mesh group (BuildPlace.lua uses this table when building the templates)
MapV2.Material = {
	roof = "ClayRoofTiles", plaster = "Plaster", wood = "Wood", bark = "Wood", stone = "Slate",
	fabric = "Fabric", gold = "Metal", paper = "Neon", leaf = "Grass",
}

local PLAZA = 0.1 -- the plaza surface is 0.1 above the grass

MapV2.Layout = {} :: { { any } }
MapV2.Layout = {
	-- START AREA (batch AC6): open and compact. The big buildings are scaled to 0.55 and stand at the edges as a backdrop.
	-- batch AD1: the Equipment shop stands deep in the sand yard, 1.7 times bigger (0.55 -> 0.94); display stands at x = 86, the shop spot at (80; -4);
	-- a big 3D sign EQUIPMENT (pack Extra) stands on its roof, facing the kick pad
	{ "Shop", 104, -4, 90, 0.94, PLAZA },
	{ "EquipSign", 98, -4, 90, 1.15, 8.6 }, -- stands on the front edge of the shop roof (in front of the stands it hid the building)
	{ "BeltShrine", -86, 8, -90, 0.55, PLAZA }, -- left flank, front towards the lane; the Belt Up spot at (-72; 8)
	{ "Dojo", -118, -2, -90, 0.55, PLAZA }, -- backdrop only; the Coach stands alone at (-62.5; -4), the UPGRADE pad at (-56.5; -4)
	-- cartoon clouds (round white blobs, no outline, no shadow) far around the start area, 150-250 studs up
	{ "CloudA", -260, -180, 20, 1.6, 190 }, { "CloudC", 280, -140, -30, 1.4, 220 }, { "CloudB", -40, -330, 10, 1.8, 170 },
	{ "CloudB", -330, 60, 60, 1.5, 240 }, { "CloudA", 340, 120, -70, 1.7, 200 }, { "CloudC", -200, 300, 40, 1.5, 230 },
	{ "CloudB", 180, 340, -20, 1.9, 180 }, { "CloudA", 20, 480, 0, 2.2, 250 }, { "CloudC", -420, -260, 80, 1.6, 210 }, { "CloudB", 430, -300, -50, 1.7, 160 },
	-- paving (one thin mesh in lane coordinates): its bounding box runs d = -86 .. 22, so its pivot sits at d = -32
	{ "StartPlaza", 0, -32, 0, 1, 0.02 },
	-- start ramp of the lane banks (both sides in one mesh), d = 30 .. 40
	{ "LaneBankEnd", 0, 35, 0, 1, 0 },
	-- KICK ZONE: tiled strip 100 x 10 across the start of the lane, white line on the lane side (d = 0)
	{ "KickZone", 0, -3, 0, 1, PLAZA + 0.05 },
	-- (the glowing edge of the kick zone is the white neon outline drawn by client/NeonRings around the whole zone)
	-- two flag pillars at the lane edges, before the bank ramp
	{ "FlagPillar", -56, 25, 180, 1, 0 }, { "FlagPillar", 56, 25, 0, 1, 0 },
	-- small village gates and four small houses at the far edges
	{ "VillageGate", -138, -18, 90, 0.45, 0 }, { "VillageGate", 138, -18, -90, 0.45, 0 },
	{ "House1", -132, 16, 100, 0.55, 0 }, { "House0", 132, 16, -100, 0.55, 0 }, { "House2", -140, -72, 90, 0.55, 0 }, { "House2", 140, -72, -90, 0.55, 0 },
	-- lamp posts and stone lanterns: beside the kick zone flanks, never on the strip in front of the pitch gates
	-- batch AD1: half of the lamps, lanterns, trees and rocks were taken out (performance)
	{ "LampPost", -66, -9, 90, 1, PLAZA }, { "LampPost", 66, 14, 90, 1, PLAZA }, { "LampPost", -130, -46, 90, 1, 0 },
	{ "StoneLantern", -72, 16, 0, 1, PLAZA }, { "StoneLantern", 70, -18, 0, 1, PLAZA },
	-- decor in front of the small Dojo
	{ "BigDrum", -98, 18, 160, 1, PLAZA }, { "BigDrum", 98, 18, 200, 1, PLAZA },
	{ "TrainingDummy", -107, -8, -90, 1, PLAZA }, { "TrainingDummy", -107, 4, -90, 1, PLAZA }, { "WeaponRack", -108, 11, -90, 1, PLAZA },
	-- trees, bamboo and rocks behind the row of pitches and at the side edges
	{ "PineTree", -92, -104, 20, 1.1, 0 }, { "BlossomTree", -28, -104, 210, 1.15, 0 },
	{ "RoundTree", 60, -106, 250, 1.2, 0 }, { "PineTree", 92, -104, 95, 1.0, 0 },
	{ "BlossomTree", 134, -94, 200, 0.9, 0 },
	{ "BambooClump", -138, -4, 120, 0.9, 0 }, { "BambooClump", 122, -112, 190, 1.0, 0 },
	{ "RoundTree", -144, -34, 60, 1.1, 0 }, { "PineTree", 142, -118, 15, 1.1, 0 },
	{ "Rock", -44, -96, 130, 1.2, 0 }, { "Rock", 110, -98, 220, 0.9, 0 }, { "Rock", 76, -100, 170, 1.0, 0 },
}

MapV2.Collide = {
	KickZone = { { 0, 0.1, 0, 34, 0.2, 6 } },
	Dojo = { { 0, 6, 2, 38, 12, 18 } },
	Shop = { { 0, 5, 1.5, 26, 10, 15 } },
	BeltShrine = { { 0, 7, 2, 30, 14, 18 } },
	House0 = { { 0, 5, 0, 17, 10, 12.5 } }, House1 = { { 0, 5, 0, 16.5, 10, 12 } }, House2 = { { 0, 5, 0, 14, 10, 11.5 } },
	VillageGate = { { -9.4, 5, 0, 3, 10, 3 }, { 9.4, 5, 0, 3, 10, 3 } },
	FlagPillar = { { 0, 5, 0, 3.4, 10, 3.4 } },
	LampPost = { { 0, 4, 0, 1, 8, 1 } }, StoneLantern = { { 0, 2.5, 0, 2, 5, 2 } },
	BigDrum = { { 0, 2.5, 0, 4.2, 5, 2.8 } }, TrainingDummy = { { 0, 2.5, 0.4, 1.4, 5, 1.4 } }, WeaponRack = { { 0, 3, 0, 5.4, 6, 1.4 } },
	PineTree = { { 0, 3, 0, 1.8, 6, 1.8 } }, BlossomTree = { { 0, 3, 0, 1.6, 6, 1.6 } }, RoundTree = { { 0, 3, 0, 1.6, 6, 1.6 } },
	BambooClump = { { -1, 4, 0.8, 3.5, 8, 3.5 } }, Rock = { { 0, 1.2, 0, 4.4, 2.4, 3 } },
}

-- decoration buildings and props removed while Features.DecorHouses is false (batch AD1)
MapV2.Decor = { House0 = true, House1 = true, House2 = true, VillageGate = true, BigDrum = true, TrainingDummy = true, WeaponRack = true }
MapV2.LightMax = 12 -- maximum number of warm lights (lamp posts first, then stone lanterns)

function MapV2.ready(): boolean
	local f = script.Parent.Parent:FindFirstChild("KK_MapV2")
	return f ~= nil and f:FindFirstChild("KK2_Dojo") ~= nil
end

-- builds the whole Layout table into `parent`; returns the number of pieces placed.
-- only (batch B1b): when given, only the pieces named in it are built (Brick start area: the Cartoon pieces of the lane stay)
function MapV2.build(parent: Instance, only: { [string]: boolean }?): number
	local templates = script.Parent.Parent:WaitForChild("KK_MapV2")
	local folder = Instance.new("Folder")
	folder.Name = "MapV2"
	local lights, count = 0, 0
	for i, row in ipairs(MapV2.Layout) do
		local name: string, x: number, d: number, rot: number, scale: number, up: number = row[1], row[2], row[3], row[4], row[5], row[6]
		if only and not only[name] then
			continue
		end
		if (MapV2.Decor[name] and not Features.DecorHouses) or (name == "BeltShrine" and not Features.Rebirth) then
			continue -- parked by a feature switch (shared/Features)
		end
		local tpl = templates:FindFirstChild("KK2_" .. name)
		if not tpl or not tpl:IsA("Model") then
			continue
		end
		local m = tpl:Clone()
		m.Name = ("KK2_%s_%d"):format(name, i)
		if scale ~= 1 then
			m:ScaleTo(scale)
		end
		local origin = MapKit.at(x, d, rot, up)
		m:PivotTo(origin)
		for _, box in ipairs(MapV2.Collide[name] or {}) do
			local c = Instance.new("Part")
			c.Name = "Collide"
			c.Anchored = true
			c.Transparency = 1
			c.CastShadow = false
			c.CanQuery, c.CanTouch = false, false
			c.Size = Vector3.new(box[4], box[5], box[6]) * scale
			c.CFrame = origin * CFrame.new(box[1] * scale, box[2] * scale, box[3] * scale)
			c.Parent = m
		end
		if (name == "LampPost" or name == "StoneLantern") and lights < MapV2.LightMax then
			local paper = m:FindFirstChild(("KK2_%s__paper"):format(name))
			if paper then
				lights += 1
				local light = Instance.new("PointLight")
				light.Color = Color3.fromRGB(255, 200, 130)
				light.Range, light.Brightness, light.Shadows = 14, 0.8, false
				light.Parent = paper
			end
		end
		m.Parent = folder
		count += 1
	end
	folder.Parent = parent
	return count
end

return MapV2
