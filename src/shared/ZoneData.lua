--!strict
-- CLUB ZONES along the kick lane (batch AC2): each of the 10 clubs owns the stretch between two pairs of marks (Econ.clubOfMark).
-- This module holds the scenery of each zone: which Blender-made props stand behind the stands, how often, and the light ground tone.
-- All meshes come from ONE asset (blender\build_zones.py -> KK2_Zones.fbx); templates live in ReplicatedStorage.KK_Zones
-- (built by tools\BuildPlace.lua, split by mesh name "KK2_<piece>__<group>"). Groups "main" and "accent" are near-white and are tinted
-- with the two club colours by the client (client/ZoneScenery), so one gate, flag and lamp mesh serves every club.
local Econ = require(script.Parent.Econ)
local LaneRuler = require(script.Parent.LaneRuler)

local ZoneData = {}

-- STYLE v1 (batch AC10): the same pieces, rebuilt by blender\build_zones.py with a cartoon gate and the kk3_post pass (brighter colours,
-- bevel, ink outline as an inverted hull -> single-sided MeshParts). Old look: asset 84188363229579 with the materials listed below.
ZoneData.AssetId = "104453388308470" -- rev d (batch AD1: flags and lamps without outline); rev c 123252208203179; -- rev c (every shell faces outwards); earlier uploads: 95865657919200, 90034896816134
ZoneData.OldAssetId = "84188363229579"
ZoneData.Style3 = true

-- Roblox material per mesh group
-- style v1: everything is SmoothPlastic, only the glowing paper keeps Neon (old table kept below as OldMaterial)
ZoneData.Material = { paper = "Neon" }
ZoneData.OldMaterial = {
	main = "SmoothPlastic", accent = "SmoothPlastic", sign = "SmoothPlastic", roof = "ClayRoofTiles", stone = "Slate", wood = "Wood", bark = "Wood",
	leaf = "Grass", fabric = "Fabric", gold = "Metal", paper = "Neon", iron = "Metal", brick = "Brick", sand = "Sand", snow = "Snow",
	cloud = "SmoothPlastic", dark = "Slate", coal = "Slate", water = "SmoothPlastic", ball = "SmoothPlastic", plaster = "Plaster",
}
-- groups that never cast a shadow (glowing or soft pieces)
ZoneData.NoShadow = { paper = true, cloud = true, water = true }

export type Zone = { props: { string }, every: number, ground: Color3 }
-- props: pieces placed behind the stands; every: one prop per side every N conveyor segments of 40 studs (far zones are long, so sparser);
-- ground: light tint multiplied into the lane-side ground of the zone.
ZoneData.Zones = {
	{ props = { "Z1StiltHouse", "Z1RiceMortar", "Z1BambooFence" }, every = 1, ground = Color3.fromRGB(255, 255, 255) }, -- Bamboo Village FC
	{ props = { "Z2CrateStack", "Z2DockCrane", "Z2Sailboat" }, every = 1, ground = Color3.fromRGB(214, 228, 255) }, -- Harbor Dockers
	{ props = { "Z3PalmTree", "Z3BeachHut", "Z3SurfDrums" }, every = 1, ground = Color3.fromRGB(255, 244, 200) }, -- Samba Coast
	{ props = { "Z4Chimney", "Z4Forge", "Z4GearCoal" }, every = 1, ground = Color3.fromRGB(205, 205, 205) }, -- Northern Foundry
	{ props = { "Z5SnowPine", "Z5Chalet", "Z5EagleRock" }, every = 3, ground = Color3.fromRGB(226, 250, 255) }, -- Alpine Eagles
	{ props = { "Z6DunePalm", "Z6Tent", "Z6SandstonePillar" }, every = 3, ground = Color3.fromRGB(255, 232, 160) }, -- Desert Falcons
	{ props = { "Z7WallTower", "Z7Fountain", "Z7RoyalFlag" }, every = 3, ground = Color3.fromRGB(232, 255, 226) }, -- Royal Capital
	{ props = { "Z8Lighthouse", "Z8BlackReef", "Z8LightningRod" }, every = 6, ground = Color3.fromRGB(176, 190, 228) }, -- Thunder Bay Storm
	{ props = { "Z9Pagoda", "Z9DragonPillar", "Z9IncenseBurner" }, every = 6, ground = Color3.fromRGB(255, 218, 214) }, -- Dragon Gate United
	{ props = { "Z10FloatingIsland", "Z10PhoenixStatue", "Z10LightPillar" }, every = 6, ground = Color3.fromRGB(244, 232, 255) }, -- Celestial Phoenix
} :: { Zone }

ZoneData.GateAfter = 8 -- the zone gate stands this many studs past the zone's first mark (clear of the mark pillars)
ZoneData.FirstGateD = 40 -- zone 1 starts at the kick zone; its gate stands a little down the lane

-- distance along the lane where zone `zone` starts in world `world` (zone 1 starts at 0)
function ZoneData.startOf(zone: number, world: number): number
	-- batch EL1b: a position ON THE LANE (shared/LaneRuler; the real distance while Features.LaneRuler is off)
	return if zone <= 1 then 0 else LaneRuler.lane(Econ.markD(2 * (zone - 1), world), world)
end

-- batch EL1b step 3: zone number without an end (1, 2, 3, ...) of a position on the lane. With the wall at mark 20 it is zoneAt.
function ZoneData.fullZoneAt(d: number, world: number): number
	if not Econ.Endless then
		return ZoneData.zoneAt(d, world)
	end
	local zone = Econ.zoneOfMark(math.floor(LaneRuler.markIndex(LaneRuler.toReal(d)) + 1e-9))
	return zone
end

-- zone (1..10) of a distance along the lane: the club zone whose scenery stands there (endless lane: the ten zones come round again)
function ZoneData.zoneAt(d: number, world: number): number
	if Econ.Endless then
		return (ZoneData.fullZoneAt(d, world) - 1) % #ZoneData.Zones + 1
	end
	local zone = 1
	for z = 2, #ZoneData.Zones do
		if d >= ZoneData.startOf(z, world) then
			zone = z
		else
			break
		end
	end
	return zone
end

function ZoneData.gateD(zone: number, world: number): number
	return if zone <= 1 then ZoneData.FirstGateD else ZoneData.startOf(zone, world) + ZoneData.GateAfter
end

return ZoneData
