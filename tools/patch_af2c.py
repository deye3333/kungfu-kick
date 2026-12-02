import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p)


patch("F:\\KungfuKick\\src\\client\\BallSim.lua", [
    ("-- hit-stop in seconds (ball and camera stand still). The kick loop takes them on its next frame; the strongest of a frame wins.\n"
     "local camKick = { shake = 0, fov = 0, stop = 0 }\n"
     "function BallSim.impulse(shake: number, fov: number, stop: number)\n",
     "-- hit-stop in seconds (ball and camera stand still), linger in seconds (the chase camera stays where it is while the ball flies on, then\n"
     "-- catches up: the landing spot stays in view). The kick loop takes them on its next frame; the strongest of a frame wins.\n"
     "local camKick = { shake = 0, fov = 0, stop = 0, linger = 0 }\n"
     "function BallSim.impulse(shake: number, fov: number, stop: number, linger: number?)\n"
     "\tcamKick.linger = math.max(camKick.linger, linger or 0)\n"),
    ("\tcamKick.shake, camKick.fov, camKick.stop = 0, 0, 0\n\tlocal fovKick = 0\n",
     "\tcamKick.shake, camKick.fov, camKick.stop, camKick.linger = 0, 0, 0, 0\n\tlocal fovKick, lingerT, camLag = 0, 0, 0\n"),
    ("\t\tcamBack += (12 + math.min(hs * 0.012, 4) - camBack) * math.clamp(rdt * 4, 0, 1)\n",
     "\t\tcamBack += (12 + math.min(hs * 0.012, 4) - camBack) * math.clamp(rdt * 4, 0, 1)\n"
     "\t\tif camKick.linger > 0 then\n\t\t\tlingerT = math.max(lingerT, camKick.linger)\n\t\t\tcamKick.linger = 0\n\t\tend\n"
     "\t\tif lingerT > 0 then -- batch AF2: the camera stays behind for a moment (at most 45 studs), then catches up\n"
     "\t\t\tlingerT -= rdt\n\t\t\tcamLag = math.min(camLag + hs * rdt, 45)\n"
     "\t\telse\n\t\t\tcamLag *= math.exp(-rdt * 3.5)\n\t\tend\n"),
    ("\t\tlocal chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - camBack)\n",
     "\t\tlocal chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - camBack - camLag)\n"),
])
patch("F:\\KungfuKick\\src\\client\\ImpactFX.lua", [
    ("local ImpactFX = {}\n",
     "local ImpactFX = {}\n-- the chase camera stays at the landing spot for a moment on the stronger levels (seconds per level); false = off\n"
     "ImpactFX.Linger = { 0, 0.05, 0.12, 0.22, 0.35 } :: { number } | false\n"),
    ("\t\tBallSim.impulse(shake, fov, stop)",
     "\t\tlocal linger = ImpactFX.Linger\n\t\tBallSim.impulse(shake, fov, stop, if linger then linger[math.clamp(level, 1, 5)] else 0)"),
])
