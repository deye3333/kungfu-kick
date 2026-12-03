# Kungfu Kick - BO O TUONG VO SAN (dot M): moi vat lieu (Giay, Go, Gach, Kinh) 8 dang o khuyet A..H, thay cho phep khoet luc choi.
#   blender -b --factory-startup -P build_wallbreaks_v1.py   -> kk_wallbreaks.blend ; KK_EXPORT=1 them KK_WallBreaks.fbx + KK_WallBreaks.json
# Cung co o (8.333 x 5.333, day 1), cung goc toa do (TAM o) va cung quy uoc voi o nguyen trong build_walls_v1.py: Z len, mat truoc huong -Y,
# mau trong vertex color. Phan MAT cua moi dang nam trong mot cung tron (tam ngoai o, ban kinh tim bang chia doi cho dung ti le mat);
# mep cung lom chom theo vat lieu. JSON kem "breaks": mat na 4 x 4 (bit = hang * 4 + cot, cot theo +X va hang theo +Y cua ROBLOX, bit bat = da mat,
# lay mau o tam 16 o con bang phep thu diem-trong-da-giac tren CHINH hinh da dung) cho 4 huong xoay quanh truc vuong goc mat tuong
# (Roblox CFrame.Angles(0, 0, k * 90 do); o khong vuong nen khi xoay 90 do game doi cho hai canh cua Size).
import bpy, bmesh, math, os, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ GIAY")[0])

OUT_BLEND = os.path.join(HERE, "kk_wallbreaks.blend")
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_WallBreaks.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_WallBreaks.json"
CW, CH, T = 100 / 12, 32 / 6, 1.0
hw, hh = CW / 2, CH / 2
MAX_TRIS = 80
P = {k: hexc(v) for k, v in {
    "giay": "F2E6C4", "giay2": "E9DAB2", "nan": "8A5A34", "nandam": "6E4826",
    "van1": "A9743F", "van2": "96653A", "van3": "B8834C", "nep": "6E4826",
    "gach1": "B5533C", "gach2": "A8462F", "gach3": "C2634A", "vua": "CFC3AE",
    "kinh": "BFE9F5", "kinh2": "D8F4FB", "thep": "8C93A8", "thepdam": "5A6178",
}.items()}

# dang: (ten, tam cung (x, z) theo toa do Blender, ti le MAT). Tam luon nam o phia +x / +z (goc tren phai nhin tu mat truoc).
SHAPES = [
    ("A", (hw, hh), 0.12),              # goc khuyet nho
    ("B", (hw, hh), 0.35),              # goc khuyet lon
    ("C", (0.0, hh + 3.0), 0.25),       # canh khuyet nong (rong, can)
    ("D", (hw + 9.0, 0.0), 0.50),       # nua o
    ("E", (0.0, hh + 9.0), 0.75),       # canh khuyet sau: con mot dai duoi day
    ("F", (hw + 1.5, hh + 3.5), 0.65),  # con mot goc lon
    ("G", (hw + 1.5, hh + 3.5), 0.88),  # con mot goc nho
    ("H", (0.0, hh + 0.2), 0.15),       # khuyet giua canh
]

def lost_frac(c, r, n=160):
    k = 0
    for i in range(n):
        x = -hw + (i + 0.5) * CW / n
        for j in range(n):
            z = -hh + (j + 0.5) * CH / n
            if (x - c[0]) ** 2 + (z - c[1]) ** 2 < r * r:
                k += 1
    return k / (n * n)

