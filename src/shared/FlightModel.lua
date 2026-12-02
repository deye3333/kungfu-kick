--!strict
-- FLIGHT MODEL (batch AF4): the path of a kicked ball as real physics, solved so that the ball stops exactly at the SERVER distance D.
-- Pure numbers (no Instance), deterministic from the kick's seed: the server and the client build the same plan, so both know how long
-- the show lasts. Picture and timing only: distance, marks and Cash are decided elsewhere (KickSim) and never change here.
--   * every airborne hop: gravity G with linear drag lam (the same lam for the whole kick):
--       x(t) = u / lam * (1 - e^(-lam t));   y(t) = (w + G / lam) / lam * (1 - e^(-lam t)) - G t / lam
--   * first hop: speed v0 at the launch angle of the timing tier; lam = a * G / (2 * v0 * sin(angle))
--   * every landing: horizontal speed x BounceU, vertical speed x BounceW; bouncing ends when the next hop would be lower than MinHop
--     or after MaxBounces; then a roll with constant braking max(MU * G, u / RollMax)
--   * v0 is solved (bisection) so that hops + roll = D; if the first apex is above the ceiling (the apex of the AF1 flight), the angle
--     is lowered until it fits: the angle of the timing tier is only the highest one
--   * sideways: the first hop leaves the aim line and bends back to it (hard at the end); the bounces drift on a little
local FlightModel = {}

FlightModel.G = 196.2
FlightModel.BounceW = 0.60
FlightModel.BounceU = 0.78
FlightModel.MU = 0.12
FlightModel.MinHop = 0.6
FlightModel.MaxBounces = 4
FlightModel.RollMax = 1.8
FlightModel.HeightScale = 1.0 -- one number to raise or lower every flight (server and client read it here)
-- quality 1 Miss, 2 OK, 3 Good, 4 Perfect, 5 Chi special / secret shot: HIGHEST launch angle (degrees), ceiling factor, drag a, swerve factor
FlightModel.Quality = {
	{ angle = 11, ceil = 0.70, drag = 0.9, swerve = 0.4 },
	{ angle = 24, ceil = 0.90, drag = 0.8, swerve = 0.7 },
	{ angle = 28, ceil = 1.00, drag = 0.8, swerve = 0.85 },
	{ angle = 32, ceil = 1.15, drag = 0.75, swerve = 1 },
	{ angle = 35, ceil = 1.30, drag = 0.7, swerve = 1.15 },
}
local SWERVE_PEAK = 0.3257 -- highest value of s - s ^ 2.5

-- SLOW MOTION OFF THE FOOT (batch AF5, Features.LaunchSlowMo; picture only). For H real seconds after the hit-stop the picture runs at
-- the rate s(u) = s0 + (1 - s0) * (u / H) ^ 3, with s0 = clamp(FirstSpeed / v0, 0.01, 1): a weak kick is hardly slowed, a strong one
-- starts at about 3 studs per frame and bursts away. Picture time tau(u) = s0 * u + (1 - s0) * u ^ 4 / (4 * H ^ 3). The kick therefore
-- lasts launchDelay(v0) = H - tau(H) = 0.75 * H * (1 - s0) real seconds longer: the server and the client both add it.
FlightModel.Launch = { H = 0.30, FirstSpeed = 180 }

function FlightModel.launchS0(v0: number): number
	return math.clamp(FlightModel.Launch.FirstSpeed / math.max(v0, 1e-6), 0.01, 1)
end

function FlightModel.launchDelay(v0: number): number
	return 0.75 * FlightModel.Launch.H * (1 - FlightModel.launchS0(v0))
end

-- picture time after u real seconds from the moment the ball leaves the foot
function FlightModel.launchTau(v0: number, u: number): number
	local H = FlightModel.Launch.H
	if u <= 0 then
		return 0
	end
	local s0 = FlightModel.launchS0(v0)
	if u >= H then
		return u - 0.75 * H * (1 - s0)
	end
	return s0 * u + (1 - s0) * u ^ 4 / (4 * H ^ 3)
