# One-off patch for batch AC4 (raised earth banks beside the lane; the lane itself keeps its height). Prints NOT FOUND for any miss.
import io, os, sys

ROOT = r"F:\KungfuKick"
BANK_ID = sys.argv[1]


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


patch(r"src\shared\MapV2.lua", [
    ("packs", "MapV2.Packs = { StartArea = \"93859750550426\" }\nMapV2.BoxPivot = { KickZone = true, StartPlaza = true, SellKiosk = true }",
     "-- batch AC4: LaneBank = the raised earth banks beside the lane (one repeatable 40-stud segment holding both banks + the start ramp)\n"
     "MapV2.Packs = { StartArea = \"93859750550426\", LaneBank = \"%s\" }\n"
     "MapV2.BoxPivot = { KickZone = true, StartPlaza = true, SellKiosk = true, LaneBank = true, LaneBankEnd = true }\n"
     "MapV2.BankHeight = 7 -- the banks rise 7 studs; stands, flags and club zone props stand on top (the lane keeps its height)\n"
     "MapV2.BankFrom = 40 -- the banks start here (after the Dojo and the Shop); the ramp LaneBankEnd covers d = 30 .. 40" % BANK_ID),
    ("ramp", "\t-- KICK ZONE: tiled strip 100 x 10", "\t-- start ramp of the lane banks (both sides in one mesh), d = 30 .. 40\n\t{ \"LaneBankEnd\", 0, 35, 0, 1, 0 },\n\t-- KICK ZONE: tiled strip 100 x 10"),
    ("flag1", "{ \"FlagPillar\", -58, 30, ", "{ \"FlagPillar\", -56, 25, "),
    ("flag2", "{ \"FlagPillar\", 58, 30, ", "{ \"FlagPillar\", 56, 25, "),
])
patch(r"src\server\MapBuilder.lua", [
    ("trees", "\t\tfor _, side in ipairs({ 1, -1 }) do\n\t\t\tfor _, d in ipairs({ 94, 112 }) do\n\t\t\t\tMapKit.place(\"Tree\", MapKit.at(side * 126, d), map)\n\t\t\tend\n\t\tend\n",
     "\t\t-- (batch AC4: the version 1 trees beside the lane are gone; the lane banks and the club zone scenery stand there now)\n"),
])
patch(r"src\client\Stands.lua", [
    ("req", "local ZoneScenery = require(script.Parent.ZoneScenery)\n", "local ZoneScenery = require(script.Parent.ZoneScenery)\nlocal MapV2 = require(KKE:WaitForChild(\"MapV2\"))\n"),
    ("const", "local ROWS = { 0, 2, 4 } -- tiers that have spectators",
     "local BANK = MapV2.BankHeight -- stands and spectators stand on the raised earth banks beside the lane (batch AC4)\nlocal ROWS = { 0, 2, 4 } -- tiers that have spectators"),
    ("type", "type Slot = { id: number, index: number, shown: boolean, z: number, tile: BasePart, stands: { BasePart }, rows: { Row } }",
     "type Slot = { id: number, index: number, shown: boolean, z: number, tile: BasePart, bank: Model?, stands: { BasePart }, rows: { Row } }"),
    ("new", "local slot: Slot = { id = i, index = -9999, shown = false, z = 0, tile = MapKit.place(\"GrassLane\", HIDE, parent), stands = {}, rows = {} }",
     "local slot: Slot = { id = i, index = -9999, shown = false, z = 0, tile = MapKit.place(\"GrassLane\", HIDE, parent), bank = nil, stands = {}, rows = {} }\n"
     "\tlocal kit = ReplicatedStorage:FindFirstChild(\"KK_MapV2\")\n"
     "\tlocal bankTpl = kit and kit:FindFirstChild(\"KK2_LaneBank\") -- one 40-stud segment holding both banks (Blender mesh)\n"
     "\tif bankTpl and bankTpl:IsA(\"Model\") then\n"
     "\t\tlocal bank = bankTpl:Clone()\n"
     "\t\tbank:PivotTo(HIDE)\n"
     "\t\tbank.Parent = parent\n"
     "\t\tslot.bank = bank\n"
     "\tend"),
    ("hide", "\tif not slot.shown then\n\t\tslot.tile.CFrame = HIDE\n", "\tif not slot.shown then\n\t\tslot.tile.CFrame = HIDE\n\t\tif slot.bank then\n\t\t\tslot.bank:PivotTo(HIDE)\n\t\tend\n"),
    ("show", "\tlocal r = 0\n\tfor s, side in ipairs({ 1, -1 }) do\n",
     "\tif slot.bank then -- the banks carry the light ground tone of the club zone on their grass\n"
     "\t\tslot.bank:PivotTo(MapKit.at(0, z))\n"
     "\t\tlocal tone = ZoneScenery.groundTint(real, Lane.world)\n"
     "\t\tfor _, p in ipairs(slot.bank:GetChildren()) do\n"
     "\t\t\tif p:IsA(\"BasePart\") and p:GetAttribute(\"Group\") == \"leaf\" then\n"
     "\t\t\t\tp.Color = tone\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\tend\n"
     "\tlocal r = 0\n\tfor s, side in ipairs({ 1, -1 }) do\n"),
    ("stand", "MapKit.move(slot.stands[s], \"Stand\", MapKit.at(side * 64, z, rot))", "MapKit.move(slot.stands[s], \"Stand\", MapKit.at(side * 64, z, rot, BANK))"),
    ("rows", "row.origin = MapKit.at(side * (64 + 1.2 + tier * 2.4), z, rot, 1.93 + tier * 1.8)", "row.origin = MapKit.at(side * (64 + 1.2 + tier * 2.4), z, rot, BANK + 1.93 + tier * 1.8)"),
    ("from", "local STANDS_FROM = 60 --", "local STANDS_FROM = MapV2.BankFrom + SEG / 2 -- = 60;"),
])
patch(r"src\client\ZoneScenery.lua", [
    ("req", "local ZoneData = require(KKE.ZoneData)\n", "local ZoneData = require(KKE.ZoneData)\nlocal MapV2 = require(KKE.MapV2)\n"),
    ("const", "local EDGE_X = 62.5 -- flags and lamps stand between the lane edge and the stands",
     "local BANK = MapV2.BankHeight -- everything except the gates stands on the raised banks beside the lane (batch AC4)\nlocal EDGE_X = 62.5 -- flags and lamps stand on the crest of the bank, in front of the stands"),
    ("flag", "put(\"ZoneFlag\", MapKit.at(side * EDGE_X, z + 20, if side == 1 then 0 else 180), 1, true)", "put(\"ZoneFlag\", MapKit.at(side * EDGE_X, z + 20, if side == 1 then 0 else 180, BANK), 1, true)"),
    ("lamp", "put(\"ZoneLamp\", MapKit.at(side * EDGE_X, z - 20, 0), 1, true)", "put(\"ZoneLamp\", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 1, true)"),
    ("prop", "put(pick, MapKit.at(x, z + (hash(seg, side * 3) - 0.5) * 14, rot), 0.9 + hash(seg, side * 5) * 0.4, false)", "put(pick, MapKit.at(x, z + (hash(seg, side * 3) - 0.5) * 14, rot, BANK), 0.9 + hash(seg, side * 5) * 0.4, false)"),
])
patch(r"src\client\KKEClient.client.lua", [
    ("side", "Sideline.init()\n", "-- batch AC4: the rope-fence onlookers by the lane edge (client/Sideline) are no longer built: the Dojo, the Shop and the lane banks stand there now\n"),
])
print("patched")
