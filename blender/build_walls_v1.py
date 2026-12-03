# Kungfu Kick - TUONG THEO VAT LIEU (dot K): o tuong nguyen, manh vo, tuong nguyen tam (nhin xa), khung tuong, khung trum.
# Dung lai lop Mesh, bang mau va ham make() cua build_items_v1.py.
#   blender -b --factory-startup -P build_walls_v1.py   -> kk_walls.blend ; KK_EXPORT=1 them KK_Walls.fbx + KK_Walls.json
# Quy uoc: don vi stud, Z len, mat TRUOC cua tuong (phia nguoi sut) huong -Y. O tuong: 8.333 x 5.333, day 1 (game co gian theo be day vat lieu),
# goc o TAM o. Tuong nguyen tam / khung: goc o tam day. Mau that nam trong vertex color (MeshPart de mau trang).
import bpy, math, os, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ GIAY")[0])

OUT_BLEND = r"F:\KungfuKick\blender\kk_walls.blend"
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_Walls.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_Walls.json"
CW, CH, T = 100 / 12, 32 / 6, 1.0
rn = random.Random(31)
P = {k: hexc(v) for k, v in {
    "giay": "F2E6C4", "giay2": "E9DAB2", "giay3": "F7EED6", "nan": "8A5A34", "nandam": "6E4826",
    "van1": "A9743F", "van2": "96653A", "van3": "B8834C", "nep": "6E4826", "dinh": "3A3028",
    "gach1": "B5533C", "gach2": "A8462F", "gach3": "C2634A", "vua": "CFC3AE",
    "kinh": "BFE9F5", "kinh2": "D8F4FB", "kinh3": "A6DCEC", "thep": "8C93A8", "thepdam": "5A6178",
    "vang": "FFC531", "vangnhat": "FFE04A", "dotham": "B81F2E", "do": "E5383B", "muc": "1B2440",
}.items()}

def raised(m, x0, x1, z0, z1, y0, y1, col, sides="lr"):
    """tam noi tren mat truoc: mat truoc o y1 (am hon y0), kem cac mat ben duoc chon (l, r, t, b)"""
    m.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], col)
    if "l" in sides: m.quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], col)
    if "r" in sides: m.quad([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], col)
    if "b" in sides: m.quad([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], col)
    if "t" in sides: m.quad([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], col)

