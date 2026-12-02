# batch AF5, part A: kick probe hooks, frame clock, hit-stop by frames (init.client.lua, ImpactFX.lua)
import io

ROOT = "F:\\KungfuKick\\src\\"


def patch(rel, pairs):
    p = ROOT + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


patch("client\\init.client.lua", [
    ("local KickAnim = require(script.KickAnim)\n",
     "local KickAnim = require(script.KickAnim)\nlocal KickProbe = require(script.KickProbe)\nlocal FrameClock = require(script.FrameClock)\n"),
    # run-up
    ("""	local setTime, stop = KickAnim.drive(char)
	local strike = KickAnim.strikeTime
""", """	local setTime, stop = KickAnim.drive(char)
	local strike = KickAnim.strikeTime
	if KickProbe.on then -- [DEV] batch AF5
		KickProbe.driven = true
		KickProbe.setBall(teeBall, teeBase)
		KickProbe.ballStep, KickProbe.camStep = FrameClock.where, FrameClock.where
	end
"""),
    ("""		setTime(t)
		-- diagonal run-up""", """		setTime(t)
		KickProbe.anim = t
		-- diagonal run-up"""),
    ("""	local fx = KickVFX.begin(char, tier, attrNum("Aura")) -- charge wind tinted with the equipped Chi colour
	while t < strike do
		local dt = RunService.RenderStepped:Wait()
		real += dt
""", """	local fx = KickVFX.begin(char, tier, attrNum("Aura")) -- charge wind tinted with the equipped Chi colour
	local lastDt = 1 / 60
	while t < strike do
		local dt = FrameClock.wait()
		lastDt = dt
		real += dt
"""),
    ("""	local hold, squash = fx.impact(ballPos, dir)
	local bulge = 0.5""", """	local hold, squash = fx.impact(ballPos, dir)
	if KickProbe.on then
		KickProbe.event("marker")
		KickProbe.event("stopBegin")
		KickProbe.event("footFx")
		KickProbe.event("kickSound")
		KickProbe.phase("hitstop")
	end
	local bulge = 0.5"""),
    ("""	local tee = teeBall
	local teeMesh = tee
	local h0 = os.clock()
	while os.clock() - h0 < hold do
		local u = (os.clock() - h0) / hold
		if tee and teeMesh then
			local sq = 1 - (1 - squash) * math.sin(math.clamp(u, 0, 1) * math.pi * 0.5)
			tee.Size = Vector3.new(1 + (1 - sq) * bulge, 1 + (1 - sq) * bulge, sq) * teeBase
			tee.CFrame = CFrame.lookAt(ballPos + dir * (1 - sq) * Balance.Flight.BallRadius, ballPos + dir * 4)
				* CFrame.Angles(0, 0, if tier == "PERFECT" then u * 14 else 0)
		end
		RunService.RenderStepped:Wait()
	end
	fx.release(ballPos, dir)""", """	local tee = teeBall
	local teeMesh = tee
	local h0 = os.clock()
	-- batch AF5 (Features.KickSync): the hit-stop runs on the frame clock of the kick and lasts at least 4 RENDERED frames (3 at 30 frames
	-- per second); the ball is flat from its first frame (the contact frame) and the camera shake starts in that frame too
	local sync = Features.KickSync and hold > 0
	local held, shown = 0, 0
	local floorFrames = if lastDt > 1 / 45 then 3 else 4
	local shotCF = camera.CFrame
	local kickShake = if sync and not UIMotion.reduced then math.max(fx.shake, 0.25) else 0
	if kickShake > 0 then
		KickProbe.event("shake")
		if plan then
			plan.shakeShown = true
		end
	end
	while if sync then held < hold or shown < floorFrames else os.clock() - h0 < hold do
		local u = if sync then math.clamp(held / hold, 0.35, 1) else (os.clock() - h0) / hold
		if tee and teeMesh then
			local sq = 1 - (1 - squash) * math.sin(math.clamp(u, 0, 1) * math.pi * 0.5)
			tee.Size = Vector3.new(1 + (1 - sq) * bulge, 1 + (1 - sq) * bulge, sq) * teeBase
			tee.CFrame = CFrame.lookAt(ballPos + dir * (1 - sq) * Balance.Flight.BallRadius, ballPos + dir * 4)
				* CFrame.Angles(0, 0, if tier == "PERFECT" then u * 14 else 0)
		end
		if kickShake > 0 then
			local k = kickShake * (1 - 0.5 * math.clamp(held / hold, 0, 1)) * 2
			camera.CFrame = shotCF + Vector3.new(math.noise(held * 30, 0) * k, math.noise(0, held * 30) * k, 0)
		end
		shown += 1
		held += FrameClock.wait()
	end
	if kickShake > 0 then
		camera.CFrame = shotCF
	end
	KickProbe.event("stopEnd")
	fx.release(ballPos, dir)"""),
    ("""	elseif tier == "PERFECT" and not UIMotion.reduced then -- Perfect: FOV +6 then back within 0.25 s""",
     """	elseif tier == "PERFECT" and not UIMotion.reduced and not Features.LaunchSlowMo then -- Perfect: FOV +6 then back within 0.25 s (batch AF5: the burst off the foot does it)"""),
    ("""		while t < KickAnim.duration and char.Parent and not leaving do
			advance(RunService.RenderStepped:Wait())
		end
		fx.stop()
		stop()""", """		while t < KickAnim.duration and char.Parent and not leaving do
			advance(FrameClock.wait())
		end
		fx.stop()
		stop()
		KickProbe.driven = false"""),
    # release(): begin the record, facts of the kick
    ("""	KickVFX.color = PowerBar.chargeColor -- batch AD1: the contact shock ring takes the colour the meter had on release
""", """	KickVFX.color = PowerBar.chargeColor -- batch AD1: the contact shock ring takes the colour the meter had on release
	if KickProbe.on then -- [DEV] batch AF5: one record per kick, t = 0 here
		KickProbe.begin()
		local m = KickProbe.meta
		m.d, m.tier, m.special, m.secret, m.wall = o.d, res.tier, o.special == true, secretTier, o.wall == true
		m.sync, m.slowMo = Features.KickSync, Features.LaunchSlowMo
	end
"""),
    ("""		showTime = (tonumber(o.flight.T) or showTime) + (if o.wall then 1.1 else 0) -- batch AF4: the model's time, as on the server""",
     """		showTime = (tonumber(o.flight.T) or showTime) + (tonumber(o.flight.delay) or 0) + (if o.wall then 1.1 else 0) -- batch AF4: the model's time, as on the server (AF5: plus the slow motion off the foot)"""),
    ("""	if not o.wall then
		SFX.play("ball_land", { gain = 0.5 }) -- the ball rolls to a stop
	end""", """	if not o.wall then
		SFX.play("ball_land", { gain = 0.5 }) -- the ball rolls to a stop
	end
	KickProbe.phase("stop")"""),
    ("""	if res.recruit and not leaving then
		-- ball blocked by the wall""", """	if KickProbe.on then
		KickProbe.event("result")
		KickProbe.phase("result")
		task.delay(0.25, KickProbe.finish)
	end
	if res.recruit and not leaving then
		-- ball blocked by the wall"""),
    ("""	elseif kind == "bounce" then
		SFX.play("ball_land", { gain = math.max(1 - 0.2 * d.n, 0.3) })""", """	elseif kind == "bounce" then
		SFX.play("ball_land", { gain = math.max(1 - 0.2 * d.n, 0.3) })
		KickProbe.event("landSound")"""),
    ("""	if c.cmd == "strobe" then""", """	if c.cmd == "probe" then -- [DEV] batch AF5: frame recorder of the kick
		KickProbe.set(c.on == true)
		PowerBar.setResult(if c.on then "[DEV] kick probe on" else "[DEV] kick probe off")
	elseif c.cmd == "strobe" then"""),
])

patch("client\\ImpactFX.lua", [
    ("local BallSim = require(script.Parent.BallSim)\n", "local BallSim = require(script.Parent.BallSim)\nlocal KickProbe = require(script.Parent.KickProbe)\n"),
    ("""		BallSim.impulse(shake, fov, stop, if linger then linger[math.clamp(level, 1, 5)] else 0) -- during the hit-stop""",
     """		KickProbe.event("landFx")
		BallSim.impulse(shake, fov, stop, if linger then linger[math.clamp(level, 1, 5)] else 0) -- during the hit-stop"""),
])
print("ok")
