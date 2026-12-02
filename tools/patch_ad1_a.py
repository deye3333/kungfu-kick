# Batch AD1, part A: shared config and server. Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def patch(rel, pairs):
    p = os.path.join(ROOT, rel)
    with io.open(p, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new, 1)
    with io.open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


# ---------------------------------------------------------------- Balance: small kick pad with five spots
patch(r"src\shared\Balance.lua", [
    ("zone", "Balance.KickZone = { X = 0, HalfWidth = 50, Back = -10, Front = 0, Slack = 3, Margin = 1.5 }\n",
     "-- batch AD1: the strip shrank to a pad of 34 x 6 with FIVE KICK SPOTS (rings of SpotRadius, 7 studs apart). A player must stand in a ring to\n"
     "-- take that spot (server/KickSpots keeps who holds which); walking across the pad does nothing. ExitBack: where LEAVE puts the player, behind the spot.\n"
     "Balance.KickZone = { X = 0, HalfWidth = 17, Back = -6, Front = 0, Slack = 3, Margin = 1.5,\n"
     "\tSpots = { -14, -7, 0, 7, 14 }, SpotZ = -3, SpotRadius = 2, SpotSlack = 2.5, ExitBack = 5.5 }\n"
     "function Balance.kickSpot(index: number): Vector3?\n"
     "\tlocal x = Balance.KickZone.Spots[index]\n"
     "\treturn if x then Vector3.new(Balance.KickZone.X + x, 0, Balance.KickZone.SpotZ) else nil\n"
     "end\n"),
])
# ---------------------------------------------------------------- TrainingTiers: disc farther back, hold-to-buy reach
patch(r"src\shared\TrainingTiers.lua", [
    ("pad", "\tPadBack = 3.8, -- upgrade disc centre behind the player's back (towards the kick zone), right in front of the ring\n",
     "\tPadBack = 6.6, -- upgrade disc centre behind the player's back (towards the kick zone); batch AD1: 2.7 studs of clear ground between ring and disc (was 3.8)\n"
     "\tPadReach = 4, -- batch AD1: hold F within this distance of the disc centre to buy the next tier (the server allows PadReach + 1.5)\n"
     "\tPadHold = 0.6, -- seconds F must be held\n"),
])
# ---------------------------------------------------------------- MapKit: shop spot moved with the Equipment shop
patch(r"src\shared\MapKit.lua", [
    ("shop", "shop = Vector3.new(56, 0, -4)", "shop = Vector3.new(80, 0, -4)"),
    ("name", "shop = \"Boots & Ball Shop\"", "shop = \"Equipment\""),
])
# ---------------------------------------------------------------- MapV2: pad, shop, decor switch, fewer lamps and trees
patch(r"src\shared\MapV2.lua", [
    ("id", "\tKickZone = \"96964716177835\", -- tiled strip across the start of the lane, style v1 colours (blender\\build_kick_zone.py)\n",
     "\tKickZone = \"94747470949592\", -- batch AD1: small pad 34 x 6 with five chalk rings (blender\\build_kick_zone.py); the 100 x 10 strip was 96964716177835\n"),
    ("shop", "\t{ \"Shop\", 74, -4, 90, 0.55, PLAZA }, -- right flank of the kick zone, front towards the lane; three display stands at x = 61, the Shop spot at (56; -4)\n",
     "\t-- batch AD1: the Equipment shop stands deep in the sand yard, 1.7 times bigger (0.55 -> 0.94); display stands at x = 86, the shop spot at (80; -4);\n"
     "\t-- a big 3D sign EQUIPMENT (pack Extra) spans the stands in front of it, facing the kick pad\n"
     "\t{ \"Shop\", 104, -4, 90, 0.94, PLAZA },\n"
     "\t{ \"EquipSign\", 89.5, -4, 90, 1.3, PLAZA },\n"),
    ("zone", "\t{ \"KickZone\", 0, -5, 0, 1, PLAZA + 0.05 },\n", "\t{ \"KickZone\", 0, -3, 0, 1, PLAZA + 0.05 },\n"),
    ("lamps", "\t{ \"LampPost\", -66, -9, 90, 1, PLAZA }, { \"LampPost\", 66, 9, 90, 1, PLAZA }, { \"LampPost\", -54, 10, 0, 1, PLAZA }, { \"LampPost\", 54, 10, 0, 1, PLAZA },\n"
              "\t{ \"LampPost\", -130, -46, 90, 1, 0 }, { \"LampPost\", 130, -46, 90, 1, 0 },\n"
              "\t{ \"StoneLantern\", -72, 0, 0, 1, PLAZA }, { \"StoneLantern\", -72, 16, 0, 1, PLAZA }, { \"StoneLantern\", 66, -13, 0, 1, PLAZA }, { \"StoneLantern\", 66, 4, 0, 1, PLAZA },\n",
     "\t-- batch AD1: half of the lamps, lanterns, trees and rocks were taken out (performance)\n"
     "\t{ \"LampPost\", -66, -9, 90, 1, PLAZA }, { \"LampPost\", 66, 14, 90, 1, PLAZA }, { \"LampPost\", -130, -46, 90, 1, 0 },\n"
     "\t{ \"StoneLantern\", -72, 16, 0, 1, PLAZA }, { \"StoneLantern\", 70, -18, 0, 1, PLAZA },\n"),
    ("trees", "\t{ \"PineTree\", -92, -104, 20, 1.1, 0 }, { \"RoundTree\", -60, -106, 75, 0.95, 0 }, { \"BlossomTree\", -28, -104, 210, 1.15, 0 },\n"
              "\t{ \"BlossomTree\", 28, -104, 35, 1.05, 0 }, { \"RoundTree\", 60, -106, 250, 1.2, 0 }, { \"PineTree\", 92, -104, 95, 1.0, 0 },\n"
              "\t{ \"BlossomTree\", -134, -94, 30, 0.85, 0 }, { \"BlossomTree\", 134, -94, 200, 0.9, 0 },\n"
              "\t{ \"BambooClump\", -138, -4, 120, 0.9, 0 }, { \"BambooClump\", 138, -4, 300, 0.9, 0 }, { \"BambooClump\", -122, -112, 10, 1.0, 0 }, { \"BambooClump\", 122, -112, 190, 1.0, 0 },\n"
              "\t{ \"RoundTree\", -144, -34, 60, 1.1, 0 }, { \"RoundTree\", 144, -34, 160, 1.0, 0 }, { \"PineTree\", -142, -118, 220, 1.2, 0 }, { \"PineTree\", 142, -118, 15, 1.1, 0 },\n"
              "\t{ \"Rock\", -44, -96, 130, 1.2, 0 }, { \"Rock\", 44, -96, 290, 1.1, 0 }, { \"Rock\", -110, -98, 40, 1.0, 0 }, { \"Rock\", 110, -98, 220, 0.9, 0 },\n"
              "\t{ \"Rock\", -76, -100, 10, 0.85, 0 }, { \"Rock\", 76, -100, 170, 1.0, 0 },\n",
     "\t{ \"PineTree\", -92, -104, 20, 1.1, 0 }, { \"BlossomTree\", -28, -104, 210, 1.15, 0 },\n"
     "\t{ \"RoundTree\", 60, -106, 250, 1.2, 0 }, { \"PineTree\", 92, -104, 95, 1.0, 0 },\n"
     "\t{ \"BlossomTree\", 134, -94, 200, 0.9, 0 },\n"
     "\t{ \"BambooClump\", -138, -4, 120, 0.9, 0 }, { \"BambooClump\", 122, -112, 190, 1.0, 0 },\n"
     "\t{ \"RoundTree\", -144, -34, 60, 1.1, 0 }, { \"PineTree\", 142, -118, 15, 1.1, 0 },\n"
     "\t{ \"Rock\", -44, -96, 130, 1.2, 0 }, { \"Rock\", 110, -98, 220, 0.9, 0 }, { \"Rock\", 76, -100, 170, 1.0, 0 },\n"),
    ("collide", "\tKickZone = { { 0, 0.1, 0, 100, 0.2, 10 } },\n", "\tKickZone = { { 0, 0.1, 0, 34, 0.2, 6 } },\n\tEquipSign = { { -9.2, 5, 0, 1.4, 10, 1.4 }, { 9.2, 5, 0, 1.4, 10, 1.4 } },\n"),
    ("pivot", "MapV2.BoxPivot = { KickZone = true,", "MapV2.BoxPivot = { EquipSign = true, KickZone = true,"),
    ("packs", "Town = \"138763819622455\", StartKit = \"132520742419806\" }",
     "Town = \"138763819622455\", StartKit = \"132520742419806\", Extra = \"75099776560951\" } -- Extra (batch AD1): EquipSign, built with kk3_kit"),
    ("style3", "MapV2.Style3 = { Town = true, StartKit = true }", "MapV2.Style3 = { Town = true, StartKit = true, Extra = true }"),
    ("bank", "LaneBank = \"78316176303944\"", "LaneBank = \"112917253606378\""),
    ("skip", "\t\tlocal tpl = templates:FindFirstChild(\"KK2_\" .. name)\n\t\tif not tpl or not tpl:IsA(\"Model\") then\n\t\t\tcontinue\n\t\tend\n",
     "\t\tif (MapV2.Decor[name] and not Features.DecorHouses) or (name == \"BeltShrine\" and not Features.Rebirth) then\n\t\t\tcontinue -- parked by a feature switch (shared/Features)\n\t\tend\n"
     "\t\tlocal tpl = templates:FindFirstChild(\"KK2_\" .. name)\n\t\tif not tpl or not tpl:IsA(\"Model\") then\n\t\t\tcontinue\n\t\tend\n"),
    ("decor", "MapV2.LightMax = 12", "-- decoration buildings and props removed while Features.DecorHouses is false (batch AD1)\n"
     "MapV2.Decor = { House0 = true, House1 = true, House2 = true, VillageGate = true, BigDrum = true, TrainingDummy = true, WeaponRack = true }\n"
     "MapV2.LightMax = 12"),
])
p = os.path.join(ROOT, r"src\shared\MapV2.lua")
with io.open(p, encoding="utf-8", newline="") as fh:
    t = fh.read()