def cell(mat, v, W=CW, H=CH):
    """mot o tuong, goc o tam. MOI chi tiet la mot HOP KIN rieng (cam nhe vao than, khong chung dinh, khong trung mat) de mesh kin:
    GeometryService moi khoet duoc lo tron len o tuong. Moi o = than + 4 hop chi tiet = 60 tam giac."""
    m = Mesh()
    hw, hh, f = W / 2, H / 2, -T / 2
    r = random.Random(sum(ord(c) for c in mat) + v * 17)
    def deco(x0, x1, z0, z1, out, col):      # hop noi ra truoc `out`, cam vao than 0.12
        m.box(((x0 + x1) / 2, f + 0.06 - out / 2, (z0 + z1) / 2), (x1 - x0, 0.12 + out, z1 - z0), col)
    if mat == "Giay":       # vach giay: mat giay mau kem + khung nan go manh chia o
        m.box((0, 0.03, 0), (W, T - 0.06, H), P[("giay", "giay2", "giay3")[v % 3]])
        b = 0.3
        if v == 0:
            bars = [(-hw + 0.02, hw - 0.02, -hh + 0.02, -hh + b), (-hw + 0.02, hw - 0.02, hh - b, hh - 0.02), (-hw + 0.02, -hw + b, -hh + b + 0.02, hh - b - 0.02), (hw - b, hw - 0.02, -hh + b + 0.02, hh - b - 0.02)]
        elif v == 1:
            bars = [(-hw + 0.02, hw - 0.02, -hh + 0.02, -hh + b), (-hw + 0.02, hw - 0.02, hh - b, hh - 0.02), (-hw / 3 - 0.12, -hw / 3 + 0.12, -hh + b + 0.02, hh - b - 0.02), (hw / 3 - 0.12, hw / 3 + 0.12, -hh + b + 0.02, hh - b - 0.02)]
        else:
            bars = [(-hw + 0.02, -hw + b, -hh + 0.02, hh - 0.02), (hw - b, hw - 0.02, -hh + 0.02, hh - 0.02), (-hw + b + 0.02, hw - b - 0.02, hh - b, hh - 0.02), (-hw + b + 0.02, hw - b - 0.02, -0.12, 0.12)]
        for k, (x0, x1, z0, z1) in enumerate(bars):
            deco(x0, x1, z0, z1, 0.07, P["nan"] if k < 2 else P["nandam"])
    elif mat == "Go":       # van ghep doc, nep ngang
        m.box((0, 0.05, 0), (W, T - 0.1, H), P["nep"])
        n = 4 if v == 0 else 3
        for k in range(n):
            x0, x1 = -hw + k * W / n + 0.06, -hw + (k + 1) * W / n - 0.06
            deco(x0, x1, -hh + 0.03, hh - 0.03, r.uniform(0.02, 0.09), P[("van1", "van2", "van3")[(k + v) % 3]])
        if v != 0:
            zc = -hh * 0.45 if v == 1 else hh * 0.5
            deco(-hw + 0.03, hw - 0.03, zc - 0.32, zc + 0.32, 0.2, P["nep"])
    elif mat == "Gach":     # gach do xep lech, mach vua lom
        m.box((0, 0.05, 0), (W, T - 0.1, H), P["vua"])
        g = 0.14
        off = (0.5, 0.3, 0.7)[v % 3]
        for ri, (c0, c1) in enumerate(((-hh, 0.0), (0.0, hh))):
            cut = -hw + W * (off if ri == 0 else 1 - off)
            for (x0, x1) in ((-hw, cut), (cut, hw)):
                deco(x0 + g, x1 - g, c0 + g, c1 - g, r.uniform(0.02, 0.07), P[("gach1", "gach2", "gach3")[r.randint(0, 2)]])
    else:                   # kinh day xanh nhat trong khung kim loai
        m.box((0, 0.0, 0), (W - 0.2, T * 0.5, H - 0.2), P[("kinh", "kinh2", "kinh3")[v % 3]])
        b = 0.36
        col = P["thep"] if v != 1 else P["thepdam"]
        m.box((0, 0, -hh + b / 2), (W, T, b), col); m.box((0, 0, hh - b / 2), (W, T, b), col)
        m.box((-hw + b / 2, 0, 0), (b, T * 0.96, H - 2 * b + 0.04), col); m.box((hw - b / 2, 0, 0), (b, T * 0.96, H - 2 * b + 0.04), col)
    return m
MATS = ("Giay", "Go", "Gach", "Kinh")
for mat in MATS:
    for v in range(3):
        ob = make("Cell_%s_%d" % (mat, v + 1), cell(mat, v), "o tuong %s bien the %d: 8.333 x 5.333 day 1, goc o tam, mat truoc -Y" % (mat, v + 1))
        bm = bmesh.new(); bm.from_mesh(ob.data)                    # han dinh trong tung hop de moi hop la mot vo kin (mat van phang)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bm.to_mesh(ob.data); bm.free()

# ---------------------------------------------------------------- manh vo rieng tung vat lieu (goc o tam manh)
def shard(pts, t, col, col2=None):
    m = Mesh()
    a = [(x, -t / 2, z) for (x, z) in pts]; b = [(x, t / 2, z) for (x, z) in pts]
    m.quad(a, col); m.quad(list(reversed(b)), col2 or col)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        m.quad([a[j], a[i], b[i], b[j]], col2 or col)
    return m
