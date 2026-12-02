# One-off patch for batch AC3 (start area rearranged: six mini pitches in two rows behind the kick zone, a sell spot per pitch,
# Dojo and Shop beside the kick zone, Belt Up Shrine at the back). Exact-string replacements; prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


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


# ---------------------------------------------------------------- TeamConfig: pitch positions and the pitch frame
cut(r"src\shared\TeamConfig.lua", "centres", "-- centres of the 6 pitches:", "-- selling a player = 30 seconds",
    "-- START AREA (batch AC3): the six pitches stand in TWO ROWS OF THREE right behind the kick zone (which covers d = -10 .. 0), gates facing it.\n"
    "-- One pitch module is 56 wide (along its gate side) and 48.8 deep; columns are 64 apart (8-stud aisles), the rows leave an 8-stud cross aisle.\n"
    "-- Pitch 1 is the middle of the front row; the front row fills first.\n"
    "TeamConfig.BackWidth = 300 -- width of the ground behind the kick zone\n"
    "TeamConfig.BackDepth = 240 -- ground behind the kick zone (two rows of pitches, the path behind them, the Belt Up Shrine, background houses)\n"
    "TeamConfig.GateOffset = 20 -- the gate is this far from the grass centre\n"
    "TeamConfig.PlotCenters = {\n"
    "\tVector3.new(0, 0.2, -40), Vector3.new(-64, 0.2, -40), Vector3.new(64, 0.2, -40),\n"
    "\tVector3.new(0, 0.2, -97), Vector3.new(-64, 0.2, -97), Vector3.new(64, 0.2, -97),\n"
    "}\n\n"
    "-- PITCH FRAME of pitch `index` at height y: origin at the grass centre, local +X towards the gate (= towards the kick zone, world +Z),\n"
    "-- local +Z along the gate side (world -X). TeamConfig.Pads, the training spot and the sell spot are all given in this frame.\n"
    "function TeamConfig.pitchCFrame(index: number, y: number?): CFrame?\n"
    "\tlocal c = TeamConfig.PlotCenters[index]\n"
    "\tif not c then\n\t\treturn nil\n\tend\n"
    "\treturn CFrame.new(c.X, y or 0, c.Z) * CFrame.Angles(0, -math.pi / 2, 0)\n"
    "end\n\n"
    "-- where the owner appears: a few studs outside the gate, facing the kick zone\n"
    "function TeamConfig.homeCFrame(index: number, y: number?): CFrame?\n"
    "\tlocal pitch = TeamConfig.pitchCFrame(index, y)\n"
    "\tif not pitch then\n\t\treturn nil\n\tend\n"
    "\tlocal at = (pitch * CFrame.new(TeamConfig.GateOffset + 5, 0, 0)).Position\n"
    "\treturn CFrame.lookAt(at, at + Vector3.zAxis)\n"
    "end\n\n")
patch(r"src\shared\TeamConfig.lua", [("pc", "-- Pitch coordinates: x across, z along; +z is towards the kick spot.", "-- Pitch coordinates (the pitch frame, see TeamConfig.pitchCFrame): x across the pitch, towards the gate; z along the pitch.")])