if "local Features" not in t:
    a = t.find("local MapV2 = {}")
    if a < 0:
        print("NOT FOUND MapV2 header")
    else:
        t = t[:a] + "local Features = require(script.Parent.Features)\n" + t[a:]
        with io.open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(t)

# ---------------------------------------------------------------- server
patch(r"src\server\Training.lua", [
    ("onpad", "\treturn pos ~= nil and distanceTo(player, pos.X, pos.Z) <= s.PadRadius + s.Slack\n",
     "\treturn pos ~= nil and distanceTo(player, pos.X, pos.Z) <= s.PadReach + 1.5 -- batch AD1: hold F on or near the disc\n"),
    ("msg", "return false, \"Stand on the upgrade pad of your own pitch.\"", "return false, \"Stand on or next to the upgrade pad of your own pitch.\""),
    ("export", "function Training.remove(player: Player)\n", "Training.act = act -- for the dev self test\n\nfunction Training.remove(player: Player)\n"),
])
patch(r"src\server\Team.lua", [
    ("swap", "\telseif action == \"remove\" then\n",
     "\telseif action == \"swap\" then -- batch AD1 (BAG, pitch full): benched player a takes slot b, the player who was there goes to the bench\n"
     "\t\tif not isInt(a, 1, 2 ^ 31) or not isInt(b, 1, TeamConfig.SlotCount) then\n\t\t\treturn false, \"Invalid.\"\n\t\tend\n"
     "\t\tif not team.cards[a] then\n\t\t\treturn false, \"Player not found.\"\n\t\tend\n"
     "\t\tif slotOf(team, a) then\n\t\t\treturn false, \"That player is already on the pitch.\"\n\t\tend\n"
     "\t\tif b > team.unlocked or not team.slots[b] then\n\t\t\treturn false, \"Pick an equipped player to swap out.\"\n\t\tend\n"
     "\t\tteam.slots[b] = a\n\t\treturn true, \"\"\n"
     "\telseif action == \"remove\" then\n"),
    ("export", "function Team.add(player: Player)\n", "Team.handle = handle -- for the dev self test\n\nfunction Team.add(player: Player)\n"),
])
patch(r"src\server\Rebirth.lua", [
    ("flag", "\tlocal now = os.clock()\n\tif now - (lastAction[player] or 0) < 1 then\n\t\treturn false, \"Too fast.\"\n\tend\n\tlastAction[player] = now\n\tif p.belt >= #Econ.Belts - 1 then",
     "\tif not Features.Rebirth then -- batch AD1: Belt Up is parked (shared/Features); data and code stay\n\t\treturn false, \"Belt Up is switched off for now.\"\n\tend\n"
     "\tlocal now = os.clock()\n\tif now - (lastAction[player] or 0) < 1 then\n\t\treturn false, \"Too fast.\"\n\tend\n\tlastAction[player] = now\n\tif p.belt >= #Econ.Belts - 1 then"),
    ("init", "function Rebirth.init(remotes: Instance, onChange: (Player) -> ())\n", "Rebirth.tryAscend = nil :: any -- set below, for the dev self test\n\nfunction Rebirth.init(remotes: Instance, onChange: (Player) -> ())\n\tRebirth.tryAscend = ascend\n"),
])
p = os.path.join(ROOT, r"src\server\Rebirth.lua")
with io.open(p, encoding="utf-8", newline="") as fh:
    t = fh.read()