make("Manh_Giay_1", shard([(-0.9, -0.6), (0.8, -0.7), (1.0, 0.5), (-0.2, 0.8), (-1.0, 0.3)], 0.05, P["giay"], P["giay2"]), "mang giay mong")
make("Manh_Giay_2", shard([(-0.6, -0.9), (0.7, -0.4), (0.4, 0.9), (-0.7, 0.5)], 0.05, P["giay3"], P["giay2"]), "mang giay mong")
make("Manh_Giay_3", shard([(-1.2, -0.12), (1.2, -0.12), (1.0, 0.12), (-1.1, 0.12)], 0.12, P["nan"], P["nandam"]), "nan go gay")
make("Manh_Go_1", shard([(-0.35, -1.4), (0.35, -1.5), (0.4, 1.2), (0.0, 1.6), (-0.35, 1.3)], 0.22, P["van1"], P["van2"]), "thanh van gay")
make("Manh_Go_2", shard([(-0.3, -0.9), (0.32, -0.8), (0.1, 1.0), (-0.28, 0.7)], 0.2, P["van3"], P["van2"]), "thanh van ngan")
make("Manh_Go_3", shard([(-0.08, -0.6), (0.1, -0.5), (0.02, 0.7)], 0.08, P["van2"], P["nep"]), "dam go nhon")
make("Manh_Go_4", shard([(-0.9, -0.2), (0.9, -0.22), (0.95, 0.2), (-0.85, 0.22)], 0.24, P["nep"], P["nep"]), "khuc nep ngang")
m = Mesh(); m.box((0, 0, 0), (1.6, 0.8, 0.8), P["gach1"], top=P["gach3"]); make("Manh_Gach_1", m, "vien gach nguyen")
m = Mesh(); m.hexa([(-0.5, -0.4, -0.4), (0.4, -0.4, -0.4), (0.5, 0.4, -0.4), (-0.5, 0.4, -0.4), (-0.5, -0.4, 0.4), (0.25, -0.4, 0.4), (0.45, 0.4, 0.4), (-0.5, 0.4, 0.4)], P["gach2"], P["gach3"]); make("Manh_Gach_2", m, "nua vien gach")
make("Manh_Gach_3", shard([(-0.4, -0.3), (0.35, -0.35), (0.42, 0.2), (0.0, 0.42), (-0.38, 0.25)], 0.3, P["vua"], P["gach1"]), "cuc vua + gach vun")
make("Manh_Kinh_1", shard([(-0.25, -1.1), (0.35, -0.5), (0.1, 1.2)], 0.1, P["kinh2"], P["kinh3"]), "manh kinh nhon dai")
make("Manh_Kinh_2", shard([(-0.6, -0.4), (0.7, -0.2), (-0.1, 0.8)], 0.1, P["kinh"], P["kinh3"]), "manh kinh tam giac")
make("Manh_Kinh_3", shard([(-0.5, -0.5), (0.4, -0.6), (0.6, 0.1), (-0.1, 0.7), (-0.6, 0.2)], 0.1, P["kinh3"], P["kinh"]), "manh kinh nam canh")
make("Manh_Kinh_4", shard([(-0.9, -0.1), (0.9, -0.1), (0.9, 0.1), (-0.9, 0.1)], 0.14, P["thep"], P["thepdam"]), "doan khung kim loai")

