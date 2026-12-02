# Batch AD1, part B: client modules except PowerBar / TeamUI. Prints NOT FOUND for any miss.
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


# ---------------------------------------------------------------- MapKit: Belt Up spot parked, shop name
patch(r"src\shared\MapKit.lua", [
    ("name2", "shop = \"Equipment\"", "shop = \"EQUIPMENT\""),
    ("temple", "MapKit.SpotName = {", "if not require(script.Parent.Features).Rebirth then\n\tMapKit.Spots.temple = nil -- batch AD1: Belt Up is parked: no spot, no ring, no marker, no panel\nend\nMapKit.SpotName = {"),
])

# ---------------------------------------------------------------- Stands: long lane floor and banks, half the spectators
patch(r"src\client\Stands.lua", [
    ("bank", "\tlocal bankTpl = kit and kit:FindFirstChild(\"KK2_LaneBank\") -- one 40-stud segment holding both banks (Blender mesh)\n",
     "\tlocal bankTpl = nil :: any -- batch AD1: the banks are long pieces now (see Stands.init), not one segment per slot\n\tlocal _ = kit\n"),
    ("rows", "\t\tfor k, _tier in ipairs(ROWS) do\n", "\t\tfor k, _tier in ipairs(if i % 2 == 1 then ROWS else {}) do -- batch AD1: spectators on every second segment only (half as many)\n"),
    ("tile", "\tif tileOn then\n\t\tMapKit.move(slot.tile, \"GrassLane\", MapKit.at(0, z))\n\t\tslot.tile.Color = ZoneScenery.groundTint(real, Lane.world) -- light ground tone of the club zone\n\telse\n\t\tslot.tile.CFrame = HIDE\n\tend\n",
     "\tlocal _ = tileOn\n\tslot.tile.CFrame = HIDE -- batch AD1: the floor is drawn by the long LaneFloor pieces\n"),
    ("rowuse", "\t\t\tr += 1\n\t\t\tlocal row = slot.rows[r]\n\t\t\trow.origin = ", "\t\t\tr += 1\n\t\t\tlocal row = slot.rows[r]\n\t\t\tif not row then\n\t\t\t\tcontinue\n\t\t\tend\n\t\t\trow.origin = "),
    ("far1", "\t-- far lane floor: the same GrassLane module stretched to 2000 studs, continuing after the conveyor segments, so the lane is not cut off at the horizon\n"
             "\tlocal far = MapKit.place(\"GrassLane\", HIDE, f)\n\tfar.Size = Vector3.new(far.Size.X, far.Size.Y, 2000)\n",
     "\t-- LONG LANE (batch AD1): four LaneFloor pieces and four long bank pieces of 2,000 studs each. Piece n covers d = 40 + 2000 n .. 2040 + 2000 n;\n"
     "\t-- the pieces under the ball, one behind and two ahead are shown, so the lane is closed 4,000 to 6,000 studs ahead and has no gaps behind.\n"
     "\tlocal LONG, LONG_FROM = 2000, MapV2.BankFrom\n"
     "\tlocal floors: { BasePart } = {}\n\tlocal longBanks: { Model } = {}\n"
     "\tlocal kitV2 = ReplicatedStorage:FindFirstChild(\"KK_MapV2\")\n"
     "\tlocal longTpl = kitV2 and kitV2:FindFirstChild(\"KK2_LaneBankLong\")\n"
     "\tfor k = 1, 4 do\n"
     "\t\tfloors[k] = MapKit.place(\"LaneFloor\", HIDE, f)\n"
     "\t\tif longTpl and longTpl:IsA(\"Model\") then\n\t\t\tlocal b = longTpl:Clone()\n\t\t\tb:PivotTo(HIDE)\n\t\t\tb.Parent = f\n\t\t\tlongBanks[k] = b\n\t\tend\n"
     "\tend\n\tlocal longKey = \"\"\n"),
    ("far2", "\t\tlocal phase = Lane.originZ % SEG\n\t\tlocal lastEnd = (math.floor((focusZ + phase) / SEG) - BEHIND + SLOTS) * SEG - phase\n\t\tfar.CFrame = CFrame.new(0, MapKit.GroundY - 0.3, math.max(lastEnd, STATIC_END - Lane.originZ) + 1000)\n",
     "\t\tlocal baseN = math.floor((focusZ + Lane.originZ - LONG_FROM) / LONG)\n"
     "\t\tlocal key = (\"%d|%d\"):format(baseN, Lane.originZ)\n"
     "\t\tif key ~= longKey then -- only moved when the ball enters another piece or the floating origin shifts\n"
     "\t\t\tlongKey = key\n"
     "\t\t\tfor k = 1, 4 do\n"
     "\t\t\t\tlocal n = baseN - 2 + k\n"
     "\t\t\t\tlocal at = if n >= 0 then MapKit.at(0, LONG_FROM + n * LONG + LONG / 2 - Lane.originZ) else HIDE\n"
     "\t\t\t\tif n >= 0 then\n\t\t\t\t\tMapKit.move(floors[k], \"LaneFloor\", at)\n\t\t\t\telse\n\t\t\t\t\tfloors[k].CFrame = HIDE\n\t\t\t\tend\n"
     "\t\t\t\tif longBanks[k] then\n\t\t\t\t\tlongBanks[k]:PivotTo(at)\n\t\t\t\tend\n"
     "\t\t\tend\n"
     "\t\tend\n"),
])

