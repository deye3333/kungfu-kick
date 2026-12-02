# Batch AC7 supplement: the trainer is locked on the stance (only STOP TRAINING releases them); every stand-in spot gets a neon marker.
# Usage: python patch_ac7b.py <Neon asset id>. Prints NOT FOUND for any miss.
import io, os, sys

ROOT = r"F:\KungfuKick"
NEON_ID = sys.argv[1]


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


# ---------------------------------------------------------------- shared
patch(r"src\shared\TrainingTiers.lua", [
    ("exit", "function TrainingTiers.sellPosition(index: number): Vector3?",
     "-- where the trainer is put after STOP TRAINING: just outside the ring, beside it on the gate side (not on the upgrade disc), facing the kick zone\n"
     "function TrainingTiers.exitCFrame(index: number): CFrame?\n"
     "\tlocal s = TrainingTiers.Spot\n"
     "\tlocal pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY + s.Up)\n"
     "\tif not pitch then\n\t\treturn nil\n\tend\n"
     "\tlocal at = (pitch * CFrame.new(s.StanceX + 1, 0, s.StanceZ + s.Radius + 1.6)).Position\n"
     "\treturn CFrame.lookAt(at, at + Vector3.zAxis)\n"
     "end\n\n"
     "function TrainingTiers.sellPosition(index: number): Vector3?"),
])
patch(r"src\shared\MapKit.lua", [
    ("coach", "coach = Vector3.new(-54, 0, -4),", "coach = Vector3.new(-56.5, 0, -4),"),
    ("open", "MapKit.SpotOpen = 7 -- studs: the panel opens by itself inside this range", "MapKit.SpotOpen = 5 -- studs: the panel opens by itself inside this range; the neon ring of the spot has exactly this radius"),
])
patch(r"src\server\MapBuilder.lua", [
    ("coachAt", "local coachAt = MapKit.at(-59.5, -4, -90, 0.14)", "local coachAt = MapKit.at(-62.5, -4, -90, 0.14)"),
    ("pad", "local pad = MapKit.at(-54, -4, 0, 0.16)", "local pad = MapKit.at(-56.5, -4, 0, 0.16)"),
])
patch(r"src\shared\MapV2.lua", [
    ("pack", "LaneBank = \"133299119916359\" }", "LaneBank = \"133299119916359\", Neon = \"%s\" } -- Neon: ring, running arcs and bar of the interaction spot markers (client/NeonRings)" % NEON_ID),
    ("edge", "\n\t-- glowing white bar along the front edge of the kick zone (Neon)\n\t{ \"KickZoneEdge\", 0, -0.25, 0, 1, PLAZA + 0.26 },",
     "\n\t-- (the glowing edge of the kick zone is the white neon outline drawn by client/NeonRings around the whole zone)"),
    ("c", "-- backdrop only; the Coach stands alone at (-59.5; -4), the UPGRADE pad at (-54; -4)", "-- backdrop only; the Coach stands alone at (-62.5; -4), the UPGRADE pad at (-56.5; -4)"),
])

