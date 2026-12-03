--!strict
-- Formulas shared by client + server (ECONOMY V2, batch E). Every number comes from Econ.
-- resolveKick is the CORE of one kick: the server calls it to decide the result, the client only replays the result the server sends back.
local Balance = require(script.Parent.Balance)
local Econ = require(script.Parent.Econ)
local SecretShot = require(script.Parent.SecretShot)
local KickSim = {}

local W = Balance.Wall
local COUNT = Econ.WallCount

-- REAL position of wall n along the lane (studs, kick spot at z = 0): 60, 135, 229, ... 20577
KickSim.world = 1 -- CLIENT ONLY: the local player's world, set by Lane.begin (the server always passes the world explicitly to Econ.markD)
function KickSim.wallZ(n: number): number
	if n <= 0 then
		return 0
	end
	return Econ.markD(n, KickSim.world)
end

-- length of segment s (segment s lies between wall s and wall s + 1; segment 0 = kick spot to wall 1)
function KickSim.segLen(s: number): number
	return KickSim.wallZ(s + 1) - KickSim.wallZ(s)
end

function KickSim.segOf(z: number): number
	local s = 0
	while s < COUNT and z >= KickSim.wallZ(s + 1) do
		s += 1
	end
	return s
end

function KickSim.progress(z: number): number
	local s = KickSim.segOf(z)
	return s + math.clamp((z - KickSim.wallZ(s)) / KickSim.segLen(s), 0, 1)
end

KickSim.isBoss = Econ.isBoss

-- HP and rewards are in BASE UNITS (not yet multiplied by S); w = world (belt + 1)
function KickSim.wallHP(n: number, w: number?): number
	return Econ.wallHP(n, w or 1)
end
KickSim.wallReward = Econ.wallReward

-- 1 Paper, 2 Wood, 3 Brick, 4 Glass (visual only)
function KickSim.material(n: number): number
	return math.clamp(math.ceil(n / W.PerMaterial), 1, 4)
end

function KickSim.upgradeCost(key: string, level: number): number
	return Econ.upgradeCost(key, level)
end

-- Default hit point on wall n (the client replaces it with the point where the real trajectory crosses the wall face)
function KickSim.wallHit(seed: number, n: number)
	local rng = Random.new((seed % 1000003) * 31 + n * 7919)
	return { u = rng:NextNumber(-0.3, 0.3), v = 0.03, dx = 0 }
end

-- damage stage 0..20 from the share of HP left (0..1)
function KickSim.damageStage(leftPct: number): number
	return math.clamp(math.floor((1 - leftPct) / (1 / W.DamageStages) + 1e-6), 0, W.DamageStages)
end

-- Brand-new state of one player in world w (the part resolveKick reads and writes)
function KickSim.newState(w: number?): { [string]: any } -- open table: Profile adds L.hl and kick.shoe later
	return { w = w or 1, L = { pw = 0, roll = 0, lk = 0 }, ball = 0, aura = 0, best = 0, streak = 0, chi = 0 }
end