# ---------------------------------------------------------------- ZoneScenery: gates far ahead, fewer small pieces
patch(r"src\client\ZoneScenery.lua", [
    ("gates", "\t\tlocal show = z == zone or z == zone + 1\n\t\tlocal gate = if show or z == zone + 2 then gateOf(z) else gates[z]\n",
     "\t\tlocal gd = ZoneData.gateD(z, world)\n\t\tlocal show = gd > real - 600 and gd < real + 4500 -- batch AD1: every gate up to 4,500 studs ahead is standing (was: this zone and the next)\n"
     "\t\tlocal gate = if show then gateOf(z) else gates[z]\n"),
    ("small", "\t\tput(\"ZoneFlag\", MapKit.at(side * EDGE_X, z + 20, if side == 1 then 0 else 180, BANK), 1, true)\n\t\tput(\"ZoneLamp\", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 1, true)\n",
     "\t\tif seg % 2 == 0 then -- batch AD1 (about 12 pieces per view): a flag on every second segment, a lamp on every fourth, alternating sides\n"
     "\t\t\tput(\"ZoneFlag\", MapKit.at(side * EDGE_X, z + 20, if side == 1 then 0 else 180, BANK), 1, true)\n\t\tend\n"
     "\t\tif (seg + (if side == 1 then 0 else 2)) % 4 == 1 then\n"
     "\t\t\tput(\"ZoneLamp\", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 1, true)\n\t\tend\n"),
])

