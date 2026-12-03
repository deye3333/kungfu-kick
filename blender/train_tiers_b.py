# Kungfu Kick: training walls and balls for tiers 4-13 (batch AC1). Loaded by build_train_tiers.py (exec), which provides
# Kit, C, W, H, T, R, TARGET_Z, disc, shade, flat, ico_dirs, box_at, bmesh, math, Vector.
# Same rules as tiers 1-3: wall origin at the centre of the base, target face towards -Y, about 5 wide x 6 high x 0.9 thick;
# balls of radius 0.75 centred on the origin with flat vertex colours. Every tier has its own shape, material groups and colours.
FRONT = -T / 2


def plate(k, mat, col, r0, r1, y0, y1, z, n=24, cx=0.0):
    """thick ring / disc plate on the front: from y0 (front face) back to y1, centre height z"""
    v, q = [], []
    for j in range(n):
        a = 2 * math.pi * j / n
        ca, sa = math.cos(a), math.sin(a)
        v += [(cx + r0 * ca, y0, z + r0 * sa), (cx + r1 * ca, y0, z + r1 * sa), (cx + r0 * ca, y1, z + r0 * sa), (cx + r1 * ca, y1, z + r1 * sa)]
    for j in range(n):
        a0, a1 = 4 * j, 4 * ((j + 1) % n)
        q.append((a0, a0 + 1, a1 + 1, a1))
        q.append((a0 + 1, a0 + 3, a1 + 3, a1 + 1))
        if r0 > 1e-6:
            q.append((a0 + 2, a0, a1, a1 + 2))
    k.faces_from(mat, col, v, q, jitter=0.02)


def star(k, mat, col, cx, z, r, y0, y1, points=5, inner=0.45, rot=0.0):
    """star-shaped plate on the front face"""
    n = points * 2
    v = [(cx, y0, z), (cx, y1, z)]
    for j in range(n):
        a = rot + math.pi / 2 + math.pi * j / points
        rr = r if j % 2 == 0 else r * inner
        v += [(cx + rr * math.cos(a), y0, z + rr * math.sin(a)), (cx + rr * math.cos(a), y1, z + rr * math.sin(a))]
    q = []
    for j in range(n):
        a0, a1 = 2 + 2 * j, 2 + 2 * ((j + 1) % n)
        q.append((0, a1, a0))
        q.append((a0, a1, a1 + 1, a0 + 1))
    k.faces_from(mat, col, v, q, jitter=0.02)


def footing(k, col, extra=1.2, h=0.4):
    k.box("stone", col, (0, 0, h / 2), (W + extra, T + 0.8, h))


def bull(k, ring_col, mat="fabric", z=TARGET_Z, front=FRONT, r=1.4):
    """the target every wall keeps: a ring and a bull's eye"""
    disc(k, ring_col, r - 0.32, r, 0.05, mat=mat, z=z, front=front)
    disc(k, ring_col, 0.0, 0.42, 0.05, mat=mat, z=z, front=front)


# ---------------------------------------------------------------- tier 4: Stone Courtyard Wall
def wall_stone():
    k = Kit("TrainWall4", seed=24)
    footing(k, C["stone_d"])
    rng = k.rng
    z = 0.4
    row = 0
    while z < H - 0.7:
        h = min(rng.uniform(0.85, 1.25), H - 0.6 - z)
        x = -W / 2
        if row % 2:
            x -= rng.uniform(0.4, 0.9)
        while x < W / 2 - 1e-6:
            w = rng.uniform(1.0, 1.9)
            x0, x1 = max(x, -W / 2), min(x + w, W / 2)
            if x1 - x0 > 0.15:
                col = shade((C["stone"], C["stone_l"], C["stone_d"])[rng.randrange(3)], rng.uniform(0.92, 1.08))
                k.box("stone", col, ((x0 + x1) / 2, rng.uniform(-0.05, 0.05), z + h / 2), (x1 - x0 - 0.07, T + rng.uniform(-0.08, 0.12), h - 0.07), top=0.97)
            x += w
        z += h
        row += 1
    k.box("plaster", shade(C["stone_d"], 0.7), (0, 0, 0.4 + (H - 1.0) / 2), (W - 0.05, T - 0.2, H - 1.0))  # dark joints behind the blocks
    for sx in (-1, 1):  # square stone piers with caps
        k.box("stone", C["stone_l"], (sx * (W / 2 + 0.3), 0, H / 2), (0.7, T + 0.4, H))
        k.box("stone", C["stone"], (sx * (W / 2 + 0.3), 0, H + 0.12), (0.95, T + 0.65, 0.24), top=0.8)
    k.box("stone", C["stone_l"], (0, 0, H - 0.47), (W + 0.2, T + 0.3, 0.3))  # coping course
    k.box("roof", shade(C["stone_d"], 0.95), (0, 0, H - 0.1), (W + 0.5, T + 1.1, 0.44), top=0.6)  # grey tile cap
    k.box("roof", shade(C["stone_d"], 0.75), (0, 0, H + 0.2), (W + 0.3, 0.4, 0.22))
    for i in range(9):  # round tile ends along the eaves
        k.cyl("roof", shade(C["stone_d"], 0.85), (-W / 2 + 0.3 + i * (W - 0.6) / 8, -T / 2 - 0.5, H - 0.36), 0.14, 0.14, 0.12, n=6)
    for sx, sz, s in ((-1.9, 0.5, 0.3), (1.4, 0.46, 0.24), (2.2, 0.5, 0.2)):  # moss tufts at the foot
        k.blob("leaf", C["leaf_d"], (sx, -T / 2 - 0.3, sz), s, sub=1, squash=(1.3, 0.9, 0.6))
    plate(k, "stone", C["stone_l"], 1.15, 1.6, FRONT - 0.14, FRONT, TARGET_Z, n=20)  # carved stone ring
    disc(k, C["paper_red"], 0.0, 0.42, 0.05, mat="fabric")
    return k.finish()


