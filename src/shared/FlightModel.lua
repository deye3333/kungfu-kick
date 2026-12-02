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

-- LAUNCH ANGLE STYLES (batch AF6). The physics is the same in every style; only the way the launch angle is CHOSEN differs:
-- the FLOOR angle (degrees) per quality. The angle starts at the highest one of the tier; when the first apex would pass the near
-- ceiling (FlightModel.ceiling) it is lowered, but not below the floor; only the far ceiling (FlightModel.ceilingFar) can push it
-- under the floor. "cur" = no floor (the rule of place version 161: a stronger kick only gets flatter), "mid" = the owner's choice,
-- "high" = the floor is the highest angle. The style of a kick is kept by the SERVER per player and sent with the kick result.
FlightModel.MinAngle = 0.2 -- degrees: the lowest angle any rule may reach
FlightModel.Styles = {
	cur = { 0.2, 0.2, 0.2, 0.2, 0.2 },
	mid = { 9, 16, 18, 21, 24 },
	high = { 11, 24, 28, 32, 35 },
} :: { [string]: { number } }
FlightModel.StyleNames = { "cur", "mid", "high" }
FlightModel.DefaultStyle = "mid" -- "cur" = behaviour of place version 161

-- a valid style name; anything else is the default
function FlightModel.style(name: any): string
	return if typeof(name) == "string" and FlightModel.Styles[name] then name else FlightModel.DefaultStyle
end

-- SLOW MOTION OFF THE FOOT (batch AF5, Features.LaunchSlowMo; picture only). For H real seconds after the hit-stop the picture runs at
-- the rate s(u) = s0 + (1 - s0) * (u / H) ^ 3, with s0 = clamp(FirstSpeed / v0, 0.01, 1): a weak kick is hardly slowed, a strong one
-- starts at about 3 studs per frame and bursts away. Picture time tau(u) = s0 * u + (1 - s0) * u ^ 4 / (4 * H ^ 3). The kick therefore
-- lasts launchDelay(v0) = H - tau(H) = 0.75 * H * (1 - s0) real seconds longer: the server and the client both add it.
-- batch K (Features.ContactBeat): 0.42 s and a slower start (35 studs/s), so the ball is still next to the kicker while the camera
-- holds the close-up for Contact.HoldClose seconds
local ContactBeat = require(script.Parent.Features).ContactBeat == true
-- NO BOUNCE (batch NB1, Features.NoBounce): the ball flies ONE arc from the foot to exactly D and stands still where it lands: no
-- bounces, no roll. The physics of the arc and the angle rule are unchanged; only the far ceiling is new (see ceilingFar).
local NoBounce = require(script.Parent.Features).NoBounce == true
FlightModel.NoBounce = NoBounce
local Endless = (require(script.Parent.Features) :: any).EndlessLane == true
FlightModel.MaxShow = 3.2 -- endless lane: longest time in the air of one kick (seconds)
-- batch P1 (endless lane): the ball is never DRAWN higher than ApexMax studs (the side walls are 120 high and the camera stays under
-- them). The arc is solved as before; past that height its heights are scaled down evenly (plan.yScale). Distance and time are untouched.
FlightModel.ApexMax = 100
-- batch H1 (the owner, 03/12: the ball flew too high, the edge of the map came into view): the arc stays LOW. Near ceiling at most
-- NearCap, far ceiling FarCap for every distance (FarSlope 0), both x ceiling factor of the timing (0.7 .. 1.3) x HeightScale. Before:
-- near 160, FarCap 280, FarSlope 0.07 (a kick to The Wall peaked at 252 .. 364 studs; now 63 .. 91).
FlightModel.NearCap = 60
-- batch F2: a far kick must be in the air longer than a near one although both peak at the ceiling. A flight whose apex sits on the far
-- ceiling is played SLOWER by the factor 1 + SlowMax x (X - SlowFrom) / (SlowTo - SlowFrom) (clamped to 0 .. 1): the same arc, every
-- speed divided by the factor (as if gravity were weaker). The Wall (X 2,892): x 1.45, about 2.3 s for an OK kick.
FlightModel.SlowFrom, FlightModel.SlowTo, FlightModel.SlowMax = 850, 2892.42, 0.45
FlightModel.FarCap = 70 -- far ceiling with NoBounce: max(FarCap, FarSlope x D) x ceiling factor of the timing x HeightScale
FlightModel.FarSlope = 0.02 -- only matters beyond 3,500 studs of lane (the lane ends at The Wall, X 2,892): keeps a very long arc solvable
FlightModel.WallOver = 26 -- NoBounce, a kick into The Wall: the arc is aimed this far behind the wall
FlightModel.ImpactSteps = { 70, 130, 150, 165 } -- batch H1: was 70 / 130 / 200 / 270; with the low arc a far kick lands at 139 (OK), 158 (Perfect), 170 (special) -- impact level = 1 + how many of these the vertical landing speed reaches
FlightModel.Launch = if ContactBeat then { H = 0.42, FirstSpeed = 35 } else { H = 0.30, FirstSpeed = 180 }
-- THE CONTACT (batch K): real seconds of the hit-stop by quality (1 Miss, 2 OK, 3 Good, 4 Perfect, 5 Chi special / secret shot);
-- Base = the hit-stop before this batch; HoldClose = real seconds the camera stays at the close-up after the ball has left the foot;
-- BlendEnd = real seconds after the release at which the camera is behind the ball (before the slow motion ends)
FlightModel.Contact = { Hitstop = { 0.10, 0.14, 0.16, 0.18, 0.22 }, Base = 0.06, HoldClose = 0.12, BlendEnd = 0.38, On = ContactBeat }

