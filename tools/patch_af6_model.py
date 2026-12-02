# batch AF6: launch angle styles in shared/FlightModel (cur = the rule of place version 161, mid, high)
import io

P = "F:\\KungfuKick\\src\\shared\\FlightModel.lua"
s = io.open(P, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep("""local SWERVE_PEAK = 0.3257 -- highest value of s - s ^ 2.5
""", """local SWERVE_PEAK = 0.3257 -- highest value of s - s ^ 2.5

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
""")

rep("""	return math.clamp(2.2 * math.sqrt(D / 2), 8, 160) * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
end
""", """	return math.clamp(2.2 * math.sqrt(D / 2), 8, 160) * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
end

-- the far ceiling (batch AF6): no first apex is ever higher than this, whatever the style
function FlightModel.ceilingFar(quality: number): number
	return 160 * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
end
""")

rep("""-- opts (picture only, they never change the timing): side = 1 / -1, roomSide / roomBack = studs free on the swerve side / the other side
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
""", """-- opts (picture only, they never change the timing): side = 1 / -1, roomSide / roomBack = studs free on the swerve side / the other side;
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
""")

rep("""	local cap = FlightModel.ceiling(D, quality)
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
""", """	floorAngle = math.clamp(floorAngle, FlightModel.MinAngle, angle)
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
	local far = FlightModel.ceilingFar(quality)
	if hops[1].apex > far * (1 + 1e-9) then -- the far ceiling holds for every style
		lower(FlightModel.MinAngle, far)
	end
""")

rep("""function FlightModel.show(D: number, reach: number?, hitsWall: boolean, quality: number, seed: number?, opts: Options?): (number, Plan)
	if hitsWall then
		local far = math.clamp(reach or D, D * 1.02, D * 4)
		local plan = FlightModel.plan(far, quality, seed, opts)
		return FlightModel.timeAt(plan, D), plan
	end
	local plan = FlightModel.plan(D, quality, seed, opts)
""", """function FlightModel.show(D: number, reach: number?, hitsWall: boolean, quality: number, seed: number?, opts: Options?, style: string?): (number, Plan)
	if hitsWall then
		local far = math.clamp(reach or D, D * 1.02, D * 4)
		local plan = FlightModel.plan(far, quality, seed, opts, style)
		return FlightModel.timeAt(plan, D), plan
	end
	local plan = FlightModel.plan(D, quality, seed, opts, style)
""")

# the old check values were made with the rule of version 161: they now run under "cur"
rep("""		local p = FlightModel.plan(c[1], c[2], nil)
		local endD = FlightModel.at(p, p.total)""", """		local p = FlightModel.plan(c[1], c[2], nil, nil, "cur")
		local endD = FlightModel.at(p, p.total)""")

rep("""	-- seeded plans: still stop exactly at D, and the same seed gives the same plan
""", """	-- batch AF6: check values of the three styles (no variation). D, quality, angle, v0, first hop, seconds in the air, apex, total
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
		for _, list in ipairs({ styleCases.all, styleCases[name] }) do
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
		if math.abs(p.v0 - c[2]) < 1e-6 and math.abs(p.angle - c[3]) < 1e-6 and math.abs(p.total - c[4]) < 1e-6 then
			nCur += 1
		else
			all = false
			table.insert(out, ("cur D %d: FAIL v0 %.9f angle %.9f total %.9f"):format(c[1], p.v0, p.angle, p.total))
		end
	end
	table.insert(out, ("cur = version 161: %d / 6"):format(nCur))
	-- seeded plans: still stop exactly at D, and the same seed gives the same plan
""")

rep("""	return all, table.concat(out, "\\n")
end
""", """	return all, table.concat(out, "\\n")
end

-- batch AF6: n random kicks (D 15..30,000, every quality, every style, with variation): the ball stops within 0.01 stud of D, the
-- first apex is not more than 0.5% over the far ceiling, the time is finite and positive, the angle lies in [MinAngle, highest x 1.06].
-- Returns (number passed, n, text of the first failures). Heavy: `yield` (optional) is called every 25 kicks.
function FlightModel.fuzz(n: number, seed: number, yield: (() -> ())?): (number, number, string)
	local rng = Random.new(seed)
	local pass, bad = 0, {}
	for i = 1, n do
		local D = 15 * (2000 ^ rng:NextNumber())
		local q = rng:NextInteger(1, 5)
		local name = FlightModel.StyleNames[rng:NextInteger(1, #FlightModel.StyleNames)]
		local sd = rng:NextInteger(1, 2 ^ 31 - 1)
		local p = FlightModel.plan(D, q, sd, nil, name)
		local endD = FlightModel.at(p, p.total - 1e-6)
		local ok = math.abs(endD - D) < 0.01 and p.apex <= FlightModel.ceilingFar(q) * 1.005 and p.total == p.total and p.total > 0 and p.total < math.huge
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
""")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
