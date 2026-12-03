--!strict
-- TRAINING SPOT (batch AA1): every mini pitch has its own wall-ball training spot in the free strip at the front of the pitch.
-- This module holds the 13 station tiers (name, wall mesh, ball mesh, effect colour), the Blender-made mesh assets and the spot layout.
-- Templates live in ReplicatedStorage.KK_Training (built by tools\BuildPlace.lua from the asset ids below; FBX from blender\build_train_tiers.py).
-- XP per rep, tier prices and the 13-tier cap stay in Econ.Train.
local MapKit = require(script.Parent.MapKit)
local TeamConfig = require(script.Parent.TeamConfig)

local TrainingTiers = {}

TrainingTiers.AssetId = {
	-- batch AC8 (style v1): the tier 1-3 walls come from ONE pack made with kk3_kit (old singles: 101269436839786, 103375558216805, 94877726903557)
	Style3Walls = "134743354556381",
	-- batch AC9 (style v1): the tier 1-3 balls come from ONE pack made with kk3_kit (old singles: 87622162986709, 108777600513204, 119522565266289)
	Style3Balls = "125967429587690",
	-- batch AC1: ONE asset holding the walls and balls of tiers 4-13 (meshes named KK2_TrainWall<n>__<group> / KK2_TrainBall<n>__<group>);
	-- the template builder splits it by mesh name
	-- batch AC11 (style v1): tiers 4-13 rebuilt by blender\build_train_tiers.py with the kk3_post pass (old pack: 76555819861154)
	TrainTiers4to13 = "128459437288696", -- rev c (flat plates get back faces instead of a hull, shells face outwards); earlier uploads: 83181236785501, 102524713776031
}

-- Roblox material per mesh group (group = the part of the mesh name after "__")
-- style v1: everything is SmoothPlastic, only glowing paper keeps Neon (the old table is kept as OldMaterial)
TrainingTiers.Material = { paper = "Neon" }
TrainingTiers.OldMaterial = {
	roof = "ClayRoofTiles", plaster = "Plaster", wood = "Wood", stone = "Slate", fabric = "Fabric", gold = "Metal", ball = "SmoothPlastic",
	iron = "Metal", jade = "Marble", paper = "Neon", leaf = "Grass", cloud = "SmoothPlastic",
}
-- pieces made with kk3_kit carry their ink outline as an inverted hull: their MeshParts must be single-sided
TrainingTiers.SingleSided = { TrainWall1 = true, TrainWall2 = true, TrainWall3 = true, TrainBall1 = true, TrainBall2 = true, TrainBall3 = true }
for n = 4, 13 do -- batch AC11: tiers 4-13 carry the same kind of outline
	TrainingTiers.SingleSided["TrainWall" .. n] = true
	TrainingTiers.SingleSided["TrainBall" .. n] = n ~= 8 -- the lantern ball is a plain glowing paper mesh (no outline)
end
-- balls are always SmoothPlastic whatever their mesh group (a rough material makes a small spinning ball look dirty)
TrainingTiers.BallMaterial = "SmoothPlastic"
-- exceptions: the paper lantern ball glows
TrainingTiers.BallMaterialOf = { TrainBall8 = "Neon" }

export type Tier = { name: string, ball: string, wall: string, ballMesh: string, color: Color3, placeholder: boolean }
local function tier(name: string, ball: string, n: number, hex: string, placeholder: boolean): Tier
	return { name = name, ball = ball, wall = "TrainWall" .. n, ballMesh = "TrainBall" .. n, color = Color3.fromHex(hex), placeholder = placeholder }
end
-- Every tier has its own wall and ball mesh (tiers 1-3: batch AA1; tiers 4-13: batch AC1, blender\train_tiers_b.py). `color` tints the dust thrown off the wall.
TrainingTiers.Tiers = {
	tier("Village Brick Wall", "Old Leather Ball", 1, "C9A27A", false),
	tier("Bamboo Fence", "Woven Rattan Ball", 2, "B8D46A", false),
	tier("Dojo Wood Gate", "Dojo Training Ball", 3, "E8B848", false),
	tier("Stone Courtyard Wall", "Stone Vein Ball", 4, "B8B4AA", false),
	tier("Bronze Gong Wall", "Bronze Ball", 5, "CD8B45", false),
	tier("Iron Temple Door", "Riveted Iron Ball", 6, "8E97A6", false),
	tier("Jade Screen", "Jade Ball", 7, "5FD0A0", false),
	tier("Lantern Festival Wall", "Lantern Ball", 8, "FF9A3D", false),
	tier("Tiger Mural Wall", "Tiger Stripe Ball", 9, "F2A33A", false),
	tier("Dragon Pillar Wall", "Dragon Scale Ball", 10, "4BD0E0", false),
	tier("Thunder Drum Wall", "Lightning Ball", 11, "8FB4FF", false),
	tier("Golden Palace Wall", "Golden Ball", 12, "FFD24A", false),
	tier("Celestial Gate", "Star Ball", 13, "FFF4BE", false),
} :: { Tier }