# ---------------------------------------------------------------- BallSim: camera straight behind the ball, bounce effects, no slow approach to The Wall
patch(r"src\client\BallSim.lua", [
    ("hold", "local CAM_HOLD = 0.5 -- seconds the kick-camera framing is held after contact\nlocal CAM_BLEND = 0.9 -- seconds of the blend from the kick camera to the chase camera\n",
     "-- CAMERA (batch AD1): on contact the camera pulls back behind the kicker (CAM_PULL seconds, FOV 70 -> 80), then it is \"kicked away\" with the ball:\n"
     "-- it accelerates to the chase view (CAM_BLEND seconds, ease-in) and stays STRAIGHT behind the ball on the lane axis (no yaw, level horizon),\n"
     "-- 12 to 16 studs back, 3.5 above, looking a little ahead of the ball; FOV up to 90 with speed.\n"
     "local CAM_PULL = 0.2\nlocal CAM_BLEND = 0.55\nlocal DUST = Color3.fromHex(\"FFF8EA\")\nlocal DIRT = Color3.fromHex(\"8E4E25\")\n"),
    ("wallspeed", "\t\tv = speedAt()\n\t\tlocal stepD = math.max(v, 1.5) * dt\n",
     "\t\tv = speedAt()\n\t\tif leg.result == \"wall\" and leg.dir > 0 then\n\t\t\tv = math.max(v, leg.v0 * 0.6) -- batch AD1: the ball slams into The Wall at speed, it never crawls up to it (display only)\n\t\tend\n\t\tlocal stepD = math.max(v, 1.5) * dt\n"),
    ("bounce", "\t\t\t\tarcIndex += 1\n\t\t\t\tonEvent(\"bounce\", { n = arcIndex - 1 })\n",
     "\t\t\t\tarcIndex += 1\n\t\t\t\tonEvent(\"bounce\", { n = arcIndex - 1 })\n"
     "\t\t\t\t-- batch AD1: every touchdown throws a ring of round dust and a few clods, sized by the ball speed; the camera shakes a little\n"
     "\t\t\t\tlocal k = math.clamp(v * scale / 140, 0.45, 1.5)\n"
     "\t\t\t\tlocal ground = Vector3.new(x, groundY - F.BallRadius + 0.2, z - Lane.originZ)\n"
     "\t\t\t\tif VfxKit.live() < VfxKit.Cap then\n"
     "\t\t\t\t\tVfxKit.blobRing(ground, Vector3.yAxis, 0.5 * k, 9 * k, 1.1 * k, 0.55, DUST)\n"
     "\t\t\t\t\tfor _ = 1, 3 do\n"
     "\t\t\t\t\t\tlocal s = (0.18 + math.random() * 0.2) * k\n"
     "\t\t\t\t\t\tlocal clod = VfxKit.mesh(\"DirtChunk\", DIRT, Enum.Material.SmoothPlastic, 0)\n"
     "\t\t\t\t\t\tclod.Size = Vector3.new(s, s * 1.4, s)\n"
     "\t\t\t\t\t\tVfxKit.debris(clod, nil, ground, Vector3.new(math.random() - 0.5, 1.2 + math.random(), math.random() - 0.2).Unit * (7 + 6 * k), Vector3.new(math.random(), math.random(), math.random()) * 10, 0.8, ground.Y)\n"
     "\t\t\t\t\tend\n"
     "\t\t\t\tend\n"
     "\t\t\t\tshake = math.max(shake, 0.25 * k)\n"),
    ("cam", "\t\tlocal hs = v * scale\n\t\tcamBack += (17 + math.min(hs * 0.03, 14) - camBack) * math.clamp(rdt * 4, 0, 1)\n"
            "\t\tlocal wantSide = Vector3.new(x + 5, 7 + (y - groundY) * 0.5 + math.min(hs * 0.02, 9), 0)\n"
            "\t\tcamSide = camSide:Lerp(wantSide, math.clamp(rdt * 6, 0, 1))\n"
            "\t\tlocal chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - camBack)\n"
            "\t\tlocal chaseCF = CFrame.lookAt(chasePos, renderPos + Vector3.new(0, 0, 14))\n"
            "\t\tif elapsed < CAM_HOLD then\n\t\t\tcamPos = camStart\n\t\t\tcamera.CFrame = camStartCF + wobble\n\t\telse\n"
            "\t\t\tlocal blend = math.clamp((elapsed - CAM_HOLD) / CAM_BLEND, 0, 1)\n\t\t\tblend = blend * blend * (3 - 2 * blend)\n"
            "\t\t\tcamPos = camStart:Lerp(chasePos, blend)\n\t\t\tcamera.CFrame = camStartCF:Lerp(chaseCF, blend) + wobble\n\t\tend\n",
     "\t\tlocal hs = v * scale\n"
     "\t\tcamBack += (12 + math.min(hs * 0.012, 4) - camBack) * math.clamp(rdt * 4, 0, 1)\n"
     "\t\t-- straight behind the ball: same x as the ball (eased), 3.5 above it (eased, so it dips as the ball falls), no sideways offset\n"
     "\t\tlocal wantSide = Vector3.new(x, y + 3.5, 0)\n"
     "\t\tcamSide = camSide:Lerp(wantSide, math.clamp(rdt * 7, 0, 1))\n"
     "\t\tlocal chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - camBack)\n"
     "\t\tlocal chaseCF = CFrame.lookAt(chasePos, Vector3.new(chasePos.X, y + 0.6, renderPos.Z + 9)) -- looks along the lane axis only: level horizon\n"
     "\t\tlocal wantFov = 70\n"
     "\t\tif elapsed < CAM_PULL then\n"
     "\t\t\tlocal a = elapsed / CAM_PULL\n\t\t\ta = a * a * (3 - 2 * a)\n"
     "\t\t\tcamPos = camStart:Lerp(pullCF.Position, a)\n"
     "\t\t\tcamera.CFrame = camStartCF:Lerp(pullCF, a) + wobble\n"
     "\t\t\twantFov = 70 + 10 * a\n"
     "\t\telse\n"
     "\t\t\tlocal blend = math.clamp((elapsed - CAM_PULL) / CAM_BLEND, 0, 1)\n"
     "\t\t\tblend = blend * blend -- ease-in: the camera is kicked away after the ball\n"
     "\t\t\tcamPos = pullCF.Position:Lerp(chasePos, blend)\n"
     "\t\t\tcamera.CFrame = pullCF:Lerp(chaseCF, blend) + wobble\n"
     "\t\t\twantFov = 80 + 10 * math.clamp(hs / 260, 0, 1) - 8 * math.clamp((elapsed - 2.5) / 1.5, 0, 1) * (1 - math.clamp(hs / 260, 0, 1))\n"
     "\t\tend\n"
     "\t\tif not UIMotion.reduced then\n\t\t\tcamera.FieldOfView += (wantFov - camera.FieldOfView) * math.clamp(rdt * 8, 0, 1)\n\t\tend\n"),
    ("pull", "\tlocal camBack = 17\n\tlocal camSide = Vector3.new(startPos.X + 5, 8, 0)\n",
     "\tlocal camBack = 13\n\tlocal camSide = Vector3.new(startPos.X, startPos.Y + 3.5, 0)\n"
     "\tlocal baseFov = camera.FieldOfView\n"
     "\tlocal pullAt = Vector3.new(startPos.X, 5.2, startPos.Z - 16) -- 15 studs behind the kicker (who stands about 1 stud behind the ball), 5 up\n"
     "\tlocal pullCF = CFrame.lookAt(pullAt, Vector3.new(startPos.X, 2.2, startPos.Z + 12))\n"
     "\tif shake < 0.25 then\n\t\tshake = 0.25 -- a light shake on every contact\n\tend\n"),
    ("end", "\tflightDestroy()\n\tif power then\n\t\tpower.finish()\n\tend\n",
     "\tflightDestroy()\n\tif power then\n\t\tpower.finish()\n\tend\n"
     "\t-- batch AD1: the last stop gets the biggest dust ring; the field of view goes back\n"
     "\tif VfxKit.live() < VfxKit.Cap and outcome.legs[#outcome.legs].result ~= \"wall\" then\n"
     "\t\tVfxKit.blobRing(Vector3.new(renderPos.X, groundY - F.BallRadius + 0.2, renderPos.Z), Vector3.yAxis, 0.8, 12, 1.5, 0.7, DUST)\n\tend\n"
     "\tgame:GetService(\"TweenService\"):Create(camera, TweenInfo.new(0.5), { FieldOfView = baseFov }):Play()\n"),
])