def ball_stone():
    k = Kit("TrainBall4", seed=34)
    b = k.bm("stone")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        vein = math.sin(c.x * 7 + c.y * 5 + 1.3) * math.sin(c.z * 6 - c.x * 3)
        if abs(vein) < 0.12:
            flat(b, [f], (84, 84, 90))
        else:
            flat(b, [f], (176, 174, 168), 0.9 + 0.16 * ((f.index * 7) % 5) / 4)
    return k.finish()


# ---------------------------------------------------------------- tier 5: Bronze Gong Wall
def wall_gong():
    k = Kit("TrainWall5", seed=25)
    footing(k, C["stone"])
    bronze, bronze_l, bronze_d = (190, 124, 58), (222, 160, 84), (140, 86, 40)
    for sx in (-1, 1):  # lacquered frame on carved feet
        px = sx * (W / 2 + 0.15)
        k.box("wood", C["lacquer_d"], (px, 0, 0.62), (0.9, T + 1.1, 0.45), top=0.7)
        k.box("wood", C["lacquer"], (px, 0, H / 2 + 0.3), (0.55, T - 0.1, H - 0.4))
        k.box("gold", C["gold"], (px, 0, 1.2), (0.62, T, 0.16))
        k.box("gold", C["gold"], (px, 0, H - 0.9), (0.62, T, 0.16))
    k.box("wood", C["lacquer"], (0, 0, H - 0.2), (W + 1.7, T + 0.1, 0.5))
    k.box("wood", C["lacquer_d"], (0, 0, H + 0.2), (W + 2.0, T + 0.35, 0.3), top=0.9)
    for sx in (-1, 1):  # upturned beam ends
        k.seg("wood", C["lacquer"], (sx * (W / 2 + 0.85), 0, H - 0.2), (sx * (W / 2 + 1.0), 0, H + 0.5), 0.5, 0.4, 0.3, 0.25)
    k.box("wood", C["lacquer_d"], (0, 0, 0.75), (W - 0.4, T - 0.3, 0.3))  # bottom rail
    # the gong: thick bronze disc with a raised rim and a centre boss, hung on two cords
    gz = 3.05
    plate(k, "gold", bronze, 0.0, 2.3, FRONT + 0.1, FRONT + 0.55, gz, n=28)
    plate(k, "gold", bronze_d, 2.0, 2.3, FRONT - 0.08, FRONT + 0.1, gz, n=28)
    plate(k, "gold", bronze_l, 1.25, 1.45, FRONT + 0.02, FRONT + 0.1, gz, n=28)
    plate(k, "gold", bronze_l, 0.0, 0.55, FRONT - 0.12, FRONT + 0.1, gz, n=16)
    plate(k, "gold", bronze_d, 0.0, 2.3, T / 2 - 0.3, T / 2 - 0.34, gz, n=28)  # back face
    for sx in (-1, 1):
        k.seg("fabric", C["cream"], (sx * 1.25, FRONT + 0.3, gz + 1.95), (sx * 1.1, 0, H - 0.4), 0.09, 0.09)
        k.cyl("gold", C["gold"], (sx * 1.1, 0, H - 0.52), 0.14, 0.14, 0.12, n=6)
    k.seg("wood", C["wood_d"], (W / 2 - 0.2, -T / 2 - 0.35, 0.9), (W / 2 - 0.2, -T / 2 - 0.35, 2.3), 0.12, 0.12)  # mallet on its hook
    k.cyl("fabric", C["red_cloth"], (W / 2 - 0.2, -T / 2 - 0.35, 2.2), 0.22, 0.22, 0.4, n=8)
    return k.finish()


def ball_bronze():
    k = Kit("TrainBall5", seed=35)
    b = k.bm("gold")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        g = int((math.atan2(c.y, c.x) + math.pi) / (math.pi / 4)) % 8
        flat(b, [f], (198, 130, 62) if g % 2 == 0 else (170, 106, 48), 0.94 + 0.12 * ((f.index * 5) % 3) / 2)
    for i in range(8):  # raised ribs from pole to pole
        a = i * math.pi / 4
        rad = Vector((math.cos(a), math.sin(a), 0))
        for j in range(10):
            t0, t1 = -1.25 + 2.5 * j / 10, -1.25 + 2.5 * (j + 1) / 10
            p0 = (rad * math.cos(t0) + Vector((0, 0, math.sin(t0)))) * (R + 0.015)
            p1 = (rad * math.cos(t1) + Vector((0, 0, math.sin(t1)))) * (R + 0.015)
            mid = (p0 + p1) / 2
            x = (p1 - p0).normalized()
            z = mid.normalized()
            box_at(b, (232, 176, 96), mid, x, z.cross(x), z, (p1 - p0).length * 1.05, 0.07, 0.05)
    return k.finish()