# ---------------------------------------------------------------- server Training: lock on the stance, release only through "stop"
patch(r"src\server\Training.lua", [
    ("type", "tapSeq: number, bonus: number }\n", "tapSeq: number, bonus: number, locked: boolean, holdAt: number, walk: number, jumpH: number, jumpP: number }\n"),
    ("new", "tapSeq = 0, bonus = 0 }", "tapSeq = 0, bonus = 0, locked = false, holdAt = 0, walk = 16, jumpH = 7.2, jumpP = 50 }"),
    ("stopfn", "local function stop(player: Player)\n\tlocal s = sessionOf(player)\n",
     "-- LOCK (batch AC7 supplement): while training the character stands on the stance and cannot walk or jump. The server sets WalkSpeed and\n"
     "-- jump to 0 at once, lets the client glide the character onto the stance for a moment, then puts it there itself and anchors the root.\n"
     "-- Every step the position is checked; more than 1 stud off and it is put back. Only \"stop\" (the STOP TRAINING button), death, a reset or\n"
     "-- leaving releases the lock; on release the character is placed just outside the ring, facing the kick zone.\n"
     "local function bodyOf(player: Player): (Humanoid?, BasePart?)\n"
     "\tlocal char = player.Character\n"
     "\tlocal hum = char and char:FindFirstChildOfClass(\"Humanoid\")\n"
     "\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n"
     "\treturn hum, if root and root:IsA(\"BasePart\") then root else nil\n"
     "end\n\n"
     "local function lock(player: Player, s: Session, now: number)\n"
     "\tlocal hum = bodyOf(player)\n"
     "\tif hum then\n"
     "\t\tif hum.WalkSpeed > 0 then\n\t\t\ts.walk, s.jumpH, s.jumpP = hum.WalkSpeed, hum.JumpHeight, hum.JumpPower\n\t\tend\n"
     "\t\thum.WalkSpeed, hum.JumpHeight, hum.JumpPower = 0, 0, 0\n"
     "\tend\n"
     "\ts.locked, s.holdAt = true, now + 0.45\n"
     "end\n\n"
     "local function hold(player: Player, s: Session)\n"
     "\tlocal _, root = bodyOf(player)\n"
     "\tlocal plot = Plots.of(player)\n"
     "\tlocal cf = plot and TrainingTiers.spotCFrame(plot.index)\n"
     "\tif not root or not cf then\n\t\treturn\n\tend\n"
     "\tlocal off = Vector3.new(root.Position.X - cf.Position.X, 0, root.Position.Z - cf.Position.Z).Magnitude\n"
     "\tif off > 1 or not root.Anchored then\n"
     "\t\troot.AssemblyLinearVelocity = Vector3.zero\n"
     "\t\troot.CFrame = cf.Rotation + Vector3.new(cf.Position.X, root.Position.Y, cf.Position.Z)\n"
     "\t\troot.Anchored = true\n"
     "\tend\n"
     "end\n\n"
     "local function unlock(player: Player, s: Session)\n"
     "\tif not s.locked then\n\t\treturn\n\tend\n"
     "\ts.locked = false\n"
     "\tlocal hum, root = bodyOf(player)\n"
     "\tif hum then\n"
     "\t\thum.WalkSpeed, hum.JumpHeight, hum.JumpPower = s.walk, s.jumpH, s.jumpP\n"
     "\tend\n"
     "\tif root then\n"
     "\t\troot.Anchored = false\n"
     "\t\tlocal plot = Plots.of(player)\n"
     "\t\tlocal out = plot and TrainingTiers.exitCFrame(plot.index)\n"
     "\t\tif out and hum and hum.Health > 0 then\n"
     "\t\t\troot.CFrame = out.Rotation + Vector3.new(out.Position.X, root.Position.Y, out.Position.Z)\n"
     "\t\tend\n"
     "\tend\n"
     "end\n\n"
     "local function stop(player: Player)\n\tlocal s = sessionOf(player)\n\tunlock(player, s)\n"),
    ("step", "\t\tif now >= s.nextTap then -- offer a tap prompt",
     "\t\tlocal hum = bodyOf(player)\n"
     "\t\tif not hum or hum.Health <= 0 then -- died or reset: training ends (no teleport)\n"
     "\t\t\tstop(player)\n\t\t\tcontinue\n\t\tend\n"
     "\t\tif s.locked and now >= s.holdAt then\n\t\t\thold(player, s)\n\t\tend\n"
     "\t\tif now >= s.nextTap then -- offer a tap prompt"),
    ("start", "\t\ts.nextTap = s.lastRep + rng:NextNumber(TAP.intervalMin, TAP.intervalMax)\n", "\t\tlock(player, s, s.lastRep)\n\t\ts.nextTap = s.lastRep + rng:NextNumber(TAP.intervalMin, TAP.intervalMax)\n"),
    ("remove", "function Training.remove(player: Player)\n\tsessions[player] = nil\n", "function Training.remove(player: Player)\n\tlocal s = sessions[player]\n\tif s then\n\t\tunlock(player, s)\n\tend\n\tsessions[player] = nil\n"),
])