# ---------------------------------------------------------------- KickVFX: compact contact effect
patch(r"src\client\KickVFX.lua", [
    ("params", "\tnormal = { hitStop = 2 / 30, squash = 0.7, flash = 1.3, rings = 1, ringR = 2.5, lines = 5, charge = 22, shake = 0.3 },",
     "\t-- batch AD1: every real kick freezes 0.06 s on contact; the contact effect is compact (nothing between the camera and the kicker)\n"
     "\tnormal = { hitStop = 0.06, squash = 0.7, flash = 1.0, rings = 1, ringR = 2.5, lines = 3, charge = 22, shake = 0.3 },"),
    ("good", "\tgood = { hitStop = 0, squash = 0.8, flash = 1.6, rings = 1, ringR = 3.0, lines = 6, charge = 30, shake = 0.5 },", "\tgood = { hitStop = 0.06, squash = 0.8, flash = 1.2, rings = 1, ringR = 3.0, lines = 3, charge = 30, shake = 0.5 },"),
    ("perfect", "\tperfect = { hitStop = 0.05, squash = 0.72, flash = 2.8, rings = 2, ringR = 4.6, lines = 9, charge = 55, shake = 1.0, dim = 0.22, smoke = 26, dirt = 8 },",
     "\tperfect = { hitStop = 0.06, squash = 0.72, flash = 1.6, rings = 2, ringR = 3.6, lines = 3, charge = 55, shake = 1.0, dim = 0.22, smoke = 26, dirt = 5 },"),
    ("release", "\t\tfor i = 1, P.rings do -- shock rings lined up along the flight direction\n\t\t\ttask.delay((i - 1) * 0.06, function()\n"
                "\t\t\t\tVfxKit.ring(ballPos + dir * (i - 1) * 2.2, dir, 0.4, P.ringR * (1 - 0.18 * (i - 1)), 0.3, if i == 1 then WHITE else BLUE, 0.12)\n",
     "\t\tlocal ringColor = KickVFX.color or WHITE -- batch AD1: the shock ring carries the colour of the power level reached on the meter\n"
     "\t\tfor i = 1, P.rings do -- shock rings lined up along the flight direction\n\t\t\ttask.delay((i - 1) * 0.06, function()\n"
     "\t\t\t\tVfxKit.ring(ballPos + dir * (i - 1) * 2.2, dir, 0.4, P.ringR * (1 - 0.18 * (i - 1)), 0.3, if i == 1 then ringColor else ringColor:Lerp(WHITE, 0.5), 0.14)\n"),
    ("fan", "\t\tif level == \"perfect\" then\n\t\t\tVfxKit.flash(ballPos, P.flash * 1.4, 0.16, Color3.fromRGB(255, 246, 216))\n"
            "\t\t\t-- muzzle smoke: a jet along the shot direction + a ring spreading sideways around the axis\n"
            "\t\t\tlocal smoke = Color3.fromRGB(236, 238, 242)\n"
            "\t\t\tVfxKit.dust(ballPos, dir, P.smoke, 30, 1.5, 0.9, smoke, 14)\n"
            "\t\t\tVfxKit.puffRing(ballPos + dir * 0.4, dir, 0.6, 12, 1.0, 0.85, smoke) -- smoke ring spreading sideways (Blender SmokeRing mesh)\n",
     "\t\tif level ~= \"weak\" then -- batch AD1: 6 to 8 SMALL dust puffs (at most 1.2 studs) fanning out low over the ground on the far side of the ball\n"
     "\t\t\tlocal a, _b = VfxKit.perp(dir)\n"
     "\t\t\tlocal n = if level == \"perfect\" then 8 else 6\n"
     "\t\t\tlocal feet = Vector3.new(ballPos.X, ballPos.Y - 0.55, ballPos.Z)\n"
     "\t\t\tfor i = 1, n do\n"
     "\t\t\t\tlocal ang = math.rad(-70 + 140 * (i - 1) / (n - 1))\n"
     "\t\t\t\tlocal way = (dir * math.cos(ang) + a * math.sin(ang) + Vector3.new(0, 0.18, 0)).Unit\n"
     "\t\t\t\tVfxKit.blobs(feet + way * 0.6, way, 1, 9 + math.random() * 5, 0.55 + math.random() * 0.25, 0.45, Color3.fromHex(\"FFF8EA\"), 6)\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\t\tif level == \"perfect\" then\n\t\t\tVfxKit.flash(ballPos, P.flash * 1.2, 0.14, Color3.fromRGB(255, 246, 216))\n"),
])