# ---------------------------------------------------------------- tier 6: Iron Temple Door
def wall_iron():
    k = Kit("TrainWall6", seed=26)
    iron, iron_l, iron_d = (72, 78, 90), (128, 136, 150), (44, 48, 58)
    k.box("stone", C["stone_d"], (0, 0, 0.18), (W + 1.5, T + 1.1, 0.36))
    k.box("stone", C["stone"], (0, 0, 0.46), (W + 0.6, T + 0.5, 0.2))
    for sx in (-1, 1):  # stone jambs made of three blocks
        for i in range(3):
            k.box("stone", shade(C["stone_l"], 0.94 + 0.06 * i), (sx * (W / 2 + 0.3), 0, 0.56 + (H - 1.1) / 3 * (i + 0.5)), (0.75, T + 0.45, (H - 1.1) / 3 - 0.05))
    k.box("stone", C["stone_l"], (0, 0, H - 0.3), (W + 1.5, T + 0.6, 0.55))  # lintel
    k.box("stone", C["stone"], (0, 0, H + 0.12), (W + 1.9, T + 0.9, 0.3), top=0.85)
    k.box("stone", C["stone_d"], (0, -T / 2 - 0.32, H - 0.3), (1.4, 0.12, 0.36))  # keystone plaque
    # two iron leaves: plates with raised bands and rows of round rivets
    door_h = H - 1.1
    for leaf in (-1, 1):
        k.box("iron", iron, (leaf * (W / 4), 0, 0.56 + door_h / 2), (W / 2 - 0.06, T * 0.6, door_h))
        for i in range(4):
            zc = 0.56 + door_h * (i + 0.5) / 4
            k.box("iron", iron_d, (leaf * (W / 4), FRONT + 0.1, zc + door_h / 8 - 0.09), (W / 2 - 0.1, 0.14, 0.18))
            for j in range(4):
                xc = leaf * (0.35 + j * (W / 2 - 0.7) / 3)
                k.blob("iron", iron_l, (xc, FRONT + 0.1, zc - 0.2), 0.15, sub=1, squash=(1, 0.6, 1), noise=0.0)
        k.box("iron", iron_d, (leaf * 0.09, FRONT + 0.1, 0.56 + door_h / 2), (0.14, 0.16, door_h))  # meeting stile
    for sx in (-1, 1):  # knocker rings on square backing plates
        for j in range(12):
            a0, a1 = 2 * math.pi * j / 12, 2 * math.pi * (j + 1) / 12
            k.seg("gold", C["gold"], (sx * 0.55 + 0.24 * math.cos(a0), FRONT - 0.1, 1.35 + 0.24 * math.sin(a0)), (sx * 0.55 + 0.24 * math.cos(a1), FRONT - 0.1, 1.35 + 0.24 * math.sin(a1)), 0.07, 0.07)
        k.box("gold", shade(C["gold"], 0.8), (sx * 0.55, FRONT + 0.06, 1.6), (0.34, 0.14, 0.34))
    bull(k, (214, 60, 48), z=2.9, front=FRONT + 0.05, r=1.3)
    return k.finish()


def ball_iron():
    k = Kit("TrainBall6", seed=36)
    b = k.bm("iron")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        band = abs(c.z) < 0.1 or abs(c.x) < 0.1 or abs(c.y) < 0.1
        flat(b, [f], (46, 50, 60) if band else (84, 90, 104), 0.92 + 0.14 * ((f.index * 3) % 4) / 3)
    dirs = ico_dirs()
    pts = list(dirs)
    for i in range(len(dirs)):
        for j in range(i + 1, len(dirs)):
            if 0.4 < dirs[i].dot(dirs[j]) < 0.5:
                pts.append((dirs[i] + dirs[j]).normalized())
    for p in pts:  # round-headed rivets
        x = p.orthogonal().normalized()
        box_at(b, (150, 158, 172), p * (R + 0.02), x, p.cross(x), p, 0.13, 0.13, 0.08)
    return k.finish()


# ---------------------------------------------------------------- tier 7: Jade Screen
def wall_jade():
    k = Kit("TrainWall7", seed=27)
    jade, jade_l, jade_d = (88, 190, 142), (150, 226, 186), (48, 140, 104)
    for sx in (-1, 1):  # carved wooden feet
        k.box("wood", C["wood_d"], (sx * (W / 2 - 0.5), 0, 0.3), (1.0, T + 1.3, 0.6), top=0.55)
        k.box("wood", C["wood"], (sx * (W / 2 - 0.5), 0, 0.72), (0.6, T + 0.5, 0.3))
    k.box("wood", C["wood_d"], (0, 0, 0.98), (W + 0.5, T - 0.1, 0.3))  # bottom rail
    k.box("wood", C["wood_d"], (0, 0, H + 0.05), (W + 0.5, T - 0.1, 0.34))  # top rail
    k.box("wood", C["wood"], (0, 0, H + 0.38), (W - 0.6, T - 0.3, 0.34), top=0.7)
    for sx in (-1, 1):
        k.box("wood", C["wood_d"], (sx * (W / 2 + 0.1), 0, (H + 1.0) / 2), (0.32, T - 0.1, H - 0.8))
        k.box("gold", C["gold"], (sx * (W / 2 + 0.1), 0, 1.0), (0.4, T, 0.2))
        k.box("gold", C["gold"], (sx * (W / 2 + 0.1), 0, H + 0.02), (0.4, T, 0.2))
    # pierced geometric fretwork: a grid of jade bars with open squares, around a solid round medallion
    z0, z1 = 1.13, H - 0.12
    nx, nz = 8, 8
    dx, dz = W / nx, (z1 - z0) / nz
    cz = (z0 + z1) / 2
    for i in range(nx + 1):
        x = -W / 2 + i * dx
        k.box("jade", jade if i % 2 == 0 else jade_d, (x, 0, cz), (0.16, T * 0.5, z1 - z0))
    for j in range(nz + 1):
        z = z0 + j * dz
        k.box("jade", jade_d if j % 2 == 0 else jade, (0, 0, z), (W, T * 0.5, 0.16))
    for i in range(nx):  # small diamonds in every other opening
        for j in range(nz):
            x, z = -W / 2 + (i + 0.5) * dx, z0 + (j + 0.5) * dz
            if (i + j) % 2 == 0 and math.hypot(x, z - TARGET_Z - 0.4) > 1.9:
                k.box("jade", jade_l, (x, 0, z), (0.3, T * 0.4, 0.3), rz=0.0)
    mz = TARGET_Z + 0.4
    plate(k, "jade", jade, 0.0, 1.75, FRONT + 0.12, T / 2 - 0.12, mz, n=24)  # solid medallion (the ball lands here)
    plate(k, "jade", jade_l, 1.45, 1.75, FRONT + 0.02, FRONT + 0.12, mz, n=24)
    plate(k, "jade", jade_l, 0.0, 0.45, FRONT + 0.02, FRONT + 0.12, mz, n=12)
    plate(k, "jade", jade_d, 0.0, 1.75, T / 2 - 0.12, T / 2 - 0.16, mz, n=24)
    return k.finish()


