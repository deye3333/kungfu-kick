# batch AF4 correction (owner, 02/12 20:53): the new flight must not be higher than the AF1 flight. Ceiling = the AF1 apex rule.
p = r"F:\KungfuKick\src\shared\FlightModel.lua"
s = open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:50])
    s = s.replace(a, b)


rep("FlightModel.RollMax = 1.8\n", "FlightModel.RollMax = 1.8\nFlightModel.HeightScale = 1.0 -- one number to raise or lower every flight (server and client read it here)\n")
rep("-- quality 1 Miss, 2 OK, 3 Good, 4 Perfect, 5 Chi special / secret shot: launch angle (degrees), ceiling factor, drag a, swerve factor",
    "-- quality 1 Miss, 2 OK, 3 Good, 4 Perfect, 5 Chi special / secret shot: HIGHEST launch angle (degrees), ceiling factor, drag a, swerve factor")
for old, new in (("angle = 11, ceil = 0.55", "angle = 11, ceil = 0.70"), ("angle = 24, ceil = 0.80", "angle = 24, ceil = 0.90"),
                 ("angle = 28, ceil = 0.90", "angle = 28, ceil = 1.00"), ("angle = 32, ceil = 1.00", "angle = 32, ceil = 1.15"),
                 ("angle = 35, ceil = 1.15", "angle = 35, ceil = 1.30")):
    rep(old, new)
rep('''	local base = if D <= 3000 then 160 else math.min(420, 160 * math.sqrt(D / 3000))
	return base * FlightModel.Quality[quality].ceil
''', '''	-- the apex rule of the AF1 flight (the owner: the ball need not fly higher than it did)
	return math.clamp(2.2 * math.sqrt(D / 2), 8, 160) * FlightModel.Quality[quality].ceil * FlightModel.HeightScale
''')
rep("		local lo, hi = 1, angle\n", "		local lo, hi = 0.2, angle\n")
rep('''		{ 400, 4, 309.8, 287.7, 1.51, 55.2, 4.04, nil, { 67.2, 22.0, 8.5 }, 14.7 },
		{ 1054, 2, 564.0, 769.7, 2.09, 106.5, 5.71, nil, { 172.6, 55.6, 21.2, 8.8 }, 26.2 },
		{ 3000, 4, 1193.7, 2162.5, 2.56, 160, 7.01, 13.5, nil, nil },
		{ 8983, 2, 3075.3, 6586.2, 3.02, 221.5, 7.89, 6.2, nil, nil },
''', '''		{ 400, 4, 346.6, 282.3, 1.21, 35.8, 3.71, 22.4, { 65.9, 21.6, 8.3 }, 21.8 },
		{ 1054, 2, 780.6, 747.5, 1.37, 45.5, 4.43, 11.1, { 167.6, 54.0, 20.6 }, 64.3 },
		{ 3000, 4, 1488.6, 2147.3, 2.01, 98.0, 5.87, 8.4, nil, nil },
		{ 8983, 2, 3934.5, 6546.3, 2.33, 132.7, 6.51, 3.7, nil, nil },
''')
rep("--   * v0 is solved (bisection) so that hops + roll = D; if the first apex is above the ceiling, the angle is lowered until it fits",
    "--   * v0 is solved (bisection) so that hops + roll = D; if the first apex is above the ceiling (the apex of the AF1 flight), the angle\n--     is lowered until it fits: the angle of the timing tier is only the highest one")
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
