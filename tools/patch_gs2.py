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
        ("Features.GateSmash = true\n",
         "Features.GateSmash = true\n"
         "-- GATE SMASH, SECOND LOOK (batch GS2, needs GateSmash): the broken part is replaced by a lattice of 2 x 4 / 2 x 2 bricks in its own\n"
         "-- colours that tears open from the crossing point, thick shock rings, streaks and a light camera shake (client/GateBurst; needs the\n"
         "-- template FXBrick4 of tools\\BuildGateBricks.lua). false = the first look of batch GS1.\n"
         "Features.GateSmashV2 = false\n"),
    ]),
    patch(SRC + "client\\GateSmash.lua", [
        ("local BallSim = require(script.Parent.BallSim)\n",
         "local BallSim = require(script.Parent.BallSim)\nlocal GateBurst = require(script.Parent.GateBurst)\n"),
        # world x range of the hidden beam segment (second look)
        ("\tlocal split = false\n\tif model then\n",
         "\tlocal split = false\n\tlocal wx0, wx1 = x0, x1 -- world x of the same rectangle (second look)\n\tif model then\n"),
        ("\t\t\t\tx0, x1 = c.X - p.Size.X / 2, c.X + p.Size.X / 2\n",
         "\t\t\t\tx0, x1 = c.X - p.Size.X / 2, c.X + p.Size.X / 2\n"
         "\t\t\t\twx0, wx1 = p.Position.X - p.Size.X / 2, p.Position.X + p.Size.X / 2\n"),
        ("\tlocal n = if low then 8 else PIECES\n"
         "\tlocal nearN = math.floor(n * 0.45)\n"
         "\tlocal cx, cy = math.clamp(hx, x0, x1), math.clamp(hy - gy, y0, y1)\n"
         "\tfor i = 1, n do\n",
         "\tlocal n = if low then 8 else PIECES\n"
         "\tlocal nearN = math.floor(n * 0.45)\n"
         "\tlocal cx, cy = math.clamp(hx, x0, x1), math.clamp(hy - gy, y0, y1)\n"
         "\tlocal v2 = Features.GateSmashV2 and GateBurst.ready() and (split or kind == \"board\")\n"
         "\tif v2 then -- batch GS2: a lattice of bricks stands where the part was, then tears open (client/GateBurst)\n"
         "\t\tif kind ~= \"beam\" then\n"
         "\t\t\twx0, wx1 = x0, x1\n"
         "\t\tend\n"
         "\t\tn = GateBurst.burst(kind, wx0, wx1, y0, y1, if kind == \"beam\" then hz + 0.75 else hz, hx, hy, dir, speed, main, trail, low, if low then BACK_AFTER_WEAK else BACK_AFTER)\n"
         "\tend\n"
         "\tfor i = 1, if v2 then 0 else n do\n"),
        ("\tif not low then\n\t\tnextRing = nextRing % RINGS + 1\n",
         "\tif not low and not v2 then\n\t\tnextRing = nextRing % RINGS + 1\n"),
        ("\tif smashed == 1 then\n\t\tBallSim.impulse(0, 2, 0) -- the field of view bumps by 2 degrees on the first gate of a kick only; no hit-stop\n\tend\n",
         "\tif v2 then -- a light shake on every broken gate (about 0.3 studs, gone in 0.15 s), weaker on the 2nd, 3rd ...; FOV bump on the first only\n"
         "\t\tBallSim.impulse(0.3 * 0.7 ^ math.min(smashed - 1, 4), if smashed == 1 then 2 else 0, 0)\n"
         "\telseif smashed == 1 then\n\t\tBallSim.impulse(0, 2, 0) -- the field of view bumps by 2 degrees on the first gate of a kick only; no hit-stop\n\tend\n"),
        ("split=%s low=%s pieces=%d sound=%s\"):format(total, zone, kind, hx, hy - gy, tostring(split), tostring(low), n, name))",
         "split=%s low=%s pieces=%d sound=%s v2=%s\"):format(total, zone, kind, hx, hy - gy, tostring(split), tostring(low), n, name, tostring(v2)))"),
        ("\t\tready = true\n\t\tBallSim.onStep = GateSmash.step\n",
         "\t\tif Features.GateSmashV2 then\n\t\t\tGateBurst.init() -- false (template missing): the first look stays\n\t\tend\n"
         "\t\tready = true\n\t\tBallSim.onStep = GateSmash.step\n"),
    ]),
    patch(SRC + "client\\BallTrail.lua", [
        ("\tlocal color = if tint then Color3.new(tint.R * 0.55, tint.G * 0.55, tint.B * 0.55) else (if curl == 0 then IVORY elseif curl > 0 then CYAN else ORANGE)\n",
         "\t-- batch GS2: an orange tint (secret tier 2) is drawn from a deeper orange, at 45% for the body, or Neon shows it as yellow\n"
         "\tif tint and tint.R > 0.9 and tint.B < 0.25 and tint.G > tint.R * 0.5 and tint.G < tint.R * 0.75 then\n"
         "\t\ttint = Color3.fromRGB(255, 96, 16)\n"
         "\tend\n"
         "\tlocal dim = if tint and tint.G < 0.4 then 0.45 else 0.55\n"
         "\tlocal color = if tint then Color3.new(tint.R * dim, tint.G * dim, tint.B * dim) else (if curl == 0 then IVORY elseif curl > 0 then CYAN else ORANGE)\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