-- real seconds of the hit-stop of a kick of this quality; nil = the old hit-stop (Features.ContactBeat off)
function FlightModel.contactHold(q: number): number?
	if not FlightModel.Contact.On then
		return nil
	end
	return FlightModel.Contact.Hitstop[math.clamp(math.floor(q), 1, 5)]
end

-- real seconds the kick lasts longer than before batch K because of the longer hit-stop (server and client add the same)
function FlightModel.contactExtra(q: number): number
	local hold = FlightModel.contactHold(q)
	return if hold then math.max(hold - FlightModel.Contact.Base, 0) else 0
end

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
	slow: number, -- batch F2: time factor of a capped far flight (1 = none)
	kx: number, -- horizontal stretch that makes the sum exactly D (1 unless the solve could not close the gap)
	side: number, -- 1 / -1: side the first hop swerves to
	swerve: number, -- studs (unsigned)
	drift: number, -- studs the bounces move on to the other side
	curl: number, -- studs the roll adds
	-- the landing of the FIRST hop (batch NB1): speeds at the touchdown, angle of descent (degrees), impact level 1..5 and the real
	-- seconds the show stays on the landed ball (0 unless NoBounce)
	impactU: number,
	impactW: number,
	impactAngle: number,
	impactLevel: number,
	landingHold: number,
}

-- impact level 1..5 from the vertical speed of the touchdown
function FlightModel.impactLevel(w: number): number
	local n = 1
	for _, step in ipairs(FlightModel.ImpactSteps) do
		if math.abs(w) >= step then
			n += 1
		end
	end
	return n
end

-- real seconds the show holds on the landed ball (NoBounce)
function FlightModel.landingHold(w: number): number
	return math.clamp(0.40 + 0.0012 * math.abs(w), 0.45, 0.85)
end

function FlightModel.ceiling(D: number, quality: number): number
	-- the apex rule of the AF1 flight (the owner: the ball need not fly higher than it did)
	return math.clamp(2.2 * math.sqrt(D / 2), 8, math.max(FlightModel.NearCap, FlightModel.FarSlope * D)) * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
end

