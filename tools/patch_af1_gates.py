import io

p = r"F:\KungfuKick\src\client\FlightPath.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


def cut(a, b, new):
    global s
    i = s.index(a)
    j = s.index(b, i)
    s = s[:i] + new + s[j:]


rep(
    "--   * no arc passes through the crossbar of a zone gate: its apex is lowered (or raised) until the ball goes under or over it",
    "--   * no arc passes through the crossbar of a zone gate: near a gate the ball dips under the bar (through the gate) or hops over it",
)
rep(
    "	wobble: number,\n",
    "	wobble: number,\n	dodges: { Dodge },\n",
)
rep(
    "export type Path = {",
    "export type Dodge = { g: number, shift: number, near: number, far: number } -- height shift around gate g, fading out over near / far studs\nexport type Path = {",
)
# old "scale the apex" helper -> local dodge
cut(
    "local function hitsGate(",
    "-- total: server distance",
    """-- GATE CROSSBAR: a tall arc crosses the height of the crossbar for hundreds of studs, so some gate always stands in the way and no change of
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

""",
)
cut(
    "	for i, a in ipairs(arcs) do -- under or over every gate crossbar, never through it",
    "	side = if side < 0 then -1 else 1",
    """	local dodges: { Dodge } = {}
	for i, a in ipairs(arcs) do -- under or over every gate crossbar, never through it
		if not (hitsWall and i == #arcs) then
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

""",
)
rep(
    "		wobble = if quality == 1 then F.MissWobble else 0,\n",
    "		wobble = if quality == 1 then F.MissWobble else 0,\n		dodges = dodges,\n",
)
rep(
    "			return a.apex * shape((d - a.d0) / (a.d1 - a.d0), a.first), i\n",
    """			local h = a.apex * shape((d - a.d0) / (a.d1 - a.d0), a.first)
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
""",
)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))

p = r"F:\KungfuKick\src\client\Tuning.lua"
s = io.open(p, encoding="utf-8", newline="").read()
rep("	GateDepth = 10,", "	GateDepth = 10,\n	GateBlend = 90, -- studs over which the ball eases under or over a crossbar".replace("\n", "\r\n" if "\r\n" in s else "\n"))
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