if "local Features" not in t:
    a = t.find("local Rebirth = {}")
    if a < 0:
        print("NOT FOUND Rebirth header")
    else:
        t = t[:a] + "local Features = require(game:GetService(\"ReplicatedStorage\"):WaitForChild(\"KKE\"):WaitForChild(\"Features\"))\n" + t[a:]
        with io.open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(t)

patch(r"src\server\KKEServer.server.lua", [
    ("req", "local Rebirth = require(script.Rebirth)\n", "local Rebirth = require(script.Rebirth)\nlocal KickSpots = require(script.KickSpots)\nlocal Features = require(KKE.Features)\n"),
    ("init", "Rebirth.init(remotes, function(player: Player)\n\tTeam.refresh(player)\nend)\n",
     "Rebirth.init(remotes, function(player: Player)\n\tTeam.refresh(player)\nend)\n"
     "KickSpots.init(remotes, function(player: Player): boolean -- batch AD1: kick spots; busy = that player's kick is being played\n"
     "\tlocal p = Profile.get(player)\n\treturn p ~= nil and p.busy == true\nend)\n"),
    ("tag", "\tlocal old = head:FindFirstChild(\"KKEBelt\")\n\tif old then\n\t\told:Destroy()\n\tend\n",
     "\tlocal old = head:FindFirstChild(\"KKEBelt\")\n\tif old then\n\t\told:Destroy()\n\tend\n\tif not Features.Rebirth then\n\t\treturn -- batch AD1: no belt tag while Belt Up is parked\n\tend\n"),
    ("zone", "\tlocal char = player.Character\n\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n\tif not root or not root:IsA(\"BasePart\") or not Balance.inKickZone(root.Position.X, root.Position.Z, Balance.KickZone.Slack) then\n\t\treturn nil\n\tend\n",
     "\t-- batch AD1: the player must HOLD one of the kick spots (server/KickSpots: entered through a checked request, kept in place by the server)\n"
     "\tif not KickSpots.of(player) then\n\t\treturn nil\n\tend\n"),
])