# ---------------------------------------------------------------- TrainingSpot: labels, disc label, constant-speed ball
patch(r"src\client\TrainingSpot.lua", [
    ("wall", "\t\tspot.label.Text = (\"%s\\nTier %d · +%s XP / rep\"):format(info.name, tier, UIStyle.num(Econ.trainRepXp(tier)))\n",
     "\t\tlocal _ = info\n\t\tspot.label.Text = (\"+%s XP\"):format(UIStyle.num(Econ.trainRepXp(tier))) -- batch AD1: only the XP of the current tier\n"),
    ("pad", "\t\t\tspot.padLabel.Text = \"MAX TIER\"\n", "\t\t\tspot.padLabel.Text = \"MAX\"\n"),
    ("pad2", "\t\t\tspot.padLabel.Text = (\"<font color=\\\"#FF4B4B\\\">%s</font>\\n+%s XP / rep\"):format(UIStyle.money(price), UIStyle.num(Econ.trainRepXp(tier + 1)))\n",
     "\t\t\t-- batch AD1: next tier, its XP, and the price (green when the owner can pay, red when not)\n"
     "\t\t\tlocal stats = owner:FindFirstChild(\"leaderstats\")\n\t\t\tlocal cash = stats and stats:FindFirstChild(\"Cash\")\n"
     "\t\t\tlocal can = cash ~= nil and cash:IsA(\"NumberValue\") and cash.Value >= price\n"
     "\t\t\tspot.padLabel.Text = (\"TIER %d\\n+%s XP\\n<font color=\\\"%s\\\">%s</font>\"):format(tier + 1, UIStyle.num(Econ.trainRepXp(tier + 1)), if can then \"#5CFF7A\" else \"#FF4B4B\", UIStyle.money(price))\n"),
    ("padsize", "\t\tspot.padLabel = billboard(pad + Vector3.new(0, 4.2, 0), 320, 56, Color3.new(1, 1, 1), spot.folder)\n",
     "\t\tspot.padLabel = billboard(pad + Vector3.new(0, 4.6, 0), 300, 96, Color3.new(1, 1, 1), spot.folder)\n"),
    ("cash", "\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"Belt\"):Connect(function()\n\t\trefreshLabels(spot)\n\tend))\n",
     "\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"Belt\"):Connect(function()\n\t\trefreshLabels(spot)\n\tend))\n"
     "\tif owner == player then -- the price colour follows the owner's Cash (checked twice a second, only on the own pitch)\n"
     "\t\tlocal alive = true\n"
     "\t\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"GymTier\"):Connect(function()\n\t\t\trefreshLabels(spot)\n\t\tend))\n"
     "\t\ttask.spawn(function()\n\t\t\twhile alive and spot.owner == owner do\n\t\t\t\trefreshLabels(spot)\n\t\t\t\ttask.wait(0.5)\n\t\t\tend\n\t\tend)\n"
     "\t\ttable.insert(spot.conns, owner.AncestryChanged:Connect(function()\n\t\t\talive = owner.Parent ~= nil\n\t\tend))\n"
     "\tend\n"),
    ("speed", "local function sample(list: { number }, i: number, a: number, k: number): number\n",
     "-- batch AD1: the ball flies from the foot to the wall at CONSTANT speed (the exported path eased in front of the wall): on a copy of the path,\n"
     "-- every sample between a hit frame and its wall frame is put on the straight line between the two, evenly spaced.\n"
     "do\n"
     "\tlocal fixed = table.clone(Data.ball)\n"
     "\tfor k, h in ipairs(Data.hitFrames) do\n"
     "\t\tlocal w = Data.wallFrames[k]\n"
     "\t\tif w and w > h then\n"
     "\t\t\tfor f = h, w do\n"
     "\t\t\t\tlocal u = (f - h) / (w - h)\n"
     "\t\t\t\tfor axis = 1, 3 do\n"
     "\t\t\t\t\tlocal p0, p1 = Data.ball[h * 3 + axis], Data.ball[w * 3 + axis]\n"
     "\t\t\t\t\tfixed[f * 3 + axis] = p0 + (p1 - p0) * u\n"
     "\t\t\t\tend\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\tend\n"
     "\tData.ballEven = fixed\n"
     "end\n\n"
     "local function sample(list: { number }, i: number, a: number, k: number): number\n"),
    ("use", "local pos = Vector3.new(sample(Data.ball, i, a, 1), sample(Data.ball, i, a, 2), sample(Data.ball, i, a, 3))",
     "local pos = Vector3.new(sample(Data.ballEven, i, a, 1), sample(Data.ballEven, i, a, 2), sample(Data.ballEven, i, a, 3))"),
])

