--!strict
-- LANE RULER (batch EL1b). The real distance D of a kick grows by powers, so the lane cannot be drawn 1 : 1 for ever. The ruler draws the
-- lane true to scale up to mark 5 and gives every later mark exactly 160 studs:
--   real distance D  -> lane position X = toLane(D);   lane position X -> real distance = toReal(X)
-- The HUD, the mark signs and the result card ALWAYS show the real distance. Pure functions, no state; the same on server and client.
-- The mark formula (first mark 60, step x 1.25) is Econ's: D(n) = K x (1.25 ^ n - 1), K = 60 / 0.25 = 240.
local Econ = require(script.Parent.Econ)
local Features = require(script.Parent.Features)

local LaneRuler = {}

local K = Econ.MarkK
local STEP = Econ.MarkStep
local LN = math.log(STEP)
LaneRuler.K = K
LaneRuler.Join = 5 -- the lane is 1 : 1 up to this mark
LaneRuler.Pitch = 160 -- studs of lane per mark after it
LaneRuler.MaxMark = 2000
LaneRuler.D5 = K * (STEP ^ LaneRuler.Join - 1) -- 492.421875
LaneRuler.on = Features.LaneRuler == true or (Features :: any).EndlessLane == true -- the endless lane always uses the ruler
if (Features :: any).EndlessLane == true and Features.LaneRuler ~= true then
	warn("[KKE] Features.EndlessLane needs the lane ruler: the ruler is used although Features.LaneRuler is off")
end

local JOIN, PITCH, MAX, D5 = LaneRuler.Join, LaneRuler.Pitch, LaneRuler.MaxMark, LaneRuler.D5

local function bad(v: number): boolean
	return typeof(v) ~= "number" or v ~= v or v <= 0
end

-- marks passed at real distance d, with its fraction (0 for a bad value, never over 2000)
function LaneRuler.markIndex(d: number): number
	if bad(d) then
		return 0
	end
	return math.min(MAX, math.log(d / K + 1) / LN)
end

-- real distance of mark n (n may have a fraction)
function LaneRuler.markDistance(n: number): number
	if typeof(n) ~= "number" or n ~= n then
		return 0
	end
	return K * (STEP ^ math.clamp(n, 0, MAX) - 1)
end

function LaneRuler.toLane(d: number): number
	if bad(d) then
		return 0
	end
	if d <= D5 then
		return d
	end
	return D5 + PITCH * (LaneRuler.markIndex(d) - JOIN)
end

function LaneRuler.toReal(x: number): number
	if bad(x) then
		return 0
	end
	if x <= D5 then
		return x
	end
	return LaneRuler.markDistance(JOIN + (x - D5) / PITCH)
end

function LaneRuler.markX(n: number): number
	return LaneRuler.toLane(LaneRuler.markDistance(n))
end

-- THE TWO FUNCTIONS THE GAME CALLS. world = the player's world (marks of world w stand at Econ.tough(w) times the distance, so they keep
-- their place on the lane in every world). With Features.LaneRuler off both return their input: the lane is 1 : 1 as before.
function LaneRuler.lane(d: number, world: number?): number
	if not LaneRuler.on then
		return d
	end
	return LaneRuler.toLane(d / Econ.tough(world or 1))
end

function LaneRuler.real(x: number, world: number?): number
	if not LaneRuler.on then
		return x
	end
	return LaneRuler.toReal(x) * Econ.tough(world or 1)
end

