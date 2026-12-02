# batch AF4: client/init (tee squash by strength, the model's show time for the safety net, /kk strobe) and a Strobe fix
p = r"F:\KungfuKick\src\client\Strobe.lua"
s = open(p, encoding="utf-8").read()
a = "\tused += 1\n\tpx[used], py[used], pz[used] = x, y, zr\n\tdrawnOrigin = Lane.originZ\n"
assert s.count(a) == 1
s = s.replace(a, "\tif drawnOrigin ~= Lane.originZ then\n\t\tredraw()\n\tend\n\tused += 1\n\tpx[used], py[used], pz[used] = x, y, zr\n")
open(p, "w", encoding="utf-8", newline="\n").write(s)
p = r"F:\KungfuKick\src\client\init.client.lua"
s = open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:50])
    s = s.replace(a, b)


rep("local leavable, leaving = false, false\n", "local leavable, leaving = false, false\n-- batch AF4 (Features.FlightV2): how flat the ball is pressed on the foot in the hit-stop of this kick (nil = the value of KickVFX)\nlocal teeSquash: number? = nil\n")
rep("\tlocal hold, squash = fx.impact(ballPos, dir)\n", "\tlocal hold, squash = fx.impact(ballPos, dir)\n\tlocal bulge = 0.5\n\tif teeSquash then -- flatter with the strength of the kick; the other two axes swell as in the secret cutscene (0.8 against 0.62)\n\t\tsquash, bulge = teeSquash, 0.44\n\tend\n")
rep("tee.Size = Vector3.new(1 + (1 - sq) * 0.5, 1 + (1 - sq) * 0.5, sq) * teeBase", "tee.Size = Vector3.new(1 + (1 - sq) * bulge, 1 + (1 - sq) * bulge, sq) * teeBase")
rep("\tKickVFX.color = PowerBar.chargeColor", "\tteeSquash = nil\n\tif Features.FlightV2 and typeof(o.flight) == \"table\" then\n\t\tteeSquash = if secretTier > 0 then 0.34 elseif o.special then 0.38 else ({ 0.80, 0.68, 0.56, 0.45 })[math.clamp(res.ri, 1, 4)]\n\tend\n\tKickVFX.color = PowerBar.chargeColor")
rep("\ttask.delay((tonumber(o.time) or 0) / math.max(tonumber(o.scale) or 1, 1) + 3, function()", "\tlocal showTime = (tonumber(o.time) or 0) / math.max(tonumber(o.scale) or 1, 1)\n\tif Features.FlightV2 and typeof(o.flight) == \"table\" then\n\t\tshowTime = (tonumber(o.flight.T) or showTime) + (if o.wall then 1.1 else 0) -- batch AF4: the model's time, as on the server\n\tend\n\ttask.delay(showTime + 3, function()")
rep("\tif c.cmd == \"slow\" then\n", "\tif c.cmd == \"strobe\" then -- [DEV] batch AF4: ghost balls along the flight path\n\t\tStrobe.set(c.on == true)\n\t\tPowerBar.setResult(if c.on then \"[DEV] strobe on: a ghost ball every 0.1 s\" else \"[DEV] strobe off\")\n\telseif c.cmd == \"slow\" then\n")
rep("local BallSim = require(script.BallSim)\n", "local BallSim = require(script.BallSim)\nlocal Strobe = require(script.Strobe)\n")
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