# ---------------------------------------------------------------- tuong nguyen tam (nhin xa): 12 x 6 o in tren mot khoi, khong co o roi
for mat in MATS:
    m = Mesh()
    m.box((0, 0.05, 16), (100, T - 0.1, 32), {"Giay": P["giay2"], "Go": P["nep"], "Gach": P["vua"], "Kinh": P["kinh"]}[mat])
    for rrow in range(6):
        xs = [-50 + i * CW for i in range(13)] if rrow % 2 == 0 else [-50] + [-50 + CW / 2 + i * CW for i in range(12)] + [50]
        for i in range(len(xs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            z0, z1 = rrow * CH, (rrow + 1) * CH
            g = {"Giay": 0.3, "Go": 0.06, "Gach": 0.14, "Kinh": 0.36}[mat]
            col = {"Giay": ("giay", "giay2", "giay3"), "Go": ("van1", "van2", "van3"), "Gach": ("gach1", "gach2", "gach3"), "Kinh": ("kinh", "kinh2", "kinh3")}[mat][(i + rrow * 2) % 3]
            m.quad([(x0 + g, -T / 2 - 0.02, z0 + g), (x1 - g, -T / 2 - 0.02, z0 + g), (x1 - g, -T / 2 - 0.02, z1 - g), (x0 + g, -T / 2 - 0.02, z1 - g)], P[col])
    m.quad([(-50, -T / 2 - 0.01, 0), (50, -T / 2 - 0.01, 0), (50, -T / 2 - 0.01, 32), (-50, -T / 2 - 0.01, 32)], {"Giay": P["nan"], "Go": P["nep"], "Gach": P["vua"], "Kinh": P["thep"]}[mat])
    make("Wall_%s_Full" % mat, m, "tuong %s nguyen tam 100 x 32 day 1 (dung khi o xa va chua bi trung), goc o tam day" % mat)

# ---------------------------------------------------------------- khung tuong: 2 tru + 1 xa tren (goc o tam day, tuong 100 x 32 nam giua)
FR = {"Giay": ("nan", "nandam"), "Go": ("nep", "van2"), "Gach": ("gach2", "vua"), "Kinh": ("thep", "thepdam")}
for mat in MATS:
    a, b = P[FR[mat][0]], P[FR[mat][1]]
    m = Mesh()
    for sx in (-1, 1):
        m.box((sx * 50.9, 0, 16.6), (1.8, 2.2, 33.2), a); m.box((sx * 50.9, 0, 0.5), (2.4, 2.8, 1.0), b); m.box((sx * 50.9, 0, 33.6), (2.6, 3.0, 0.8), b)
    m.box((0, 0, 32.9), (100, 2.0, 1.8), a); m.box((0, 0, 34.0), (104.4, 2.6, 0.6), b)
    make("Khung_%s" % mat, m, "khung tuong %s: 2 tru + xa tren, goc o tam day" % mat)

# khung TRUM: to hon 1.25 lan, vien vang, hai dai co hai ben, phu hieu nam dam o giua (tu thiet ke). Tuong trum 100 x 40.
m = Mesh()
for sx in (-1, 1):
    m.box((sx * 51.2, 0, 20.6), (2.3, 2.8, 41.2), P["muc"]); m.box((sx * 51.2, 0, 0.6), (3.2, 3.6, 1.2), P["vang"]); m.box((sx * 51.2, 0, 41.8), (3.4, 3.8, 1.2), P["vang"])
    m.box((sx * 51.2, -1.45, 21), (0.5, 0.12, 38), P["vang"])
    # dai co do treo hai ben, duoi nhon
    x0, x1 = sx * 47.5 - 1.8, sx * 47.5 + 1.8
    m.extrude([(x0, -1.3, 38), (x1, -1.3, 38), (x1, -1.3, 22), (sx * 47.5, -1.3, 19.5), (x0, -1.3, 22)], (0, 0.14, 0), P["dotham"])
    m.box((sx * 47.5, -1.36, 30), (1.4, 0.1, 6.0), P["vang"]); m.box((sx * 47.5, -1.2, 38.3), (4.4, 0.4, 0.6), P["vangnhat"])
m.box((0, 0, 41.1), (100, 2.6, 2.2), P["muc"]); m.box((0, 0, 42.5), (106, 3.4, 0.8), P["vang"]); m.box((0, -1.35, 40.2), (100, 0.14, 0.5), P["vangnhat"])
# phu hieu nam dam: dia do vien vang + nam dam khoi mau vang
ec = (0, -1.5, 44.5)
m.cyl((0, -1.2, 44.5), 4.2, 0.5, P["vang"], n=10, axis=(0, -1, 0)); m.cyl((0, -1.7, 44.5), 3.6, 0.2, P["dotham"], n=10, axis=(0, -1, 0))
m.box((0, -2.1, 44.1), (3.0, 0.7, 2.4), P["vangnhat"])
for k in range(4):
    m.box((-1.125 + k * 0.75, -2.2, 45.7), (0.66, 0.9, 1.1), P["vangnhat"] if k % 2 == 0 else P["vang"])
m.box((-1.9, -2.2, 44.3), (0.8, 0.9, 1.6), P["vang"], rot=(0, 20, 0)); m.box((0, -2.1, 42.6), (2.2, 0.6, 0.8), P["vang"])
make("Khung_Trum", m, "khung trum (tuong 100 x 40): tru va xa to hon 1.25 lan, vien vang, 2 dai co, phu hieu nam dam; goc o tam day")

sc = bpy.context.scene
col = bpy.data.collections.new("TUONG"); sc.collection.children.link(col)
for i, (name, info) in enumerate(ITEMS.items()):
    col.objects.link(info["obj"])
    big = name.startswith("Wall_") or name.startswith("Khung_")
    info["obj"].location = ((i % 6) * 12, (i // 6) * 10, 4) if not big else ((i % 3) * 120, 80 + (i // 3) * 12, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    for i, (name, info) in enumerate(ITEMS.items()):
        ob = info["obj"]; ob.location = ((i % 7) * 130, (i // 7) * 60, 0); ob.select_set(True)
        info["export_at"] = list(ob.location)
    bpy.context.view_layer.objects.active = next(iter(ITEMS.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='OFF')
report = {"items": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in ITEMS.items()}, "tris_total": sum(i["tris"] for i in ITEMS.values())}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("KK_WALLS", len(ITEMS), "mesh", report["tris_total"], "tris; cell max", max(i["tris"] for n, i in ITEMS.items() if n.startswith("Cell")), "manh max", max(i["tris"] for n, i in ITEMS.items() if n.startswith("Manh")))
for n, i in ITEMS.items():
    print("  %-16s %5d tris  size %s min %s" % (n, i["tris"], i["size"], i["min"]))
