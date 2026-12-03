# Kungfu Kick - MESH 4 TUYET CHIEU CON LAI (dot K): Loi Dinh Cuoc, Manh Ho Cuoc, Thang Long Cuoc, Thien Than Cuoc.
# Chay lai phan dung mesh cua build_power_v1.py (de kk_power.blend co du ca dot J lan dot K) roi dung them mesh moi.
#   blender -b --factory-startup -P build_power_v2.py   -> kk_power.blend ; KK_EXPORT=1 them KK_Power2.fbx + KK_Power2.json (chi mesh moi)
# Quy uoc nhu v1: +Y = huong bong bay, goc o tam bong, Z len. Tu thiet ke, khong chep chieu cua phim / game nao.
import bpy, bmesh, math, os, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
v1 = open(os.path.join(HERE, "build_power_v1.py"), encoding="utf-8").read()
os.environ["KK_EXPORT_V1"] = "0"
exec(v1.split("sc = bpy.context.scene")[0])          # Mesh, C, make, ITEMS + toan bo mesh dot J
OLD = set(ITEMS.keys())
OUT_BLEND = r"F:\KungfuKick\blender\kk_power.blend"
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_Power2.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_Power2.json"
r2 = random.Random(77)
OR, BK, IV = C["cam"], C["den"], C["nga"]

# ---------------------------------------------------------------- LOI DINH: 3 mesh tia set (luan phien moi 0,1 giay), moi mesh 3 dai gap khuc quan quanh truc bay
for n in range(3):
    m = Mesh()
    for b in range(3):
        a0 = b * math.tau / 3 + n * 0.7
        pts = []
        for s in range(9):
            a = a0 + s * 0.55 + r2.uniform(-0.25, 0.25)
            rr = 1.5 + (0.55 if s % 2 else -0.35) + r2.uniform(-0.15, 0.15) + s * 0.08
            pts.append(Vector((math.cos(a) * rr, 0.6 - s * 1.5 + r2.uniform(-0.3, 0.3), math.sin(a) * rr)))
        m.tube(pts, [0.04, 0.2, 0.16, 0.22, 0.16, 0.2, 0.14, 0.1, 0.02], 3, W if b != 1 else G1)
    make("Bolt_%d" % (n + 1), m, "Loi Dinh: 3 dai set gap khuc quan quanh truc bay (dai ~12), mau trang de nhuom")
m = Mesh()
N = 18
pts = [Vector((math.cos(k * math.tau / N) * (1.0 + (0.18 if k % 2 else -0.14)), (0.12 if k % 3 == 0 else -0.08), math.sin(k * math.tau / N) * (1.0 + (0.18 if k % 2 else -0.14)))) for k in range(N)]
m.tube(pts, 0.07, 3, W, closed=True)
make("Bolt_Ring", m, "vong tia dien gap khuc ban kinh 1 (phong to khi tuong vo), truc vong = Y")

# ---------------------------------------------------------------- MANH HO: dau ho bang khoi nang luong om phia truoc bong (ham tren + ham duoi roi de ha mieng), 3 vet cao cong
m = Mesh()       # ham tren + so; ban le ham o (y = -0.6, z = -0.1)
m.box((0, 0.5, 0.75), (2.6, 2.4, 1.3), OR); m.box((0, 1.75, 0.45), (1.7, 0.8, 0.7), IV)
m.box((0, 2.18, 0.62), (0.5, 0.12, 0.3), BK)
for sx in (-1, 1):
    m.box((sx * 0.72, 1.55, 0.95), (0.6, 0.16, 0.32), C["vangnhat"], rot=(0, sx * -14, 0)); m.box((sx * 0.72, 1.64, 0.95), (0.16, 0.06, 0.3), BK)
    m.hexa([(sx * 0.75 - 0.42, -0.1, 1.38), (sx * 0.75 + 0.42, -0.1, 1.38), (sx * 0.75 + 0.42, 0.5, 1.38), (sx * 0.75 - 0.42, 0.5, 1.38),
            (sx * 1.05 - 0.12, 0.05, 2.05), (sx * 1.05 + 0.12, 0.05, 2.05), (sx * 1.05 + 0.12, 0.3, 2.05), (sx * 1.05 - 0.12, 0.3, 2.05)], OR, BK)
    for k in range(3):
        m.box((sx * 1.31, 0.9 - k * 0.6, 0.8), (0.04, 0.2, 1.0 - k * 0.15), BK)
    m.cone((sx * 0.6, 1.9, 0.12), 0.14, (sx * 0.6, 1.95, -0.5), IV, n=4)