-- the far ceiling (batch AF6): no first apex is ever higher than this, whatever the style
-- batch NB1: with NoBounce the whole distance is one arc, so the ceiling grows with the distance D
function FlightModel.ceilingFar(quality: number, D: number?): number
	local base = if NoBounce then math.max(FlightModel.FarCap, FlightModel.FarSlope * (D or 0)) else 160
	return base * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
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
		if NoBounce then -- one arc: the ball stands still where it lands
			return hops, lam, t0, x0, 0, FlightModel.MU * g, 0
		end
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
-- opts (picture only, they never change the timing): side = 1 / -1, roomSide / roomBack = studs free on the swerve side / the other side;
-- style = launch angle style (FlightModel.Styles; nil or unknown = FlightModel.DefaultStyle)
function FlightModel.plan(D: number, quality: number, seed: number?, opts: Options?, style: string?): Plan
	quality = math.clamp(math.floor(quality), 1, 5)
	D = math.max(D, 0.5)
	local Q = FlightModel.Quality[quality]
	local angle, drag = Q.angle, Q.drag
	local floorAngle = FlightModel.Styles[FlightModel.style(style)][quality]
	local jit: { number }? = nil
	local rng = if seed then Random.new(seed) else nil
	if rng then
		local af = 1 + rng:NextNumber(-0.06, 0.06)
		angle *= af
		if floorAngle > FlightModel.MinAngle then -- the variation of the angle moves the floor with it
			floorAngle *= af
		end
		drag *= 1 + rng:NextNumber(-0.12, 0.12)
		local j = {}
		for i = 1, FlightModel.MaxBounces + 1 do
			j[i] = rng:NextNumber(-0.04, 0.04)
		end
		jit = j
	end
	local v0 = solveSpeed(D, angle, drag, jit)
	local hops, lam, t0, x0, u, d, rollLen = chain(v0, angle, drag, jit)
	floorAngle = math.clamp(floorAngle, FlightModel.MinAngle, angle)
	-- lowers the angle inside [from, angle] until the first apex touches `cap` (the flight is solved to D at every step)
	local function lower(from: number, cap: number)
		local lo, hi = from, angle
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
	local cap = FlightModel.ceiling(D, quality)
	if hops[1].apex > cap then -- too high for the near ceiling: lower the launch angle, but not below the floor of the style
		local atFloor = false
		if floorAngle > FlightModel.MinAngle then
			local v = solveSpeed(D, floorAngle, drag, jit)
			local h = chain(v, floorAngle, drag, jit)
			atFloor = h[1].apex > cap
		end
		if atFloor then
			angle = floorAngle
			v0 = solveSpeed(D, angle, drag, jit)
			hops, lam, t0, x0, u, d, rollLen = chain(v0, angle, drag, jit)
		else
			lower(floorAngle, cap)
		end
	end
	local far = FlightModel.ceilingFar(quality, D)
	if hops[1].apex > far * (1 + 1e-9) then -- the far ceiling holds for every style
		lower(FlightModel.MinAngle, far)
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
	-- batch F2: the slow factor of a capped far flight (1 = none). Impact level and landing hold stay those of the real arc.
	local slow = 1
	if NoBounce and hops[1].apex >= far * 0.999 then
		slow = 1 + FlightModel.SlowMax * math.clamp((D - FlightModel.SlowFrom) / (FlightModel.SlowTo - FlightModel.SlowFrom), 0, 1)
	end
	-- batch EL1b step 3 (endless lane): past the place of the old wall the time in the air still grows with the distance, but slowly
	-- (the arc gets higher), and it never passes MaxShow seconds: a longer arc is played faster.
	if NoBounce and Endless and (t0 + rollT) * slow > FlightModel.MaxShow then
		slow = FlightModel.MaxShow / math.max(t0 + rollT, 1e-6)
	end
	local level, hold = FlightModel.impactLevel(hops[1].wT), if NoBounce then FlightModel.landingHold(hops[1].wT) else 0
	local impactW = math.abs(hops[1].wT)
	if slow ~= 1 then
		v0 /= slow
		hops[1].T *= slow -- one arc (NoBounce): t0 is 0
	end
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
		total = (t0 + rollT) * slow,
		slow = slow,
		r1 = hops[1].len * kx,
		apex = hops[1].apex * (if Endless and hops[1].apex > FlightModel.ApexMax then FlightModel.ApexMax / hops[1].apex else 1),
		yScale = if Endless and hops[1].apex > FlightModel.ApexMax then FlightModel.ApexMax / hops[1].apex else 1,
		kx = kx,
		side = side,
		swerve = amp,
		drift = drift,
		curl = curl,
		impactU = hops[1].uT * kx,
		impactW = impactW,
		impactAngle = math.deg(math.atan2(math.abs(hops[1].wT), math.max(hops[1].uT * kx, 1e-9))),
		impactLevel = level,
		landingHold = hold,
	}
