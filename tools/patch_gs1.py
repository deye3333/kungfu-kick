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
        ("Features.SecretShots = false\n",
         "Features.SecretShots = false\n"
         "-- GATE SMASH (batch GS1): a ball that flies into the sign board or the beam of a zone gate breaks it (client/GateSmash: picture and\n"
         "-- sound on the kicker's device only, the distance is not touched). false = the ball passes through the gate as before.\n"
         "Features.GateSmash = false\n"),
    ]),
    patch(SRC + "client\\BallSim.lua", [
        ("BallSim.Live = { kick = 0, active = false, x = 0, zr = 0, floor = 0.2, ground = false, speed = 0 }\n",
         "BallSim.Live = { kick = 0, active = false, x = 0, zr = 0, floor = 0.2, ground = false, speed = 0 }\n"
         "-- batch GS1 (client/GateSmash): called on every frame of a flight with the DRAWN ball: x, y, real lane z, speed as shown, kick counter,\n"
         "-- trail tint of the kick (nil = the plain trail). Picture only.\n"
         "BallSim.onStep = nil :: ((number, number, number, number, number, Color3?) -> ())?\n"),
        ("\t\tlive.x, live.zr, live.speed = x, z, v * scale\n",
         "\t\tlive.x, live.zr, live.speed = x, z, v * scale\n"
         "\t\tif BallSim.onStep then\n\t\t\tBallSim.onStep(x, y, z, v * scale, live.kick, plan.trailTint)\n\t\tend\n"),
    ]),
    patch(SRC + "client\\ZoneScenery.lua", [
        ("-- focus = DRAW position of the ball along the lane (0 at the kick zone); originZ = Lane.originZ; world = current world\n",
         "-- the gate of a zone if it has been built (batch GS1: client/GateSmash hides its board / beam for a moment)\n"
         "function ZoneScenery.gateModel(zone: number): Model?\n"
         "\tlocal gate = gates[zone]\n"
         "\treturn if gate and gate.key ~= \"hidden\" then gate.model else nil\n"
         "end\n\n"
         "-- focus = DRAW position of the ball along the lane (0 at the kick zone); originZ = Lane.originZ; world = current world\n"),
    ]),
    patch(SRC + "client\\init.client.lua", [
        ("local ImpactFX = require(script.ImpactFX)\n",
         "local ImpactFX = require(script.ImpactFX)\nlocal GateSmash = require(script.GateSmash)\nGateSmash.init()\n"),
        ("\telseif c.cmd == \"hold\" then\n",
         "\telseif c.cmd == \"gate\" then -- [DEV] a picture-only ball through the nearest zone gate at this height\n"
         "\t\tPowerBar.setResult(\"[DEV] \" .. GateSmash.demo(c.height))\n"
         "\telseif c.cmd == \"hold\" then\n"),
    ]),
    patch(SRC + "server\\DevCommands.lua", [
        (" \u00b7 impact 1-5|test", " \u00b7 impact 1-5|test \u00b7 gate <height>"),
        ("\t\telseif cmd == \"impact\" then -- visual check only",
         "\t\telseif cmd == \"gate\" then -- visual check only: a picture ball through the nearest zone gate at this height (client/GateSmash)\n"
         "\t\t\tnote:FireClient(player, { cmd = \"gate\", height = math.clamp(math.floor(tonumber(a) or 25), 1, 200) })\n"
         "\t\t\treturn\n"
         "\t\telseif cmd == \"impact\" then -- visual check only"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