def ball_jade():
    k = Kit("TrainBall7", seed=37)
    b = k.bm("jade")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        swirl = 0.5 + 0.5 * math.sin(c.z * 4 + math.atan2(c.y, c.x) * 2)
        col = tuple(int(a + (b2 - a) * swirl) for a, b2 in zip((60, 160, 118), (170, 236, 200)))
        flat(b, [f], col)
    return k.finish()


# ---------------------------------------------------------------- tier 8: Lantern Festival Wall
def wall_lantern():
    k = Kit("TrainWall8", seed=28)
    footing(k, C["stone_l"])
    k.box("plaster", C["red_cloth"], (0, 0, 0.4 + (H - 1.0) / 2), (W, T, H - 1.0))  # red wall
    k.box("plaster", shade(C["red_cloth"], 0.75), (0, 0, 0.75), (W + 0.02, T + 0.06, 0.7))  # darker skirting
    for sx in (-1, 1):
        k.cyl("wood", C["black"], (sx * (W / 2 + 0.25), 0, 0.4), 0.3, 0.27, H - 0.4, n=8)
        k.cyl("gold", C["gold"], (sx * (W / 2 + 0.25), 0, H - 0.6), 0.31, 0.31, 0.14, n=8)
    k.box("wood", C["black"], (0, 0, H - 0.35), (W + 1.4, T + 0.3, 0.4))
    k.box("roof", C["roof_red"], (0, 0, H + 0.02), (W + 2.0, T + 1.5, 0.36), top=0.75)
    k.box("roof", shade(C["roof_red"], 0.75), (0, 0, H + 0.32), (W + 1.4, 0.45, 0.24))
    for sx in (-1, 1):
        k.seg("roof", C["roof_red"], (sx * (W / 2 + 0.6), 0, H + 0.02), (sx * (W / 2 + 1.15), 0, H + 0.42), 1.0, 0.28, 0.5, 0.18)
    # string of paper lanterns under the eaves, and two big ones by the posts
    k.seg("fabric", C["black"], (-W / 2 - 0.2, FRONT - 0.5, H - 0.62), (W / 2 + 0.2, FRONT - 0.5, H - 0.62), 0.06, 0.06)
    cols = (C["paper"], (255, 150, 90), C["paper"], (255, 120, 110), C["paper"], (255, 150, 90), C["paper"])
    for i in range(7):
        x = -W / 2 + 0.35 + i * (W - 0.7) / 6
        drop = 0.25 + 0.12 * (i % 2)
        k.seg("fabric", C["black"], (x, FRONT - 0.5, H - 0.62), (x, FRONT - 0.5, H - 0.62 - drop), 0.04, 0.04)
        k.lathe("paper", cols[i], (x, FRONT - 0.5, H - 1.3 - drop), [(0.1, 0.0), (0.26, 0.12), (0.3, 0.34), (0.26, 0.56), (0.1, 0.68)], n=8)
        k.cyl("gold", C["gold"], (x, FRONT - 0.5, H - 0.68 - drop), 0.11, 0.11, 0.07, n=6)
        k.cyl("fabric", C["red_cloth"], (x, FRONT - 0.5, H - 1.55 - drop), 0.03, 0.03, 0.25, n=4)
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.45)
        k.lathe("paper", (255, 170, 80), (x, FRONT - 0.55, 1.15), [(0.16, 0.0), (0.42, 0.2), (0.5, 0.55), (0.42, 0.9), (0.16, 1.1)], n=10)
        k.cyl("gold", C["gold"], (x, FRONT - 0.55, 2.25), 0.18, 0.18, 0.1, n=8)
        k.cyl("gold", C["gold"], (x, FRONT - 0.55, 1.07), 0.18, 0.18, 0.1, n=8)
        k.seg("fabric", C["black"], (x, FRONT - 0.55, 2.3), (x, FRONT - 0.2, 3.0), 0.05, 0.05)
    disc(k, C["cream"], 0.0, 1.5, 0.04, z=2.75)
    bull(k, C["gold"], mat="gold", z=2.75, r=1.3)
    return k.finish()


def ball_lantern():
    k = Kit("TrainBall8", seed=38)
    b = k.bm("paper")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R * 0.97)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        if abs(c.z) > 0.9:
            flat(b, [f], (232, 184, 72))
        else:
            flat(b, [f], (255, 96, 60), 0.9 + 0.1 * (1 - abs(c.z)))
    for i in range(10):  # bamboo ribs
        a = i * math.pi / 5
        rad = Vector((math.cos(a), math.sin(a), 0))
        for j in range(8):
            t0, t1 = -1.1 + 2.2 * j / 8, -1.1 + 2.2 * (j + 1) / 8
            p0 = (rad * math.cos(t0) + Vector((0, 0, math.sin(t0)))) * R
            p1 = (rad * math.cos(t1) + Vector((0, 0, math.sin(t1)))) * R
            mid = (p0 + p1) / 2
            x = (p1 - p0).normalized()
            z = mid.normalized()
            box_at(b, (150, 40, 30), mid, x, z.cross(x), z, (p1 - p0).length * 1.05, 0.045, 0.04)
    return k.finish()