# ---------------------------------------------------------------- Plots: built from the pitch frame; owners are sent to their gate
patch(r"src\server\Plots.lua", [
    ("head", "-- 6 pitches on both sides of the kick lane (three per side, gates facing the lane).", "-- 6 pitches in two rows of three behind the kick zone, gates facing it (TeamConfig.PlotCenters / pitchCFrame, batch AC3)."),
    ("origin", "\t-- module origin is at the gate, lane side. Unrotated, the module extends toward -X; pitches on the right (x > 0) are rotated 180 degrees.\n"
               "\tlocal right = center.X > 0\n"
               "\tlocal origin = CFrame.new(center.X - (if right then PITCH_OFFSET else -PITCH_OFFSET), MapKit.GroundY, center.Z) * CFrame.Angles(0, if right then math.pi else 0, 0)\n",
     "\t-- the module origin is at the gate and the module extends towards its own -X, so it is placed in the pitch frame, GateOffset along local +X\n"
     "\tlocal pitch = (TeamConfig.pitchCFrame(index, MapKit.GroundY) or CFrame.new(center.X, MapKit.GroundY, center.Z)) :: CFrame\n"
     "\tlocal origin = pitch * CFrame.new(PITCH_OFFSET, 0, 0)\n"),
    ("pitch", "\tlocal pitch = CFrame.new(center.X, MapKit.GroundY, center.Z)\n", ""),
    ("label", "\t-- owner name sign on the gate, facing the lane\n", "\t-- owner name sign on the gate, facing the kick zone\n"),
    ("home", "function Plots.release(player: Player)",
     "-- puts the owner's character just outside the gate of their own pitch, facing the kick zone (on spawn and when the pitch is assigned)\n"
     "function Plots.sendHome(player: Player)\n"
     "\tlocal p = Plots.of(player)\n"
     "\tlocal char = player.Character\n"
     "\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n"
     "\tlocal home = p and TeamConfig.homeCFrame(p.index, MapKit.GroundY + 3)\n"
     "\tif home and char and root and root:IsA(\"BasePart\") then\n"
     "\t\tchar:PivotTo(home)\n"
     "\tend\nend\n\n"
     "function Plots.release(player: Player)"),
])
patch(r"src\server\KKEServer.server.lua", [
    ("spawn", "spawn.Position = Vector3.new(0, 0.3, -38) -- middle of the plaza", "spawn.Position = Vector3.new(0, 0.3, -15) -- the strip between the kick zone and the first row of pitches (owners are then moved to their own gate)"),
    ("char", "\tConns.on(player, player.CharacterAdded, function()\n\t\ttask.defer(beltTag, player)\n",
     "\tConns.on(player, player.CharacterAdded, function()\n\t\ttask.defer(beltTag, player)\n\t\ttask.defer(function()\n\t\t\ttask.wait(0.1) -- after the default spawn placement\n\t\t\trequire(script.Plots).sendHome(player)\n\t\tend)\n"),
    ("add", "\tTeam.add(player)\n", "\tTeam.add(player)\n\trequire(script.Plots).sendHome(player) -- the pitch was just assigned: appear in front of its gate\n"),
    ("cmt", "\t-- pitch area behind the Kick Spot: wider than the kick lane to fit 6 pitches in a row", "\t-- start area behind the kick zone: two rows of pitches, the Belt Up Shrine and the background houses"),
])

# ---------------------------------------------------------------- TrainingTiers: spot from the pitch frame + the sell spot
cut(r"src\shared\TrainingTiers.lua", "spot", "-- CFrame of the spot of pitch `index`", "function TrainingTiers.padPosition",
    "-- SELL SPOT of every pitch (batch AC3): a small red ring in the gate-side corner, mirrored from the upgrade disc across the entrance,\n"
    "-- with a small kiosk (Blender mesh KK2_SellKiosk) beside it. Pitch-frame coordinates.\n"
    "TrainingTiers.Sell = { X = 10.5, Z = -16.5, Radius = 2.4, Slack = 2.5, KioskX = 10.5, KioskZ = -20.3 }\n\n"
    "-- CFrame of the spot of pitch `index`: origin on the grass under the stance, -Z (look) towards the wall (away from the gate), +X the player's right\n"
    "function TrainingTiers.spotCFrame(index: number): CFrame?\n"
    "\tlocal s = TrainingTiers.Spot\n"
    "\tlocal pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY + s.Up)\n"
    "\tif not pitch then\n\t\treturn nil\n\tend\n"
    "\tlocal pos = (pitch * CFrame.new(s.StanceX, 0, s.StanceZ)).Position\n"
    "\treturn CFrame.lookAt(pos, pos - pitch.RightVector)\n"
    "end\n\n"
    "function TrainingTiers.sellPosition(index: number): Vector3?\n"
    "\tlocal pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)\n"
    "\treturn if pitch then (pitch * CFrame.new(TrainingTiers.Sell.X, 0, TrainingTiers.Sell.Z)).Position else nil\n"
    "end\n\n"
    "-- the kiosk stands at the end of the pitch behind the sell ring, its counter facing the ring\n"
    "function TrainingTiers.kioskCFrame(index: number): CFrame?\n"
    "\tlocal pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)\n"
    "\treturn if pitch then pitch * CFrame.new(TrainingTiers.Sell.KioskX, 0, TrainingTiers.Sell.KioskZ) * CFrame.Angles(0, math.pi, 0) else nil\n"
    "end\n\n")

