--!strict
-- FLIGHT PATH (batch AF1): the SHAPE of a kick on the client: how high the ball climbs, how it dives, how far it swings sideways with spin
-- and how it darts to the spin side after each landing. Presentation only: the distance along the lane is the server's (KickSim) and never changes.
--   * first flight: apex H = clamp(ApexK * sqrt(R1), ApexMin, ApexMax) * quality; apex at ApexAt of the flight, then a dive (steeper than the climb)
--   * bounces: each apex is BounceRatio of the one before (symmetric hops)
--   * sideways: swing A = clamp(SwingK * R1, SwingMin, SwingMax) * quality, peak at SwingAt, back on the aim line at the first landing;
--     after that every bounce kicks a few degrees to the spin side and the roll curls a little (never more than StopDrift + RollCurl studs in all)
--   * no arc passes through the crossbar of a zone gate: near a gate the ball dips under the bar (through the gate) or hops over it
-- All numbers live in Tuning.Flight.
local Tuning = require(script.Parent.Tuning)
local Features = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("Features"))

local FlightPath = {}

export type Arc = { d0: number, d1: number, apex: number, first: boolean }
export type Drift = { d0: number, d1: number, from: number, to: number, k: number }
export type Dodge = { g: number, shift: number, near: number, far: number } -- height shift around gate g, fading out over near / far studs
export type Path = {
	arcs: { Arc },
	drifts: { Drift },
	r1: number, -- length of the first flight
	apex: number, -- apex of the first flight
	swing: number, -- signed swing of the first flight (+ = towards +X)
	side: number, -- spin side: 1 or -1
	total: number,
	wobble: number,
	dodges: { Dodge },
}

-- height of an arc as a fraction of its apex, u = 0..1 along the arc
local function shape(u: number, first: boolean): number
	if not first then
		return 4 * u * (1 - u)
	end
	local F = Tuning.Flight
	local a = F.ApexAt
	if u < a then
		local c = 1 - u / a
		return 1 - c * c
	end
	return 1 - ((u - a) / (1 - a)) ^ F.DiveExp
end

-- d(shape)/du
local function shapeSlope(u: number, first: boolean): number
	if not first then
		return 4 * (1 - 2 * u)
	end
	local F = Tuning.Flight
	local a = F.ApexAt
	if u < a then
		return 2 * (1 - u / a) / a
	end
	return -F.DiveExp * ((u - a) / (1 - a)) ^ (F.DiveExp - 1) / (1 - a)
end

-- GATE CROSSBAR: a tall arc crosses the height of the crossbar for hundreds of studs, so some gate always stands in the way and no change of
-- the apex avoids them all. Instead the ball keeps its arc and shifts only near the gate: down to pass through the gate, or up to clear the bar.
local function dodgeOf(arc: Arc, g: number): Dodge?
	local F = Tuning.Flight
	local len = arc.d1 - arc.d0
	local lo, hi, hit = math.huge, -math.huge, false
	for i = -2, 2 do
		local u = (g + i * F.GateDepth / 2 - arc.d0) / len
		if u <= 0 or u >= 1 then
			return nil -- the arc starts or ends inside the gate: it is on the ground there
		end
		local h = arc.apex * shape(u, arc.first)
		lo, hi = math.min(lo, h), math.max(hi, h)
		hit = hit or (h > F.GateLow and h < F.GateHigh)
	end
	if not hit then
		return nil
	end
	local up, down = F.GateHigh - lo, F.GateLow - hi
	local room = F.GateDepth * 1.2
	return {
		g = g,
		shift = if up < -down then up else down,
		near = math.max(math.min(F.GateBlend, g - arc.d0 - room), 1),
		far = math.max(math.min(F.GateBlend, arc.d1 - g - room), 1),
	}
end