# ---------------------------------------------------------------- tier 9: Tiger Mural Wall
def wall_tiger():
    k = Kit("TrainWall9", seed=29)
    orange, orange_d = (242, 150, 48), (206, 110, 36)
    footing(k, C["stone"])
    k.box("plaster", (248, 244, 232), (0, 0, 0.4 + (H - 1.0) / 2), (W, T, H - 1.0))  # white wall
    for sx in (-1, 1):
        k.box("wood", orange_d, (sx * (W / 2 + 0.22), 0, H / 2), (0.45, T + 0.3, H))
    k.box("wood", C["black"], (0, 0, H - 0.4), (W + 1.2, T + 0.35, 0.36))
    k.box("roof", orange, (0, 0, H - 0.02), (W + 2.0, T + 1.5, 0.4), top=0.72)  # orange tiled roof
    k.box("roof", orange_d, (0, 0, H + 0.3), (W + 1.4, 0.45, 0.24))
    for i in range(10):
        k.cyl("roof", orange_d, (-W / 2 - 0.6 + i * (W + 1.2) / 9, -T / 2 - 0.68, H - 0.3), 0.13, 0.13, 0.12, n=6)
    # raised relief: stylised tiger stripes sweeping in from both sides, thick tapered wedges
    stripes = [(-2.45, 5.0, -0.7, 4.55, 0.42), (-2.45, 4.25, -1.0, 3.9, 0.38), (-2.45, 1.9, -1.2, 2.1, 0.36), (-2.45, 1.2, -0.8, 1.5, 0.4),
               (2.45, 5.0, 0.7, 4.55, 0.42), (2.45, 4.25, 1.0, 3.9, 0.38), (2.45, 1.9, 1.2, 2.1, 0.36), (2.45, 1.2, 0.8, 1.5, 0.4),
               (-2.45, 3.3, -1.75, 3.15, 0.3), (2.45, 3.3, 1.75, 3.15, 0.3), (-0.5, 5.3, 0.0, 4.85, 0.3), (0.5, 5.3, 0.0, 4.85, 0.3)]
    for x0, z0, x1, z1, w in stripes:
        k.seg("wood", C["black"], (x0, FRONT - 0.07, z0), (x1, FRONT - 0.07, z1), 0.2, w, 0.2, 0.04)
    for sx in (-1, 1):  # orange cheek patches behind the stripes
        k.box("plaster", orange, (sx * 1.95, FRONT - 0.02, 3.1), (1.0, 0.06, 4.2))
    disc(k, orange, 1.05, 1.4, 0.06, z=TARGET_Z + 0.2)
    disc(k, C["black"], 0.0, 0.42, 0.06, mat="wood", z=TARGET_Z + 0.2)
    return k.finish()


def ball_tiger():
    k = Kit("TrainBall9", seed=39)
    b = k.bm("ball")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        a = math.atan2(c.y, c.x)
        s = math.sin(c.z * 9 + math.sin(a * 3) * 1.4)
        if s > 0.45 and abs(c.z) < 0.92:
            flat(b, [f], (32, 26, 24))
        elif c.x < -0.55:
            flat(b, [f], (250, 240, 220))
        else:
            flat(b, [f], (242, 150, 48), 0.94 + 0.1 * ((f.index * 3) % 3) / 2)
    return k.finish()


