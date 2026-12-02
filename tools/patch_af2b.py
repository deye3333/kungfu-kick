import io

p = "F:\\KungfuKick\\src\\client\\ImpactFX.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80])
    s = s.replace(a, b)


# the effect keeps moving during the hit-stop (ball and camera stand still, the ground erupts)
rep("local freezeUntil = 0\n", "")
rep("""		if os.clock() < freezeUntil then
			sdt = 0 -- hit-stop: the effect stands still together with the ball
		end
""", "")
rep("""		BallSim.impulse(shake, fov, stop)
		if stop > 0 then
			freezeUntil = os.clock() + stop
		end
""", """		BallSim.impulse(shake, fov, stop) -- during the hit-stop the ball and the camera stand still while the effect keeps moving
""")
# forward carry: the debris is thrown along with the ball, so it stays in the chase view for a moment
rep("-- same colours as client/BallTrail", """-- CARRY: the chase camera passes the landing spot in about 0.1 s, so dust, chips and thrown bricks keep a share of the ball's speed and fly
-- along the lane with it (cx, cz = that velocity, set by ImpactFX.play)
local cx, cz = 0, 0
-- same colours as client/BallTrail""")
rep("math.cos(a) * reach * 3, rnd(1, 4), math.sin(a) * reach * 3, size * 0.6",
    "math.cos(a) * reach * 3 + cx * 1.2, rnd(1, 4), math.sin(a) * reach * 3 + cz * 1.2, size * 0.6")
rep("""		local l = len * rnd(0.75, 1.1)
		local it = grow("Crack\"""".replace('\\"', '"'), """		local l = len * rnd(0.75, 1.1) * (1 + 0.6 * math.max(math.cos(a) * fx + math.sin(a) * fz, 0)) -- longer ahead of the ball
		local it = grow("Crack\"""".replace('\\"', '"'))
rep("local function cracks(n: number,", "local fx, fz = 0, 1 -- flat direction of the ball\nlocal function cracks(n: number,")
rep("throw(kind, bx, floor - h / 2 - 0.03, bz, math.cos(a) * push, up, math.sin(a) * push,",
    "throw(kind, bx, floor - h / 2 - 0.03, bz, math.cos(a) * push + cx * carry, up, math.sin(a) * push + cz * carry,")
rep("out: number, delay: number, life: number, tones: { Color3 }, tilt: number)\n\tlocal h =",
    "out: number, delay: number, life: number, tones: { Color3 }, tilt: number, carry: number)\n\tlocal h =")
rep("""		throw("Chip", x + math.cos(a) * 0.8, floor + 0.3, z + math.sin(a) * 0.8, math.cos(a) * s, rnd(0.6, 1.3) * speed * 1.4, math.sin(a) * s,""",
    """		local c = rnd(0.25, 0.8)
		throw("Chip", x + math.cos(a) * 0.8, floor + 0.3, z + math.sin(a) * 0.8, math.cos(a) * s + cx * c, rnd(0.6, 1.3) * speed * 1.4, math.sin(a) * s + cz * c,""")
rep("""brickRing("Brick1", 8, x, floor, z, 2, 3, 2.5, 0.25, 0, 1.4, lane, 0.5)""", """brickRing("Brick1", 8, x, floor, z, 2, 3, 2.5, 0.25, 0, 1.4, lane, 0.5, 0.25)""")
rep("""brickRing("Brick2", 10, x, floor, z, 3, 2.4, 1.2, 0.4, 0, 3, lane, 0.3)""", """brickRing("Brick2", 10, x, floor, z, 3, 2.4, 1.2, 0.4, 0, 3, lane, 0.3, 0.08)""")
rep("""x, floor, z, 5 * k, 3.5, 3, 0.85, 0, hold, mixed, 0.5)""", """x, floor, z, 5 * k, 3.5, 3, 0.85, 0, hold, mixed, 0.5, 0.12)""")
rep("""x, floor, z, 9 * k, 5.5, 4, 0.9, 0.05, hold, lane, 0.6)""", """x, floor, z, 9 * k, 5.5, 4, 0.9, 0.05, hold, lane, 0.6, 0.2)""")
rep("""(r - 9 * k) / 45, 0, lane, 0.25)""", """(r - 9 * k) / 45, 0, lane, 0.25, 0)""")
rep("function ImpactFX.play(level: number, x: number, floor: number, z: number, dir: Vector3, trail: Color3, zone: number)\n\tif not ready then\n\t\treturn\n\tend\n",
    "function ImpactFX.play(level: number, x: number, floor: number, z: number, dir: Vector3, trail: Color3, zone: number, speed: number?)\n\tif not ready then\n\t\treturn\n\tend\n"
    "\tlocal carry = math.min(speed or 0, 200)\n\tfx, fz = dir.X, dir.Z\n\tcx, cz = fx * carry, fz * carry\n")
rep("TRAIL[if curl > 0 then 2 elseif curl < 0 then 3 else 1], zone)", "TRAIL[if curl > 0 then 2 elseif curl < 0 then 3 else 1], zone, info.horizontalSpeed)")
rep("""		ringOfDust(5, x, floor, z, 1.2, 0.45, DUST)
		ensureLoop()""", """		cx, cz = 0, 0
		ringOfDust(5, x, floor, z, 1.2, 0.45, DUST)
		ensureLoop()""")
rep("workspace:SetAttribute(\"KKE_ImpactBusy\", busy)\n\tif onLevel then", "workspace:SetAttribute(\"KKE_ImpactBusy\", busy)\n\tworkspace:SetAttribute(\"KKE_ImpactClock\", os.clock())\n\tif onLevel then")
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