function TrainingTiers.of(n: number): Tier
	return TrainingTiers.Tiers[math.clamp(math.floor(n), 1, #TrainingTiers.Tiers)]
end

-- Spot layout inside one mini pitch (pitch coordinates of TeamConfig: x across, z along; the 11 team pads use z from -19 to 11).
-- The player stands 5 studs off the pitch centreline near one end of the pitch, back to the gate, and kicks across the pitch at a wall 7 studs away.
-- batch AC7: the spot is OUTSIDE the front fence, on the right of the gate (seen from the kick zone): the wall leans against the fence,
-- the player stands 7 studs in front of it and kicks towards the own pitch, the upgrade disc lies right behind the ring (towards the kick zone).
-- The fence is at pitch x = 16 (TeamConfig.GateOffset); the whole cluster reaches x = 29.4 and stays inside the pitch width (z within +-22.4).
TrainingTiers.Spot = {
	StanceX = 24.1, -- stance: wall front face (17.1) + 7
	StanceZ = -11.5, -- right of the gate
	Up = 0.14, -- the cluster stands on the paving, 0.14 above MapKit.GroundY (wall base, ball and neon markers use this level)
	Radius = 2.4, -- dashed ring around the stance
	Slack = 2.5, -- extra distance the server allows (lag)
	WallAhead = 7, -- stance to the front face of the wall (the distance approved in train_v2.blend)
	WallThick = 0.9,
	PadBack = 6.6, -- upgrade disc centre behind the player's back (towards the kick zone); batch AD1: 2.7 studs of clear ground between ring and disc (was 3.8)
	PadReach = 4, -- batch AD1: hold F within this distance of the disc centre to buy the next tier (the server allows PadReach + 1.5)
	PadHold = 0.6, -- seconds F must be held
	PadRadius = 1.5,
}
-- owner board floating above the back half of the pitch, and the capacity sign on the front fence left of the gate (pitch frame)
TrainingTiers.Board = { X = -8, Height = 16 }
TrainingTiers.Sign = { X = 16.6, Z = 6.4 }

-- SELL SPOT of every pitch (batch AC7): outside the front fence on the LEFT of the gate: a small kiosk (Blender mesh KK2_SellKiosk, scaled)
-- against the fence and a small red ring in front of it. Pitch-frame coordinates.
TrainingTiers.Sell = { X = 21.4, Z = 11.5, Radius = 1.8, Slack = 2.5, KioskX = 17.6, KioskZ = 11.5, KioskScale = 0.8 }

-- CFrame of the spot of pitch `index`: origin on the grass under the stance, -Z (look) towards the wall (away from the gate), +X the player's right
function TrainingTiers.spotCFrame(index: number): CFrame?
	local s = TrainingTiers.Spot
	local pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY + s.Up)
	if not pitch then
		return nil
	end
	local pos = (pitch * CFrame.new(s.StanceX, 0, s.StanceZ)).Position
	return CFrame.lookAt(pos, pos - pitch.RightVector)
end

-- where the trainer is put after STOP TRAINING: just outside the ring, beside it on the gate side (not on the upgrade disc), facing the kick zone
function TrainingTiers.exitCFrame(index: number): CFrame?
	local s = TrainingTiers.Spot
	local pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY + s.Up)
	if not pitch then
		return nil
	end
	local at = (pitch * CFrame.new(s.StanceX + 1, 0, s.StanceZ + s.Radius + 1.6)).Position
	return CFrame.lookAt(at, at + Vector3.zAxis)
end

function TrainingTiers.sellPosition(index: number): Vector3?
	local pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)
	return if pitch then (pitch * CFrame.new(TrainingTiers.Sell.X, 0, TrainingTiers.Sell.Z)).Position else nil
end

-- the kiosk stands against the front fence, its counter facing the ring (towards the kick zone)
function TrainingTiers.kioskCFrame(index: number): CFrame?
	local pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)
	return if pitch then pitch * CFrame.new(TrainingTiers.Sell.KioskX, 0, TrainingTiers.Sell.KioskZ) * CFrame.Angles(0, -math.pi / 2, 0) else nil
end

-- capacity sign: on the front fence beside the gate, its board facing the kick zone
function TrainingTiers.signCFrame(index: number): CFrame?
	local pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)
	return if pitch then pitch * CFrame.new(TrainingTiers.Sign.X, 0, TrainingTiers.Sign.Z) * CFrame.Angles(0, -math.pi / 2, 0) else nil
end

function TrainingTiers.boardPosition(index: number): Vector3?
	local pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)
	return if pitch then (pitch * CFrame.new(TrainingTiers.Board.X, TrainingTiers.Board.Height, 0)).Position else nil
end

function TrainingTiers.padPosition(index: number): Vector3?
	local cf = TrainingTiers.spotCFrame(index)
	return if cf then (cf * CFrame.new(0, 0, TrainingTiers.Spot.PadBack)).Position else nil
end

return TrainingTiers