# ---------------------------------------------------------------- tier 10: Dragon Pillar Wall
def wall_dragon():
    k = Kit("TrainWall10", seed=30)
    teal, teal_l, teal_d = (52, 170, 180), (110, 222, 226), (30, 112, 128)
    k.box("stone", C["stone_d"], (0, 0, 0.2), (W + 1.9, T + 1.2, 0.4))
    # middle panel covered in overlapping dragon scales (rows of half-round tiles)
    k.box("plaster", teal_d, (0, 0, 0.4 + (H - 1.1) / 2), (W - 0.7, T * 0.7, H - 1.1))
    rows = 7  # style v1 (batch AC11): fewer, bigger scales so the piece stays under 4,000 triangles with its ink outline
    for r in range(rows):
        z = 0.75 + r * (H - 1.75) / (rows - 1)
        n = 5
        for i in range(n + (r % 2)):
            x = -(W - 0.9) / 2 + (i + (0.5 if r % 2 == 0 else 0.0)) * (W - 0.9) / n
            if abs(x) > (W - 0.9) / 2 - 0.1 or math.hypot(x, z - TARGET_Z - 0.3) < 1.35:
                continue
            plate(k, "plaster", teal if (i + r) % 2 else teal_l, 0.0, 0.52, FRONT + 0.02 - 0.012 * r, FRONT + 0.14, z, n=6, cx=x)
    for sx in (-1, 1):  # round pillars with a dragon coiled around each
        px = sx * (W / 2 + 0.15)
        k.cyl("stone", C["stone"], (px, 0, 0.4), 0.62, 0.55, 0.4, n=10)
        k.cyl("wood", C["lacquer"], (px, 0, 0.8), 0.42, 0.4, H - 1.3, n=10)
        k.cyl("gold", C["gold"], (px, 0, H - 0.5), 0.5, 0.56, 0.22, n=10)
        turns, steps = 2.6, 20
        prev = None
        for s in range(steps + 1):
            u = s / steps
            a = sx * (u * turns * 2 * math.pi) - math.pi / 2
            p = (px + 0.52 * math.cos(a), 0.52 * math.sin(a), 1.0 + u * (H - 2.1))
            if prev:
                k.seg("plaster", teal if s % 2 else teal_l, prev, p, 0.3 - 0.1 * u, 0.3 - 0.1 * u)
                if s % 3 == 0:
                    k.box("gold", C["gold"], (p[0] + 0.14 * math.cos(a), p[1] + 0.14 * math.sin(a), p[2] + 0.12), (0.12, 0.12, 0.18), top=0.2)  # back spines
            prev = p
        k.blob("plaster", teal_l, (px + 0.05 * sx, -0.55, H - 0.95), 0.34, sub=1, squash=(0.9, 1.4, 0.8), noise=0.05)  # head looking out over the pitch
        for e in (-1, 1):
            k.box("gold", C["gold"], (px + e * 0.16, -0.5, H - 0.68), (0.07, 0.07, 0.3), top=0.2)  # horns
        k.box("fabric", C["paper_red"], (px, -0.98, H - 1.02), (0.14, 0.2, 0.06))  # tongue
    k.box("wood", C["lacquer_d"], (0, 0, H - 0.5), (W + 0.4, T, 0.4))
    k.box("roof", teal_d, (0, 0, H - 0.08), (W + 2.2, T + 1.4, 0.38), top=0.72)
    k.box("roof", shade(teal_d, 0.75), (0, 0, H + 0.22), (W + 1.5, 0.45, 0.24))
    k.blob("gold", C["gold"], (0, 0, H + 0.55), 0.26, sub=1, noise=0.0)  # pearl on the ridge
    disc(k, C["cream"], 0.0, 1.3, 0.16, z=TARGET_Z + 0.3)
    bull(k, C["gold"], mat="gold", z=TARGET_Z + 0.3, front=FRONT - 0.13, r=1.25)
    return k.finish()


def ball_dragon():
    k = Kit("TrainBall10", seed=40)
    b = k.bm("ball")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        row = int((c.z + 1) * 5)
        seg_i = int((math.atan2(c.y, c.x) + math.pi) / (math.pi / 6) + 0.5 * (row % 2))
        flat(b, [f], ((52, 170, 180), (110, 222, 226), (30, 112, 128))[(row + seg_i) % 3])
    for p in ico_dirs():  # gold scale tips
        x = p.orthogonal().normalized()
        box_at(b, (232, 184, 72), p * (R + 0.015), x, p.cross(x), p, 0.2, 0.2, 0.06)
    return k.finish()


# ---------------------------------------------------------------- tier 11: Thunder Drum Wall
def wall_drum():
    k = Kit("TrainWall11", seed=31)
    navy, navy_l, bolt = (34, 52, 104), (64, 96, 170), (255, 226, 80)
    footing(k, C["stone_d"], extra=1.6)
    for sx in (-1, 1):  # heavy dark frame with braces
        px = sx * (W / 2 + 0.25)
        k.box("wood", navy, (px, 0, H / 2 + 0.2), (0.6, T + 0.3, H - 0.4))
        k.seg("wood", navy_l, (px, 0, 0.5), (px - sx * 1.2, 0, 0.5), 0.4, 0.3)
        k.seg("wood", navy_l, (px, -T / 2 - 0.7, 0.45), (px, 0, 1.9), 0.3, 0.3)
        k.seg("wood", navy_l, (px, T / 2 + 0.7, 0.45), (px, 0, 1.9), 0.3, 0.3)
        k.box("gold", C["gold"], (px, 0, H - 0.6), (0.68, T + 0.38, 0.2))
    k.box("wood", navy, (0, 0, H + 0.02), (W + 1.9, T + 0.4, 0.5))
    for sx in (-1, 1):
        k.box("gold", C["gold"], (sx * (W / 2 + 0.8), 0, H + 0.02), (0.22, T + 0.5, 0.58))
    # the drum: a thick barrel on its side (ring of staves), skin on the front, gold studs around the rim
    dz, dr = 3.0, 2.3
    plate(k, "wood", C["lacquer"], dr - 0.02, dr + 0.2, FRONT - 0.15, T / 2 + 0.15, dz, n=24)
    plate(k, "wood", C["lacquer_d"], 0.0, dr + 0.2, T / 2 + 0.1, T / 2 + 0.06, dz, n=24)
    plate(k, "plaster", C["cream"], 0.0, dr, FRONT - 0.1, FRONT + 0.05, dz, n=24)  # drum skin (plaster group: stays cream in game)
    for j in range(16):
        a = 2 * math.pi * j / 16
        k.blob("gold", C["gold"], ((dr + 0.09) * math.cos(a), FRONT - 0.17, dz + (dr + 0.09) * math.sin(a)), 0.1, sub=1, noise=0.0)
    for sx in (-1, 1):  # chains to the beam
        k.seg("gold", shade(C["gold"], 0.8), (sx * 1.3, 0, dz + dr - 0.25), (sx * 1.3, 0, H - 0.2), 0.1, 0.1)
    # raised lightning bolts on the skin (zig-zag wedges), glowing
    zig = [(0.55, 1.75), (-0.3, 0.55), (0.25, 0.45), (-0.6, -1.0), (0.05, -0.2), (-0.35, -0.3), (0.55, 1.75)]
    for i in range(len(zig) - 2):
        (x0, z0), (x1, z1) = zig[i], zig[i + 1]
        k.seg("paper", bolt, (x0, FRONT - 0.16, dz + z0), (x1, FRONT - 0.16, dz + z1), 0.12, 0.32, 0.12, 0.2)
    for sx in (-1, 1):
        small = [(sx * 1.55, 0.9), (sx * 1.15, 0.2), (sx * 1.5, 0.15), (sx * 1.1, -0.8)]
        for i in range(3):
            (x0, z0), (x1, z1) = small[i], small[i + 1]
            k.seg("paper", bolt, (x0, FRONT - 0.16, dz + z0), (x1, FRONT - 0.16, dz + z1), 0.1, 0.2, 0.1, 0.1)
    return k.finish()


