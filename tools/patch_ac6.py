# One-off patch for batch AC6: five mini pitches in ONE row behind the kick zone (scaled 0.8), the Coach standing alone beside the kick zone,
# small decor buildings at the edges. Usage: python patch_ac6.py <StartArea asset id>. Prints NOT FOUND for any miss.
import io, os, sys

ROOT = r"F:\KungfuKick"
PLAZA_ID = sys.argv[1]


def load(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as fh:
        return fh.read()


def save(rel, text):
    with io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def patch(rel, pairs):
    text = load(rel)
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    save(rel, text)


def cut(rel, tag, start, end, new):
    text = load(rel)
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    save(rel, text[:a] + new + text[b:])


# ---------------------------------------------------------------- TeamConfig
cut(r"src\shared\TeamConfig.lua", "area", "-- START AREA (batch AC3)", "-- PITCH FRAME of pitch",
    "-- START AREA (batch AC6): FIVE pitches in ONE ROW right behind the kick zone (which covers d = -10 .. 0), gates facing it, so every\n"
    "-- owner sees the kick zone from the gate and the strip in front of the gates (16 studs deep) stays open. The pitch module is scaled to\n"
    "-- PitchScale (0.8): 44.8 wide (along the gate side) x 39 deep; pitches are 50.8 apart (6-stud aisles). Pitch 1 is the middle one and the\n"
    "-- row fills from the middle outwards. A server gives pitches to 5 players at most (set Max Players = 5 in Game Settings).\n"
    "TeamConfig.BackWidth = 300 -- width of the ground behind the kick zone\n"
    "TeamConfig.BackDepth = 140 -- ground behind the kick zone (the row of pitches and the trees behind it)\n"
    "TeamConfig.PitchScale = 0.8 -- the MiniPitch module, its pads and its sign are scaled by this\n"
    "TeamConfig.GateOffset = 16 -- the gate is this far from the grass centre (20 x PitchScale)\n"
    "TeamConfig.PlotCenters = {\n"
    "\tVector3.new(0, 0.2, -42), Vector3.new(-50.8, 0.2, -42), Vector3.new(50.8, 0.2, -42), Vector3.new(-101.6, 0.2, -42), Vector3.new(101.6, 0.2, -42),\n"
    "}\n\n")
patch(r"src\shared\TeamConfig.lua", [("max", "TeamConfig.MaxPlots = 6", "TeamConfig.MaxPlots = 5")])

# ---------------------------------------------------------------- Plots: scaled module, pads and sign
patch(r"src\server\Plots.lua", [
    ("head", "-- 6 pitches in two rows of three behind the kick zone, gates facing it (TeamConfig.PlotCenters / pitchCFrame, batch AC3).",
     "-- 5 pitches in one row behind the kick zone, gates facing it, scaled by TeamConfig.PitchScale (TeamConfig.PlotCenters / pitchCFrame, batch AC6)."),
    ("off", "local PITCH_OFFSET = 20 -- grass centre is 20 studs from the gate (module origin), away from the lane", "local SCALE = TeamConfig.PitchScale\nlocal PITCH_OFFSET = TeamConfig.GateOffset -- the grass centre is this far from the gate (module origin)\n\n"
     "-- a map module placed at `origin` and scaled about that origin (the module mesh is authored at full size)\n"
     "local function placeScaled(name: string, origin: CFrame, parent: Instance, scale: number, color: Color3?): MeshPart\n"
     "\tlocal part = MapKit.place(name, origin, parent, color)\n"
     "\tlocal offset = origin:ToObjectSpace(part.CFrame)\n"
     "\tpart.Size = part.Size * scale\n"
     "\tpart.CFrame = origin * (offset.Rotation + offset.Position * scale)\n"
     "\treturn part\nend"),
    ("base", "\tlocal base = MapKit.place(\"MiniPitch\", origin, model)\n", "\tlocal base = placeScaled(\"MiniPitch\", origin, model, SCALE)\n"),
    ("lab", "\tMapKit.place(\"MiniPitchLabel\", origin, model, MapData.Accent[(index - 1) % #MapData.Accent + 1])\n",
     "\tplaceScaled(\"MiniPitchLabel\", origin, model, SCALE, MapData.Accent[(index - 1) % #MapData.Accent + 1])\n"),
    ("pad", "\t\tlocal pad = MapKit.place(\"PlayerPad\", pitch * CFrame.new(pos.x, 0.1, pos.z), model, PAD_LOCKED)\n",
     "\t\tlocal pad = placeScaled(\"PlayerPad\", pitch * CFrame.new(pos.x * SCALE, 0.1, pos.z * SCALE), model, 0.85, PAD_LOCKED)\n"),
    ("sign", "MapKit.sign(origin, CFrame.new(0.05, 7.0, 0) * CFrame.Angles(0, math.rad(90), 0), Vector2.new(10.6, 2.4),",
     "MapKit.sign(origin, CFrame.new(0.05, 7.0 * SCALE, 0) * CFrame.Angles(0, math.rad(90), 0), Vector2.new(10.6 * SCALE, 2.4 * SCALE),"),
])
patch(r"src\server\Team.lua", [
    ("add", "function Team.add(player: Player)\n\tPlots.assign(player)\n",
     "function Team.add(player: Player)\n\tif not Plots.assign(player) then\n\t\tplayer:SetAttribute(\"NoPitch\", true) -- every pitch is taken: the client tells the player (they can still kick)\n\tend\n"),
])
patch(r"src\client\Stations.lua", [
    ("nopitch", "\trefreshLabels()\n\n\t-- watcher: which ring is the player standing in",
     "\trefreshLabels()\n\t-- a server hands out TeamConfig.MaxPlots pitches; a player beyond that gets a notice instead of a pitch\n"
     "\tlocal function noPitch()\n"
     "\t\tif player:GetAttribute(\"NoPitch\") == true then\n"
     "\t\t\tTeamUI.say(\"This server has no free pitch (5 players). You can still kick; join another server to own a pitch.\")\n"
     "\t\tend\n\tend\n"
     "\tplayer:GetAttributeChangedSignal(\"NoPitch\"):Connect(noPitch)\n\ttask.delay(4, noPitch)\n\n\t-- watcher: which ring is the player standing in"),
])
patch(r"src\server\KKEServer.server.lua", [("spawn", "spawn.Position = Vector3.new(0, 0.3, -15)", "spawn.Position = Vector3.new(0, 0.3, -18)")])

# ---------------------------------------------------------------- TrainingTiers: spot numbers for the smaller pitch
patch(r"src\shared\TrainingTiers.lua", [
    ("sz", "\tStanceZ = 16.5, -- train_v2.blend used 17.5; moved 1 stud so the wall clears the goal frame at the end of the pitch",
     "\tStanceZ = 13.6, -- batch AC6 (pitch scaled 0.8: grass 24 x 35.2): the wall (6.9 wide) fits between the strikers' pads (z up to 9.8) and the goal (z = 17.6)"),
    ("pb", "\tPadBack = 5.5, -- upgrade pad centre behind the player's back, next to the gate side\n\tPadRadius = 2.2,",
     "\tPadBack = 4.8, -- upgrade disc centre behind the player's back, on the gate side (the grass ends 12 from the centreline)\n\tPadRadius = 2.0,"),
    ("sell", "TrainingTiers.Sell = { X = 10.5, Z = -16.5, Radius = 2.4, Slack = 2.5, KioskX = 10.5, KioskZ = -20.3 }",
     "TrainingTiers.Sell = { X = 9.8, Z = -13.4, Radius = 2.2, Slack = 2.5, KioskX = 9.8, KioskZ = -16.3 }"),
    ("cm", "-- The player stands 5 studs off the pitch centreline in the strip z = 12.5 .. 21, back to the gate, and kicks across the pitch at a wall 7 studs away.",
     "-- The player stands 5 studs off the pitch centreline near one end of the pitch, back to the gate, and kicks across the pitch at a wall 7 studs away."),
])

# ---------------------------------------------------------------- MapKit spots + MapBuilder
patch(r"src\shared\MapKit.lua", [
    ("coach", "coach = Vector3.new(-62, 0, 4), -- the UPGRADE pad in front of the Coach Dojo", "coach = Vector3.new(-54, 0, -4), -- the UPGRADE pad in front of the Coach, who stands alone left of the kick zone"),
    ("shop", "shop = Vector3.new(65, 0, 4),", "shop = Vector3.new(56, 0, -4),"),
    ("temple", "temple = Vector3.new(0, 0, -136),", "temple = Vector3.new(-72, 0, 8),"),
])
patch(r"src\server\MapBuilder.lua", [
    ("tiles", "from d = -240 to 120 (the start area reaches back to d = -220)\n\tfor d = -220, 100, 40 do", "from d = -140 to 120\n\tfor d = -120, 100, 40 do"),
    ("hall", "local hall = if v2 then MapKit.at(-84, 4, -90, 0.1)", "local hall = if v2 then MapKit.at(-118, -2, -90, 0.1)"),
    ("hsign", "MapKit.sign(hall, if v2 then CFrame.new(0, 9.4, -9.9) else CFrame.new(0, 8.2, -8.6), Vector2.new(11.4, 2.0),",
     "MapKit.sign(hall, if v2 then CFrame.new(0, 9.4 * 0.55, -9.9 * 0.55) else CFrame.new(0, 8.2, -8.6), if v2 then Vector2.new(6.3, 1.1) else Vector2.new(11.4, 2.0),"),
    ("coachAt", "local coachAt = MapKit.at(-68.5, 9.5, -60, 0.04)", "local coachAt = MapKit.at(-59.5, -4, -90, 0.14) -- batch AC6: the Coach stands alone on the paving left of the kick zone, facing the UPGRADE pad"),
    ("prompt", "\tprompt.Parent = coach -- stands out in front of the dojo, next to the counter, facing the UPGRADE pad\n",
     "\tprompt.Parent = coach\n"
     "\tlocal tagGui = Instance.new(\"BillboardGui\") -- name tag above the Coach\n"
     "\ttagGui.Name = \"CoachTag\"\n"
     "\ttagGui.Size = UDim2.fromOffset(220, 54)\n"
     "\ttagGui.StudsOffset = Vector3.new(0, 3.2, 0)\n"
     "\ttagGui.AlwaysOnTop = true\n"
     "\ttagGui.MaxDistance = 140\n"
     "\ttagGui.Parent = coachHead\n"
     "\tlocal tagText = Instance.new(\"TextLabel\")\n"
     "\ttagText.Size = UDim2.fromScale(1, 1)\n"
     "\ttagText.BackgroundTransparency = 1\n"
     "\ttagText.Font = Enum.Font.GothamBlack\n"
     "\ttagText.TextScaled = true\n"
     "\ttagText.TextColor3 = Color3.fromHex(\"4BE36A\")\n"
     "\ttagText.TextStrokeTransparency = 0\n"
     "\ttagText.Text = \"COACH\\nUpgrades\"\n"
     "\ttagText.Parent = tagGui\n"),
    ("pad", "local pad = MapKit.at(-62, 4, 0, 0.16)", "local pad = MapKit.at(-54, -4, 0, 0.16)"),
    ("shopAt", "local shop = if v2 then MapKit.at(82, 4, 90, 0.1)", "local shop = if v2 then MapKit.at(74, -4, 90, 0.1)"),
    ("ssign", "MapKit.sign(shop, if v2 then CFrame.new(0, 8.4, -8.4) else CFrame.new(0, 8.2, -8.6), Vector2.new(11.4, 2.0),",
     "MapKit.sign(shop, if v2 then CFrame.new(0, 8.4 * 0.55, -8.4 * 0.55) else CFrame.new(0, 8.2, -8.6), if v2 then Vector2.new(6.3, 1.1) else Vector2.new(11.4, 2.0),"),
    ("ped", "local at = MapKit.at(68.5, -2 + (i - 1) * 6, 0, 0.14)", "local at = MapKit.at(61, -8.5 + (i - 1) * 4.5, 0, 0.14)"),
    ("tag", "MapKit.at(68.5, -2 + (i - 1) * 6 + 2.1, 90, 1.6)", "MapKit.at(61, -8.5 + (i - 1) * 4.5 + 2.1, 90, 1.6)"),
    ("shelf", "\tItemKit.place(\"Shop_Shelf\", MapKit.at(85, 4, 90, 0.5), map) -- wooden shelf against the shop's inner wall, facing the plaza\n", ""),
    ("gate", "local gate = if v2 then MapKit.at(0, -160, 180, 0.1)", "local gate = if v2 then MapKit.at(-86, 8, -90, 0.1)"),
    ("gsign", "MapKit.sign(gate, CFrame.new(0, if v2 then 12 else 8.6, if v2 then -14.3 else -0.55), Vector2.new(13, 0.9),",
     "MapKit.sign(gate, CFrame.new(0, if v2 then 12 * 0.55 else 8.6, if v2 then -14.3 * 0.55 else -0.55), if v2 then Vector2.new(7.2, 0.6) else Vector2.new(13, 0.9),"),
    ("cm1", "-- Coach Dojo (left of the kick zone), open face toward the lane", "-- Coach Dojo: a small backdrop building at the left edge (batch AC6); the Coach himself stands alone by the kick zone"),
    ("cm3", "-- Belt Up Shrine at the very back of the start area, on the centre axis", "-- Belt Up Shrine: small, on the left flank of the kick zone, facing the lane"),
])

# ---------------------------------------------------------------- MapV2: packs id + a fresh Layout table
patch(r"src\shared\MapV2.lua", [("pack", "StartArea = \"93859750550426\"", "StartArea = \"%s\"" % PLAZA_ID)])
LAYOUT = '''MapV2.Layout = {
	-- START AREA (batch AC6): open and compact. The big buildings are scaled to 0.55 and stand at the edges as a backdrop.
	{ "Shop", 74, -4, 90, 0.55, PLAZA }, -- right flank of the kick zone, front towards the lane; three display stands at x = 61, the Shop spot at (56; -4)
	{ "BeltShrine", -86, 8, -90, 0.55, PLAZA }, -- left flank, front towards the lane; the Belt Up spot at (-72; 8)
	{ "Dojo", -118, -2, -90, 0.55, PLAZA }, -- backdrop only; the Coach stands alone at (-59.5; -4), the UPGRADE pad at (-54; -4)
	-- paving (one thin mesh in lane coordinates): its bounding box runs d = -72 .. 22, so its pivot sits at d = -25
	{ "StartPlaza", 0, -25, 0, 1, 0.02 },
	-- start ramp of the lane banks (both sides in one mesh), d = 30 .. 40
	{ "LaneBankEnd", 0, 35, 0, 1, 0 },
	-- KICK ZONE: tiled strip 100 x 10 across the start of the lane, white line on the lane side (d = 0)
	{ "KickZone", 0, -5, 0, 1, PLAZA + 0.05 },
	-- two flag pillars at the lane edges, before the bank ramp
	{ "FlagPillar", -56, 25, 180, 1, 0 }, { "FlagPillar", 56, 25, 0, 1, 0 },
	-- small village gates and four small houses at the far edges
	{ "VillageGate", -138, -18, 90, 0.45, 0 }, { "VillageGate", 138, -18, -90, 0.45, 0 },
	{ "House1", -132, 16, 100, 0.55, 0 }, { "House0", 132, 16, -100, 0.55, 0 }, { "House2", -140, -58, 90, 0.55, 0 }, { "House2", 140, -58, -90, 0.55, 0 },
	-- lamp posts and stone lanterns: beside the kick zone flanks, never on the strip in front of the pitch gates
	{ "LampPost", -66, -9, 90, 1, PLAZA }, { "LampPost", 66, 9, 90, 1, PLAZA }, { "LampPost", -54, 10, 0, 1, PLAZA }, { "LampPost", 54, 10, 0, 1, PLAZA },
	{ "LampPost", -130, -46, 90, 1, 0 }, { "LampPost", 130, -46, 90, 1, 0 },
	{ "StoneLantern", -72, 0, 0, 1, PLAZA }, { "StoneLantern", -72, 16, 0, 1, PLAZA }, { "StoneLantern", 66, -13, 0, 1, PLAZA }, { "StoneLantern", 66, 4, 0, 1, PLAZA },
	-- decor in front of the small Dojo
	{ "BigDrum", -98, 18, 160, 1, PLAZA }, { "BigDrum", 98, 18, 200, 1, PLAZA },
	{ "TrainingDummy", -107, -8, -90, 1, PLAZA }, { "TrainingDummy", -107, 4, -90, 1, PLAZA }, { "WeaponRack", -108, 11, -90, 1, PLAZA },
	-- trees, bamboo and rocks behind the row of pitches and at the side edges
	{ "PineTree", -92, -90, 20, 1.1, 0 }, { "RoundTree", -60, -92, 75, 0.95, 0 }, { "BlossomTree", -28, -90, 210, 1.15, 0 },
	{ "BlossomTree", 28, -90, 35, 1.05, 0 }, { "RoundTree", 60, -92, 250, 1.2, 0 }, { "PineTree", 92, -90, 95, 1.0, 0 },
	{ "BlossomTree", -134, -80, 30, 0.85, 0 }, { "BlossomTree", 134, -80, 200, 0.9, 0 },
	{ "BambooClump", -138, -4, 120, 0.9, 0 }, { "BambooClump", 138, -4, 300, 0.9, 0 }, { "BambooClump", -122, -98, 10, 1.0, 0 }, { "BambooClump", 122, -98, 190, 1.0, 0 },
	{ "RoundTree", -144, -34, 60, 1.1, 0 }, { "RoundTree", 144, -34, 160, 1.0, 0 }, { "PineTree", -142, -104, 220, 1.2, 0 }, { "PineTree", 142, -104, 15, 1.1, 0 },
	{ "Rock", -44, -82, 130, 1.2, 0 }, { "Rock", 44, -82, 290, 1.1, 0 }, { "Rock", -110, -84, 40, 1.0, 0 }, { "Rock", 110, -84, 220, 0.9, 0 },
	{ "Rock", -76, -86, 10, 0.85, 0 }, { "Rock", 76, -86, 170, 1.0, 0 },
}

'''
cut(r"src\shared\MapV2.lua", "layout", "MapV2.Layout = {\n", "MapV2.Collide = {", LAYOUT)
print("patched")