end

-- state at time t (seconds after the ball left the foot): distance along the lane, height above the ground, horizontal speed,
-- vertical speed, phase (hop index 1..n; n + 1 = rolling; n + 2 = standing still)
function FlightModel.at(plan: Plan, t: number): (number, number, number, number, number)
	local n = #plan.hops
	if t >= plan.total then
		return plan.D, 0, 0, 0, n + 2
	end
	local slow = plan.slow
	t /= slow -- batch F2: the arc is played `slow` times slower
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
			local ys = plan.yScale or 1
			return (h.x0 + h.u / lam * (1 - e)) * plan.kx, math.max(k / lam * (1 - e) - g * s / lam, 0) * ys, h.u * e * plan.kx / slow, (k * e - g / lam) / slow * ys, i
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
function FlightModel.show(D: number, reach: number?, hitsWall: boolean, quality: number, seed: number?, opts: Options?, style: string?): (number, Plan)
	if hitsWall then
		-- batch NB1: one arc would still be far up in the sky at D, so with NoBounce the ball is aimed to come down WallOver studs
		-- behind the wall: it meets the wall face about 10 to 14 studs above the ground
		local far = if NoBounce then D + FlightModel.WallOver else math.clamp(reach or D, D * 1.02, D * 4)
		local plan = FlightModel.plan(far, quality, seed, opts, style)
		return FlightModel.timeAt(plan, D), plan
	end
	local plan = FlightModel.plan(D, quality, seed, opts, style)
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
	for _, c in ipairs(if NoBounce then {} else cases) do
		local p = FlightModel.plan(c[1], c[2], nil, nil, "cur")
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
	-- batch K: with Features.ContactBeat the values of H 0.42, first speed 35
	local launchCases = if ContactBeat
		then { { 182.5, 0.192, 8.3, 0.255 }, { 346.6, 0.101, 9.4, 0.283 }, { 780.6, 0.045, 12.2, 0.301 }, { 1488.6, 0.024, 16.9, 0.308 }, { 3934.5, 0.010, 33.8, 0.312 } }
		else { { 182.5, 0.986, nil, 0.003 }, { 346.6, 0.519, 27.8, 0.108 }, { 780.6, 0.231, 29.8, 0.173 }, { 1488.6, 0.121, 33.1, 0.198 }, { 3934.5, 0.046, 44.6, 0.215 } }
	for _, c in ipairs(launchCases :: { { any } }) do
		local s0, delay = FlightModel.launchS0(c[1]), FlightModel.launchDelay(c[1])
		local half = c[1] * FlightModel.launchTau(c[1], FlightModel.Launch.H / 2)
		local ok = math.abs(s0 - c[2]) < 0.001 and math.abs(delay - c[4]) < 0.001 and (c[3] == nil or math.abs(half - c[3]) < 0.1)
		ok = ok and math.abs(FlightModel.launchTau(c[1], FlightModel.Launch.H) - (FlightModel.Launch.H - delay)) < 1e-9 and math.abs(FlightModel.launchTau(c[1], 1) - (1 - delay)) < 1e-9
		all = all and ok
		table.insert(out, ("launch v0 %.1f: %s s0 %.3f half %.1f delay %.3f"):format(c[1], if ok then "PASS" else "FAIL", s0, half, delay))
	end
	-- batch AF6: check values of the three styles (no variation). D, quality, angle, v0, first hop, seconds in the air, apex, total
	local styleCases: { [string]: { { number } } } = {
		all = { { 60, 2, 24.00, 126.8, 38.9, 0.47, 5.4, 1.73 }, { 154, 1, 11.00, 277.7, 89.8, 0.48, 5.5, 2.51 }, { 187, 2, 24.00, 232.7, 131.0, 0.86, 18.1, 2.74 } },
		cur = { { 428, 2, 17.13, 406.1, 302.3, 1.09, 29.0, 3.64 }, { 435, 4, 21.62, 366.2, 306.4, 1.24, 37.3, 3.85 }, { 980, 2, 11.48, 739.3, 694.3, 1.34, 43.8, 4.39 },
			{ 980, 4, 14.80, 646.9, 689.6, 1.52, 56.0, 4.74 }, { 3000, 4, 8.45, 1488.6, 2147.3, 2.01, 98.0, 5.87 }, { 8983, 2, 3.73, 3934.5, 6546.3, 2.33, 132.7, 6.51 } },
		mid = { { 428, 2, 17.13, 406.1, 302.3, 1.09, 29.0, 3.64 }, { 435, 4, 21.62, 366.2, 306.4, 1.24, 37.3, 3.85 }, { 980, 2, 16.00, 637.6, 701.4, 1.60, 62.5, 4.89 },
			{ 980, 4, 21.00, 560.8, 701.8, 1.84, 82.8, 5.37 }, { 1558.6, 2, 16.00, 809.8, 1131.4, 2.03, 100.8, 5.91 }, { 2308.7, 2, 15.38, 1005.7, 1684.3, 2.43, 144.0, 6.71 },
			{ 3000, 4, 15.45, 1124.7, 2166.3, 2.75, 184.0, 7.38 }, { 8983, 2, 4.04, 3782.4, 6553.4, 2.43, 144.0, 6.71 } },
		high = { { 428, 2, 24.00, 357.1, 308.4, 1.32, 42.7, 3.84 }, { 435, 4, 32.00, 323.1, 312.8, 1.57, 60.1, 4.21 }, { 980, 2, 24.00, 543.9, 715.6, 2.02, 99.0, 5.51 },
			{ 980, 4, 32.00, 486.9, 710.5, 2.37, 136.4, 6.09 }, { 1558.6, 2, 22.17, 706.9, 1137.0, 2.43, 144.0, 6.71 }, { 2308.7, 2, 15.38, 1005.7, 1684.3, 2.43, 144.0, 6.71 },
			{ 3000, 4, 15.45, 1124.7, 2166.3, 2.75, 184.0, 7.38 }, { 8983, 2, 4.04, 3782.4, 6553.4, 2.43, 144.0, 6.71 } },
	}
	local nStyle, nStyleOk = 0, 0
	for _, name in ipairs(FlightModel.StyleNames) do
		for _, list in ipairs(if NoBounce then {} else { styleCases.all, styleCases[name] }) do
			for _, c in ipairs(list) do
				local p = FlightModel.plan(c[1], c[2], nil, nil, name)
				local function rel(a: number, b: number): boolean
					return math.abs(a - b) <= math.max(math.abs(b) * 0.005, 0.05)
				end
				local ok = math.abs(p.angle - c[3]) <= 0.03 and rel(p.v0, c[4]) and rel(p.hops[1].len, c[5]) and math.abs(p.hops[1].T - c[6]) <= 0.02 and rel(p.apex, c[7]) and math.abs(p.total - c[8]) <= 0.02
				ok = ok and math.abs(FlightModel.at(p, p.total - 1e-5) - c[1]) < 0.01
				nStyle += 1
				nStyleOk += if ok then 1 else 0
				if not ok then
					all = false
					table.insert(out, ("style %s D %s q%d: FAIL angle %.2f v0 %.1f first %.1f in %.2f apex %.1f total %.2f"):format(name, tostring(c[1]), c[2], p.angle, p.v0, p.hops[1].len, p.hops[1].T, p.apex, p.total))
				end
			end
		end
	end
	table.insert(out, ("styles: %d / %d check values"):format(nStyleOk, nStyle))
	-- "cur" is the rule of place version 161: six seeded plans recorded from that version (D, v0, angle, total)
	local nCur = 0
	for _, c in ipairs({
		{ 60, 126.81462312006867, 23.745338441515589, 1.7342381542685783 },
		{ 187, 233.19162040624957, 23.745338441515589, 2.7389012181633756 },
		{ 428, 405.67115403141452, 17.140054271257974, 3.6509467203520325 },
		{ 980, 740.37348423650076, 11.457299403151509, 4.3343296245946465 },
		{ 3000, 1718.5152175296516, 6.4940607644526356, 5.1494050672850031 },
		{ 8983, 3945.5984502904321, 3.718568356934937, 6.4134309382325245 },
	}) do
		local p = FlightModel.plan(c[1], 2, 12345, nil, "cur")
		if NoBounce or math.abs(p.v0 - c[2]) < 1e-6 and math.abs(p.angle - c[3]) < 1e-6 and math.abs(p.total - c[4]) < 1e-6 then
			nCur += 1
		else
			all = false
			table.insert(out, ("cur D %d: FAIL v0 %.9f angle %.9f total %.9f"):format(c[1], p.v0, p.angle, p.total))
		end
	end
	table.insert(out, if NoBounce then "bounce check values skipped (NoBounce on)" else ("cur = version 161: %d / 6"):format(nCur))
	if NoBounce then
		-- batch NB1: one arc. X, quality, angle, v0, apex, seconds in the air, angle of descent (no variation)
		local nb: { [string]: { { number } } } = {
			mid = { { 60, 2, 24.00, 157.5, 8.3, 0.58, 35.7 }, { 115, 2, 22.79, 222.4, 15.0, 0.79, 34.1 }, { 154, 1, 11.00, 363.7, 9.5, 0.63, 18.3 }, { 187, 2, 18.23, 310.9, 19.1, 0.89, 28.0 },
				{ 428, 2, 16.00, 498.1, 38.1, 1.25, 24.8 }, { 435, 4, 21.00, 441.5, 51.3, 1.45, 31.1 }, { 858.29, 2, 13.29, 766.2, 63.0, 1.61, 20.8 }, { 980, 2, 11.69, 846.8, 63.0, 1.65, 18.4 },
				{ 980, 4, 14.97, 746.1, 80.5, 1.87, 22.8 }, { 1903.33, 2, 6.08, 1352.2, 63.0, 1.98, 9.7 }, { 2308.7, 2, 5.02, 1526.6, 63.0, 2.13, 8.1 }, { 2892.42, 2, 4.01, 1740.6, 63.0, 2.33, 6.4 },
				{ 2892.42, 4, 5.17, 1515.4, 80.5, 2.64, 8.1 }, { 2892.42, 5, 5.91, 1401.6, 91.0, 2.80, 9.0 }, { 4492.42, 4, 4.28, 2074.7, 103.3, 2.99, 6.7 }, { 6092.42, 2, 3.31, 2776.6, 109.7, 3.08, 5.3 } },
			cur = { { 428, 2, 12.28, 562.3, 29.0, 1.09, 19.3 }, { 980, 2, 8.19, 1033.2, 43.8, 1.34, 13.1 }, { 2892.42, 4, 4.44, 2370.7, 69.0, 1.68, 6.9 } },
			high = { { 187, 2, 24.00, 278.0, 25.9, 1.03, 35.7 }, { 980, 2, 11.69, 846.8, 63.0, 1.65, 18.4 }, { 980, 4, 14.97, 746.1, 80.5, 1.87, 22.8 }, { 1903.33, 2, 6.08, 1352.2, 63.0, 1.98, 9.7 } },
		}
		local n, nOk = 0, 0
		for _, name in ipairs(FlightModel.StyleNames) do
			for _, c in ipairs(nb[name]) do
				local p = FlightModel.plan(c[1], c[2], nil, nil, name)
				local function rel(a: number, b: number): boolean
					return math.abs(a - b) <= math.max(math.abs(b) * 0.005, 0.05)
				end
				local ok = math.abs(p.angle - c[3]) <= 0.03 and rel(p.v0, c[4]) and rel(p.apex, if Endless then math.min(c[5], FlightModel.ApexMax) else c[5]) and math.abs(p.total - c[6]) <= 0.02 and math.abs(p.impactAngle - c[7]) <= 0.15
				ok = ok and #p.hops == 1 and p.rollLen == 0 and math.abs(FlightModel.at(p, p.total - 1e-6) - c[1]) < 0.01 and FlightModel.at(p, p.total) == p.D
				n += 1
				nOk += if ok then 1 else 0
				if not ok then
					all = false
					table.insert(out, ("one arc %s X %s q%d: FAIL angle %.2f v0 %.1f apex %.1f T %.2f descent %.1f"):format(name, tostring(c[1]), c[2], p.angle, p.v0, p.apex, p.total, p.impactAngle))
				end
			end
		end
		-- impact level and landing hold (style mid): X, quality, level, hold
		for _, c in ipairs({ { 60, 2, 1, 0.46 }, { 187, 2, 2, 0.49 }, { 435, 4, 2, 0.55 }, { 980, 2, 3, 0.57 }, { 1903.33, 2, 3, 0.57 }, { 2892.42, 2, 3, 0.57 }, { 2892.42, 4, 4, 0.59 }, { 2892.42, 5, 5, 0.60 } }) do
			local p = FlightModel.plan(c[1], c[2], nil, nil, "mid")
			local ok = p.impactLevel == c[3] and math.abs(p.landingHold - c[4]) <= 0.006
			n += 1
			nOk += if ok then 1 else 0
			if not ok then
				all = false
				table.insert(out, ("impact X %s q%d: FAIL level %d hold %.3f w %.1f"):format(tostring(c[1]), c[2], p.impactLevel, p.landingHold, p.impactW))
			end
		end
		table.insert(out, ("one arc (NoBounce): %d / %d check values"):format(nOk, n))
	end
	-- seeded plans: still stop exactly at D, and the same seed gives the same plan
	for seed = 1, 40 do
		local D = 60 + seed * seed * 13.7
		local q = seed % 5 + 1
		local a, b = FlightModel.plan(D, q, seed * 7919), FlightModel.plan(D, q, seed * 7919)
		local endD = FlightModel.at(a, a.total - 1e-5)
		-- (a ball that lands at speed is still impactU x 1e-5 studs short of D at that moment)
		if math.abs(endD - D) > 0.01 + a.impactU * (if NoBounce then 2e-5 else 0) or FlightModel.at(a, a.total) ~= D or a.total ~= b.total or a.total ~= a.total or a.total <= 0 or a.total > 30 then
			all = false
			table.insert(out, ("seed %d D %.0f q%d: FAIL end %.3f total %.3f kx %.6f"):format(seed, D, q, endD, a.total, a.kx))
		end
	end
	return all, table.concat(out, "\n")