for k in (-1, 0, 1):
    m.box((k * 0.45, 0.6, 1.41), (0.16, 1.4 - abs(k) * 0.3, 0.04), BK)
make("Tiger_Head", m, "Manh Ho: so + ham tren (mat huong +Y), bong nam trong mieng; goc o tam bong")
m = Mesh()       # ham duoi: goc tai BAN LE (dat tai y = -0.6, z = -0.1 so voi tam bong), keo dai ve +Y
m.box((0, 1.3, -0.45), (2.2, 2.6, 0.5), OR); m.box((0, 2.3, -0.3), (1.5, 0.7, 0.4), IV)
for sx in (-1, 1):
    m.cone((sx * 0.5, 2.4, -0.1), 0.13, (sx * 0.5, 2.45, 0.45), IV, n=4)
    m.box((sx * 1.11, 1.2, -0.45), (0.04, 1.6, 0.2), BK)
make("Tiger_Jaw", m, "Manh Ho: ham duoi, goc o ban le (xoay quanh truc ngang de ha mieng)")
m = Mesh()
for k in range(3):
    N = 12
    pts = [Vector(((k - 1) * 1.1 + math.sin(t / N * 2.2) * 0.9, -1.2 - t / N * 9, 0.9 - (t / N) ** 1.5 * 1.6 + math.sin(t / N * 3) * 0.5)) for t in range(N + 1)]
    rad = [0.03 + 0.34 * math.sin(math.pi * t / N) ** 0.7 for t in range(N + 1)]
    m.tube(pts, rad, 4, lambda s, q: OR if q < 2 else C["vangnhat"], flat=0.35, ref=lambda t: (0, 0, 1), spin=math.pi / 4)
make("Tiger_Claw", m, "Manh Ho: 3 vet cao cong keo phia sau bong (dai ~10)")

# ---------------------------------------------------------------- THANG LONG: dau rong + dot than (dung lap lai 10-14 dot, thu nho dan)
m = Mesh()
m.box((0, 0.5, 0.1), (1.5, 1.8, 1.2), C["ngoc"]); m.box((0, 1.75, -0.05), (1.05, 1.0, 0.75), C["ngocdam"]); m.box((0, 1.75, -0.5), (0.95, 0.95, 0.2), C["ngocnhat"])
for sx in (-1, 1):
    m.box((sx * 0.55, 1.05, 0.6), (0.3, 0.36, 0.2), C["vangnhat"]); m.box((sx * 0.38, 2.26, 0.2), (0.16, 0.1, 0.14), BK)
    m.tube([(sx * 0.5, 0.1, 0.65), (sx * 0.7, -0.5, 1.3), (sx * 0.85, -1.4, 1.75)], [0.17, 0.12, 0.02], 4, C["vang"])
    m.tube([(sx * 0.55, 2.2, -0.1), (sx * 1.2, 2.7, 0.1), (sx * 1.5, 2.0, -0.3)], [0.06, 0.05, 0.012], 3, C["vangnhat"])
    m.box((sx * 0.8, 0.4, 0.1), (0.1, 1.0, 0.7), C["vang"])
    m.cone((sx * 0.35, 2.1, -0.4), 0.09, (sx * 0.35, 2.15, -0.75), IV, n=4)
