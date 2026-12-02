import io

ROOT = "F:\\KungfuKick\\src\\"


def patch(rel, pairs):
    p = ROOT + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", rel)


patch("client\\BallSim.lua", [
    ("local distEvent = { z = 0, wall = 1, v = 0 }\n",
     "local distEvent = { z = 0, wall = 1, v = 0 }\n"
     "-- batch AF2 (client/ImpactFX): LIVE STATE of the ball, one table reused every frame: kick (counts the kicks), active, x / floor (as drawn),\n"
     "-- zr (real lane z; drawn at zr - Lane.originZ), ground (rolling or touching the ground), speed (studs/s as shown).\n"
     "BallSim.Live = { kick = 0, active = false, x = 0, zr = 0, floor = 0.2, ground = false, speed = 0 }\n"
     "-- CAMERA IMPULSE from an effect: shake (same unit as the kick shake; The Wall = 1.3), extra field of view in degrees (fades out),\n"
     "-- hit-stop in seconds (ball and camera stand still). The kick loop takes them on its next frame; the strongest of a frame wins.\n"
     "local camKick = { shake = 0, fov = 0, stop = 0 }\n"
     "function BallSim.impulse(shake: number, fov: number, stop: number)\n"
     "\tcamKick.shake = math.max(camKick.shake, shake)\n"
     "\tcamKick.fov = math.max(camKick.fov, fov)\n"
     "\tcamKick.stop = math.max(camKick.stop, stop)\n"
     "end\n"),
    ("\t\t\tspecial = outcome.special == true,\n\t\t\tsecretTier = nil,\n",
     "\t\t\tspecial = outcome.special == true,\n\t\t\tsecretTier = nil,\n"
     "\t\t\tcurl = plan.curl or 0, -- batch AF2: trail colour side, world, flat direction of the ball\n"
     "\t\t\tworld = plan.world or 1,\n"
     "\t\t\tdirection = flatDir,\n"),
    ("\tlocal function contact(kind: string, index: number, vertical: number, horizontal: number)\n",
     "\tlocal flatDir = Vector3.zAxis\n\tlocal function contact(kind: string, index: number, vertical: number, horizontal: number)\n"),
    ("\tlocal renderPos = startPos\n\tlocal done = false\n",
     "\tlocal renderPos = startPos\n\tlocal done = false\n"
     "\tlocal live = BallSim.Live\n\tlive.kick += 1\n\tlive.active, live.ground, live.floor = true, false, groundY - F.BallRadius\n"
     "\tcamKick.shake, camKick.fov, camKick.stop = 0, 0, 0\n\tlocal fovKick = 0\n"),
    ("\t\tlocal rdt = RunService.RenderStepped:Wait() * slowRate() -- /kk slow: slows the show down to inspect effects\n",
     "\t\tlocal rdt = RunService.RenderStepped:Wait() * slowRate() -- /kk slow: slows the show down to inspect effects\n"
     "\t\tif camKick.stop > 0 then -- batch AF2: hit-stop asked by the impact effect of the last frame\n"
     "\t\t\tlocal t0, hold = os.clock(), camKick.stop\n\t\t\tcamKick.stop = 0\n"
     "\t\t\twhile os.clock() - t0 < hold and ball.Parent do\n\t\t\t\tRunService.RenderStepped:Wait()\n\t\t\tend\n\t\tend\n"),
    ("\t\t\t\tlocal k = math.clamp(v * scale / 140, 0.45, 1.5)\n"
     "\t\t\t\tlocal ground = Vector3.new(x, groundY - F.BallRadius + 0.2, z - Lane.originZ)\n"
     "\t\t\t\tif VfxKit.live() < VfxKit.Cap then\n",
     "\t\t\t\t-- batch AF2: client/ImpactFX listens to the contact and plays the impact by strength; this dust is only the fallback without it\n"
     "\t\t\t\tlocal k = math.clamp(v * scale / 140, 0.45, 1.5)\n"
     "\t\t\t\tlocal ground = Vector3.new(x, groundY - F.BallRadius + 0.2, z - Lane.originZ)\n"
     "\t\t\t\tif #listeners == 0 and VfxKit.live() < VfxKit.Cap then\n"),
    ("\t\t\t\tshake = math.max(shake, 0.25 * k)\n",
     "\t\t\t\tif #listeners == 0 then\n\t\t\t\t\tshake = math.max(shake, 0.25 * k)\n\t\t\t\tend\n"),
    ("\t\tprevPos = renderPos\n",
     "\t\tprevPos = renderPos\n"
     "\t\tif math.abs(flyDir.X) + math.abs(flyDir.Z) > 0.05 then\n\t\t\tflatDir = Vector3.new(flyDir.X, 0, flyDir.Z).Unit\n\t\tend\n"
     "\t\tlive.x, live.zr, live.speed = x, z, v * scale\n\t\tlive.ground = leg.dir > 0 and y <= groundY + 0.05\n"),
    ("\t\tshake = math.max(shake - rdt * 2.5, 0)\n",
     "\t\tif camKick.shake > 0 or camKick.fov > 0 then\n\t\t\tshake = math.max(shake, camKick.shake)\n\t\t\tfovKick = math.max(fovKick, camKick.fov)\n"
     "\t\t\tcamKick.shake, camKick.fov = 0, 0\n\t\tend\n\t\tfovKick *= math.exp(-rdt * 3)\n"
     "\t\tshake = math.max(shake - rdt * 2.5, 0)\n"),
    ("\t\t\tcamera.FieldOfView += (wantFov - camera.FieldOfView) * math.clamp(rdt * 8, 0, 1)\n",
     "\t\t\tcamera.FieldOfView += (wantFov + fovKick - camera.FieldOfView) * math.clamp(rdt * (if fovKick > 0.5 then 18 else 8), 0, 1)\n"),
    ("\tcontact(\"stop\", arcIndex, 0, 0)\n",
     "\tcontact(\"stop\", arcIndex, 0, 0)\n\tlive.active, live.ground = false, false\n"),
    ("\tif VfxKit.live() < VfxKit.Cap and outcome.legs[#outcome.legs].result ~= \"wall\" then\n",
     "\tif #listeners == 0 and VfxKit.live() < VfxKit.Cap and outcome.legs[#outcome.legs].result ~= \"wall\" then\n"),
])

