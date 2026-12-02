import io

p = r"F:\KungfuKick\src\client\init.client.lua"
s = io.open(p, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


rep(
    """res.mult * (if o.special then 2 else 1), if plan.curl ~= 0 then " · CURVE" else "")""",
    """res.mult * (if o.special then 2 else 1), "") -- batch AF1: every kick swerves now, so the CURVE tag is gone""",
)
rep(
    """	plan.perfect = res.tier == "PERFECT" or o.special -- brighter, thicker trail""",
    """	plan.perfect = res.tier == "PERFECT" or o.special -- brighter, thicker trail
	plan.world = world -- batch AF1: the flight shape needs the zone gate distances of this world""",
)
rep(
    """ShotPath.new(res.seed, laneX :: number, T.CurveChance, T.CurveMax,""",
    """ShotPath.new(res.seed, laneX :: number, 1, T.CurveMax,""",  # batch AF1: every kick bends, side from the seed
)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