# ---------------------------------------------------------------- Team: selling only at the sell spot of the player's own pitch
cut(r"src\server\Team.lua", "sell", "-- SELL STALL: selling only works", "\treturn Vector3.new(root.Position.X - stall.X",
    "-- SELL SPOT: selling only works while standing in the sell ring of the player's OWN pitch (server check), and only for benched players\n"
    "local function atSellStall(player: Player): boolean\n"
    "\tlocal char = player.Character\n"
    "\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n"
    "\tlocal plot = Plots.of(player)\n"
    "\tlocal at = plot and TrainingTiers.sellPosition(plot.index)\n"
    "\tlocal stall = TrainingTiers.Sell\n"
    "\tif not at or not root or not root:IsA(\"BasePart\") then\n"
    "\t\treturn false\n"
    "\tend\n"
    "\treturn Vector3.new(root.Position.X - at.X, 0, root.Position.Z - at.Z).Magnitude <= stall.Radius + stall.Slack\nend\n__TAIL__")
text = load(r"src\server\Team.lua")
a = text.find("__TAIL__")
b = text.find("end\n", a)
if a < 0 or b < 0:
    print("NOT FOUND Team tail")
else:
    text = text[:a] + text[b + 4:]
    if "local TrainingTiers" not in text:
        text = text.replace("local Plots = require(script.Parent.Plots)\n", "local Plots = require(script.Parent.Plots)\nlocal TrainingTiers = require(KKE:WaitForChild(\"TrainingTiers\"))\n", 1)
    save(r"src\server\Team.lua", text)

patch(r"src\shared\Balance.lua", [("sell", "Balance.SellStall = { X = 24, D = -19, Radius = 5, Slack = 2.5 } -- batch AC2: moved back off the kick zone (the strip covers d = -10 .. 0)",
                                   "-- (batch AC3: the shared stall is gone; every mini pitch has its own sell spot, see shared/TrainingTiers.Sell)")])

# ---------------------------------------------------------------- Stations: sell ring comes from the player's own pitch
cut(r"src\client\Stations.lua", "stall", "\tlocal st, sell = TrainingTiers.Spot, Balance.SellStall\n", "\t-- HUD (1280 x 720 design frame of the main HUD)",
    "\tlocal st, sell = TrainingTiers.Spot, TrainingTiers.Sell -- the rings, the kiosk and the labels are drawn by client/TrainingSpot\n\n")
patch(r"src\client\Stations.lua", [
    ("mine", "\t\t\tlocal spot = TrainingSpot.mine() -- the spot on the local player's own pitch (nil until a pitch is assigned)",
     "\t\t\tlocal spot, spotIndex = TrainingSpot.mine() -- the spot on the local player's own pitch (nil until a pitch is assigned)"),
    ("insell", "\t\t\t\tinSell = Vector3.new(pos.X - sell.X, 0, pos.Z - sell.D).Magnitude <= sell.Radius\n",
     "\t\t\t\tlocal sellAt = if spotIndex then TrainingTiers.sellPosition(spotIndex) else nil\n"
     "\t\t\t\tinSell = sellAt ~= nil and Vector3.new(pos.X - sellAt.X, 0, pos.Z - sellAt.Z).Magnitude <= sell.Radius\n"),
    ("say", "TeamUI.say(\"Sell stall: pick a benched player in the Team panel, or sell all Common\")", "TeamUI.say(\"Sell spot: pick a benched player in the Team panel, or sell all Common\")"),
    ("hd", "--   * SELL STALL in the plaza: red dashed ring; standing in it turns on sell mode in the Team panel and shows \"SELL ALL COMMON\".",
     "--   * SELL SPOT on the player's own pitch: red dashed ring; standing in it turns on sell mode in the Team panel and shows \"SELL ALL COMMON\"."),
])