# ---------------------------------------------------------------- Tutorial
patch(r"src\client\Tutorial.lua", [
    ("l1", "[1] = \"Step onto the kick zone and hold KICK (F key)\",", "[1] = \"Step into a white ring on the kick pad, then hold the mouse\","),
    ("l7", "[7] = \"Kick Power up! Back to the kick zone, pass more Marks!\",", "[7] = \"Kick Power up! Back to the kick pad, pass more Marks!\","),
    ("zone", "\tlocal onZone = hrp ~= nil and hrp:IsA(\"BasePart\") and Balance.inKickZone(hrp.Position.X, hrp.Position.Z) -- already standing on it: no arrow\n"
             "\tlocal line = if (step == 7 or step == 1) and phase == \"idle\" and not TeamUI.isOpen(\"shop\") and not onZone then Vector3.new(zone.X, 0, (zone.Back + zone.Front) / 2) else nil\n",
     "\tlocal _ = hrp\n\tlocal onZone = game:GetService(\"Players\").LocalPlayer:GetAttribute(\"KickSpot\") ~= nil -- already holding a kick spot: no arrow\n"
     "\tlocal line = if (step == 7 or step == 1) and phase == \"idle\" and not TeamUI.isOpen(\"shop\") and not onZone then Vector3.new(zone.X, 0, zone.SpotZ) else nil\n"),
])

