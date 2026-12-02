# Batch AC9 part 2: reduced HUD in the kick stance, pitch cut after Discovery, bench message. Prints NOT FOUND for any miss.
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
        text = text.replace(old, new, 1)
    save(rel, text)


# ---------------------------------------------------------------- server: the recruit result also says which pad and how full the bench is
patch(r"src\server\Team.lua", [
    ("slotvar", "\tlocal placed = false\n\tfor slot = 1, team.unlocked do", "\tlocal placed = false\n\tlocal placedSlot: number? = nil\n\tfor slot = 1, team.unlocked do"),
    ("slotset", "\t\t\tteam.slots[slot] = id\n\t\t\tplaced = true\n", "\t\t\tteam.slots[slot] = id\n\t\t\tplaced = true\n\t\t\tplacedSlot = slot\n"),
    ("ret", "placed = placed, sold = sold, club = clubIndex }", "placed = placed, slot = placedSlot, bench = benchCount(team), sold = sold, club = clubIndex }"),
])

# ---------------------------------------------------------------- PlotView: a figure can pop (jump) once
patch(r"src\client\PlotView.lua", [
    ("type", "ball: BasePart?, rainbow: boolean }", "ball: BasePart?, rainbow: boolean, popT: number? }"),
    ("pop", "function PlotView.init()\n",
     "-- the figure on this pad jumps once (batch AC9: the new footballer pops up during the pitch cut)\n"
     "function PlotView.pop(pad: BasePart)\n"
     "\tlocal f = figures[pad]\n"
     "\tif f then\n"
     "\t\tf.popT = os.clock()\n"
     "\tend\n"
     "end\n\n"
     "function PlotView.init()\n"),
    ("loop", "\t\t\t\tlocal cfs, ballCF = pose(f, now * 1 + f.phase)\n",
     "\t\t\t\tlocal cfs, ballCF = pose(f, now * 1 + f.phase)\n"
     "\t\t\t\tlocal popT = f.popT\n"
     "\t\t\t\tif popT then\n"
     "\t\t\t\t\tlocal k = (now - popT) / 0.42\n"
     "\t\t\t\t\tif k >= 1 then\n"
     "\t\t\t\t\t\tf.popT = nil\n"
     "\t\t\t\t\telse\n"
     "\t\t\t\t\t\tlocal up = Vector3.new(0, math.sin(k * math.pi) * 2.4, 0)\n"
     "\t\t\t\t\t\tfor i = 1, #cfs do\n"
     "\t\t\t\t\t\t\tcfs[i] += up\n"
     "\t\t\t\t\t\tend\n"
     "\t\t\t\t\t\tif ballCF then\n"
     "\t\t\t\t\t\t\tballCF += up\n"
     "\t\t\t\t\t\tend\n"
     "\t\t\t\t\tend\n"
     "\t\t\t\tend\n"),
])