# ---------------------------------------------------------------- TrainingSpot: kiosk for every owned pitch, red ring + label for the owner
patch(r"src\client\TrainingSpot.lua", [
    ("kiosk", "\tbuildLook(spot)\n\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"GymTier\")",
     "\t-- SELL SPOT: the kiosk shows on every owned pitch; the red ring and its label only on the local player's own pitch\n"
     "\tlocal kit = ReplicatedStorage:FindFirstChild(\"KK_MapV2\")\n"
     "\tlocal kioskTpl = kit and kit:FindFirstChild(\"KK2_SellKiosk\")\n"
     "\tlocal kioskAt = TrainingTiers.kioskCFrame(spot.index)\n"
     "\tif kioskTpl and kioskTpl:IsA(\"Model\") and kioskAt then\n"
     "\t\tlocal kiosk = kioskTpl:Clone()\n"
     "\t\tkiosk.Name = \"SellKiosk\"\n"
     "\t\tkiosk:PivotTo(kioskAt)\n"
     "\t\tkiosk.Parent = spot.folder\n"
     "\tend\n"
     "\tlocal sellAt = TrainingTiers.sellPosition(spot.index)\n"
     "\tif owner == player and sellAt then\n"
     "\t\tdashedRing(sellAt, TrainingTiers.Sell.Radius, SELL_COLOR, \"SellRing\", spot.folder)\n"
     "\t\tlocal sellLabel = billboard(sellAt + Vector3.new(0, 6.6, 0), 220, 48, Color3.fromHex(\"FF9A8F\"), spot.folder)\n"
     "\t\tsellLabel.Text = \"SELL\\nbenched players\"\n"
     "\tend\n"
     "\tbuildLook(spot)\n\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"GymTier\")"),
    ("col", "local RING_COLOR = Color3.new(1, 1, 1)", "local SELL_COLOR = Color3.fromHex(\"E5383B\") -- red dashed ring of the sell spot\nlocal RING_COLOR = Color3.new(1, 1, 1)"),
    ("hd", "-- a dashed ring for the upgrade pad behind the player's back and floating labels.", "-- the yellow upgrade disc behind the player's back, the sell kiosk and its red ring (batch AC3) and floating labels."),
])

# ---------------------------------------------------------------- MapKit spots, MapBuilder, MapV2 layout
patch(r"src\shared\MapKit.lua", [
    ("coach", "coach = Vector3.new(-24, 0, -30),", "coach = Vector3.new(-62, 0, 4),"),
    ("shop", "shop = Vector3.new(27, 0, -30),", "shop = Vector3.new(65, 0, 4),"),
    ("temple", "temple = Vector3.new(0, 0, -53),", "temple = Vector3.new(0, 0, -136),"),
])
patch(r"src\server\MapBuilder.lua", [
    ("tiles", "\t-- ground: 300 x 40 tiles (120-wide striped grass lane + stone path + outer grass), from d = -120 to 120\n\tfor d = -100, 100, 40 do",
     "\t-- ground: 300 x 40 tiles (120-wide striped grass lane + stone path + outer grass), from d = -240 to 120 (the start area reaches back to d = -220)\n\tfor d = -220, 100, 40 do"),
    ("plaza", "\tMapKit.place(\"Plaza\", MapKit.at(0, -35, 0, 0.02), map)\n", "\t-- batch AC3: the old square Plaza module is replaced by the paved walkways of the new start area (MapV2 piece \"StartPlaza\")\n"),
    ("hall", "local hall = if v2 then MapKit.at(-46, -30, -90, 0.1)", "local hall = if v2 then MapKit.at(-84, 4, -90, 0.1)"),
    ("coachAt", "local coachAt = MapKit.at(-30.5, -24.5, -60, 0.04)", "local coachAt = MapKit.at(-68.5, 9.5, -60, 0.04)"),
    ("pad", "local pad = MapKit.at(-24, -30, 0, 0.06)", "local pad = MapKit.at(-62, 4, 0, 0.16)"),
    ("shopAt", "local shop = if v2 then MapKit.at(44, -30, 90, 0.1)", "local shop = if v2 then MapKit.at(82, 4, 90, 0.1)"),
    ("ped", "local at = MapKit.at(30.5, -36 + (i - 1) * 6, 0, 0.04)", "local at = MapKit.at(68.5, -2 + (i - 1) * 6, 0, 0.14)"),
    ("tag", "MapKit.at(30.5, -36 + (i - 1) * 6 + 2.1, 90, 1.5)", "MapKit.at(68.5, -2 + (i - 1) * 6 + 2.1, 90, 1.6)"),
    ("shelf", "MapKit.at(47, -30, 90, 0.5)", "MapKit.at(85, 4, 90, 0.5)"),
    ("gate", "local gate = if v2 then MapKit.at(0, -77, 180, 0.1)", "local gate = if v2 then MapKit.at(0, -160, 180, 0.1)"),
    ("cm1", "-- Coach Dojo (left side), open face toward the middle of the plaza", "-- Coach Dojo (left of the kick zone), open face toward the lane"),
    ("cm2", "-- Boots & Ball Shop (right side)", "-- Boots & Ball Shop (right of the kick zone)"),
    ("cm3", "-- Belt Up Shrine at the end of the plaza", "-- Belt Up Shrine at the very back of the start area, on the centre axis"),
])


