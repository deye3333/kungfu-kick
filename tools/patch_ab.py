# One-off patch for batch AB (Kick Zone replaces the Kick Spot disc). Exact-string replacements; prints NOT FOUND for any miss.
import io, os, re

SRC = r"F:\KungfuKick\src"


def patch(rel, pairs):
    path = os.path.join(SRC, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def cut(rel, tag, start, end, new):
    """replace everything from `start` up to (not including) `end`"""
    path = os.path.join(SRC, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text[:a] + new + text[b:])


patch(r"shared\Balance.lua", [("zone",
    "-- KICK SPOT: the white dashed ring at the start of the lane (drawn by server/MapBuilder). The player must stand on it to kick (the server checks Radius + Slack).\nBalance.KickSpot = { X = 0, D = -2, Radius = 7, Slack = 3, PromptRange = 30 }",
    "-- KICK ZONE (batch AB): a tiled strip across the whole lane width at the start of the lane (Blender slab \"KickZone\", placed by MapV2.Layout).\n"
    "-- Standing anywhere on it puts the player in the kick stance; the kick starts from the player's own spot, kept Margin studs inside the strip\n"
    "-- so the run-up and the ball contact stay on the lane. The server checks the rectangle + Slack. d runs from Back to Front (the white line).\n"
    "Balance.KickZone = { X = 0, HalfWidth = 50, Back = -10, Front = 0, Slack = 3, Margin = 1.5 }\n"
    "function Balance.inKickZone(x: number, z: number, slack: number?): boolean\n"
    "\tlocal zone, s = Balance.KickZone, slack or 0\n"
    "\treturn math.abs(x - zone.X) <= zone.HalfWidth + s and z >= zone.Back - s and z <= zone.Front + s\n"
    "end")])

patch(r"server\KKEServer.server.lua", [("check",
    "\t-- KICK SPOT: the character must be standing on the pad (server check, with a little slack for lag)\n\tlocal char = player.Character\n\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n\tlocal spot = Balance.KickSpot\n\tif not root or not root:IsA(\"BasePart\") or (Vector3.new(root.Position.X - spot.X, 0, root.Position.Z - spot.D)).Magnitude > spot.Radius + spot.Slack then",
    "\t-- KICK ZONE: the character must be standing on the tiled strip (server check on the server's own copy of the position, with a little slack for lag)\n\tlocal char = player.Character\n\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n\tif not root or not root:IsA(\"BasePart\") or not Balance.inKickZone(root.Position.X, root.Position.Z, Balance.KickZone.Slack) then")])

patch(r"server\MapBuilder.lua", [("req", "local MapKit = require(KKE.MapKit)\nlocal Balance = require(KKE.Balance)", "local MapKit = require(KKE.MapKit)")])
cut(r"server\MapBuilder.lua", "ring", "\t-- KICK SPOT marker: a plain white dashed ring", "\t\tring.Parent = map\n\tend\n",
    "\t-- KICK ZONE (batch AB): the tiled strip across the start of the lane is a MapV2 piece (\"KickZone\" in MapV2.Layout); the round KickStage disc is gone.\n")
patch(r"server\MapBuilder.lua", [("tail", "\t-- KICK ZONE (batch AB): the tiled strip across the start of the lane is a MapV2 piece (\"KickZone\" in MapV2.Layout); the round KickStage disc is gone.\n\t\tring.Parent = map\n\tend\n",
                                  "\t-- KICK ZONE (batch AB): the tiled strip across the start of the lane is a MapV2 piece (\"KickZone\" in MapV2.Layout); the round KickStage disc is gone.\n")])

patch(r"shared\MapV2.lua", [
    ("id", "\tHouse0 = \"76209386533688\",", "\tKickZone = \"119676925458498\", -- batch AB: tiled strip across the start of the lane (blender\\build_kick_zone.py)\n\tHouse0 = \"76209386533688\","),
    ("row", "\t-- two flag pillars at the lane edges", "\t-- KICK ZONE: tiled strip 100 x 10 across the start of the lane, white line on the lane side (d = 0); it sits on the plaza, 0.05 proud of it\n\t{ \"KickZone\", 0, -5, 0, 1, PLAZA + 0.05 },\n\t-- two flag pillars at the lane edges"),
    ("lamp", "{ \"LampPost\", -38, -3, 0, 1, PLAZA }, { \"LampPost\", 38, -3, 0, 1, PLAZA }", "{ \"LampPost\", -54, -3, 0, 1, PLAZA }, { \"LampPost\", 54, -3, 0, 1, PLAZA }"),
    ("drum", "{ \"BigDrum\", -15, -11, 160, 1, PLAZA }, { \"BigDrum\", 15, -11, 200, 1, PLAZA }", "{ \"BigDrum\", -15, -15, 160, 1, PLAZA }, { \"BigDrum\", 15, -15, 200, 1, PLAZA }"),
    ("col", "MapV2.Collide = {\n", "MapV2.Collide = {\n\tKickZone = { { 0, 0.1, 0, 100, 0.2, 10 } },\n"),
])

patch(r"client\KKEClient.client.lua", [
    ("on", "-- KICK SPOT: the player must stand on the round pad at the start of the lane to kick (the server checks again)\nlocal function onKickSpot(): boolean\n\tlocal p = rootPos()\n\tlocal spot = Balance.KickSpot\n\treturn Vector3.new(p.X - spot.X, 0, p.Z - spot.D).Magnitude <= spot.Radius\nend",
     "-- KICK ZONE: the player must stand on the tiled strip at the start of the lane to kick (the server checks again)\nlocal function onKickSpot(): boolean\n\tlocal p = rootPos()\n\treturn Balance.inKickZone(p.X, p.Z)\nend"),
    ("msg", "PowerBar.setResult(\"Stand on the Kick Spot to kick\")", "PowerBar.setResult(\"Step onto the kick zone to kick\")"),
    ("z", "kickX, kickZ = math.clamp(pos.X, -halfW + 3, halfW - 3), math.min(pos.Z, 5)",
     "local zone = Balance.KickZone\n\t-- the kick starts from the player's own spot, pulled a little inside the strip so the run-up starts on the tiles and the ball sits just past the white line\n\tkickX, kickZ = math.clamp(pos.X, -halfW + 3, halfW - 3), math.clamp(pos.Z, zone.Back + zone.Margin, zone.Front - zone.Margin)"),
])
cut(r"client\KKEClient.client.lua", "prompt", "-- KICK SPOT watcher:", "\tlocal was: boolean? = nil\n",
    "-- KICK ZONE watcher: the KICK button is only live while standing on the tiled strip (no floating sign: the strip itself is the cue)\ndo\n")
patch(r"client\KKEClient.client.lua", [
    ("stancec", "while standing on the Kick Spot (and no kick is playing)", "while standing on the kick zone (and no kick is playing)"),
    ("loop", "\t\t\tlocal dist = Vector3.new(p.X - spot.X, 0, p.Z - spot.D).Magnitude\n\t\t\tlocal on = dist <= spot.Radius\n\t\t\tbb.Enabled = not on and not busy and dist <= spot.PromptRange\n",
     "\t\t\tlocal on = Balance.inKickZone(p.X, p.Z)\n"),
])

patch(r"client\Tutorial.lua", [
    ("t1", "[1] = \"Stand on the Kick Spot and hold KICK (F key)\",", "[1] = \"Step onto the kick zone and hold KICK (F key)\","),
    ("t7", "Back to the Kick Spot, pass more Marks!", "Back to the kick zone, pass more Marks!"),
    ("c1", "back to the Kick Spot (only when", "back to the kick zone (only when"),
    ("c2", "step 7: back to the kick line; otherwise off", "steps 1 and 7: the middle of the kick zone; otherwise off"),
    ("line", "local line = if step == 7 and phase == \"idle\" and not TeamUI.isOpen(\"shop\") then kickLine() else nil",
     "local zone = Balance.KickZone\n\tlocal line = if (step == 7 or step == 1) and phase == \"idle\" and not TeamUI.isOpen(\"shop\") then Vector3.new(zone.X, 0, (zone.Back + zone.Front) / 2) else nil"),
    ("guide", "elseif line and line:IsA(\"BasePart\") then line.Position else nil)", "else line)"),
])
print("patched")