def solve_r(c, target):
    lo, hi = 0.1, 40.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if lost_frac(c, mid, 90) < target: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def kept_outline(c, r):
    """da giac phan CON (nguoc chieu kim dong ho nhin tu mat truoc): doan chu vi o ngoai cung + cung nam trong o.
    Tra ve (diem chu vi, [goc bat dau, goc ket thuc] cua cung)"""
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    pts = []
    for e in range(4):
        a, b = Vector(corners[e]), Vector(corners[(e + 1) % 4])
        d = b - a; f = a - Vector(c)
        A, B, C = d.dot(d), 2 * f.dot(d), f.dot(f) - r * r
        ts = []
        disc = B * B - 4 * A * C
        if disc > 0:
            for s in (-1, 1):
                t = (-B + s * math.sqrt(disc)) / (2 * A)
                if 1e-6 < t < 1 - 1e-6: ts.append(t)
        pts.append((tuple(a), "corner"))
        for t in sorted(ts):
            pts.append((tuple(a + d * t), "cut"))
    n = len(pts)
    inside = lambda p: (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 < r * r - 1e-9
    seg_lost = [inside(((pts[i][0][0] + pts[(i + 1) % n][0][0]) / 2, (pts[i][0][1] + pts[(i + 1) % n][0][1]) / 2)) for i in range(n)]
    cuts = [i for i in range(n) if pts[i][1] == "cut"]
    assert len(cuts) == 2, "cung phai cat chu vi o dung 2 diem, dang cat %d" % len(cuts)
    enter = next(i for i in cuts if seg_lost[i])           # tu day chu vi di VAO cung (mat)
    exit_ = next(i for i in cuts if not seg_lost[i])       # tu day chu vi lai la phan con
    peri = []
    i = exit_
    while True:
        peri.append(pts[i][0])
        if i == enter: break
        i = (i + 1) % n
    return peri

def arc_points(c, r, p0, p1, n):
    """cung tu p0 toi p1 di qua phia TRONG o, n doan -> n - 1 diem giua"""
    a0 = math.atan2(p0[1] - c[1], p0[0] - c[0]); a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    best = None
    for d in (a1 - a0, a1 - a0 + math.tau, a1 - a0 - math.tau):
        if abs(d) > math.tau: continue
        am = a0 + d / 2
        mx, mz = c[0] + math.cos(am) * r, c[1] + math.sin(am) * r
        if -hw - 1e-6 <= mx <= hw + 1e-6 and -hh - 1e-6 <= mz <= hh + 1e-6 and (best is None or abs(d) < abs(best)):
            best = d
    assert best is not None
    return [(a0 + best * k / n) for k in range(1, n)]

def clampc(p, m=0.0):
    return (min(max(p[0], -hw + m), hw - m), min(max(p[1], -hh + m), hh - m))

def dedupe(poly, eps=0.03):
    out = []
    for p in poly:
        if not out or (abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps):
            out.append(p)
    while len(out) > 1 and abs(out[0][0] - out[-1][0]) <= eps and abs(out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out

def kept_polygon(mat, c, r, seed):
    """phan con cua o: chu vi + cung da lam lom chom theo vat lieu"""
    peri = kept_outline(c, r)
    p_enter, p_exit = peri[-1], peri[0]
    rnd = random.Random(seed)
    alen = None
    if mat == "Giay":      # giay rach co tua: rang cua nong, khong deu
        angs = arc_points(c, r, p_enter, p_exit, 7)
        mid = [clampc((c[0] + math.cos(a) * (r + (0.2 if k % 2 else -0.32) * rnd.uniform(0.7, 1.2)), c[1] + math.sin(a) * (r + (0.2 if k % 2 else -0.32) * rnd.uniform(0.7, 1.2)))) for k, a in enumerate(angs)]
    elif mat == "Go":      # go gay theo tho doc: dau van nhon, lech theo chieu doc
        angs = arc_points(c, r, p_enter, p_exit, 8)
        mid = [clampc((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r + (0.55 if k % 2 else -0.55) * rnd.uniform(0.7, 1.1))) for k, a in enumerate(angs)]
    elif mat == "Gach":    # gach vo theo bac vien gach: bac thang tren luoi W/8 x H/4
        angs = arc_points(c, r, p_enter, p_exit, 5)
        gx, gz = CW / 8, CH / 4
        raw = [p_enter] + [clampc((round((c[0] + math.cos(a) * r) / gx) * gx, round((c[1] + math.sin(a) * r) / gz) * gz)) for a in angs] + [p_exit]
        raw = dedupe(raw, 0.05)
        mid = []
        for k in range(len(raw) - 1):
            a, b = raw[k], raw[k + 1]
            if k > 0: mid.append(a)
            if abs(a[0] - b[0]) > 0.05 and abs(a[1] - b[1]) > 0.05:      # them goc bac thang, lay goc nam xa tam cung hon (phan con)
                q1, q2 = (b[0], a[1]), (a[0], b[1])
                d1 = (q1[0] - c[0]) ** 2 + (q1[1] - c[1]) ** 2; d2 = (q2[0] - c[0]) ** 2 + (q2[1] - c[1]) ** 2
                mid.append(q1 if d1 > d2 else q2)
    else:                  # kinh vo rang nhon
        angs = arc_points(c, r, p_enter, p_exit, 8)
        mid = [clampc((c[0] + math.cos(a) * (r + (0.16 if k % 2 else -0.62) * rnd.uniform(0.75, 1.15)), c[1] + math.sin(a) * (r + (0.16 if k % 2 else -0.62) * rnd.uniform(0.75, 1.15)))) for k, a in enumerate(angs)]
    return dedupe(peri + mid), len(peri)

def area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))