patch("client\\init.client.lua", [
    ("local KickVFX = require(script.KickVFX)\n",
     "local KickVFX = require(script.KickVFX)\nlocal ImpactFX = require(script.ImpactFX)\n"
     "-- batch AF2: ground impact by strength. Sound: the existing brick sounds on the strong levels (there is no dedicated big boom yet)\n"
     "ImpactFX.init(function(level: number, index: number)\n"
     "\tif index > 1 and level < 3 then\n\t\treturn\n\tend\n"
     "\tif level >= 5 then\n\t\tSFX.play(\"boss_break\", { gain = 0.9 })\n"
     "\telseif level == 4 then\n\t\tSFX.play(\"break_brick\", { gain = 0.9 })\n"
     "\telseif level == 3 then\n\t\tSFX.play(\"crack_brick\", { gain = 0.9 })\n\tend\nend)\n"),
    ("\telseif c.cmd == \"hold\" then\n",
     "\telseif c.cmd == \"impact\" then -- the next kick's first ground contact plays this impact level\n"
     "\t\tImpactFX.force(c.level)\n\t\tPowerBar.setResult((\"[DEV] next kick: ground impact level %d\"):format(c.level))\n"
     "\telseif c.cmd == \"hold\" then\n"),
])

patch("server\\DevCommands.lua", [
    ("\t\telseif cmd == \"slow\" then\n",
     "\t\telseif cmd == \"impact\" then -- visual check only: ground impact level 1-5 on the next kick's first landing\n"
     "\t\t\tnote:FireClient(player, { cmd = \"impact\", level = math.clamp(math.floor(tonumber(a) or 1), 1, 5) })\n\t\t\treturn\n"
     "\t\telseif cmd == \"slow\" then\n"),
])