# ---------------------------------------------------------------- PowerBar: kick focus (reduced HUD while standing in the kick zone)
patch(r"src\client\PowerBar.lua", [
    ("groupdef",
     "\ttable.insert(groups, { obj = obj, home = obj.Position, away = away, modes = set })\nend\n",
     "\ttable.insert(groups, { obj = obj, home = obj.Position, away = away, modes = set })\n"
     "\tif not set.kick and set.main then\n"
     "\t\tCollectionService:AddTag(obj, \"HideInKick\") -- batch AC9: main HUD frames that leave while the player stands in the kick zone\n"
     "\tend\nend\n"),
    ("groupvars", "local groups: {", "local CollectionService = game:GetService(\"CollectionService\")\nlocal hudMode = \"main\"\nlocal kickFocus = false -- true while the player stands in the kick zone: only Power and the KICK button stay\nlocal groups: {"),
    ("setmode",
     "function PowerBar.setMode(mode: string)\n\tlocal n = 0\n\tfor _, g in ipairs(groups) do\n\t\tlocal show = g.modes[mode] == true\n",
     "function PowerBar.setMode(mode: string)\n\thudMode = mode\n\tlocal n = 0\n\tfor _, g in ipairs(groups) do\n"
     "\t\tlocal show = g.modes[mode] == true and not (kickFocus and CollectionService:HasTag(g.obj, \"HideInKick\"))\n"),
    ("focus", "function PowerBar.start(serverT0: number)\n",
     "-- KICK FOCUS (batch AC9): every frame tagged \"HideInKick\" slides away while the player stands in the kick zone, and comes back when the\n"
     "-- Discovery scene / result card closes or the player steps off the zone. Only visibility changes: no button logic is touched.\n"
     "function PowerBar.setFocus(on: boolean)\n"
     "\tif kickFocus == on then\n\t\treturn\n\tend\n"
     "\tkickFocus = on\n"
     "\tfor _, obj in ipairs(CollectionService:GetTagged(\"HideInKick\")) do -- tagged frames of other modules (not sliding groups)\n"
     "\t\tlocal known = false\n"
     "\t\tfor _, g in ipairs(groups) do\n\t\t\tif g.obj == obj then\n\t\t\t\tknown = true\n\t\t\t\tbreak\n\t\t\tend\n\t\tend\n"
     "\t\tif not known and obj:IsA(\"GuiObject\") then\n"
     "\t\t\tif on then\n"
     "\t\t\t\tobj:SetAttribute(\"KickHidden\", obj.Visible)\n"
     "\t\t\t\tobj.Visible = false\n"
     "\t\t\telseif obj:GetAttribute(\"KickHidden\") == true then\n"
     "\t\t\t\tobj.Visible = true\n"
     "\t\t\t\tobj:SetAttribute(\"KickHidden\", nil)\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\tend\n"
     "\tif hudMode == \"main\" then\n\t\tPowerBar.setMode(\"main\")\n\tend\n"
     "end\n\n"
     "function PowerBar.start(serverT0: number)\n"),
])

# ---------------------------------------------------------------- main client script
patch(r"src\client\KKEClient.client.lua", [
    ("req", "local Letterbox = require(script.Letterbox)\n", "local Letterbox = require(script.Letterbox)\nlocal PitchCut = require(script.PitchCut)\n"),
    ("var", "local busy, charging, wantRelease = false, false, false\n",
     "local busy, charging, wantRelease = false, false, false\nlocal hudAfterKick = false -- the full HUD came back after a kick; it stays until the player leaves the kick zone and enters again\n"),
    ("cut", "\t\tLetterbox.flash() -- white flash as the Discovery scene closes (batch AC7)\n",
     "\t\tLetterbox.flash() -- white flash as the Discovery scene closes (batch AC7)\n"
     "\t\tlocal rec = res.recruit\n"
     "\t\tif rec.placed and typeof(rec.slot) == \"number\" then\n"
     "\t\t\ttask.wait(0.2) -- under the flash\n"
     "\t\t\tPitchCut.play(rec.slot) -- camera cut to the own pitch: the new footballer pops up on its pad (batch AC9)\n"
     "\t\telseif not (rec.sold and rec.sold.self) and typeof(rec.bench) == \"number\" then\n"
     "\t\t\tGameUI.banner((\"Added to bench (%d/%d)\"):format(rec.bench, Econ.BenchSize), nil, 2, 0.24)\n"
     "\t\tend\n"),
    ("after", "\tPowerBar.setMode(\"main\")\n\twhile kickPlaying do -- wait for the recovery motion",
     "\thudAfterKick = true\n\tPowerBar.setFocus(false) -- the full HUD returns once the Discovery scene and the result card are closed (batch AC9)\n"
     "\tPowerBar.setMode(\"main\")\n\twhile kickPlaying do -- wait for the recovery motion"),
    ("watch", "\t\t\tif not busy and on ~= was then\n\t\t\t\twas = on\n",
     "\t\t\tif not on then\n\t\t\t\thudAfterKick = false\n\t\t\tend\n"
     "\t\t\tif not busy then\n\t\t\t\tPowerBar.setFocus(on and not hudAfterKick) -- reduced HUD in the kick stance (batch AC9)\n\t\t\tend\n"
     "\t\t\tif not busy and on ~= was then\n\t\t\t\twas = on\n"),
])
print("patched")