end

export type Hop = { t0: number, T: number, x0: number, len: number, u: number, w: number, uT: number, wT: number, apex: number }
export type Plan = {
	D: number,
	quality: number,
	v0: number,
	angle: number, -- degrees, as flown
	lam: number,
	hops: { Hop },
	rollT0: number,
	rollX0: number,
	rollU: number,
	rollD: number, -- braking of the roll
	rollLen: number,
	rollT: number,
	total: number, -- seconds until the ball stands still
	r1: number, -- length of the first hop
	apex: number, -- of the first hop
	kx: number, -- horizontal stretch that makes the sum exactly D (1 unless the solve could not close the gap)
	side: number, -- 1 / -1: side the first hop swerves to
	swerve: number, -- studs (unsigned)
	drift: number, -- studs the bounces move on to the other side
	curl: number, -- studs the roll adds
}

function FlightModel.ceiling(D: number, quality: number): number
	-- the apex rule of the AF1 flight (the owner: the ball need not fly higher than it did)
	return math.clamp(2.2 * math.sqrt(D / 2), 8, 160) * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
end

-- one airborne hop from the ground: flight time, landing speeds, length, apex
local function hop(u: number, w: number, lam: number): (number, number, number, number, number)
	local g = FlightModel.G
	local k = w + g / lam
	local t = 2 * w / g
	for _ = 1, 24 do
		local e = math.exp(-lam * t)
		local y = k / lam * (1 - e) - g * t / lam
		local dy = k * e - g / lam
		if math.abs(dy) < 1e-12 then
			break
		end
		local nt = t - y / dy
		if math.abs(nt - t) < 1e-10 then
			t = nt
			break
		end
		t = nt
	end
	local e = math.exp(-lam * t)
	local ta = math.log(1 + w * lam / g) / lam
	local apex = k / lam * (1 - math.exp(-lam * ta)) - g * ta / lam
	return t, u * e, k * e - g / lam, u / lam * (1 - e), apex
end

-- the whole chain for a launch speed and angle; jit = change of the vertical bounce factor per bounce (or nil)
local function chain(v0: number, angleDeg: number, drag: number, jit: { number }?): ({ Hop }, number, number, number, number, number, number)
	local g = FlightModel.G
	local th = math.rad(angleDeg)
	local u, w = v0 * math.cos(th), v0 * math.sin(th)
	local lam = drag * g / (2 * w)
	local hops: { Hop } = {}
	local t0, x0 = 0, 0
	local bounces = 0
	while true do
		local T, uT, wT, len, apex = hop(u, w, lam)
		table.insert(hops, { t0 = t0, T = T, x0 = x0, len = len, u = u, w = w, uT = uT, wT = wT, apex = apex })
		t0 += T
		x0 += len
		u = FlightModel.BounceU * uT
		w = (FlightModel.BounceW + (if jit then jit[bounces + 1] or 0 else 0)) * math.abs(wT)
		if bounces >= FlightModel.MaxBounces or w * w / (2 * g) < FlightModel.MinHop then
			break
		end
		bounces += 1
	end
	local d = math.max(FlightModel.MU * g, u / FlightModel.RollMax)
	local rollLen = u * u / (2 * d)
	return hops, lam, t0, x0, u, d, rollLen
end

local function solveSpeed(D: number, angleDeg: number, drag: number, jit: { number }?): number
	local lo, hi = math.log(0.5), math.log(1e7)
	for _ = 1, 60 do
		local mid = (lo + hi) / 2
		local _, _, _, x0, _, _, rollLen = chain(math.exp(mid), angleDeg, drag, jit)
		if x0 + rollLen < D then
			lo = mid
		else
			hi = mid
		end
	end
	return math.exp((lo + hi) / 2)
end

export type Options = { side: number?, roomSide: number?, roomBack: number? }