# ---------------------------------------------------------------- client Stations
cut(r"src\client\Stations.lua", "stance", "-- puts the local character on the stance, facing the wall", "-- TRAINING CAMERA:",
    "-- LOCKED TRAINING (batch AC7 supplement): when the server starts the training, the local character glides onto the stance (about 0.35 s,\n"
    "-- feet on the ground, facing the wall) and the movement controls are switched off (keyboard, thumbstick, jump, tap-to-move). The server also\n"
    "-- zeroes WalkSpeed / jump and anchors the root, so the lock does not depend on this client. Only STOP TRAINING (or death) ends it.\n"
    "local controls: any = nil\n"
    "local function setControls(on: boolean)\n"
    "\tif controls == nil then\n"
    "\t\tlocal ok, module = pcall(function()\n"
    "\t\t\treturn (require :: any)(player:WaitForChild(\"PlayerScripts\"):WaitForChild(\"PlayerModule\", 5))\n"
    "\t\tend)\n"
    "\t\tcontrols = if ok and module then module:GetControls() else false\n"
    "\tend\n"
    "\tif controls then\n"
    "\t\tif on then\n\t\t\tcontrols:Enable()\n\t\telse\n\t\t\tcontrols:Disable()\n\t\tend\n"
    "\tend\n"
    "end\n\n"
    "local function takeStance(cf: CFrame)\n"
    "\tlocal char = player.Character\n"
    "\tlocal root = char and char:FindFirstChild(\"HumanoidRootPart\")\n"
    "\tif not root or not root:IsA(\"BasePart\") then\n\t\treturn\n\tend\n"
    "\tlocal from = root.CFrame\n"
    "\tlocal goal = cf.Rotation + Vector3.new(cf.Position.X, root.Position.Y, cf.Position.Z)\n"
    "\tlocal t0 = os.clock()\n"
    "\tlocal conn: RBXScriptConnection\n"
    "\tconn = RunService.RenderStepped:Connect(function()\n"
    "\t\tlocal u = if UIMotion.reduced then 1 else math.clamp((os.clock() - t0) / 0.35, 0, 1)\n"
    "\t\tif root.Parent and not root.Anchored then\n"
    "\t\t\troot.AssemblyLinearVelocity = Vector3.zero\n"
    "\t\t\troot.CFrame = from:Lerp(goal, u * u * (3 - 2 * u))\n"
    "\t\tend\n"
    "\t\tif u >= 1 or not root.Parent or root.Anchored then\n\t\t\tconn:Disconnect()\n\t\tend\n"
    "\tend)\n"
    "end\n\n")
patch(r"src\client\Stations.lua", [
    ("stopbtn", "stopButton = button(\"STOP\", UDim2.fromOffset(300, 64), UDim2.new(0.5, 0, 1, -204), C.pink, function()",
     "stopButton = button(\"STOP TRAINING\", UDim2.fromOffset(380, 72), UDim2.new(0.5, 0, 1, -204), C.pink, function()"),
    ("tappos", "pos = UDim2.new(0.5, 230, 0.56, 0)", "pos = UDim2.new(0.5, 300, 0.5, 0)"),
    ("handler", "\t\t\ttakeStance(cf)\n\t\t\ttrainingCamera(cf)\n\t\telse\n\t\t\ttrainingCamera(nil)\n",
     "\t\t\tsetControls(false)\n\t\t\ttakeStance(cf)\n\t\t\ttrainingCamera(cf)\n\t\telse\n\t\t\tsetControls(true)\n\t\t\ttrainingCamera(nil)\n"),
    ("static", "\tlocal st, sell = TrainingTiers.Spot, TrainingTiers.Sell -- the rings, the kiosk and the labels are drawn by client/TrainingSpot\n",
     "\tlocal st, sell = TrainingTiers.Spot, TrainingTiers.Sell -- the rings, the kiosk and the labels are drawn by client/TrainingSpot\n"
     "\t-- NEON MARKERS of the shared stand-in spots (the per-pitch ones are made by client/TrainingSpot). Each marker has exactly the size the code checks:\n"
     "\t-- Coach / Shop / Belt Up: a ring of radius MapKit.SpotOpen; the kick zone: its rectangle (Balance.KickZone).\n"
     "\tlocal SPOT_COLORS = { coach = Color3.fromHex(\"FFA53A\"), shop = Color3.fromHex(\"FF8AD8\"), temple = Color3.fromHex(\"FF7A1F\") }\n"
     "\tfor key, at in pairs(MapKit.Spots) do\n"
     "\t\tNeonRings.circle(Vector3.new(at.X, MapKit.GroundY + 0.14, at.Z), MapKit.SpotOpen, SPOT_COLORS[key] or Color3.new(1, 1, 1))\n"
     "\tend\n"
     "\tlocal zone = Balance.KickZone\n"
     "\tNeonRings.rect(CFrame.new(zone.X, MapKit.GroundY + 0.39, (zone.Back + zone.Front) / 2), zone.HalfWidth * 2, zone.Front - zone.Back, Color3.new(1, 1, 1))\n"),
    ("req", "local TrainingSpot = require(script.Parent.TrainingSpot)\n", "local TrainingSpot = require(script.Parent.TrainingSpot)\nlocal NeonRings = require(script.Parent.NeonRings)\n"),
    ("hd", "--     Standing still in the ring starts training (server clock, 1 rep per second): the character is placed on the stance facing the wall;\n",
     "--     Stepping into the neon ring starts training (server clock, 1 rep per second): the character glides onto the stance facing the wall and is locked there;\n"),
])