def ball_thunder():
    k = Kit("TrainBall11", seed=41)
    b = k.bm("ball")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        flat(b, [f], (44, 78, 170), 0.8 + 0.3 * (0.5 + 0.5 * c.z))
    n = 24
    for j in range(n):  # raised zig-zag bolt around the equator
        a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
        h0, h1 = (0.2 if j % 2 == 0 else -0.2), (0.2 if (j + 1) % 2 == 0 else -0.2)
        p0 = Vector((math.cos(a0), math.sin(a0), h0)).normalized() * (R + 0.02)
        p1 = Vector((math.cos(a1), math.sin(a1), h1)).normalized() * (R + 0.02)
        mid = (p0 + p1) / 2
        x = (p1 - p0).normalized()
        z = mid.normalized()
        box_at(b, (255, 226, 80), mid, x, z.cross(x), z, (p1 - p0).length * 1.1, 0.1, 0.06)
    return k.finish()


# ---------------------------------------------------------------- tier 12: Golden Palace Wall
def wall_palace():
    k = Kit("TrainWall12", seed=32)
    gold, gold_l, gold_d = C["gold"], (255, 214, 110), (190, 140, 44)
    k.box("stone", (236, 232, 222), (0, 0, 0.15), (W + 2.0, T + 1.3, 0.3))  # white marble plinth, two steps
    k.box("stone", (250, 246, 238), (0, 0, 0.42), (W + 1.4, T + 0.8, 0.24))
    k.box("plaster", C["lacquer"], (0, 0, 0.54 + (H - 1.6) / 2), (W, T, H - 1.6))  # vermilion wall
    k.box("gold", gold, (0, FRONT - 0.03, 0.72), (W - 0.1, 0.08, 0.22))  # gilded skirting and frieze
    k.box("gold", gold, (0, FRONT - 0.03, H - 1.25), (W - 0.1, 0.08, 0.22))
    for i in range(7):  # gilded bosses in the frieze
        k.blob("gold", gold_l, (-W / 2 + 0.4 + i * (W - 0.8) / 6, FRONT - 0.06, H - 1.25), 0.12, sub=1, noise=0.0)
    for sx in (-1, 1):  # gilded columns with vermilion bands
        px = sx * (W / 2 + 0.25)
        k.cyl("stone", (250, 246, 238), (px, 0, 0.54), 0.48, 0.42, 0.3, n=10)
        k.cyl("gold", gold, (px, 0, 0.84), 0.34, 0.31, H - 2.0, n=10)
        for z in (1.5, 3.0, 4.3):
            k.cyl("plaster", C["lacquer"], (px, 0, z), 0.36, 0.36, 0.2, n=10)
        k.box("gold", gold_d, (px, 0, H - 1.05), (0.85, T + 0.5, 0.22), top=1.25)
    k.box("wood", C["beam_b"], (0, 0, H - 0.82), (W + 1.5, T + 0.4, 0.3))  # painted beam
    for i in range(6):
        k.box("gold", gold, (-W / 2 + 0.2 + i * (W - 0.4) / 5, 0, H - 0.82), (0.26, T + 0.48, 0.2))
    # two-tier glazed yellow roof
    k.box("roof", gold_l, (0, 0, H - 0.5), (W + 2.4, T + 1.7, 0.34), top=0.78)
    k.box("plaster", C["lacquer"], (0, 0, H - 0.2), (W + 0.6, T + 0.3, 0.28))
    k.box("roof", gold_l, (0, 0, H + 0.1), (W + 1.5, T + 1.3, 0.32), top=0.7)
    k.box("roof", gold_d, (0, 0, H + 0.38), (W + 0.7, 0.42, 0.24))
    for sx in (-1, 1):
        k.seg("roof", gold_l, (sx * (W / 2 + 0.8), 0, H - 0.5), (sx * (W / 2 + 1.4), 0, H - 0.1), 1.1, 0.26, 0.5, 0.16)
        k.seg("roof", gold_l, (sx * (W / 2 + 0.4), 0, H + 0.1), (sx * (W / 2 + 0.95), 0, H + 0.45), 0.9, 0.24, 0.4, 0.14)
        k.box("gold", gold_d, (sx * (W / 2 + 0.2), 0, H + 0.58), (0.24, 0.36, 0.3), top=0.3)
    plate(k, "gold", gold, 1.3, 1.62, FRONT - 0.12, FRONT, TARGET_Z, n=24)  # gilded ring target on a cream field
    disc(k, C["cream"], 0.0, 1.3, 0.04)
    plate(k, "gold", gold_l, 0.0, 0.45, FRONT - 0.14, FRONT, TARGET_Z, n=12)
    return k.finish()


def ball_gold():
    k = Kit("TrainBall12", seed=42)
    b = k.bm("gold")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    dirs = ico_dirs()
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        order = sorted(range(12), key=lambda i: -c.dot(dirs[i]))
        seam = c.dot(dirs[order[0]]) - c.dot(dirs[order[1]]) < 0.04
        flat(b, [f], (176, 124, 36) if seam else ((255, 214, 110), (240, 190, 80), (255, 226, 140))[order[0] % 3])
    return k.finish()


