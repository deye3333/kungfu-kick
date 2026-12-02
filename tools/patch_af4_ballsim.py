# batch AF4: BallSim flies shared/FlightModel behind Features.FlightV2 (part 1: kinematics, contacts, trail hook)
p = r'F:\KungfuKick\src\client\BallSim.lua'
s = open(p, encoding='utf-8').read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


rep('''local BallTrail = require(script.Parent.BallTrail)
''', '''local BallTrail = require(script.Parent.BallTrail)
local BallTrail2 = require(script.Parent.BallTrail2)
local FlightModel = require(KKE.FlightModel)
local Features = require(KKE.Features)
''')
rep('''	local trailUpdate, trailClear = BallTrail.attach(ball, F.BallRadius, plan.curl, plan.perfect == true, plan.trailTint)
	local flightUpdate, flightDestroy = BallFlightVFX.attach(ballMesh, F.BallRadius)
''', '''	-- batch AF4: with Features.FlightV2 and a result that carries the model's show time, the ball flies shared/FlightModel
	local V2 = Features.FlightV2 and typeof(outcome.flight) == "table"
	local trailUpdate, trailClear
	local trail2: ((number, number, number, number, number, boolean, number) -> ())? = nil
	if V2 then
		trailUpdate = function() end
		trailClear = function() end -- the new trail keeps real lane coordinates: a move of the floating origin does not tear it
	else
		trailUpdate, trailClear = BallTrail.attach(ball, F.BallRadius, plan.curl, plan.perfect == true, plan.trailTint)
	end
	local flightUpdate, flightDestroy = BallFlightVFX.attach(if V2 then nil else ballMesh, F.BallRadius)
''')
rep('''	local scale = outcome.scale
	onEvent("speed", { scale = scale })''', '''	local scale = if V2 then 1 else outcome.scale -- the model is shown in real time
	onEvent("speed", { scale = scale })''')
rep('''	local path = FlightPath.new(total, leg.result == "wall", quality, spinSide, tonumber(plan.seed) or 0, room, gates, Lane.WallHeight)
''', '''	local path = FlightPath.new(total, leg.result == "wall", quality, spinSide, tonumber(plan.seed) or 0, room, gates, Lane.WallHeight)
	local fm: FlightModel.Plan? = nil
	local fmT, tf = 0, 0
	local lands: { { d: number, u: number, w: number } } = {}
	local level = 0 -- strength of the kick, 0 to 5 (as the impact levels: by marks reached, +1 Perfect, +1 Chi, -1 Miss; a secret shot is 5)
	local secret = if typeof(outcome.secretTier) == "number" and outcome.secretTier > 0 then outcome.secretTier else nil
	local spinCF, spinRate, launchSpin = CFrame.new(), 0, 0
	local landAt = -1
	if V2 then
		local roomBack = Balance.Wall.Width / 2 - FT.LaneMargin - math.max(-spinSide * (aimX0 - laneX), -spinSide * (aimX1 - laneX))
		local q = math.clamp(math.floor(tonumber(outcome.flight.q) or quality), 1, 5)
		local plan2
		fmT, plan2 = FlightModel.show(total, outcome.reach, leg.result == "wall", q, tonumber(outcome.flight.seed), { side = spinSide, roomSide = room, roomBack = roomBack })
		fm = plan2
		path = { r1 = math.min(plan2.r1, total) } :: any
		for _, h in ipairs(plan2.hops) do
			local at = (h.x0 + h.len) * plan2.kx
			if at < total then
				table.insert(lands, { d = at, u = h.uT * plan2.kx, w = math.abs(h.wT) })
			end
		end
		local marks = tonumber(outcome.marks) or 0
		level = if marks < 3 then 1 elseif marks < 7 then 2 elseif marks < 12 then 3 else 4
		level += (if ri == 4 then 1 else 0) + (if outcome.special then 1 else 0) - (if ri == 1 then 1 else 0)
		level = if secret then 5 else math.clamp(level, 0, 5)
		local tint: Color3 = plan.trailTint or (if outcome.special then Color3.fromRGB(255, 197, 49) else TONE[ri])
		trail2 = BallTrail2.attach(ball, level, secret, tint, plan2.v0)
		launchSpin = 8 + 32 * math.clamp(math.log(math.max(plan2.v0, 150) / 150) / math.log(20), 0, 1)
		spinRate = -launchSpin
		workspace:SetAttribute("KKE_LastModel", ("v0 %.1f angle %.1f first %.1f in %.2f apex %.1f total %.2f show %.2f hops %d swerve %.1f level %d"):format(
			plan2.v0, plan2.angle, plan2.r1, plan2.hops[1].T, plan2.apex, plan2.total, fmT, #plan2.hops, plan2.swerve * plan2.side, level))
	end
''')
rep('''		local flying = leg.dir > 0 and d < path.r1
		if flying then
			v = flightSpeed
			firstFlightT += rdt
		end
		if leg.result == "wall" and leg.dir > 0 then
			v = math.max(v, leg.v0 * 0.6) -- batch AD1: the ball slams into The Wall at speed, it never crawls up to it (display only)
		end
		local stepD = math.max(v, 1.5) * dt
		if stepD >= math.abs(leg.d1 - d) then
			d = leg.d1''', '''		local flying = leg.dir > 0 and d < path.r1
		local arrive = false
		local fh, fw = 0, 0
		if fm and leg.dir > 0 then -- batch AF4: position and speed straight from the model at this time
			tf += rdt
			local fd, h, fu, w = FlightModel.at(fm, tf)
			fh, fw, v = h, w, fu
			arrive = tf >= fmT or fd >= leg.d1
			if not arrive then
				d = fd
			end
			if flying then
				firstFlightT += rdt
			end
		else
			if flying then
				v = flightSpeed
				firstFlightT += rdt
			end
			if leg.result == "wall" and leg.dir > 0 then
				v = math.max(v, leg.v0 * 0.6) -- batch AD1: the ball slams into The Wall at speed, it never crawls up to it (display only)
			end
			local stepD = math.max(v, 1.5) * dt
			arrive = stepD >= math.abs(leg.d1 - d)
			if not arrive then
				d += stepD * leg.dir
			end
		end
		if arrive then
			d = leg.d1''')
rep('''			reboundLen = math.max(math.abs(leg.d1 - leg.d0), 0.1)
		else
			d += stepD * leg.dir
		end
''', '''			reboundLen = math.max(math.abs(leg.d1 - leg.d0), 0.1)
		end
''')
rep('''		if leg.dir > 0 then
			local swerve = FlightPath.side(path, d)''', '''		if fm and leg.dir > 0 then
			local swerve = FlightModel.side(fm, d)
			x = aimX(z) + swerve
			y = groundY + fh
			if d < path.r1 then
				maxSwing = math.max(maxSwing, math.abs(swerve))
				if y >= peakY then
					apexT = firstFlightT
				end
			end
			maxAbsX = math.max(maxAbsX, math.abs(x - laneX))
			while lands[arcIndex] and d >= lands[arcIndex].d do -- touched the ground at the end of a hop
				local land = lands[arcIndex]
				arcIndex += 1
				landAt = elapsed
				onEvent("bounce", { n = arcIndex - 1 })
				contact("ground", arcIndex - 1, land.w, land.u)
			end
			while passed < Econ.WallCount and d >= KickSim.wallZ(passed + 1) do -- passed a distance mark
				passed += 1
				if passed < Econ.WallCount then
					onEvent("mark", { n = passed, first = firstMark[passed] == true })
				end
			end
		elseif leg.dir > 0 then
			local swerve = FlightPath.side(path, d)''')
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok')