def row(name, x, d, nx, nd, extra=None):
    old = '{ "%s", %s, %s, ' % (name, x, d)
    new = '{ "%s", %s, %s, ' % (name, nx, nd)
    return ("%s %s %s" % (name, x, d), old, new)


rows = [
    row("Dojo", "-46", "-30", "-84", "4"), row("Shop", "44", "-30", "82", "4"), row("BeltShrine", "0", "-77", "0", "-160"),
    row("FlagPillar", "-58", "3", "-58", "30"), row("FlagPillar", "58", "3", "58", "30"),
    row("VillageGate", "-64.6", "-35", "-118", "-15"), row("VillageGate", "64.6", "-35", "118", "-15"),
    row("House1", "-35", "-85", "-35", "-176"), row("House0", "35", "-85", "35", "-176"), row("House2", "-58", "-84", "-58", "-175"), row("House2", "58", "-84", "58", "-175"),
    row("House0", "-78", "-106", "-78", "-198"), row("House2", "-52", "-108", "-52", "-200"), row("House1", "-26", "-107", "-26", "-199"),
    row("House1", "26", "-107", "26", "-199"), row("House0", "52", "-108", "52", "-200"), row("House2", "78", "-106", "78", "-198"),
    row("LampPost", "-59", "-54", "-101", "-48"), row("LampPost", "59", "-54", "101", "-48"),
    row("LampPost", "-24", "-68", "-20", "-140"), row("LampPost", "24", "-68", "20", "-140"),
    row("StoneLantern", "-9", "-56", "-17", "-138"), row("StoneLantern", "9", "-56", "17", "-138"), row("StoneLantern", "-9", "-47", "-17", "-130"), row("StoneLantern", "9", "-47", "17", "-130"),
    row("StoneLantern", "-30.5", "-45", "-68.5", "-11"), row("StoneLantern", "-30.5", "-15", "-68.5", "19"),
    row("BigDrum", "-15", "-15", "-46", "-15"), row("BigDrum", "15", "-15", "46", "-15"),
    row("TrainingDummy", "-29.5", "-40", "-67.5", "-6"), row("TrainingDummy", "-27", "-42.5", "-65", "-8.5"), row("TrainingDummy", "-29.5", "-19", "-67.5", "15"), row("TrainingDummy", "-27", "-16.5", "-65", "17.5"),
    row("WeaponRack", "-31", "-36", "-69", "-2"), row("WeaponRack", "-31", "-13", "-69", "21"),
    row("PineTree", "-92", "-118", "-92", "-222"), row("RoundTree", "-65", "-119", "-65", "-223"), row("PineTree", "-39", "-119", "-39", "-223"), row("BlossomTree", "-13", "-118", "-13", "-222"),
    row("BlossomTree", "13", "-118", "13", "-222"), row("PineTree", "39", "-119", "39", "-223"), row("RoundTree", "65", "-119", "65", "-223"), row("PineTree", "92", "-118", "92", "-222"),
    row("BlossomTree", "-57", "-67", "-110", "-67"), row("BlossomTree", "57", "-67", "110", "-67"),
    row("BambooClump", "-65", "-60", "-112", "-100"), row("BambooClump", "65", "-60", "112", "-100"), row("BambooClump", "-65.5", "-11", "-112", "-30"), row("BambooClump", "65.5", "-11", "112", "-30"),
    row("RoundTree", "-112", "-104", "-128", "-110"), row("RoundTree", "112", "-104", "128", "-110"),
    row("Rock", "-52", "-71.5", "-108", "-80"), row("Rock", "52", "-71.5", "108", "-80"), row("Rock", "-44", "-96", "-44", "-150"), row("Rock", "44", "-96", "44", "-150"),
    row("Rock", "-66", "-95", "-66", "-152"), row("Rock", "66", "-95", "66", "-152"), row("Rock", "-13", "-99", "-30", "-184"), row("Rock", "13", "-99", "30", "-184"),
]
patch(r"src\shared\MapV2.lua", rows + [
    ("ids", "\tKickZone = \"119676925458498\",", "\tKickZone = \"119676925458498\","),
    ("pack", "-- Roblox material per mesh group (BuildPlace.lua uses this table when building the templates)",
     "-- batch AC3: ONE asset holding several pieces (meshes named KK2_<piece>__<group>): the paved walkways of the start area and the sell kiosk.\n"
     "-- The template builder splits it by mesh name; these pieces (and KickZone) take their pivot from the centre of the base of their bounding box.\n"
     "MapV2.Packs = { StartArea = \"93859750550426\" }\n"
     "MapV2.BoxPivot = { KickZone = true, StartPlaza = true, SellKiosk = true }\n\n"
     "-- Roblox material per mesh group (BuildPlace.lua uses this table when building the templates)"),
    ("plaza", "\t-- KICK ZONE: tiled strip 100 x 10",
     "\t-- START AREA paving (batch AC3): one thin mesh in lane coordinates; its bounding box runs d = -146 .. 24, so its pivot sits at d = -61\n"
     "\t{ \"StartPlaza\", 0, -61, 0, 1, 0.02 },\n"
     "\t-- KICK ZONE: tiled strip 100 x 10"),
    ("c1", "-- three main buildings: doors face the middle of the plaza, front edge a few studs from the interaction spot",
     "-- three main buildings (batch AC3): Dojo and Shop stand left and right of the kick zone, doors facing the lane; the Shrine closes the start area at the back"),
    ("c2", "-- front edge at x = -32.2; the Coach stands at (-30.5; -24.5), the UPGRADE pad at (-24; -30)", "-- front edge at x = -70.2; the Coach stands at (-68.5; 9.5), the UPGRADE pad at (-62; 4)"),
    ("c3", "-- front edge at x = 33.2; three display stands at x = 30.5", "-- front edge at x = 71.2; three display stands at x = 68.5"),
    ("c4", "-- steps reach d = -56.4; the Belt Up spot at (0; -53)", "-- steps reach d = -139.4; the Belt Up spot at (0; -136)"),
    ("c5", "-- two village gates on the path from the plaza to the pitch area (the gap between x = 60 and x = 69)", "-- two village gates at the side entrances of the start area"),
])

