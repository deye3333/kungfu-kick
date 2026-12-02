import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    return p, s.replace("\n", nl)


SRC = "F:\\KungfuKick\\src\\"
out = [
    patch(SRC + "shared\\Features.lua", [
        ("Features.MapStyle = \"Brick\"\n",
         "Features.MapStyle = \"Brick\"\n"
         "-- BRICK LANE (batch B2): the kick lane in style v2 (floor, banks, stands, spectators, zone gates, mark pillars, flags, lanterns, clouds).\n"
         "-- Only used while MapStyle is \"Brick\" and the lane templates exist (shared/MapV2.brickLane); false = the Cartoon lane as before.\n"
         "Features.BrickLane = false\n"),
    ]),
    patch(SRC + "shared\\MapV2.lua", [
        ("MapV2.BankHeight = 7 -- the banks rise 7 studs; stands, flags and club zone props stand on top (the lane keeps its height)\n",
         "-- BRICK LANE (batch B2): true while the lane is drawn in style v2: Features.BrickLane, Features.MapStyle == \"Brick\" and the lane templates\n"
         "-- (tools\\BuildBrick.lua) are in ReplicatedStorage.KK_MapV2. Read by server/MapBuilder, server/BrickStart and client/BrickLane.\n"
         "function MapV2.brickLane(): boolean\n"
         "\tif not Features.BrickLane or Features.MapStyle ~= \"Brick\" then\n\t\treturn false\n\tend\n"
         "\tlocal kit = script.Parent.Parent:WaitForChild(\"KK_MapV2\", 10)\n"
         "\treturn kit ~= nil and kit:FindFirstChild(\"KKB_LaneFloor2000\") ~= nil and kit:FindFirstChild(\"KKB_Stand40\") ~= nil and kit:FindFirstChild(\"KKB_MarkPillar\") ~= nil\n"
         "end\n"
         "-- the banks rise 7 studs (Brick lane: 8, a whole row of bricks, as the cliffs of the Brick start area); stands, flags and club zone props\n"
         "-- stand on top (the lane keeps its height)\n"
         "MapV2.BankHeight = if MapV2.brickLane() then 8 else 7\n"),
    ]),
    patch(SRC + "server\\MapBuilder.lua", [
        ("\t\t\tMapKit.place(\"GrassLane\", MapKit.at(0, d, 0, -0.08), map)\n",
         "\t\t\tlocal tile = MapKit.place(\"GrassLane\", MapKit.at(0, d, 0, -0.08), map)\n"
         "\t\t\tif MapV2.brickLane() then -- batch B2: Brick lane: the tile is only the invisible walking surface, the look is the Brick floor (client/Stands)\n"
         "\t\t\t\ttile.Transparency = 1\n\t\t\t\ttile.CastShadow = false\n\t\t\tend\n"),
    ]),
    patch(SRC + "server\\BrickStart.lua", [
        ("local TeamConfig = require(KKE.TeamConfig)\n", "local TeamConfig = require(KKE.TeamConfig)\nlocal MapV2 = require(KKE.MapV2)\n"),
        ("BrickStart.KeepCartoon = { LaneBankEnd = true }\n",
         "-- (batch B2: with the Brick lane the bank ramp is the Brick piece BankEnd, so nothing of MapV2.Layout stays)\n"
         "BrickStart.KeepCartoon = (if MapV2.brickLane() then {} else { LaneBankEnd = true }) :: { [string]: boolean }\n"),
        ("\tRock = { { 0, 1.2, 0, 4, 2.4, 4 } },\n",
         "\tRock = { { 0, 1.2, 0, 4, 2.4, 4 } },\n"
         "\tBankEnd = { { 114, 4, 4, 108, 8, 8 }, { -114, 4, 4, 108, 8, 8 } }, -- the bank steps at the start of the lane (d = 32 .. 40)\n"),
        ("\tfor _, row in ipairs(BrickStart.Layout) do\n\t\tput(row[1], BrickStart.at(row[2], row[3], row[4], row[5]))\n\tend\n",
         "\tfor _, row in ipairs(BrickStart.Layout) do\n\t\tput(row[1], BrickStart.at(row[2], row[3], row[4], row[5]))\n\tend\n"
         "\tif MapV2.brickLane() then -- batch B2: the ground beside the first 32 studs of the lane and the bank steps; the lane itself is drawn by the client\n"
         "\t\tput(\"LaneApron\", BrickStart.at(0, 0))\n\t\tput(\"BankEnd\", BrickStart.at(0, 32))\n\tend\n"),
    ]),
    patch(SRC + "client\\Stands.lua", [
        ("local MapV2 = require(KKE:WaitForChild(\"MapV2\"))\n", "local MapV2 = require(KKE:WaitForChild(\"MapV2\"))\nlocal BrickLane = require(script.Parent.BrickLane)\n"),
        ("local POSES = { \"Spectator_A\", \"Spectator_B\", \"Spectator_C\" }\n",
         "local POSES = { \"Spectator_A\", \"Spectator_B\", \"Spectator_C\" }\n"
         "-- batch B2: Brick lane (client/BrickLane): floor, banks, jagged grass edge, stands, spectator rows and clouds are Brick pieces\n"
         "local BRICK = BrickLane.on()\n"
         "local BRICK_POSES = { \"Crowd_A\", \"Crowd_B\", \"Crowd_C\" }\n"
         "local CLOUD_STEP, CLOUDS = 150, 12 -- sparse brick clouds: one every 150 studs or so, 60 to 160 studs up\n"),
        ("type Row = { parts: { BasePart }, origin: CFrame, phase: number, pose: number }\n",
         "type Row = { parts: { BasePart }, origin: CFrame, phase: number, pose: number, offs: { CFrame }? }\n"),
        ("tile: BasePart, bank: Model?, stands: { BasePart }, rows: { Row } }\n", "tile: BasePart, bank: Model?, stands: { BasePart }, bstands: { Model }, rows: { Row } }\n"),
        ("local HIDE = CFrame.new(0, -900, 0)\n",
         "local HIDE = CFrame.new(0, -900, 0)\n\n"
         "-- fixed pseudo-random number in [0, 1) from two integers\n"
         "local function hash(a: number, b: number): number\n"
         "\tlocal x = math.sin(a * 12.9898 + b * 78.233) * 43758.5453\n\treturn x - math.floor(x)\nend\n"),
        ("bank = nil, stands = {}, rows = {} }\n", "bank = nil, stands = {}, bstands = {}, rows = {} }\n"),
        ("\tlocal bankTpl = nil :: any -- batch AD1: the banks are long pieces now (see Stands.init), not one segment per slot\n",
         "\t-- batch AD1: the banks are long pieces now (see Stands.init), not one segment per slot. batch B2: Brick: the jagged grass edge of both banks\n"
         "\tlocal bankTpl: any = if BRICK and kit then kit:FindFirstChild(\"KKB_BankEdge40\") else nil\n"),
        ("\t\ttable.insert(slot.stands, MapKit.place(\"Stand\", HIDE, parent))\n",
         "\t\tif BRICK then\n"
         "\t\t\tlocal stand = BrickLane.model(\"Stand40\", parent)\n"
         "\t\t\tif stand then\n\t\t\t\ttable.insert(slot.bstands, stand)\n\t\t\tend\n"
         "\t\telse\n"
         "\t\t\ttable.insert(slot.stands, MapKit.place(\"Stand\", HIDE, parent))\n"
         "\t\tend\n"),
        ("\t\t\tlocal parts = {}\n\t\t\tfor _, name in ipairs(POSES) do\n\t\t\t\tlocal p = MapKit.place(name, HIDE, parent)\n",
         "\t\t\tlocal parts = {}\n"
         "\t\t\tlocal offs: { CFrame }? = if BRICK then {} else nil\n"
         "\t\t\tfor _, name in ipairs(if BRICK then BRICK_POSES else POSES) do\n"
         "\t\t\t\tlocal p: BasePart\n"
         "\t\t\t\tif offs then\n"
         "\t\t\t\t\tlocal row, off = BrickLane.part(name, parent)\n"
         "\t\t\t\t\tp = row\n\t\t\t\t\ttable.insert(offs, off)\n"
         "\t\t\t\telse\n"
         "\t\t\t\t\tp = MapKit.place(name, HIDE, parent)\n"
         "\t\t\t\tend\n"),
        ("phase = i * 1.3 + k * 0.7 + side, pose = 1 })\n", "phase = i * 1.3 + k * 0.7 + side, pose = 1, offs = offs })\n"),
        ("\t\tfor _, p in ipairs(slot.stands) do\n\t\t\tp.CFrame = HIDE\n\t\tend\n",
         "\t\tfor _, p in ipairs(slot.stands) do\n\t\t\tp.CFrame = HIDE\n\t\tend\n"
         "\t\tfor _, m in ipairs(slot.bstands) do\n\t\t\tm:PivotTo(HIDE)\n\t\tend\n"),
        ("\t\tMapKit.move(slot.stands[s], \"Stand\", MapKit.at(side * 64, z, rot, BANK))\n",
         "\t\tif BRICK then -- Brick stand: front bottom edge at x = 64, six steps of 2 x 2; a row stands in the middle of its step\n"
         "\t\t\tif slot.bstands[s] then\n\t\t\t\tslot.bstands[s]:PivotTo(BrickLane.at(side * 64, z, side, BANK))\n\t\t\tend\n"
         "\t\telse\n"
         "\t\t\tMapKit.move(slot.stands[s], \"Stand\", MapKit.at(side * 64, z, rot, BANK))\n"
         "\t\tend\n"),
        ("\t\t\trow.origin = MapKit.at(side * (64 + 1.2 + tier * 2.4), z, rot, BANK + 1.93 + tier * 1.8)\n",
         "\t\t\trow.origin = if BRICK then BrickLane.at(side * (65 + tier * 2), z, side, BANK + 2 + tier * 2) else MapKit.at(side * (64 + 1.2 + tier * 2.4), z, rot, BANK + 1.93 + tier * 1.8)\n"),
        ("\tlocal longTpl = kitV2 and kitV2:FindFirstChild(\"KK2_LaneBankLong\")\n\tfor k = 1, 4 do\n\t\tfloors[k] = MapKit.place(\"LaneFloor\", HIDE, f)\n",
         "\tlocal longTpl = if BRICK then nil else kitV2 and kitV2:FindFirstChild(\"KK2_LaneBankLong\")\n"
         "\tlocal brickFloors: { Model } = {}\n"
         "\tlocal brickBanks: { Model } = {}\n"
         "\tlocal bankBlocks: { BasePart } = {}\n"
         "\tfor k = 1, 4 do\n\t\tfloors[k] = MapKit.place(\"LaneFloor\", HIDE, f)\n"
         "\t\tif BRICK then -- batch B2: the Cartoon floor stays as the invisible walking surface; the look is the Brick floor and the Brick banks\n"
         "\t\t\tfloors[k].Transparency = 1\n"
         "\t\t\tbrickFloors[k] = BrickLane.model(\"LaneFloor2000\", f) :: Model\n"
         "\t\t\tbrickBanks[k] = BrickLane.model(\"LaneBank2000\", f) :: Model\n"
         "\t\t\tfor s = 1, 2 do\n\t\t\t\tbankBlocks[(k - 1) * 2 + s] = BrickLane.block(Vector3.new(108, BANK, LONG), f)\n\t\t\tend\n"
         "\t\tend\n"),
        ("\t\ttable.insert(hills, { part = MapKit.place(\"MountainBackdrop\", HIDE, f), x = h.x, dz = h.dz, rot = h.rot })\n\tend\n",
         "\t\ttable.insert(hills, { part = MapKit.place(\"MountainBackdrop\", HIDE, f), x = h.x, dz = h.dz, rot = h.rot })\n\tend\n"
         "\tlocal clouds: { { model: Model, key: string } } = {}\n"
         "\tif BRICK then\n"
         "\t\tfor i = 1, CLOUDS do\n"
         "\t\t\tlocal m = BrickLane.model(if i % 3 == 0 then \"CloudB30\" else \"CloudB16\", f)\n"
         "\t\t\tif m then\n\t\t\t\ttable.insert(clouds, { model = m, key = \"\" })\n\t\t\tend\n"
         "\t\tend\n"
         "\tend\n"),
        ("\t\t\t\tif longBanks[k] then\n\t\t\t\t\tlongBanks[k]:PivotTo(at)\n\t\t\t\tend\n",
         "\t\t\t\tif longBanks[k] then\n\t\t\t\t\tlongBanks[k]:PivotTo(at)\n\t\t\t\tend\n"
         "\t\t\t\tif BRICK then -- Brick piece n: floor d = 2000 n .. 2000 (n + 1) from the kick line; banks (and their colliders) d = 40 + 2000 n ..\n"
         "\t\t\t\t\tlocal d0 = n * LONG - Lane.originZ\n"
         "\t\t\t\t\tbrickFloors[k]:PivotTo(if n >= 0 then BrickLane.at(0, d0) else HIDE)\n"
         "\t\t\t\t\tbrickBanks[k]:PivotTo(if n >= 0 then BrickLane.at(0, d0 + LONG_FROM) else HIDE)\n"
         "\t\t\t\t\tfor s, side in ipairs({ 1, -1 }) do\n"
         "\t\t\t\t\t\tbankBlocks[(k - 1) * 2 + s].CFrame = if n >= 0 then BrickLane.at(side * 114, d0 + LONG_FROM + LONG / 2, 0, BANK / 2) else HIDE\n"
         "\t\t\t\t\tend\n"
         "\t\t\t\tend\n"),
        ("\t\tcheer = math.max(cheer - dt * 0.6, 0)\n",
         "\t\tif #clouds > 0 then -- Brick clouds: cloud i carries the cloud numbers = i (mod CLOUDS) nearest the ball; moved only when its number changes\n"
         "\t\t\tlocal cBase = math.floor((focusZ + Lane.originZ) / CLOUD_STEP) - 2\n"
         "\t\t\tfor i, c in ipairs(clouds) do\n"
         "\t\t\t\tlocal idx = cBase + ((i - 1 - cBase) % #clouds)\n"
         "\t\t\t\tlocal key = (\"%d|%d\"):format(idx, Lane.originZ)\n"
         "\t\t\t\tif key ~= c.key then\n"
         "\t\t\t\t\tc.key = key\n"
         "\t\t\t\t\tlocal d = idx * CLOUD_STEP + hash(idx, 1) * 80\n"
         "\t\t\t\t\tlocal side = if idx % 2 == 0 then 1 else -1\n"
         "\t\t\t\t\tc.model:PivotTo(if d < 160 then HIDE else BrickLane.at(side * (50 + hash(idx, 2) * 100), d - Lane.originZ, if hash(idx, 3) > 0.5 then 1 else 0, 60 + hash(idx, 4) * 100))\n"
         "\t\t\t\tend\n"
         "\t\t\tend\n"
         "\t\tend\n"
         "\t\tcheer = math.max(cheer - dt * 0.6, 0)\n"),
        ("\t\t\t\t\t\tif k == pose then\n\t\t\t\t\t\t\tMapKit.move(p, POSES[k], row.origin * CFrame.new(0, bob, 0))\n",
         "\t\t\t\t\t\tif k == pose then\n"
         "\t\t\t\t\t\t\tif row.offs then\n"
         "\t\t\t\t\t\t\t\tp.CFrame = row.origin * CFrame.new(0, bob, 0) * row.offs[k]\n"
         "\t\t\t\t\t\t\telse\n"
         "\t\t\t\t\t\t\t\tMapKit.move(p, POSES[k], row.origin * CFrame.new(0, bob, 0))\n"
         "\t\t\t\t\t\t\tend\n"),
    ]),
    patch(SRC + "client\\ZoneScenery.lua", [
        ("local UIStyle = require(script.Parent.UIStyle)\n",
         "local UIStyle = require(script.Parent.UIStyle)\nlocal BrickLane = require(script.Parent.BrickLane)\n"),
        ("local PROP_X = 96 -- big props stand behind the stands (the stands end at about x = 78)\n",
         "local PROP_X = 96 -- big props stand behind the stands (the stands end at about x = 78)\n"
         "-- batch B2: Brick lane (client/BrickLane): zone gate, flags and lanterns are Brick pieces (pool names \"B:<piece>\"); the big zone props stay Cartoon\n"
         "local BRICK = BrickLane.on()\n"),
        ("\t\tlocal folderT = templates()\n\t\tlocal tpl = folderT and folderT:FindFirstChild(\"KK2_\" .. name)\n\t\tif not tpl or not tpl:IsA(\"Model\") then\n\t\t\treturn nil\n\t\tend\n\t\tm = tpl:Clone()\n",
         "\t\tlocal folderT = templates()\n"
         "\t\tlocal tpl = if string.sub(name, 1, 2) == \"B:\" then BrickLane.template(string.sub(name, 3)) else folderT and folderT:FindFirstChild(\"KK2_\" .. name)\n"
         "\t\tif not tpl or not tpl:IsA(\"Model\") then\n\t\t\treturn nil\n\t\tend\n\t\tm = tpl:Clone()\n"),
        ("\t\t\tif group == \"main\" then\n\t\t\t\tp.Color = main\n", "\t\t\tif group == \"main\" or group == \"tint\" then -- \"tint\": the club-coloured meshes of the Brick pieces\n\t\t\t\tp.Color = main\n"),
        ("\t\t\tput(\"ZoneFlag\", MapKit.at(side * EDGE_X, z + 20, if side == 1 then 0 else 180, BANK), 1, true)\n",
         "\t\t\t-- (the cloth of the Brick flag hangs to the other side of its pole than the Cartoon one: turned half a turn)\n"
         "\t\t\tput(if BRICK then \"B:ZoneFlag\" else \"ZoneFlag\", MapKit.at(side * EDGE_X, z + 20, if (side == 1) ~= BRICK then 0 else 180, BANK), 1, true)\n"),
        ("\t\t\tput(\"ZoneLamp\", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 1, true)\n",
         "\t\t\tput(if BRICK then \"B:Lantern6\" else \"ZoneLamp\", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 1, not BRICK)\n"),
        ("\t\tlocal tpl = folderT and folderT:FindFirstChild(\"KK2_ZoneGate\")\n", "\t\tlocal tpl = if BRICK then BrickLane.template(\"ZoneGate\") else folderT and folderT:FindFirstChild(\"KK2_ZoneGate\")\n"),
        ("\t\twriteSign(m, string.upper(Econ.Clubs[zone].name))\n",
         "\t\tif BRICK then -- the club name on the dark board of the Brick gate (40 x 6, its front 3.5 studs in front of the gate centre, 25 up)\n"
         "\t\t\tlocal label = MapKit.sign(m:GetPivot(), CFrame.new(0, 25, -3.62), Vector2.new(38, 5), Enum.NormalId.Front, string.upper(Econ.Clubs[zone].name), m, Color3.new(1, 1, 1))\n"
         "\t\t\tlabel.Font = Enum.Font.FredokaOne\n"
         "\t\t\tlocal gui = label.Parent\n"
         "\t\t\tif gui and gui:IsA(\"SurfaceGui\") then\n\t\t\t\tgui.MaxDistance = 3000\n\t\t\tend\n"
         "\t\telse\n"
         "\t\t\twriteSign(m, string.upper(Econ.Clubs[zone].name))\n"
         "\t\tend\n"),
    ]),
    patch(SRC + "client\\Lane.lua", [
        ("local UIMotion = require(script.Parent.UIMotion)\n", "local UIMotion = require(script.Parent.UIMotion)\nlocal BrickLane = require(script.Parent.BrickLane)\n"),
        ("\t\tline.CFrame = CFrame.new(centerX, GROUND_Y + 0.56, rz)\n",
         "\t\tline.CFrame = CFrame.new(centerX, GROUND_Y + (if BrickLane.on() then 0.05 else 0.56), rz) -- batch B2: flat on the Brick floor\n"),
        ("\t\tlocal o = if n == COUNT then MapKit.at(centerX + side * 64, rz, 0, BANK) else MapKit.at(centerX + side * 57.5, rz)\n"
         "\t\tMapKit.place(\"WallPillar\", o, model, if n % 5 == 0 then GOLD else clubAccent)\n"
         "\t\tMapKit.sign(o, CFrame.new(0, 26.5, -2.25), Vector2.new(7.2, 4.4), Enum.NormalId.Front, label(n) .. \"\\n\" .. club.name, model)\n",
         "\t\t-- batch B2: Brick lane: the marks are Brick pillars (4 x 4 shaft, on the lane at x = +-55, clear of the ball strip); the number is written\n"
         "\t\t-- on the dark board inside the white neon frame. The two posts of The Wall stay Cartoon.\n"
         "\t\tlocal pillar = if n ~= COUNT and BrickLane.on() then BrickLane.model(\"MarkPillar\", model) else nil\n"
         "\t\tif pillar then\n"
         "\t\t\tlocal at = MapKit.at(centerX + side * 55, rz)\n"
         "\t\t\tpillar:PivotTo(at)\n"
         "\t\t\tBrickLane.tint(pillar, if n % 5 == 0 then GOLD else clubAccent)\n"
         "\t\t\tMapKit.sign(at, CFrame.new(0, 23, -2.82), Vector2.new(7.6, 5.6), Enum.NormalId.Front, label(n) .. \"\\n\" .. club.name, model, Color3.new(1, 1, 1))\n"
         "\t\telse\n"
         "\t\t\tlocal o = if n == COUNT then MapKit.at(centerX + side * 64, rz, 0, BANK) else MapKit.at(centerX + side * 57.5, rz)\n"
         "\t\t\tMapKit.place(\"WallPillar\", o, model, if n % 5 == 0 then GOLD else clubAccent)\n"
         "\t\t\tMapKit.sign(o, CFrame.new(0, 26.5, -2.25), Vector2.new(7.2, 4.4), Enum.NormalId.Front, label(n) .. \"\\n\" .. club.name, model)\n"
         "\t\tend\n"),
    ]),
    patch(SRC + "client\\ImpactFX.lua", [
        ("local ZoneData = require(KKE.ZoneData)\n", "local ZoneData = require(KKE.ZoneData)\nlocal BrickLane = require(script.Parent.BrickLane)\n"),
        ("-- lane tones of the Brick style (laneA / laneB), earth, dust; multiplied by the light tint of the zone (ZoneData.Zones[n].ground)\n",
         "-- lane tones of the Brick style (laneA / laneB), earth, dust; multiplied by the light tint of the zone (ZoneData.Zones[n].ground).\n"
         "-- batch B2: the Brick lane floor has ONE tone pair in every zone (it is not tinted), so on the Brick lane the bricks keep the plain tones\n"),
        ("\tlocal zoneTint = (ZoneData.Zones[math.clamp(zone, 1, #ZoneData.Zones)] or ZoneData.Zones[1]).ground\n",
         "\tlocal zoneTint = if BrickLane.on() then WHITE else (ZoneData.Zones[math.clamp(zone, 1, #ZoneData.Zones)] or ZoneData.Zones[1]).ground\n"),
    ]),
]
for p, s in out:  # every file checked before anything is written: src is never left half patched
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