-- D: the server's distance (studs); quality 1..5; seed: the kick's seed (nil = no variation, for the self test);
-- opts (picture only, they never change the timing): side = 1 / -1, roomSide / roomBack = studs free on the swerve side / the other side
function FlightModel.plan(D: number, quality: number, seed: number?, opts: Options?): Plan
	quality = math.clamp(math.floor(quality), 1, 5)
	D = math.max(D, 0.5)
	local Q = FlightModel.Quality[quality]
	local angle, drag = Q.angle, Q.drag
	local jit: { number }? = nil
	local rng = if seed then Random.new(seed) else nil
	if rng then
		angle *= 1 + rng:NextNumber(-0.06, 0.06)
		drag *= 1 + rng:NextNumber(-0.12, 0.12)
		local j = {}
		for i = 1, FlightModel.MaxBounces + 1 do
			j[i] = rng:NextNumber(-0.04, 0.04)
		end
		jit = j
	end
	local v0 = solveSpeed(D, angle, drag, jit)
	local hops, lam, t0, x0, u, d, rollLen = chain(v0, angle, drag, jit)
	local cap = FlightModel.ceiling(D, quality)
	if hops[1].apex > cap then -- too high: lower the launch angle until the first apex touches the ceiling
		local lo, hi = 0.2, angle
		for _ = 1, 40 do
			local mid = (lo + hi) / 2
			local v = solveSpeed(D, mid, drag, jit)
			local h = chain(v, mid, drag, jit)
			if h[1].apex > cap then
				hi = mid
			else
				lo = mid
			end
		end
		angle = lo
		v0 = solveSpeed(D, angle, drag, jit)
		hops, lam, t0, x0, u, d, rollLen = chain(v0, angle, drag, jit)
	end
	-- safety net: whatever is left of the gap goes into the roll; if even that cannot close it, the path is stretched evenly
	local kx = 1
	local want = D - x0
	if math.abs(want - rollLen) > 1e-6 then
		if want > 0.01 and u > 1e-3 then
			rollLen = want
			d = u * u / (2 * rollLen)
		else
			kx = D / math.max(x0 + rollLen, 1e-6)
		end
	end
	local rollT = if d > 1e-9 then u / d else 0
	-- sideways (picture only). The random numbers are drawn in a fixed order so a plan is the same wherever it is built.
	local side = if opts and opts.side then (if opts.side < 0 then -1 else 1) else 1
	local amp = math.clamp(0.07 * hops[1].len, 3, 14) * Q.swerve
	if rng then
		local straight = rng:NextNumber() < 0.3
		local k = rng:NextNumber(0.6, 1)
		amp *= if straight then 0.25 else k
		if not (opts and opts.side) then
			side = if rng:NextNumber() < 0.5 then -1 else 1
		end
	end
	amp = math.min(amp, math.max(if opts and opts.roomSide then opts.roomSide else math.huge, 0))
	local back = math.max(if opts and opts.roomBack then opts.roomBack else math.huge, 0)
	local bounceLen = x0 - hops[1].len
	local drift = math.min(math.clamp(1.5 * amp / SWERVE_PEAK / math.max(hops[1].len, 1) * bounceLen * 0.3, 0, 5), back)
	local curl = math.min(1, drift * 0.25, math.max(back - drift, 0))
	return {
		D = D,
		quality = quality,
		v0 = v0,
		angle = angle,
		lam = lam,
		hops = hops,
		rollT0 = t0,
		rollX0 = x0,
		rollU = u,
		rollD = d,
		rollLen = rollLen,
		rollT = rollT,
		total = t0 + rollT,
		r1 = hops[1].len * kx,
		apex = hops[1].apex,
		kx = kx,
		side = side,
		swerve = amp,
		drift = drift,
		curl = curl,
	}
end