# ---------------------------------------------------------------- MapBuilder: Equipment shop
patch(r"src\server\MapBuilder.lua", [
    ("shop", "\tlocal shop = if v2 then MapKit.at(74, -4, 90, 0.1) else MapKit.at(40, -30, 90, 0.04)\n", "\tlocal shop = if v2 then MapKit.at(89.5, -4, 90, 0.1) else MapKit.at(40, -30, 90, 0.04)\n"),
    ("sign", "\tMapKit.sign(shop, if v2 then CFrame.new(0, 8.4 * 0.55, -8.4 * 0.55) else CFrame.new(0, 8.2, -8.6), if v2 then Vector2.new(6.3, 1.1) else Vector2.new(11.4, 2.0), Enum.NormalId.Front, \"BOOTS & BALL SHOP\", map, if v2 then Color3.fromHex(\"FFC531\") else Color3.fromHex(\"1B2440\"))\n",
     "\t-- batch AD1: the text EQUIPMENT on the big 3D sign (MapV2 piece EquipSign at the same origin, scale 1.3): cream letters with an ink outline on dark wood\n"
     "\tlocal shopSign = MapKit.sign(shop, if v2 then CFrame.new(0, 7.0 * 1.3, -0.8 * 1.3) else CFrame.new(0, 8.2, -8.6), if v2 then Vector2.new(18.2 * 1.3, 3.6 * 1.3) else Vector2.new(11.4, 2.0), Enum.NormalId.Front, \"EQUIPMENT\", map, Color3.fromHex(\"FFF8EA\"))\n"
     "\tshopSign.Font = Enum.Font.LuckiestGuy\n\tshopSign.TextStrokeColor3 = Color3.fromHex(\"14112B\")\n\tshopSign.TextStrokeTransparency = 0\n"),
    ("ped", "\t\tlocal at = MapKit.at(61, -8.5 + (i - 1) * 4.5, 0, 0.14)\n", "\t\tlocal at = MapKit.at(86, -12 + (i - 1) * 8, 0, 0.14) -- batch AD1: spread out in front of the bigger shop\n"),
    ("tag", "\t\tlocal tag = ItemKit.place(\"Shop_Tag\", MapKit.at(61, -8.5 + (i - 1) * 4.5 + 2.1, 90, 1.6), map)\n", "\t\tlocal tag = ItemKit.place(\"Shop_Tag\", MapKit.at(86, -12 + (i - 1) * 8 + 2.4, 90, 1.6), map)\n"),
    ("shrine", "\tMapKit.sign(gate, CFrame.new(0, if v2 then 12 * 0.55 else 8.6, if v2 then -14.3 * 0.55 else -0.55), if v2 then Vector2.new(7.2, 0.6) else Vector2.new(13, 0.9), Enum.NormalId.Front, \"BELT UP SHRINE\", map)\n",
     "\tif Features.Rebirth then -- batch AD1: no shrine sign while Belt Up is parked\n"
     "\t\tMapKit.sign(gate, CFrame.new(0, if v2 then 12 * 0.55 else 8.6, if v2 then -14.3 * 0.55 else -0.55), if v2 then Vector2.new(7.2, 0.6) else Vector2.new(13, 0.9), Enum.NormalId.Front, \"BELT UP SHRINE\", map)\n\tend\n"),
    ("req", "local MapV2 = require(KKE.MapV2)\n", "local MapV2 = require(KKE.MapV2)\nlocal Features = require(KKE.Features)\n"),
    ("tiles", "\tfor d = -120, 100, 40 do\n", "\tfor d = -120, 20, 40 do -- batch AD1: the lane floor from d = 40 on is the long LaneFloor piece drawn by client/Stands (no gaps)\n"),
])
print("patched A")