# ---------------------------------------------------------------- GameUI: no Farthest Mark cluster, belt chip and shrine parked
patch(r"src\client\GameUI.lua", [
    ("belt", "\ttable.insert(mainOnly, beltHolder)\n", "\tif Features.Rebirth then\n\t\ttable.insert(mainOnly, beltHolder)\n\telse\n\t\tbeltHolder.Visible = false -- batch AD1: Belt Up is parked\n\tend\n"),
    ("prog", "\ttable.insert(mainOnly, prog)\n", "\tprog.Visible = false -- batch AD1: the FARTHEST MARK cluster is gone from the HUD (the labels stay alive for the code that writes them)\n"),
    ("alert", "\tmarkers.temple.alert = player:GetAttribute(\"CanRebirth\") == true\n", "\tif markers.temple then\n\t\tmarkers.temple.alert = player:GetAttribute(\"CanRebirth\") == true\n\tend\n"),
    ("order", "\tlocal ORDER = { \"coach\", \"shop\", \"temple\" }\n", "\tlocal ORDER = if Features.Rebirth then { \"coach\", \"shop\", \"temple\" } else { \"coach\", \"shop\" }\n"),
])
p = os.path.join(ROOT, r"src\client\GameUI.lua")
with io.open(p, encoding="utf-8", newline="") as fh:
    t = fh.read()
if "local Features" not in t:
    a = t.find("local PANEL_OF")
    if a < 0:
        print("NOT FOUND GameUI header")
    else:
        t = t[:a] + "local Features = require(game:GetService(\"ReplicatedStorage\"):WaitForChild(\"KKE\"):WaitForChild(\"Features\"))\n" + t[a:]
        with io.open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(t)
print("patched B")