-- state at time t (seconds after the ball left the foot): distance along the lane, height above the ground, horizontal speed,
-- vertical speed, phase (hop index 1..n; n + 1 = rolling; n + 2 = standing still)
function FlightModel.at(plan: Plan, t: number): (number, number, number, number, number)
	local n = #plan.hops
	if t >= plan.total then
		return plan.D, 0, 0, 0, n + 2
	end
	if t >= plan.rollT0 then
		local s = t - plan.rollT0
		local x = plan.rollX0 + plan.rollU * s - plan.rollD * s * s / 2
		return math.min(x * plan.kx, plan.D), 0, (plan.rollU - plan.rollD * s) * plan.kx, 0, n + 1
	end
	local g, lam = FlightModel.G, plan.lam
	t = math.max(t, 0)
	for i = n, 1, -1 do
		local h = plan.hops[i]
		if t >= h.t0 then
			local s = t - h.t0
			local e = math.exp(-lam * s)
			local k = h.w + g / lam
			return (h.x0 + h.u / lam * (1 - e)) * plan.kx, math.max(k / lam * (1 - e) - g * s / lam, 0), h.u * e * plan.kx, k * e - g / lam, i
		end
	end
	return 0, 0, 0, 0, 1
end

-- sideways offset from the aim line at distance d (studs, + = towards the side of the plan)
function FlightModel.side(plan: Plan, d: number): number
	if d < plan.r1 then
		local s = math.clamp(d / plan.r1, 0, 1)
		return plan.side * plan.swerve * (s - s ^ 2.5) / SWERVE_PEAK
	end
	local rollX = plan.rollX0 * plan.kx
	if d < rollX then
		local p = (d - plan.r1) / math.max(rollX - plan.r1, 1e-6)
		return -plan.side * plan.drift * (1 - (1 - p) * (1 - p))
	end
	local p = math.clamp((d - rollX) / math.max(plan.D - rollX, 1e-6), 0, 1)
	return -plan.side * (plan.drift + plan.curl * p * p)
end

-- first time the ball is at distance dist (seconds); the whole time when it never gets there
function FlightModel.timeAt(plan: Plan, dist: number): number
	if dist >= plan.D then
		return plan.total
	end
	local lo, hi = 0, plan.total
	for _ = 1, 50 do
		local mid = (lo + hi) / 2
		if FlightModel.at(plan, mid) < dist then
			lo = mid
		else
			hi = mid
		end
	end
	return hi
end

-- THE SHOW TIME of a kick, the same on the server and on the client. D = stop distance; reach = distance before the clamp to The Wall
-- (the ball flies the path of `reach` and is stopped by the wall at D). Returns (seconds from the foot to the stop or the wall, plan).
function FlightModel.show(D: number, reach: number?, hitsWall: boolean, quality: number, seed: number?, opts: Options?): (number, Plan)
	if hitsWall then
		local far = math.clamp(reach or D, D * 1.02, D * 4)
		local plan = FlightModel.plan(far, quality, seed, opts)
		return FlightModel.timeAt(plan, D), plan
	end
	local plan = FlightModel.plan(D, quality, seed, opts)
	return plan.total, plan
end