def clip_rect(poly, x0, x1, z0, z1):
    """Sutherland-Hodgman: da giac (co the lom) cat boi hinh chu nhat"""
    def cut(pts, inside, inter):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            ia, ib = inside(a), inside(b)
            if ia: out.append(a)
            if ia != ib: out.append(inter(a, b))
        return out
    def ix(v):
        return lambda a, b: (v, a[1] + (b[1] - a[1]) * (v - a[0]) / (b[0] - a[0]))
    def iz(v):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]), v)
    p = list(poly)
    for inside, inter in ((lambda q: q[0] >= x0, ix(x0)), (lambda q: q[0] <= x1, ix(x1)), (lambda q: q[1] >= z0, iz(z0)), (lambda q: q[1] <= z1, iz(z1))):
        if len(p) < 3: return []
        p = cut(p, inside, inter)
    p = dedupe(p, 0.02)
    return p if len(p) >= 3 and abs(area(p)) > 0.08 else []

def on_border(a, b):
    """canh nam tren chu vi o (se ap vao o ben canh / khung): khong can mat ben"""
    for axis, lim in ((0, hw), (1, hh)):
        if abs(abs(a[axis]) - lim) < 1e-3 and abs(a[axis] - b[axis]) < 1e-3: return True
    return False

def pattern(mat):
    """cac mang noi tren mat truoc (bo cuc bien the 1 cua o nguyen): (x0, x1, z0, z1, do noi, mau)"""
    if mat == "Giay":
        b = 0.3
        return [(-hw + 0.02, hw - 0.02, -hh + 0.02, -hh + b, 0.07, P["nan"]), (-hw + 0.02, hw - 0.02, hh - b, hh - 0.02, 0.07, P["nan"]),
                (-hw + 0.02, -hw + b, -hh + b + 0.02, hh - b - 0.02, 0.07, P["nandam"]), (hw - b, hw - 0.02, -hh + b + 0.02, hh - b - 0.02, 0.07, P["nandam"])]
    if mat == "Go":
        return [(-hw + k * CW / 4 + 0.06, -hw + (k + 1) * CW / 4 - 0.06, -hh + 0.03, hh - 0.03, (0.05, 0.08, 0.03, 0.07)[k], P[("van1", "van2", "van3")[k % 3]]) for k in range(4)]
    if mat == "Gach":
        g = 0.14
        out = []
        for ri, (c0, c1) in enumerate(((-hh, 0.0), (0.0, hh))):
            cut = -hw + CW * (0.5 if ri == 0 else 0.3)
            for k, (x0, x1) in enumerate(((-hw, cut), (cut, hw))):
                out.append((x0 + g, x1 - g, c0 + g, c1 - g, 0.045, P[("gach1", "gach3", "gach2", "gach1")[ri * 2 + k]]))
        return out
    b = 0.36
    return [(-hw, hw, -hh, -hh + b, 0, P["thep"]), (-hw, hw, hh - b, hh, 0, P["thep"]), (-hw, -hw + b, -hh + b, hh - b, 0, P["thep"]), (hw - b, hw, -hh + b, hh - b, 0, P["thep"])]

BODY = {"Giay": (-0.44, 0.5, "giay"), "Go": (-0.4, 0.5, "nep"), "Gach": (-0.4, 0.5, "vua"), "Kinh": (-0.25, 0.25, "kinh")}

