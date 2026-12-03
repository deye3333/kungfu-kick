# Kungfu Kick: training station looks by tier (batch AA1). Tier 1-3 walls and balls, same kit and palette as map v2.
# Run:  blender.exe -b --factory-startup -P build_train_tiers.py
#   -> train_tiers.blend + train_tiers_report.json + train_tiers_fbx/KK2_TrainWall<n>.fbx, KK2_TrainBall<n>.fbx
# Walls: origin at the centre of the base, target face towards -Y, footprint at most 6.9 x 2.2 studs, 6.85 high (the size approved in train_v2.blend).
# Balls: radius 0.75, centred on the origin, flat vertex colours (no baked light, the ball spins).
import bpy, bmesh, os, sys, math, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "map_v2"))
from kk2_kit import Kit, C  # noqa: E402
sys.path.insert(0, HERE)
from kk3_post import stylize  # noqa: E402  (STYLE v1 pass on tiers 4-13, batch AC11)

OUT = os.path.join(HERE, "train_tiers_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
W, H, T = 5.0, 6.0, 0.9
R = 0.75
TARGET_Z = 2.6


def disc(k, col, r0, r1, depth, mat="plaster", n=24, z=TARGET_Z, front=-T / 2):
    """flat ring plate on the front face (-Y), sitting `depth` proud of it"""
    y0, y1 = front - depth, front - depth + 0.03
    v, q = [], []
    for j in range(n):
        a = 2 * math.pi * j / n
        ca, sa = math.cos(a), math.sin(a)
        v += [(r0 * ca, y0, z + r0 * sa), (r1 * ca, y0, z + r1 * sa), (r0 * ca, y1, z + r0 * sa), (r1 * ca, y1, z + r1 * sa)]
    for j in range(n):
        a0, a1 = 4 * j, 4 * ((j + 1) % n)
        q.append((a0, a0 + 1, a1 + 1, a1))
        q.append((a0 + 1, a0 + 3, a1 + 3, a1 + 1))
        if r0 > 1e-6:
            q.append((a0 + 2, a0, a1, a1 + 2))
    k.faces_from(mat, col, v, q, jitter=0.02)


def shade(col, s):
    return tuple(min(255, int(v * s)) for v in col)


# ---------------------------------------------------------------- tier 1: Village Brick Wall (the wall approved in train_v2.blend)
def wall_brick():
    k = Kit("TrainWall1", seed=21)
    k.box("stone", C["stone_d"], (0, 0, 0.2), (W + 1.2, T + 0.8, 0.4))
    rows, cols = 11, 4
    bh, bw = (H - 0.4 - 0.5) / rows, W / cols
    for r in range(rows):
        off = 0.0 if r % 2 == 0 else bw / 2
        x = -W / 2 - off
        while x < W / 2 - 1e-6:
            x0, x1 = max(x, -W / 2), min(x + bw, W / 2)
            if x1 - x0 > 0.08:
                k.box("stone", shade(C["roof_red"], 0.92 + 0.16 * ((r * 7 + int((x + 9) * 3)) % 5) / 4), ((x0 + x1) / 2, 0, 0.4 + bh * (r + 0.5)), (x1 - x0 - 0.05, T, bh - 0.05))
            x += bw
    k.box("plaster", C["plaster_d"], (0, 0, 0.4 + (H - 0.9) / 2), (W - 0.02, T - 0.12, H - 0.9))
    for sx in (-1, 1):
        k.box("wood", C["wood_d"], (sx * (W / 2 + 0.25), 0, H / 2), (0.5, T + 0.3, H))
    k.box("wood", C["lacquer"], (0, 0, H - 0.25), (W + 1.3, T + 0.4, 0.5))
    k.box("roof", C["roof"], (0, 0, H + 0.25), (W + 1.9, T + 1.3, 0.5), top=0.72)
    k.box("roof", C["roof_ridge"], (0, 0, H + 0.6), (W + 1.5, 0.5, 0.25))
    disc(k, C["cream"], 0.0, 1.8, 0.04)
    disc(k, C["paper_red"], 1.15, 1.5, 0.06, mat="fabric")
    disc(k, C["paper_red"], 0.0, 0.5, 0.06, mat="fabric")
    return k.finish()


# ---------------------------------------------------------------- tier 2: Bamboo Fence
def wall_bamboo():
    k = Kit("TrainWall2", seed=22)
    k.box("stone", C["stone"], (0, 0, 0.18), (W + 1.2, T + 0.9, 0.36), top=0.94)
    for sx in (-1.6, 0.2, 1.9):  # a few loose stones on the footing
        k.blob("stone", C["stone_d"], (sx, -T / 2 - 0.25, 0.42), 0.22, sub=1, squash=(1.2, 0.9, 0.7))
    n = 12
    step = W / n
    for i in range(n):  # thick bamboo poles side by side, each with node rings and a slanted cut top
        x = -W / 2 + step * (i + 0.5)
        h = H - 0.5 + 0.45 * math.sin(i * 1.9) + (0.3 if i % 3 == 0 else 0.0)
        col = C["bamboo"] if i % 2 == 0 else C["bamboo_d"]
        r = step / 2 - 0.015
        k.cyl("wood", col, (x, 0, 0.36), r, r * 0.92, h - 0.36, n=8, rot=i * 0.4)
        z = 0.36 + 0.7 + 0.25 * math.sin(i * 2.3)
        while z < h - 0.3:
            k.cyl("wood", shade(col, 0.72), (x, 0, z), r * 1.1, r * 1.1, 0.09, n=8, rot=i * 0.4)
            z += 1.15 + 0.2 * math.sin(i + z)
        k.cyl("wood", shade(C["wood_l"], 0.9), (x, 0, h - 0.02), r * 0.9, r * 0.55, 0.06, n=8, rot=i * 0.4)
    for sx in (-1, 1):  # big end posts with a cap
        px = sx * (W / 2 + 0.38)
        k.cyl("wood", shade(C["bamboo_d"], 0.85), (px, 0, 0.3), 0.38, 0.34, H + 0.25, n=10)
        for z in (1.4, 3.0, 4.6):
            k.cyl("wood", shade(C["bamboo_d"], 0.6), (px, 0, z), 0.42, 0.42, 0.12, n=10)
        k.cyl("wood", C["wood_d"], (px, 0, H + 0.55), 0.46, 0.2, 0.3, n=10)
    for z in (1.15, 4.75):  # horizontal rails front and back, lashed with rope
        for sy in (-1, 1):
            k.seg("wood", C["wood"], (-W / 2 - 0.55, sy * (T / 2 + 0.02), z), (W / 2 + 0.55, sy * (T / 2 + 0.02), z), 0.2, 0.26)
        for i in range(0, n + 1, 2):
            x = -W / 2 + step * i
            k.box("fabric", C["cream"], (x, 0, z), (0.14, T + 0.5, 0.34))
    # woven straw target mat hung on the front
    disc(k, shade(C["paper"], 0.92), 0.0, 1.7, 0.2, mat="fabric", n=20)
    disc(k, C["paper_red"], 1.05, 1.4, 0.24, mat="fabric", n=20)
    disc(k, C["paper_red"], 0.0, 0.45, 0.24, mat="fabric", n=20)
    for a in range(8):  # straw binding spokes on the mat
        ang = a * math.pi / 4
        k.seg("fabric", shade(C["wood_l"], 1.05), (0.5 * math.cos(ang), -T / 2 - 0.27, TARGET_Z + 0.5 * math.sin(ang)), (1.68 * math.cos(ang), -T / 2 - 0.27, TARGET_Z + 1.68 * math.sin(ang)), 0.07, 0.05)
    for sx in (-1, 1):  # ropes holding the mat
        k.seg("fabric", C["cream"], (sx * 1.0, -T / 2 - 0.2, TARGET_Z + 1.35), (sx * 1.3, -T / 2 - 0.05, 4.75), 0.07, 0.07)
    return k.finish()


# ---------------------------------------------------------------- tier 3: Dojo Wood Gate
def wall_gate():
    k = Kit("TrainWall3", seed=23)
    k.box("stone", C["stone_l"], (0, 0, 0.15), (W + 1.5, T + 1.2, 0.3))
    k.box("stone", C["stone"], (0, 0, 0.42), (W + 0.9, T + 0.7, 0.24))
    for sx in (-1, 1):  # round lacquered columns on stone drums
        px = sx * (W / 2 + 0.3)
        k.cyl("stone", C["stone_d"], (px, 0, 0.3), 0.55, 0.48, 0.45, n=10)
        k.cyl("wood", C["lacquer"], (px, 0, 0.75), 0.4, 0.36, H - 1.0, n=10)
        k.cyl("gold", C["gold"], (px, 0, 1.0), 0.43, 0.43, 0.14, n=10)
        k.cyl("gold", C["gold"], (px, 0, H - 0.75), 0.4, 0.4, 0.14, n=10)
    # two door leaves made of thick planks with a gap in the middle
    planks = 8
    pw = W / planks
    for i in range(planks):
        x = -W / 2 + pw * (i + 0.5)
        gap = 0.05 if i != planks // 2 - 1 else 0.11
        k.box("wood", shade(C["wood"], 0.9 + 0.2 * ((i * 5) % 4) / 3), (x - (gap - 0.05) / 2, 0, 0.54 + (H - 1.4) / 2), (pw - gap, T * 0.62, H - 1.4))
    for z in (1.0, H - 1.25):  # cross battens front and back
        for sy in (-1, 1):
            k.box("wood", C["wood_d"], (0, sy * T * 0.36, z), (W - 0.1, 0.16, 0.42))
    for leaf in (-1, 1):  # frame around each leaf
        for sx in (0.12, W / 2 - 0.1):
            k.box("wood", C["lacquer_d"], (leaf * sx, -T * 0.36, 0.54 + (H - 1.4) / 2), (0.2, 0.16, H - 1.4))
    for ix in range(-4, 5):  # rows of round gold studs on the battens
        if ix == 0:
            continue
        for z in (1.0, H - 1.25):
            x = ix * (W / 2 - 0.25) / 4
            k.cyl("gold", C["gold"], (x, -T * 0.36 - 0.08, z - 0.09), 0.1, 0.06, 0.1, n=6)
    for sx in (-1, 1):  # ring handles on lion-plate backings
        k.box("gold", shade(C["gold"], 0.85), (sx * 0.45, -T * 0.36 - 0.1, 1.55), (0.34, 0.08, 0.34))
        for j in range(10):
            a0, a1 = 2 * math.pi * j / 10, 2 * math.pi * (j + 1) / 10
            k.seg("gold", C["gold"], (sx * 0.45 + 0.22 * math.cos(a0), -T * 0.36 - 0.18, 1.38 + 0.22 * math.sin(a0)), (sx * 0.45 + 0.22 * math.cos(a1), -T * 0.36 - 0.18, 1.38 + 0.22 * math.sin(a1)), 0.06, 0.06)
    # lintel, bracket blocks and a tiled roof cap with lifted ends
    k.box("wood", C["lacquer"], (0, 0, H - 0.55), (W + 1.5, T + 0.5, 0.46))
    k.box("wood", C["beam_g"], (0, 0, H - 0.2), (W + 1.1, T + 0.3, 0.26))
    for ix in range(-2, 3):
        k.box("wood", C["beam_b"], (ix * 1.25, 0, H + 0.04), (0.5, T + 0.75, 0.24), top=1.25)
    k.box("roof", C["roof"], (0, 0, H + 0.36), (W + 1.9, T + 1.3, 0.38), top=0.8)
    k.box("roof", C["roof_ridge"], (0, 0, H + 0.66), (W + 1.3, 0.5, 0.24))
    for sx in (-1, 1):
        k.seg("roof", C["roof"], (sx * (W / 2 + 0.5), 0, H + 0.36), (sx * (W / 2 + 0.95), 0, H + 0.72), 0.9, 0.3, 0.5, 0.2)
        k.box("gold", C["gold"], (sx * (W / 2 + 0.3), 0, H + 0.84), (0.26, 0.4, 0.3), top=0.4)
    # name board above the doors and a painted target across both leaves
    k.box("wood", C["black"], (0, -T / 2 - 0.12, H - 0.62), (1.9, 0.14, 0.62))
    k.box("gold", C["gold"], (0, -T / 2 - 0.2, H - 0.62), (1.5, 0.04, 0.3))
    front = -T * 0.31
    disc(k, C["cream"], 0.0, 1.55, 0.04, front=front, z=2.75)
    disc(k, C["lacquer"], 1.0, 1.3, 0.06, mat="fabric", front=front, z=2.75)
    disc(k, C["lacquer"], 0.0, 0.42, 0.06, mat="fabric", front=front, z=2.75)
    return k.finish()


# ---------------------------------------------------------------- balls
def flat(b, faces, col, s=1.0):
    lay = b.loops.layers.color["Col"]
    for f in faces:
        for l in f.loops:
            l[lay] = (min(1, col[0] / 255 * s), min(1, col[1] / 255 * s), min(1, col[2] / 255 * s), 1.0)


def ico_dirs():
    t = (1 + 5 ** 0.5) / 2
    pts = []
    for a, b2 in ((1, t), (-1, t), (1, -t), (-1, -t)):
        pts += [Vector((0, a, b2)), Vector((a, b2, 0)), Vector((b2, 0, a))]
    return [p.normalized() for p in pts]


def box_at(b, col, centre, x, y, z, sx, sy, sz):
    """small oriented block (axes x, y, z are unit vectors)"""
    v = []
    for dz in (-1, 1):
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(b.verts.new(centre + x * (dx * sx / 2) + y * (dy * sy / 2) + z * (dz * sz / 2)))
    fs = [b.faces.new([v[i] for i in q]) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    flat(b, fs, col)


def ball_leather():
    """old hand-stitched leather ball: 12 brown panels, dark seams, cream stitches across the seams"""
    k = Kit("TrainBall1", seed=31)
    b = k.bm("fabric")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    dirs = ico_dirs()
    browns = [(134, 86, 48), (120, 74, 40), (146, 98, 56), (110, 68, 38)]
    faces = list({f for v in res["verts"] for f in v.link_faces})
    stitches = []
    for f in faces:
        c = f.calc_center_median().normalized()
        order = sorted(range(12), key=lambda i: -c.dot(dirs[i]))
        d0, d1 = c.dot(dirs[order[0]]), c.dot(dirs[order[1]])
        if d0 - d1 < 0.035:  # seam between two panels
            flat(b, [f], (58, 36, 22))
            stitches.append((c, (dirs[order[1]] - dirs[order[0]]).normalized()))
        else:
            flat(b, [f], browns[order[0] % 4], 0.92 + 0.16 * ((order[0] * 7 + f.index) % 3) / 2)
    for i, (c, across) in enumerate(stitches):
        if i % 2:
            continue
        x = (across - c * across.dot(c)).normalized()
        y = c.cross(x)
        box_at(b, (228, 214, 180), c * (R + 0.012), x, y, c, 0.2, 0.045, 0.035)
    return k.finish()


def ball_rattan():
    """woven rattan ball: six pairs of interlaced bands around a dark core (the classic takraw weave)"""
    k = Kit("TrainBall2", seed=32)
    b = k.bm("wood")
    res = bmesh.ops.create_icosphere(b, subdivisions=2, radius=R * 0.8)
    flat(b, list({f for v in res["verts"] for f in v.link_faces}), (74, 50, 28))
    dirs = ico_dirs()
    axes = []
    for d in dirs:
        if not any(abs(d.dot(a)) > 0.99 for a in axes):
            axes.append(d)
    cols = [(214, 176, 104), (196, 156, 88), (226, 190, 120)]
    n = 20
    for ai, ax in enumerate(axes):  # 6 axes -> 6 great circles
        u = ax.orthogonal().normalized()
        w = ax.cross(u)
        for strand in (-1, 1):
            off = strand * 0.085
            rr = (R * R - off * off) ** 0.5 - 0.035 + (0.012 if (ai + (strand > 0)) % 2 else 0.0)
            ring = []
            for j in range(n):
                a = 2 * math.pi * j / n
                rad = u * math.cos(a) + w * math.sin(a)
                centre = ax * off + rad * rr
                ring.append([b.verts.new(centre + ax * (sx * 0.065) + rad * (sr * 0.035)) for sx, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            fs = []
            for j in range(n):
                p, q = ring[j], ring[(j + 1) % n]
                for e in range(4):
                    fs.append(b.faces.new((p[e], p[(e + 1) % 4], q[(e + 1) % 4], q[e])))
            flat(b, fs, cols[(ai + (strand > 0)) % 3])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    return k.finish()


def ball_dojo():
    """red and white dojo training ball: six gores, red caps, a raised gold belt"""
    k = Kit("TrainBall3", seed=33)
    b = k.bm("ball")
    res = bmesh.ops.create_icosphere(b, subdivisions=3, radius=R)
    for f in list({f for v in res["verts"] for f in v.link_faces}):
        c = f.calc_center_median().normalized()
        if abs(c.z) > 0.86:
            flat(b, [f], (196, 40, 36))
        else:
            g = int((math.atan2(c.y, c.x) + math.pi) / (math.pi / 3)) % 6
            flat(b, [f], (246, 240, 226) if g % 2 == 0 else (206, 44, 38))
    n = 24
    ring = []
    for j in range(n):  # raised belt around the equator
        a = 2 * math.pi * j / n
        rad = Vector((math.cos(a), math.sin(a), 0))
        ring.append([b.verts.new(rad * (R + sr) + Vector((0, 0, sz))) for sz, sr in ((-0.07, -0.03), (0.07, -0.03), (0.07, 0.03), (-0.07, 0.03))])
    fs = []
    for j in range(n):
        p, q = ring[j], ring[(j + 1) % n]
        for e in range(4):
            fs.append(b.faces.new((p[e], p[(e + 1) % 4], q[(e + 1) % 4], q[e])))
    flat(b, fs, (232, 184, 72))
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    return k.finish()


exec(compile(open(os.path.join(HERE, "train_tiers_b.py"), encoding="utf-8").read(), "train_tiers_b.py", "exec"))  # tiers 4-13: PIECES_B

PIECES = [("TrainWall1", wall_brick), ("TrainWall2", wall_bamboo), ("TrainWall3", wall_gate), ("TrainBall1", ball_leather), ("TrainBall2", ball_rattan), ("TrainBall3", ball_dojo)]
report = {}
x = 0.0
pack = []  # tiers 4-13 go into ONE FBX (KK2_TrainTiers4to13.fbx): one upload, split by mesh name when the templates are built
SINGLE = {n for n, _ in PIECES}
for name, fn in PIECES + PIECES_B:
    objs = fn()
    if name not in SINGLE:  # tiers 4-13 -> style v1: bevel on the simple walls, vivid colours, ink outline (balls 0.05, walls 0.1)
        raw = sum(len(o.data.polygons) for o in objs) * 2
        stylize(objs, outline=0.05 if "Ball" in name else 0.1, bevel=0.0 if "Ball" in name or raw > 700 or name in ("TrainWall9", "TrainWall10") else 0.08)
    lo, hi = [1e9] * 3, [-1e9] * 3
    tris = {}
    for o in objs:
        o.data.calc_loop_triangles()
        tris[o["kk_mat"]] = len(o.data.loop_triangles)
        for v in o.data.vertices:
            for i in range(3):
                lo[i] = min(lo[i], v.co[i])
                hi[i] = max(hi[i], v.co[i])
        m = bpy.data.materials.new("M_" + o.name)  # vertex colours visible in the viewport
        m.use_nodes = True
        try:
            bsdf = m.node_tree.nodes.get("Principled BSDF")
            attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            m.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
        except Exception:
            pass
        o.data.materials.append(m)
    report[name] = {"tris": tris, "total": sum(tris.values()), "min": [round(v, 2) for v in lo], "max": [round(v, 2) for v in hi]}
    if name in SINGLE:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK2_%s.fbx" % name), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
        for o in objs:  # lined up in the .blend for review
            o.location.x = x
            o.location.z = R if "Ball" in name else 0.0
        x += 9.0 if "Wall" in name else 3.0
    else:
        pack.append((name, objs))
    print("TIERS", name, report[name])
bpy.ops.object.select_all(action="DESELECT")
for name, objs in pack:
    for o in objs:
        o.select_set(True)
bpy.context.view_layer.objects.active = pack[0][1][0]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK3_TrainTiers4to13.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
for name, objs in pack:  # lined up in the .blend for review, after tiers 1-3
    for o in objs:
        o.location.x = x
        o.location.z = R if "Ball" in name else 0.0
    x += 9.5 if "Wall" in name else 3.0
with open(os.path.join(HERE, "train_tiers_report.json"), "w") as fh:
    json.dump(report, fh, indent=1)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
scene.collection.objects.link(sun)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "train_tiers.blend"))
print("TIERS saved")