-- check values of the brief (X within 0.05 studs; there and back within 1e-9 relative). Returns ok, "passed / all", first failures
function LaneRuler.selftest(): (boolean, string, string)
	local n, okN = 0, 0
	local fails: { string } = {}
	local function case(name: string, pass: boolean)
		n += 1
		if pass then
			okN += 1
		elseif #fails < 4 then
			table.insert(fails, name)
		end
	end
	local function near(a: number, b: number, tol: number): boolean
		return a == a and math.abs(a - b) <= tol
	end
	local marks = {
		{ 1, 60, 60 }, { 2, 135, 135 }, { 5, 492.42, 492.42 }, { 6, 675.53, 652.42 }, { 10, 1995.17, 1292.42 }, { 19, 16413.3, 2732.42 },
		{ 20, 20576.7, 2892.42 }, { 21, 25780.9, 3052.42 }, { 30, 193630, 4492.42 }, { 40, 1805320, 6092.42 }, { 100, 1.17818e12, 15692.42 },
		{ 2000, 1.58576e196, 319692.42 },
	}
	for _, m in ipairs(marks) do
		local d = LaneRuler.markDistance(m[1])
		case(("mark %d D"):format(m[1]), math.abs(d - m[2]) <= math.max(0.06, m[2] * 1e-5))
		case(("mark %d X"):format(m[1]), near(LaneRuler.markX(m[1]), m[3], 0.05))
	end
	local dist = {
		{ 187, 187 }, { 600, 590.69 }, { 980, 858.29 }, { 1000, 869.94 }, { 5000, 1903.33 }, { 100000, 4019.45 }, { 1e6, 5668.92 },
		{ 2.37e6, 6287.54 }, { 1e9, 10621.80 }, { 1e12, 15574.85 },
	}
	for _, m in ipairs(dist) do
		local x = LaneRuler.toLane(m[1])
		case(("D %g to X"):format(m[1]), near(x, m[2], 0.05))
		case(("D %g there and back"):format(m[1]), math.abs(LaneRuler.toReal(x) - m[1]) <= m[1] * 1e-9)
	end
	case("toLane(0)", LaneRuler.toLane(0) == 0)
	case("toLane(-5)", LaneRuler.toLane(-5) == 0)
	case("toLane(NaN)", LaneRuler.toLane(0 / 0) == 0)
	case("toLane(inf)", near(LaneRuler.toLane(math.huge), 319692.42, 0.05))
	case("toLane(1e300)", near(LaneRuler.toLane(1e300), 319692.42, 0.05))
	for _, v in ipairs({ 0, -5, 0 / 0, math.huge, 1e300, 1, 492.4, 493 }) do
		for _, f in ipairs({ LaneRuler.markIndex, LaneRuler.markDistance, LaneRuler.toLane, LaneRuler.toReal, LaneRuler.markX }) do
			local r = f(v)
			case("finite", r == r and math.abs(r) < math.huge)
		end
	end
	local slope = (LaneRuler.toLane(D5 + 1) - D5) / 1
	case("slope after mark 5", near(slope, 0.979, 0.003))
	local last, mono = 0, true
	local d = 1
	while d < 1e200 do
		local x = LaneRuler.toLane(d)
		mono = mono and x >= last
		last = x
		d *= 1.37
	end
	case("toLane never falls", mono)
	local zones = { { 0, 1, 1, 1 }, { 1, 1, 1, 1 }, { 2, 2, 2, 1 }, { 19, 10, 10, 1 }, { 20, 11, 1, 2 }, { 21, 11, 1, 2 }, { 39, 20, 10, 2 }, { 40, 21, 1, 3 }, { 200, 101, 1, 11 } }
	for _, z in ipairs(zones) do
		local zone, club, round = Econ.zoneOfMark(z[1])
		case(("zoneOfMark %d"):format(z[1]), zone == z[2] and club == z[3] and round == z[4])
	end
	for _, r in ipairs({ { 1, "I" }, { 2, "II" }, { 4, "IV" }, { 9, "IX" }, { 14, "XIV" }, { 40, "XL" }, { 90, "XC" } } :: { { any } }) do
		case("roman " .. r[1], Econ.roman(r[1]) == r[2])
	end
	case("club title", Econ.clubTitle(1, 1) == "BAMBOO VILLAGE FC" and Econ.clubTitle(1, 2) == "BAMBOO VILLAGE FC II")
	return okN == n, ("%d / %d"):format(okN, n), table.concat(fails, ", ")
end

return LaneRuler