def build(mat, key, c, r, seed):
    poly, nperi = kept_polygon(mat, c, r, seed)
    if area(poly) < 0: poly = list(reversed(poly))
    y0, y1, bcol = BODY[mat]
    pieces = [(clip_rect(poly, x0, x1, z0, z1), out, col) for (x0, x1, z0, z1, out, col) in pattern(mat)]
    pieces = [p for p in pieces if p[0]]
    def assemble(level):
        m = Mesh()
        front = lambda pl, y: [(x, y, z) for (x, z) in pl]
        m.quad(front(poly, y0), P[bcol]); m.quad(list(reversed(front(poly, y1))), P[bcol])
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            if mat == "Kinh" and on_border(a, b): continue           # mep kinh nam trong khung thep
            m.quad([(a[0], y1, a[1]), (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1])], P[bcol] if mat != "Kinh" else P["kinh2"])
        for (pl, out, col) in pieces:
            if mat == "Kinh":                                         # khung thep day bang ca tuong: mat truoc, mat sau, mat ben phia trong
                m.quad(front(pl, -T / 2), col)
                if level >= 1: m.quad(list(reversed(front(pl, T / 2))), col)
                for i in range(len(pl)):
                    a, b = pl[i], pl[(i + 1) % len(pl)]
                    if on_border(a, b) or level < 2: continue
                    m.quad([(a[0], T / 2, a[1]), (a[0], -T / 2, a[1]), (b[0], -T / 2, b[1]), (b[0], T / 2, b[1])], P["thepdam"])
            else:
                yf = -T / 2 - out
                m.quad(front(pl, yf), col)
                for i in range(len(pl)):
                    a, b = pl[i], pl[(i + 1) % len(pl)]
                    if level < 1 or (level < 2 and not on_border(a, b) and False): continue
                    if level == 1 and on_border(a, b): continue
                    m.quad([(a[0], y0, a[1]), (a[0], yf, a[1]), (b[0], yf, b[1]), (b[0], y0, b[1])], col)
        return m
    def tris(m):
        return sum(len(f) - 2 for f in m.f)
    for level in (2, 1, 0):
        m = assemble(level)
        if tris(m) <= MAX_TRIS: break
    return m, poly

def point_in(poly, x, z):
    k = False
    for i in range(len(poly)):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % len(poly)]
        if (z0 > z) != (z1 > z) and x < x0 + (x1 - x0) * (z - z0) / (z1 - z0):
            k = not k
    return k

def masks(poly):
    """4 mat na theo 4 huong xoay (Roblox, quanh +Z): bit (hang j, cot i) bat = tam o con do KHONG nam trong phan con"""
    out = []
    for k in range(4):
        th = k * math.pi / 2
        m = 0
        for j in range(4):
            for i in range(4):
                xn, yn = (i + 0.5) / 2 - 1, (j + 0.5) / 2 - 1                 # toa do chuan hoa trong o cua game (+X phai, +Y len)
                lx, ly = xn * math.cos(th) + yn * math.sin(th), -xn * math.sin(th) + yn * math.cos(th)   # ve he toa do rieng cua mesh
                if not point_in(poly, -lx * hw, ly * hh):                      # Roblox X = -x Blender
                    m |= 1 << (j * 4 + i)
        out.append(m)
    return out

MATS = ("Giay", "Go", "Gach", "Kinh")
BREAKS = {}
radius = {}
for (key, c, target) in SHAPES:
    radius[key] = solve_r(c, target)
for mi, mat in enumerate(MATS):
    for si, (key, c, target) in enumerate(SHAPES):
        m, poly = build(mat, key, c, radius[key], 1000 + mi * 37 + si * 11)
        name = "Break_%s_%s" % (mat, key)
        make(name, m, "o %s vo san dang %s: mat %.0f%%, cung ban kinh %.2f tam (%.2f, %.2f)" % (mat, key, target * 100, radius[key], c[0], c[1]))
        ms = masks(poly)
        BREAKS[name] = {"mat": mat, "key": key, "lost": round(1 - abs(area(poly)) / (CW * CH), 3), "radius": round(radius[key], 3), "masks": ms}

sc = bpy.context.scene
col = bpy.data.collections.new("O_VO_SAN"); sc.collection.children.link(col)
for i, (name, info) in enumerate(ITEMS.items()):
    col.objects.link(info["obj"])
    info["obj"].location = ((i % 8) * 10, (i // 8) * 8, 3)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    for i, (name, info) in enumerate(ITEMS.items()):
        ob = info["obj"]; ob.location = ((i % 8) * 20, (i // 8) * 20, 0); ob.select_set(True)
        info["export_at"] = list(ob.location)
    bpy.context.view_layer.objects.active = next(iter(ITEMS.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='OFF')
report = {"items": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in ITEMS.items()}, "breaks": BREAKS, "tris_total": sum(i["tris"] for i in ITEMS.values())}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("KK_WALLBREAKS", len(ITEMS), "mesh", report["tris_total"], "tris; max", max(i["tris"] for i in ITEMS.values()))
for n, i in ITEMS.items():
    b = BREAKS[n]
    print("  %-16s %3d tris  mat %.2f  r %.2f  masks %s" % (n, i["tris"], b["lost"], b["radius"], " ".join("%04X" % x for x in b["masks"])))