-- check values of the design (no random variation, tolerance 1%). Returns (all passed, text)
function FlightModel.selftest(): (boolean, string)
	local cases: { { any } } = {
		-- D, quality, v0, first hop length, first hop time, apex, total time, angle (nil = the tier's), bounce lengths, roll length
		{ 115, 2, 182.5, 80.6, 0.68, 11.2, 2.14, nil, { 18.1, 5.8 }, 10.5 },
		{ 400, 4, 346.6, 282.3, 1.21, 35.8, 3.71, 22.4, { 65.9, 21.6, 8.3 }, 21.8 },
		{ 1054, 2, 780.6, 747.5, 1.37, 45.5, 4.43, 11.1, { 167.6, 54.0, 20.6 }, 64.3 },
		{ 3000, 4, 1488.6, 2147.3, 2.01, 98.0, 5.87, 8.4, nil, nil },
		{ 8983, 2, 3934.5, 6546.3, 2.33, 132.7, 6.51, 3.7, nil, nil },
	}
	local out, all = {}, true
	local function near(a: number, b: number, tol: number): boolean
		return math.abs(a - b) <= math.max(math.abs(b) * tol, 0.06)
	end
	for _, c in ipairs(cases) do
		local p = FlightModel.plan(c[1], c[2], nil)
		local endD = FlightModel.at(p, p.total)
		local lastD = FlightModel.at(p, p.total - 1e-4)
		local ok = near(p.v0, c[3], 0.01) and near(p.hops[1].len, c[4], 0.01) and near(p.hops[1].T, c[5], 0.02) and near(p.apex, c[6], 0.01) and near(p.total, c[7], 0.01)
		ok = ok and math.abs(endD - c[1]) < 0.01 and math.abs(lastD - c[1]) < 0.05 and math.abs(p.kx - 1) < 1e-6
		if c[8] then
			ok = ok and near(p.angle, c[8], 0.02)
		end
		local bl = {}
		for i = 2, #p.hops do
			bl[i - 1] = ("%.1f"):format(p.hops[i].len)
			if c[9] then
				ok = ok and c[9][i - 1] ~= nil and near(p.hops[i].len, c[9][i - 1], 0.015)
			end
		end
		if c[9] then
			ok = ok and #p.hops - 1 == #c[9] and near(p.rollLen, c[10], 0.015)
		end
		all = all and ok
		table.insert(out, ("D %d q%d: %s v0 %.1f angle %.1f first %.1f in %.2f apex %.1f bounces %s roll %.1f total %.2f"):format(
			c[1], c[2], if ok then "PASS" else "FAIL", p.v0, p.angle, p.hops[1].len, p.hops[1].T, p.apex, table.concat(bl, "/"), p.rollLen, p.total))
	end
	-- batch AF5: slow motion off the foot (H 0.30): v0, s0, studs travelled at half of H, real seconds added
	for _, c in ipairs({ { 182.5, 0.986, nil, 0.003 }, { 346.6, 0.519, 27.8, 0.108 }, { 780.6, 0.231, 29.8, 0.173 }, { 1488.6, 0.121, 33.1, 0.198 }, { 3934.5, 0.046, 44.6, 0.215 } } :: { { any } }) do
		local s0, delay = FlightModel.launchS0(c[1]), FlightModel.launchDelay(c[1])
		local half = c[1] * FlightModel.launchTau(c[1], FlightModel.Launch.H / 2)
		local ok = math.abs(s0 - c[2]) < 0.001 and math.abs(delay - c[4]) < 0.001 and (c[3] == nil or math.abs(half - c[3]) < 0.1)
		ok = ok and math.abs(FlightModel.launchTau(c[1], FlightModel.Launch.H) - (FlightModel.Launch.H - delay)) < 1e-9 and math.abs(FlightModel.launchTau(c[1], 1) - (1 - delay)) < 1e-9
		all = all and ok
		table.insert(out, ("launch v0 %.1f: %s s0 %.3f half %.1f delay %.3f"):format(c[1], if ok then "PASS" else "FAIL", s0, half, delay))
	end
	-- seeded plans: still stop exactly at D, and the same seed gives the same plan
	for seed = 1, 40 do
		local D = 60 + seed * seed * 13.7
		local q = seed % 5 + 1
		local a, b = FlightModel.plan(D, q, seed * 7919), FlightModel.plan(D, q, seed * 7919)
		local endD = FlightModel.at(a, a.total - 1e-5)
		if math.abs(endD - D) > 0.01 or a.total ~= b.total or a.total ~= a.total or a.total <= 0 or a.total > 30 then
			all = false
			table.insert(out, ("seed %d D %.0f q%d: FAIL end %.3f total %.3f kx %.6f"):format(seed, D, q, endD, a.total, a.kx))
		end
	end
	return all, table.concat(out, "\n")
end

return FlightModel