end

-- batch AF6: n random kicks (D 15..30,000, every quality, every style, with variation): the ball stops within 0.01 stud of D, the
-- first apex is not more than 0.5% over the far ceiling, the time is finite and positive, the angle lies in [MinAngle, highest x 1.06].
-- Returns (number passed, n, text of the first failures). Heavy: `yield` (optional) is called every 25 kicks.
function FlightModel.fuzz(n: number, seed: number, yield: (() -> ())?): (number, number, string)
	local rng = Random.new(seed)
	local pass, bad = 0, {}
	for i = 1, n do
		local D = 15 * ((if NoBounce then 20000 / 15 else 2000) ^ rng:NextNumber())
		local q = rng:NextInteger(1, 5)
		local name = FlightModel.StyleNames[rng:NextInteger(1, #FlightModel.StyleNames)]
		local sd = rng:NextInteger(1, 2 ^ 31 - 1)
		local p = FlightModel.plan(D, q, sd, nil, name)
		local endD = FlightModel.at(p, p.total - 1e-6)
		local ok = math.abs(endD - D) < 0.01 and (p.apex <= FlightModel.ceilingFar(q, D) * 1.005 or p.angle <= FlightModel.MinAngle + 1e-6) and p.total == p.total and p.total > 0 and p.total < math.huge
		ok = ok and p.angle >= FlightModel.MinAngle - 1e-9 and p.angle <= FlightModel.Quality[q].angle * 1.06 + 1e-9
		if ok then
			pass += 1
		elseif #bad < 5 then
			table.insert(bad, ("D %.1f q%d %s seed %d: end %.4f apex %.1f total %.3f angle %.2f"):format(D, q, name, sd, endD, p.apex, p.total, p.angle))
		end
		if yield and i % 25 == 0 then
			yield()
		end
	end
	return pass, n, table.concat(bad, "; ")
end

return FlightModel