make("Dragon_Head", m, "Thang Long: dau rong (mom huong +Y), goc o tam bong")
m = Mesh()
pts = [Vector((0, 0.9, 0)), Vector((0, 0.3, 0)), Vector((0, -0.3, 0)), Vector((0, -0.9, 0))]
m.tube(pts, [0.5, 0.56, 0.54, 0.46], 6, lambda s, q: C["ngocnhat"] if q in (4, 5) else (C["ngoc"] if s % 2 == 0 else C["ngocdam"]), ref=lambda t: (1, 0, 0))
m.extrude([(-0.04, 0.5, 0.5), (-0.04, -0.5, 0.5), (-0.04, -0.2, 1.05)], (0.08, 0, 0), C["vang"])
make("Dragon_Seg", m, "Thang Long: mot dot than (dai 1.8, ban kinh ~0.55) co vay lung vang; +Y = phia dau")

# ---------------------------------------------------------------- THIEN THAN: canh anh sang (trai / phai), hao quang, long vu khoi
def wing(sx):
    m = Mesh()
    m.tube([(sx * 0.3, 0, 0.2), (sx * 1.8, -0.2, 1.3), (sx * 3.6, -0.5, 1.6), (sx * 5.2, -0.9, 1.1)], [0.26, 0.22, 0.16, 0.05], 4, W)     # xuong canh
    for k in range(7):                                                                                                      # long canh xoe xuong duoi
        u = k / 6
        root = Vector((sx * (0.9 + u * 4.0), -0.15 - u * 0.7, 1.15 + math.sin(u * math.pi) * 0.4 - u * 0.2))
        L = 2.6 - abs(u - 0.45) * 1.6
        tip = root + Vector((sx * (0.3 + u * 0.9), -0.5, -L))
        side = Vector((sx * 0.34, 0, 0))
        m.extrude([tuple(root - side), tuple(root + side), tuple(root.lerp(tip, 0.7) + side * 0.8), tuple(tip), tuple(root.lerp(tip, 0.7) - side * 0.8)], (0, 0.12, 0), W if k % 2 == 0 else C["vangnhat"])
    return m
make("Wing_R", wing(1), "Thien Than: canh ben +X (goc canh o tam bong), xoe ngang, long ru xuong")
make("Wing_L", wing(-1), "Thien Than: canh ben -X")
m = Mesh()
m.torus((0, 0, 0), 1.0, 0.09, W, seg=20, sides=4, normal=(0, 1, 0), flat=1.3)
for k in range(12):
    a = k * math.tau / 12
    d = Vector((math.cos(a), 0, math.sin(a)))
    m.cone(tuple(d * 1.08), 0.09, tuple(d * (1.5 if k % 2 == 0 else 1.28)), C["vangnhat"] if k % 2 == 0 else W, n=4)
make("Angel_Halo", m, "Thien Than: vong hao quang ban kinh 1 (truc vong = Y, vuong goc huong bay)")
m = Mesh()
m.extrude([(-0.16, 0, -0.5), (0.16, 0, -0.5), (0.22, 0, 0.2), (0, 0, 0.7), (-0.22, 0, 0.2)], (0, 0.08, 0), W, C["vangnhat"])
m.box((0, 0.04, -0.65), (0.06, 0.06, 0.4), C["vang"])
make("Feather", m, "long vu dang khoi (dai 1.4)")

sc = bpy.context.scene
col = bpy.data.collections.new("TUYET_CHIEU"); sc.collection.children.link(col)
for i, (name, info) in enumerate(ITEMS.items()):
    col.objects.link(info["obj"]); info["obj"].location = ((i % 6) * 9, (i // 6) * 18, 2)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
NEW = {n: i for n, i in ITEMS.items() if n not in OLD}
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    for i, (name, info) in enumerate(NEW.items()):
        ob = info["obj"]; ob.location = ((i % 5) * 40, (i // 5) * 40, 0); ob.select_set(True)
        info["export_at"] = list(ob.location)
    bpy.context.view_layer.objects.active = next(iter(NEW.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='OFF')
report = {"items": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in NEW.items()}, "tris_total": sum(i["tris"] for i in NEW.values())}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("KK_POWER2", len(NEW), "mesh moi", report["tris_total"], "tris")
for n, i in NEW.items():
    print("  %-14s %5d tris  size %s" % (n, i["tris"], i["size"]))