-- CORE OF ONE KICK, RULE V3 (batch V): kick for distance, one unbreakable wall at mark 20.
-- The server calls this to decide the result; the client only replays it. `st` is EDITED in place: chi, streak, best.
-- ri = timing 1 Miss, 2 OK, 3 Good, 4 Perfect. `cash` is already multiplied by S; markCash / firstCash / dist are base units.
--   E = power * timing * special;  stop distance d = 70 * (E / 10) ^ 0.725 * 1.04 ^ bounceRollLevel, clamped to The Wall
--   marks passed = marks n with D(n) <= d;  cash = (sum R(n) passed + frac * R(next) + d / 5) * ball * streak * world * gamepass
-- legs: what the client replays { d0, d1, v0, dir, result = "stop" | "wall" }.
-- batch AF3s: secretTier (0 / nil = none) is decided by the SERVER (shared/SecretShot.pick); its force multiplies E next to the Chi special.
function KickSim.resolveKick(st: any, ri: number, _seed: number?, secretTier: number?, forceReach: number?)
	local w = st.w or 1
	local decel = Econ.Decel
	local special = st.chi >= Econ.ChiFull
	if special then
		st.chi = 0
	end
	local Pw = Econ.power(st.L.pw, st.ball) -- batch SH1: the equipped ball gives both the Kick Power and the Cash multiplier
	local roll = Econ.Upgrades.Roll.step ^ st.L.roll -- Bounce & Roll level
	local secret = SecretShot.clean(secretTier)
	local E = Pw * Econ.Rhythm[ri] * (if special then 2 else 1) * SecretShot.force(secret)
	local wallD = Econ.markD(COUNT, w)
	local reach = Econ.kickDistance(E, roll)
	if forceReach and forceReach == forceReach and forceReach > 0 then -- [DEV] /kk dist (server/DevCommands): the distance of this kick is given
		reach = math.min(forceReach, 1e300)
	end
	-- batch EL1b step 3 (Econ.Endless): there is no wall; mark 2,000 only caps the distance and every kick ends where the ball stops
	local hitTheWall = reach >= wallD and not Econ.Endless
	local d = math.min(reach, wallD)
	local passed = 0
	while passed < COUNT and Econ.markD(passed + 1, w) <= d + 1e-9 do
		passed += 1
	end
	local frac = 0
	if passed < COUNT then
		local d0 = Econ.markD(passed, w)
		frac = math.clamp((d - d0) / (Econ.markD(passed + 1, w) - d0), 0, 1)
	end
	local markCash, firstCash = 0, 0
	local lines, firsts = {}, {}
	for n = 1, passed do
		local first = n > st.best
		local bonus = if first then Econ.recordBonus(n) else 0
		markCash += Econ.markReward(n)
		firstCash += bonus
		if first then
			table.insert(firsts, n)
		end
		table.insert(lines, { n = n, base = Econ.markReward(n), first = bonus, broke = true })
	end
	if passed < COUNT and frac > 0 then -- part of the next mark's reward, in proportion to progress towards it
		markCash += frac * Econ.markReward(passed + 1)
		table.insert(lines, { n = passed + 1, base = frac * Econ.markReward(passed + 1), first = 0, broke = false })
	end
	if passed > st.best then
		st.best = passed
	end
	if not special then
		st.chi = math.min(st.chi + Econ.Chi[ri], Econ.ChiFull)
	end
	if ri >= 3 then
		st.streak = math.min(st.streak + 1, Econ.StreakMax)
	elseif ri == 1 then
		st.streak = 0
	end
	local streakMult = 1 + Econ.StreakBonus * st.streak
	local ballMult = Econ.Balls[st.ball + 1].mult
	local dist = d / Econ.StudsPerCash
	local mult = ballMult * streakMult * Econ.cashW(w) * (if st.x2Cash then 2 else 1) * Econ.S(w)
	local CAP = 1e300 -- no amount is ever infinite or NaN, however far the ball goes
	local cash = math.min((markCash + firstCash + dist) * mult, CAP)
	if cash ~= cash then
		cash = 0
	end
	markCash, firstCash = math.min(markCash, CAP), math.min(firstCash, CAP)
	for _, line in ipairs(lines) do
		line.cash = math.min(line.base * mult, CAP)
		line.firstCash = math.min(line.first * mult, CAP)
	end
	local q = passed + frac
	local luck = (Econ.luckBase(w) + Econ.LuckPerQ * q + Econ.LuckPerLevel * st.L.lk)
		* (if ri == 4 then Econ.PerfectLuck else 1)
		* Econ.Auras[st.aura + 1].mult
		* (if st.x2Luck then 2 else 1)
	-- show timing: the ball covers d with a constant deceleration; long kicks are fast-forwarded evenly by `scale`
	local v0 = math.sqrt(2 * decel * math.max(d, 0.01))
	local time = v0 / decel
	local legs = { { d0 = 0, d1 = d, v0 = v0, dir = 1, result = if hitTheWall then "wall" else "stop" } }
	local extra = 0
	if hitTheWall then -- short cosmetic rebound off The Wall (not counted in distance, cash or time)
		local back = 18
		table.insert(legs, { d0 = d, d1 = d - back * back / (2 * decel), v0 = back, dir = -1, result = "stop", cosmetic = true })
		extra = back / decel
	end
	return {
		ri = ri,
		E0 = E,
		special = special,
		secretTier = secret, -- 0 = a normal kick
		d = d,
		reach = reach, -- distance before the clamp to The Wall
		roll = roll,
		broke = passed, -- marks passed (old name kept for the modules that read it)
		marks = passed,
		frac = frac,
		q = q,
		tf = time,
		wallCash = markCash, -- mark rewards (old name kept)
		markCash = markCash,
		firstCash = firstCash,
		dist = dist,
		ballMult = ballMult,
		streakMult = streakMult,
		streak = st.streak,
		chi = st.chi,
		cash = cash,
		luck = luck,
		lines = lines, -- { n, cash, firstCash, broke }: sum(cash + firstCash) + distCash = cash
		distCash = dist * mult,
		mult = mult,
		firsts = firsts, -- marks passed for the FIRST time in this kick
		broken = {},
		hitWall = nil,
		wall = hitTheWall, -- the ball reached The Wall
		legs = legs,
		maxD = d,
		stopD = legs[#legs].d1,
		time = time + extra,
		scale = math.max(1, (time + extra) / Econ.ShowMax),
		v0 = v0,
	}
end
-- TEST VECTORS from the design (world 1, tolerance 0.1%). Returns a list of { name, pass, detail } and an all-passed flag.
-- OFFLINE INCOME: perSec = team income per second (already multiplied by Training), awaySec = seconds since the last save.
-- Returns (Cash added, clamped seconds away). Below OfflineMinSec nothing is added.
function KickSim.offlineCash(perSec: number, awaySec: number): (number, number)
	if perSec ~= perSec or awaySec ~= awaySec then
		return 0, 0
	end
	local away = math.clamp(awaySec, 0, Balance.OfflineCapSec)
	if away < Balance.OfflineMinSec or perSec <= 0 then
		return 0, away
	end
	return perSec * Balance.OfflineRate * away, away
end

function KickSim.selftest()
	local out, all = {}, true
	local function add(name: string, bad: { string })
		local pass = #bad == 0
		all = all and pass
		table.insert(out, { name = name, pass = pass, detail = table.concat(bad, "; ") })
	end
	local function run(name: string, st: any, ri: number, want: { [string]: number })
		local r = KickSim.resolveKick(st, ri)
		local bad = {}
		for key, exp in pairs(want) do
			local got = r[key]
			local tol = math.max(math.abs(exp) * 1e-3, 1e-6)
			if math.abs(got - exp) > tol then
				table.insert(bad, ("%s = %.6g (want %.6g)"):format(key, got, exp))
			end
		end
		add(name, bad)
		return r
	end
	-- V1: power 10, OK -> 70.0 studs, 1 mark passed (D1 = 60)
	local a = KickSim.newState(1)
	run("V1", a, 2, { E0 = 10, d = 70, marks = 1, frac = 0.13333, markCash = 75 + 0.13333 * 106.5, firstCash = 150, dist = 14, cash = 253.2, luck = 1.2833, chi = 10 })
	-- V2: power 409 (set through the state), Perfect -> E 613.5 -> 1,384 studs, 8 marks passed
	local b = KickSim.newState(1)
	b.best = 20
	local saved = Econ.power
	Econ.power = function()
		return 409
	end
	local r2 = run("V2", b, 4, { E0 = 613.5, d = 1384.4, marks = 8, firstCash = 0 })
	Econ.power = saved
	do
		local bad = {}
		if math.abs(Econ.markD(8, 1) - 1190.5) > 0.1 or math.abs(Econ.markD(9, 1) - 1548.1) > 0.1 then
			table.insert(bad, ("D8 = %.1f, D9 = %.1f (want 1190.5, 1548.1)"):format(Econ.markD(8, 1), Econ.markD(9, 1)))
		end
		if math.abs(r2.frac - (1384.4 - 1190.5) / (1548.1 - 1190.5)) > 2e-3 then
			table.insert(bad, ("frac = %.4f"):format(r2.frac))
		end
		add("V3", bad)
	end
	do -- V4: The Wall at 20,576.7 studs is reached exactly when E * roll... 70 * (x / 10) ^ 0.725 >= 20,576.7, x = 25,383
		local bad = {}
		if math.abs(Econ.markD(20, 1) - 20576.7) > 0.1 then
			table.insert(bad, ("wall = %.1f"):format(Econ.markD(20, 1)))
		end
		if Econ.kickDistance(25380, 1) >= Econ.markD(20, 1) or Econ.kickDistance(25386, 1) < Econ.markD(20, 1) then
			table.insert(bad, ("70 * (25383 / 10) ^ 0.725 = %.1f"):format(Econ.kickDistance(25383, 1)))
		end
		add("V4", bad)
	end
	do -- V5: a kick past The Wall is clamped, passes 20 marks, record bonus x5 at marks 10 and 20
		local c = KickSim.newState(1)
		c.L = { pw = 80, roll = 25, lk = 0 }
		c.ball = 6 -- batch SH1: was c.shoe = 6 (the ball now carries the Kick Power x4.5; its Cash x3.2 is not part of the values checked here)
		local r = KickSim.resolveKick(c, 4)
		local bad = {}
		local sumR, sumFirst = 0, 0
		for n = 1, 20 do
			sumR += Econ.markReward(n)
			sumFirst += 2 * Econ.markReward(n) * (if n == 10 or n == 20 then 5 else 1)
		end
		if Econ.Endless then -- no wall: the same kick flies on past mark 20, its distance is the reach, mark 20 pays the big record bonus
			local okGems = Econ.gemsOfMark(10) == 25 and Econ.gemsOfMark(20) == 60 and Econ.gemsOfMark(30) == 100 and Econ.gemsOfMark(40) == 140 and Econ.gemsOfMark(250) == 140 and Econ.gemsOfMark(21) == Econ.GemsFirstWall
			local far = KickSim.resolveKick(KickSim.newState(1), 2, nil, nil, 1e250)
			if r.wall or r.marks < 20 or r.d ~= r.reach or c.best ~= r.marks or r.lines[20].first ~= 10 * Econ.markReward(20) or not okGems then
				table.insert(bad, ("endless: wall = %s, marks = %d, d = %.1f"):format(tostring(r.wall), r.marks, r.d))
			end
			if far.wall or far.marks ~= Econ.WallCount or far.cash ~= far.cash or far.cash > 1e300 or far.d > 1.6e196 then
				table.insert(bad, ("endless cap: marks = %d, d = %g, cash = %g"):format(far.marks, far.d, far.cash))
			end
		else
			if not r.wall or r.marks ~= 20 or r.frac ~= 0 or math.abs(r.d - 20576.7) > 0.1 then
				table.insert(bad, ("wall = %s, marks = %d, d = %.1f"):format(tostring(r.wall), r.marks, r.d))
			end
			if math.abs(r.markCash - sumR) > sumR * 1e-6 or math.abs(r.firstCash - sumFirst) > sumFirst * 1e-6 or c.best ~= 20 then
				table.insert(bad, "mark cash / record bonus / best")
			end
		end
		add("V5", bad)
	end
	do -- V6: world 2 moves every mark and The Wall out by x1.3; Bounce & Roll level 10 = x1.04 ^ 10
		local bad = {}
		if math.abs(Econ.markD(20, 2) - 20576.7 * 1.3) > 0.2 or math.abs(Econ.kickDistance(10, 1.04 ^ 10) - 70 * 1.04 ^ 10) > 1e-6 then
			table.insert(bad, "world scale / roll")
		end
		add("V6", bad)
	end
	do -- B1 (batch SH1): the ball of tier k gives the Kick Power of the old boots k and the Cash of the old ball k, for the sum of both prices (batch G3: tier 1 is 500, not the sum 1,500)
		local bad = {}
		local oldBoots = { 1, 1.25, 1.6, 2.0, 2.6, 3.4, 4.5 }
		local oldBall = { 1, 1.2, 1.45, 1.75, 2.1, 2.6, 3.2 }
		local oldPrice = { 0, 500, 8e3 + 15e3, 120e3 + 200e3, 1.5e6 + 2.5e6, 20e6 + 30e6, 300e6 + 400e6 }
		local base = KickSim.newState(1)
		base.best = Econ.WallCount -- no first-time bonus in the comparison
		local r0 = KickSim.resolveKick(base, 2, nil, nil, 500)
		for k = 0, 6 do
			local st = KickSim.newState(1)
			st.ball = k
			st.best = Econ.WallCount
			local r = KickSim.resolveKick(st, 2)
			local same = KickSim.newState(1) -- same distance as the tier 0 kick: the Cash must differ by the old ball multiplier only
			same.ball = k
			same.best = Econ.WallCount
			local rs = KickSim.resolveKick(same, 2, nil, nil, 500)
			local item = Econ.Balls[k + 1]
			if #Econ.Balls ~= 7 or math.abs(r.E0 - 10 * oldBoots[k + 1] * Econ.Rhythm[2]) > 1e-6 or math.abs(rs.cash - r0.cash * oldBall[k + 1]) > math.max(r0.cash * 1e-9, 1) or item.price ~= oldPrice[k + 1] then
				table.insert(bad, ("tier %d: E0 %.4g, cash x%.4g, price %s"):format(k, r.E0, rs.cash / r0.cash, tostring(item.price)))
			end
		end
		add("B1", bad)
	end
	do -- T1: training numbers (batch W1)
		local bad = {}
		local function near(name: string, got: number, want: number)
			if math.abs(got - want) > math.max(math.abs(want) * 1e-3, 1e-6) then
				table.insert(bad, ("%s = %.6g (want %.6g)"):format(name, got, want))
			end
		end
		near("rep XP tier 1", Econ.trainRepXp(1), 5)
		near("rep XP tier 13", Econ.trainRepXp(13), 20480)
		near("XP level 0", Econ.trainXpFor(0), 30)
		near("XP level 10", Econ.trainXpFor(10), 201.8)
		near("price tier 1", Econ.trainTierPrice(1), 60)
		near("price tier 12", Econ.trainTierPrice(12), 2202207)
		near("mark reward 2", Econ.markReward(2), 106.5)
		add("T1", bad)
	end
	do -- F1: offline income, team 218/s away 7,200 s gives 235,440
		local got = KickSim.offlineCash(218, 7200)
		add("F1", if math.abs(got - 235440) < 0.5 then {} else { ("offline = %.6g (want 235440)"):format(got) })
	end
	return out, all
end
-- marker position on the timing bar (0..1), running 0 -> 1 -> 0
function KickSim.barPos(elapsed: number): number
	local t = (elapsed / Balance.Rhythm.Period) % 1
	return 1 - math.abs(2 * t - 1)
end

-- timing name, E multiplier and timing index (1 Miss .. 4 Perfect) for a marker position 0 (bottom) .. 1 (top)
function KickSim.rhythm(pos: number): (string, number, number)
	for _, zone in ipairs(Balance.Rhythm.Zones) do
		if pos <= zone.top then
			return Econ.RhythmName[zone.ri], Econ.Rhythm[zone.ri], zone.ri
		end
	end
	return Econ.RhythmName[4], Econ.Rhythm[4], 4
end
-- the lane no longer has objects scattered along it (function kept for Lane)
function KickSim.objects(_seed: number, _seg: number)
	return {}
end

function KickSim.fmt(n: number): string
	if n >= 1e18 then
		return string.format("%.2e", n)
	elseif n >= 1e15 then
		return string.format("%.1fQa", n / 1e15)
	elseif n >= 1e12 then
		return string.format("%.1fT", n / 1e12)
	elseif n >= 1e9 then
		return string.format("%.1fB", n / 1e9)
	elseif n >= 1e6 then
		return string.format("%.1fM", n / 1e6)
	elseif n >= 1e3 then
		return string.format("%.1fK", n / 1e3)
	end
	if n < 10 and n ~= math.floor(n) then -- small numbers with a fraction (income 0.1 Cash/s, wall HP 0.5)
		return string.format("%.2f", n)
	end
	return string.format("%d", math.floor(n + 0.5))
end

return KickSim