# ---------------------------------------------------------------- client TrainingSpot: neon rings instead of the dashed rings
patch(r"src\client\TrainingSpot.lua", [
    ("req", "local UIStyle = require(script.Parent.UIStyle)\n", "local UIStyle = require(script.Parent.UIStyle)\nlocal NeonRings = require(script.Parent.NeonRings)\n"),
    ("cols", "local RING_COLOR = Color3.new(1, 1, 1) -- white dashed ring around the stance",
     "-- neon markers (client/NeonRings) of the local player's own pitch: training cyan, upgrade yellow, sell green. Other pitches show none.\n"
     "local NEON_TRAIN, NEON_UPGRADE, NEON_SELL = Color3.fromHex(\"39D8FF\"), Color3.fromHex(\"FFC531\"), Color3.fromHex(\"4BE36A\")\n"
     "local neon: { [number]: { any } } = {}"),
    ("clear", "\tspot.folder:ClearAllChildren()\n", "\tfor _, marker in ipairs(neon[spot.index] or {}) do\n\t\tmarker:destroy()\n\tend\n\tneon[spot.index] = {}\n\tspot.folder:ClearAllChildren()\n"),
    ("ring", "\tdashedRing(ground, S.Radius, RING_COLOR, \"TrainingRing\", spot.folder)\n",
     "\tneon[spot.index] = neon[spot.index] or {}\n"
     "\tif owner == player then -- the neon ring IS the trigger area (radius S.Radius)\n"
     "\t\ttable.insert(neon[spot.index], NeonRings.circle(ground, S.Radius, NEON_TRAIN))\n"
     "\tend\n"),
    ("disc", "\t\tspot.padLabel = billboard(pad + Vector3.new(0, 4.2, 0), 320, 56, Color3.new(1, 1, 1), spot.folder)\n",
     "\t\ttable.insert(neon[spot.index], NeonRings.circle(Vector3.new(pad.X, ground.Y, pad.Z), S.PadRadius, NEON_UPGRADE))\n"
     "\t\tspot.padLabel = billboard(pad + Vector3.new(0, 4.2, 0), 320, 56, Color3.new(1, 1, 1), spot.folder)\n"),
    ("sell", "\t\tdashedRing(sellAt, TrainingTiers.Sell.Radius, SELL_COLOR, \"SellRing\", spot.folder)\n",
     "\t\ttable.insert(neon[spot.index], NeonRings.circle(sellAt, TrainingTiers.Sell.Radius, NEON_SELL))\n"),
    ("sellcol", "Color3.fromHex(\"FF9A8F\"), spot.folder)\n\t\tsellLabel.Text = \"SELL\"", "NEON_SELL, spot.folder)\n\t\tsellLabel.Text = \"SELL\""),
])
print("patched")