# ---------------------------------------------------------------- tier 13: Celestial Gate
def wall_celestial():
    k = Kit("TrainWall13", seed=33)
    white, white_d, gold, glow = (246, 246, 252), (214, 216, 232), C["gold"], (255, 244, 190)
    for sx, sy, s in ((-2.6, -0.5, 0.75), (-1.5, -0.75, 0.6), (-0.4, -0.7, 0.5), (0.8, -0.8, 0.62), (2.0, -0.6, 0.7), (2.9, -0.2, 0.55),
                      (-2.9, 0.4, 0.6), (-1.2, 0.7, 0.65), (0.4, 0.75, 0.55), (1.9, 0.6, 0.7)):  # cloud bank around the foot
        k.blob("cloud", (250, 250, 255), (sx, sy, 0.38 * s + 0.1), s, sub=1, squash=(1.25, 0.9, 0.62), noise=0.08, col2=(214, 222, 244))
    for sx in (-1, 1):  # white stone pillars with gold bands and finials
        px = sx * (W / 2 + 0.05)
        k.cyl("stone", white, (px, 0, 0.3), 0.5, 0.42, H - 0.9, n=10)
        for z in (1.2, H - 1.4):
            k.cyl("gold", gold, (px, 0, z), 0.47, 0.47, 0.18, n=10)
        k.cyl("stone", white_d, (px, 0, H - 0.6), 0.6, 0.7, 0.3, n=10)
        k.lathe("gold", gold, (px, 0, H + 0.42), [(0.14, 0.0), (0.3, 0.16), (0.2, 0.36), (0.02, 0.6)], n=8)
    # stepped white lintel with gold edges
    k.box("stone", white, (0, 0, H - 0.1), (W + 1.9, T + 0.5, 0.42))
    k.box("gold", gold, (0, 0, H + 0.16), (W + 2.2, T + 0.7, 0.12))
    k.box("stone", white_d, (0, 0, H + 0.34), (W + 1.2, T + 0.3, 0.26), top=0.85)
    for sx in (-1, 1):
        k.seg("stone", white, (sx * (W / 2 + 0.9), 0, H - 0.1), (sx * (W / 2 + 1.25), 0, H + 0.4), 0.7, 0.36, 0.4, 0.2)
    # the gate leaf: a white slab with a softly glowing round window in the middle and gold stars around it
    k.box("stone", white_d, (0, 0, 0.3 + (H - 0.7) / 2), (W - 0.7, T * 0.55, H - 0.7))
    gz = TARGET_Z + 0.5
    plate(k, "gold", gold, 1.5, 1.85, FRONT - 0.02, FRONT + 0.25, gz, n=28)
    plate(k, "paper", glow, 0.0, 1.5, FRONT + 0.1, FRONT + 0.25, gz, n=28)
    plate(k, "gold", gold, 0.55, 0.7, FRONT + 0.04, FRONT + 0.1, gz, n=16)
    for cx, z, r, rot in ((-1.85, 5.2, 0.34, 0.2), (1.85, 5.2, 0.34, -0.2), (-1.9, 1.0, 0.3, 0.5), (1.9, 1.0, 0.3, -0.5), (0.0, 0.95, 0.24, 0.0), (0.0, 5.45, 0.24, 0.0)):
        star(k, "gold", gold, cx, z, r, FRONT + 0.1, FRONT + 0.24, rot=rot)
    star(k, "paper", glow, 0.0, H + 0.95, 0.5, -0.1, 0.1)  # star crowning the gate
    k.box("gold", gold, (0, 0, H + 0.5), (0.1, 0.1, 0.2))
    return k.finish()


def ball_star():
    k = Kit("TrainBall13", seed=43)
    b = k.bm("ball")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    flat(b, list({f for v in res["verts"] for f in v.link_faces}), (250, 250, 255))
    for p in ico_dirs():  # raised gold stars
        x = p.orthogonal().normalized()
        y = p.cross(x)
        centre = p * (R + 0.035)
        c0 = b.verts.new(centre + p * 0.02)
        rim = []
        for j in range(10):
            a = math.pi * j / 5
            rr = 0.25 if j % 2 == 0 else 0.11
            rim.append((b.verts.new(p * (R + 0.035) + x * (rr * math.cos(a)) + y * (rr * math.sin(a))), b.verts.new(p * (R - 0.02) + x * (rr * math.cos(a)) + y * (rr * math.sin(a)))))
        fs = []
        for j in range(10):
            (t0, b0), (t1, b1) = rim[j], rim[(j + 1) % 10]
            fs.append(b.faces.new((c0, t0, t1)))
            fs.append(b.faces.new((t0, b0, b1, t1)))
        flat(b, fs, (255, 206, 84))
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    return k.finish()


PIECES_B = [("TrainWall4", wall_stone), ("TrainWall5", wall_gong), ("TrainWall6", wall_iron), ("TrainWall7", wall_jade), ("TrainWall8", wall_lantern),
            ("TrainWall9", wall_tiger), ("TrainWall10", wall_dragon), ("TrainWall11", wall_drum), ("TrainWall12", wall_palace), ("TrainWall13", wall_celestial),
            ("TrainBall4", ball_stone), ("TrainBall5", ball_bronze), ("TrainBall6", ball_iron), ("TrainBall7", ball_jade), ("TrainBall8", ball_lantern),
            ("TrainBall9", ball_tiger), ("TrainBall10", ball_dragon), ("TrainBall11", ball_thunder), ("TrainBall12", ball_gold), ("TrainBall13", ball_star)]