-- total: server distance of the forward leg; quality: 1 Miss, 2 OK, 3 Good, 4 Perfect, 5 Chi special; side: 1 / -1 from the server seed;
-- room: studs free on the spin side of the aim line (lane half width minus margin); gates: distances of the zone gates; wallHeight: The Wall
function FlightPath.new(
	total: number,
	hitsWall: boolean,
	quality: number,
	side: number,
	seed: number,
	room: number,
	gates: { number },
	wallHeight: number
): Path
	local F = Tuning.Flight
	quality = math.clamp(math.floor(quality), 1, 5)
	local count = if total < 150 then 2 elseif total < 800 then 3 else 4 -- bounces after the first flight (unchanged)
	local firstShare, rest = 0.5, 0.38
	local arcs: { Arc } = { { d0 = 0, d1 = total * firstShare, apex = 1, first = true } }
	local weights, sum = {}, 0
	for i = 1, count do
		weights[i] = 0.5 ^ (i - 1)
		sum += weights[i]
	end
	local at = total * firstShare
	for i = 1, count do
		local len = total * rest * weights[i] / sum
		table.insert(arcs, { d0 = at, d1 = at + len, apex = 1, first = false })
		at += len
	end
	if hitsWall then -- stretch the profile so the ball is at the top of its last hop when it reaches The Wall (unchanged)
		local last = arcs[#arcs]
		local k = total / ((last.d0 + last.d1) / 2)
		for _, a in ipairs(arcs) do
			a.d0 *= k
			a.d1 *= k
		end
	end
	local r1 = arcs[1].d1
	local apex = math.clamp(F.ApexK * math.sqrt(r1), F.ApexMin, F.ApexMax) * F.HeightQ[quality]
	apex = math.min(apex, r1 * F.ApexSteep) -- a dribble of a few studs does not lob straight up
	local h = apex
	for i, a in ipairs(arcs) do
		a.apex = if i == 1 then apex else math.max(h, 0.35)
		h *= F.BounceRatio
	end
	if hitsWall then
		local last = arcs[#arcs]
		last.apex = math.clamp(last.apex, 5, wallHeight * 0.5) -- strikes the face of The Wall
	end
	local dodges: { Dodge } = {}
	for i, a in ipairs(arcs) do -- under or over every gate crossbar, never through it
		if Features.GateBoards and not (hitsWall and i == #arcs) then -- batch AF4: no bar across the lane, nothing to avoid
			for _, g in ipairs(gates) do
				if g > a.d0 and g < a.d1 then
					local dodge = dodgeOf(a, g)
					if dodge then
						table.insert(dodges, dodge)
					end
				end
			end
		end
	end

	side = if side < 0 then -1 else 1
	local swing = math.clamp(F.SwingK * r1, F.SwingMin, F.SwingMax) * F.SwingQ[quality]
	swing = math.min(swing, math.max(room, 0))

	-- after the first landing: each bounce kicks BounceKickMin..Max degrees to the spin side, the roll curls a little
	local rng = Random.new(seed * 13 + 5)
	local drifts: { Drift } = {}
	local raw, rawSum = {}, 0
	for i = 2, #arcs do
		local len = arcs[i].d1 - arcs[i].d0
		local tan = math.tan(math.rad(rng:NextNumber(F.BounceKickMin, F.BounceKickMax)))
		raw[i] = { delta = tan * len / 2, tan = tan, len = len }
		rawSum += raw[i].delta
	end
	local budget = math.min(F.StopDrift, math.max(room, 0))
	local k = if rawSum > budget then budget / rawSum else 1
	local off = 0
	for i = 2, #arcs do
		local delta = raw[i].delta * k
		table.insert(drifts, {
			d0 = arcs[i].d0,
			d1 = arcs[i].d1,
			from = off,
			to = off + delta,
			k = math.clamp(raw[i].tan * raw[i].len / math.max(delta, 1e-3), 2, 12), -- sharp start: the ball leaves the ground at the kick angle
		})
		off += delta
	end
	local lastD = arcs[#arcs].d1
	if lastD < total then
		table.insert(
			drifts,
			{ d0 = lastD, d1 = total, from = off, to = off + math.min(F.RollCurl, math.max(room - off, 0)), k = 0 }
		)
	end
	return {
		arcs = arcs,
		drifts = drifts,
		r1 = r1,
		apex = arcs[1].apex,
		swing = swing * side,
		side = side,
		total = total,
		wobble = if quality == 1 then F.MissWobble else 0,
		dodges = dodges,
	}
end

-- height above the ground at distance d, and the index of the arc (nil while rolling)
function FlightPath.height(path: Path, d: number): (number, number?)
	for i, a in ipairs(path.arcs) do
		if d >= a.d0 and d < a.d1 then
			local h = a.apex * shape((d - a.d0) / (a.d1 - a.d0), a.first)
			local flat = Tuning.Flight.GateDepth * 1.2
			for _, dg in ipairs(path.dodges) do
				local off = d - dg.g
				local span = if off < 0 then dg.near else dg.far
				local w = 1 - math.clamp((math.abs(off) - flat) / span, 0, 1)
				if w > 0 then
					h += dg.shift * w * w * (3 - 2 * w)
				end
			end
			return math.max(h, 0), i
		end
	end
	return 0, nil
end

-- dh/dd at the END of arc i (negative): with the horizontal speed this gives the vertical speed of the landing
function FlightPath.landSlope(path: Path, i: number): number
	local a = path.arcs[i]
	return a.apex * shapeSlope(1, a.first) / (a.d1 - a.d0)
end

-- sideways offset from the aim line at distance d
function FlightPath.side(path: Path, d: number): number
	local F = Tuning.Flight
	if d < path.r1 then
		local u = math.clamp(d / path.r1, 0, 1)
		local p = math.log(0.5) / math.log(F.SwingAt) -- warp so the peak sits at SwingAt
		local x = path.swing * math.sin(math.pi * u ^ p)
		if path.wobble > 0 then
			x += path.wobble * math.sin(2 * math.pi * F.MissWobbleTurns * u) * math.sin(math.pi * u)
		end
		return x
	end
	local x = 0
	for _, s in ipairs(path.drifts) do
		if d >= s.d1 then
			x = s.to
		elseif d >= s.d0 then
			local u = (d - s.d0) / (s.d1 - s.d0)
			local e = if s.k > 0 then (1 - math.exp(-s.k * u)) / (1 - math.exp(-s.k)) else u * u
			return (s.from + (s.to - s.from) * e) * path.side
		end
	end
	return x * path.side
end

return FlightPath
