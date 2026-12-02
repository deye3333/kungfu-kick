# Batch AC10: blender\build_zones.py goes to STYLE v1 (cartoon gate, post-process on every piece), blender\build_lane_bank.py gets the style palette.
import io

path = r"F:\KungfuKick\blender\build_zones.py"
with io.open(path, encoding="utf-8", newline="") as fh:
    t = fh.read()


def rep(tag, old, new):
    global t
    if old not in t:
        print("NOT FOUND", tag)
        return
    t = t.replace(old, new, 1)


a = t.find("def zone_gate():")
b = t.find("def zone_flag():")
GATE = '''def zone_gate():
    """STYLE v1 cartoon gate spanning the lane at the start of a zone: fat round columns 116 apart, a curved beam (46 clear at the columns,
    higher in the middle), golden balls, and the sign board for the club name hanging in the middle"""
    k = Kit("ZoneGate", seed=101)
    half, clear = 58.0, 46.0
    for sx in (-1, 1):
        px = sx * half
        k.cyl("stone", C["stone_l"], (px, 0, 0), 6.2, 5.4, 2.6, n=12)
        k.cyl("stone", C["stone"], (px, 0, 2.6), 4.6, 4.2, 1.4, n=12)
        k.cyl("main", WHITE, (px, 0, 4.0), 3.3, 2.9, clear - 1.0, n=12)
        for z in (10.0, clear - 5):
            k.cyl("accent", WHITE, (px, 0, z), 3.7, 3.7, 1.8, n=12)
        k.cyl("accent", WHITE, (px, 0, clear + 3.0), 4.4, 3.6, 2.4, n=12)
        k.blob("gold", C["gold"], (px, 0, clear + 8.0), 3.4, sub=2, noise=0.0)
    n = 14
    def arc(i):  # curved beam: rises 9 studs towards the middle
        u = -1 + 2 * i / n
        return (u * (half + 4), 0, clear + 2.2 + 9.0 * (1 - u * u))
    for i in range(n):
        p0, p1 = arc(i), arc(i + 1)
        k.seg("main", WHITE, p0, p1, 4.4, 4.0)
        q0, q1 = (p0[0], 0, p0[2] + 3.4), (p1[0], 0, p1[2] + 3.4)
        k.seg("accent", WHITE, q0, q1, 3.0, 1.8)
    for i in (2, 4, 7, 10, 12):
        p = arc(i)
        k.blob("gold", C["gold"], (p[0], 0, p[2] + 5.6), 1.5, sub=1, noise=0.0)
    # sign board hanging under the beam (the game writes the club name on it), with a thick golden frame
    k.box("sign", (26, 30, 48), (0, 0, clear - 2.6), (46, 1.0, 7.0))
    for z in (clear - 6.5, clear + 1.3):
        k.box("gold", C["gold"], (0, 0, z), (48.4, 1.8, 1.2))
    for sx in (-1, 1):
        k.box("gold", C["gold"], (sx * 23.8, 0, clear - 2.6), (1.2, 1.8, 9.0))
        k.seg("wood", C["wood_d"], (sx * 18, 0, clear + 1.6), (sx * 18, 0, clear + 9.5), 1.0, 1.0)
    return k.finish()


'''
if a < 0 or b < 0:
    print("NOT FOUND gate")
else:
    t = t[:a] + GATE + t[b:]
rep("import", "from kk2_kit import Kit, C  # noqa: E402\n",
    "from kk2_kit import Kit, C  # noqa: E402\nsys.path.insert(0, HERE)\nfrom kk3_post import stylize  # noqa: E402  (STYLE v1 pass, batch AC10)\n")
rep("header", "# Kungfu Kick: scenery of the 10 club zones along the kick lane (batch AC2). Same kit and style as map v2.\n",
    "# Kungfu Kick: scenery of the 10 club zones along the kick lane (batch AC2). Built with the map v2 kit, then brought to STYLE v1 by kk3_post.stylize\n"
    "# (batch AC10: bevel on the simple pieces, brighter colours, ink outline as an inverted hull -> the MeshParts must be single-sided).\n")
rep("post", "    objs = fn()\n    lo, hi = [1e9] * 3, [-1e9] * 3\n",
    "    objs = fn()\n"
    "    raw = sum(len(o.data.polygons) for o in objs) * 2\n"
    "    small = name in (\"ZoneFlag\", \"ZoneLamp\")  # repeated many times: outline only, thin\n"
    "    stylize(objs, outline=0.08 if small else 0.2 if name == \"ZoneGate\" else 0.16, bevel=0.0 if small or raw > 520 else 0.22)\n"
    "    lo, hi = [1e9] * 3, [-1e9] * 3\n")
rep("fbx", '"KK2_Zones.fbx"', '"KK3_Zones.fbx"')
with io.open(path, "w", encoding="utf-8", newline="") as fh:
    fh.write(t)

path = r"F:\KungfuKick\blender\build_lane_bank.py"
with io.open(path, encoding="utf-8", newline="") as fh:
    t = fh.read()
rep("pal", "GRASS, GRASS2, EARTH, EARTH_D = (92, 200, 122), (84, 188, 112), (156, 112, 70), (124, 86, 54)",
    "# STYLE v1 (batch AC10): grass #5FCB45 / #52BC3B in 10-stud stripes, warm cartoon earth, an ink line along the crest and the foot\n"
    "GRASS, GRASS2, EARTH, EARTH_D = (0x5F, 0xCB, 0x45), (0x52, 0xBC, 0x3B), (0xD9, 0x95, 0x5A), (0xB8, 0x74, 0x3F)\nINK = (0x14, 0x11, 0x2B)")
rep("lip", "            quad(\"leaf\", [(sx * CREST, ya, ha), (sx * CREST, yb, hb), (sx * (CREST + 1.2), yb, hb), (sx * (CREST + 1.2), ya, ha)], GRASS2)  # grass lip\n",
    "            quad(\"leaf\", [(sx * CREST, ya, ha), (sx * CREST, yb, hb), (sx * (CREST + 1.2), yb, hb), (sx * (CREST + 1.2), ya, ha)], GRASS2)  # grass lip\n"
    "            quad(\"stone\", [(sx * (CREST - 0.35), ya, ha - 0.24 * (ha > 0.4)), (sx * (CREST - 0.35), yb, hb - 0.24 * (hb > 0.4)), (sx * (CREST + 0.02), yb, hb + 0.02), (sx * (CREST + 0.02), ya, ha + 0.02)], INK)  # ink line under the grass lip\n")
rep("fbx2", '"KK2_LaneBank.fbx"', '"KK3_LaneBank.fbx"')
with io.open(path, "w", encoding="utf-8", newline="") as fh:
    fh.write(t)
print("patched")