patch(r"src\client\Stands.lua", [("from", "local STANDS_FROM = 100 -- the stands connect right after the pitch area (segment d 80..120)",
                                  "local STANDS_FROM = 60 -- batch AC3: the pitches moved behind the kick zone, so the stands start right after the Dojo and the Shop (segment d 40..80)")])

patch(r"src\client\GameUI.lua", [
    ("sig", "function GameUI.banner(text: string, color: Color3?, seconds: number?)\n\tbannerLabel.Text = text\n",
     "-- y: vertical position on the screen (0..1), default 0.3\nfunction GameUI.banner(text: string, color: Color3?, seconds: number?, y: number?)\n\tbannerLabel.Text = text\n\tbannerLabel.Position = UDim2.fromScale(0.5, y or 0.3)\n"),
])
patch(r"src\client\KKEClient.client.lua", [
    ("zone", "Color3.fromHex(club.colors[2]):Lerp(Color3.new(1, 1, 1), 0.35), 1.8)", "Color3.fromHex(club.colors[2]):Lerp(Color3.new(1, 1, 1), 0.35), 1.8, 0.42) -- below the \"Marks passed\" box"),
])

# ---------------------------------------------------------------- BuildPlace: packs + bounding-box pivots
patch(r"tools\BuildPlace.lua", [
    ("pivot", "\t\tm.Name = \"KK2_\" .. name\n\t\tm:PivotTo(CFrame.new())\n",
     "\t\tm.Name = \"KK2_\" .. name\n"
     "\t\tif MapV2.BoxPivot[name] then\n"
     "\t\t\tlocal cf, size = (m :: Model):GetBoundingBox()\n"
     "\t\t\t(m :: Model).WorldPivot = CFrame.new(cf.Position.X, cf.Position.Y - size.Y / 2, cf.Position.Z)\n"
     "\t\tend\n"
     "\t\tm:PivotTo(CFrame.new())\n"),
    ("packs", "\tlocal old = RS:FindFirstChild(\"KK_MapV2\")\n",
     "\t-- packs: one asset holding several pieces, split by mesh name \"KK2_<piece>__<group>\"\n"
     "\tfor _, id in pairs(MapV2.Packs) do\n"
     "\t\tlocal pack = load(tonumber(id) :: number)\n"
     "\t\tlocal pieces: { [string]: Model } = {}\n"
     "\t\tfor _, p in ipairs(pack:GetDescendants()) do\n"
     "\t\t\tif p:IsA(\"MeshPart\") then\n"
     "\t\t\t\tlocal piece, group = p.Name:match(\"^KK2_(%w+)__(%w+)$\")\n"
     "\t\t\t\tif piece then\n"
     "\t\t\t\t\tlocal c = p:Clone()\n"
     "\t\t\t\t\tc.Anchored = true\n"
     "\t\t\t\t\tc.CanCollide, c.CanQuery, c.CanTouch = false, false, false\n"
     "\t\t\t\t\tc.Color = Color3.new(1, 1, 1)\n"
     "\t\t\t\t\tc.TextureID = \"\"\n"
     "\t\t\t\t\tc.CastShadow = piece ~= \"StartPlaza\"\n"
     "\t\t\t\t\tc.Material = (Enum.Material :: any)[MapV2.Material[group] or \"SmoothPlastic\"]\n"
     "\t\t\t\t\tc:SetAttribute(\"Group\", group)\n"
     "\t\t\t\t\tlocal model = pieces[piece]\n"
     "\t\t\t\t\tif not model then\n"
     "\t\t\t\t\t\tmodel = Instance.new(\"Model\")\n"
     "\t\t\t\t\t\tmodel.Name = \"KK2_\" .. piece\n"
     "\t\t\t\t\t\tmodel:SetAttribute(\"AssetId\", id)\n"
     "\t\t\t\t\t\tpieces[piece] = model\n"
     "\t\t\t\t\tend\n"
     "\t\t\t\t\tc.Parent = model\n"
     "\t\t\t\tend\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\t\tfor _, model in pairs(pieces) do\n"
     "\t\t\tlocal cf, size = model:GetBoundingBox()\n"
     "\t\t\tmodel.WorldPivot = CFrame.new(cf.Position.X, cf.Position.Y - size.Y / 2, cf.Position.Z)\n"
     "\t\t\tmodel:PivotTo(CFrame.new())\n"
     "\t\t\tmodel.Parent = folder\n"
     "\t\tend\n"
     "\t\tpack:Destroy()\n"
     "\tend\n"
     "\tlocal old = RS:FindFirstChild(\"KK_MapV2\")\n"),
])
print("patched")
