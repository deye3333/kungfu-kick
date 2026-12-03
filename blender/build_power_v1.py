# Kungfu Kick - MESH TUYET CHIEU + TRUM TUONG (dot J). Dung lai lop Mesh, bang mau va ham make() cua build_items_v1.py.
#   blender -b --factory-startup -P build_power_v1.py   -> kk_power.blend ; KK_EXPORT=1 them KK_Power.fbx + KK_Power.json
# Quy uoc: don vi stud, Z len, +Y = HUONG BONG BAY (trong game: +Z cua mesh dat doc huong bay). Mau theo dinh "Col";
# cac mesh de TRANG / xam de code nhuom theo mau Khi bang Color cua MeshPart.
import bpy, math, os, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ GIAY")[0])     # Mesh, C, hexc, mix, make, ITEMS, MAT

OUT_BLEND = r"F:\KungfuKick\blender\kk_power.blend"
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_Power.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_Power.json"
W, G1, G2 = (1, 1, 1, 1), hexc("D8DCE6"), hexc("9AA3B5")
rn = random.Random(21)

# 1. KINH LUC: non dai keo sau bong (dau rong o bong y = 0, thuon ve y = -10), 12 canh, co bac sang toi de thay khoi
m = Mesh()
N, S = 12, 5
for s in range(S):
    y0, y1 = -10 * s / S, -10 * (s + 1) / S
    r0, r1 = 1.2 * (1 - s / S) ** 0.8 + 0.02, 1.2 * (1 - (s + 1) / S) ** 0.8 + 0.02
    for k in range(N):
        a0, a1 = k * math.tau / N, (k + 1) * math.tau / N
        m.quad([(math.cos(a0) * r0, y0, math.sin(a0) * r0), (math.cos(a1) * r0, y0, math.sin(a1) * r0), (math.cos(a1) * r1, y1, math.sin(a1) * r1), (math.cos(a0) * r1, y1, math.sin(a0) * r1)],
               W if (k + s) % 2 == 0 else G1)
m.quad([(math.cos(-k * math.tau / N) * 1.22, 0, math.sin(-k * math.tau / N) * 1.22) for k in range(N)], W)
make("Power_Cone", m, "Kinh Luc: non keo sau bong, dau rong o y = 0 (ban kinh 1.2), dai 10 ve -Y; goc o tam bong")

# 2. CUONG PHONG: hai dai xoan oc manh quan quanh truc bay, y 0 -> -14, ban kinh 2.2 -> 3.0, 2 vong; A va B lech pha 180 do
for part, ph in (("A", 0.0), ("B", math.pi)):
    m = Mesh()
    N = 40
    pts = [Vector((math.cos(ph + t / N * 2 * math.tau) * (2.2 + 0.8 * t / N), -14 * t / N, math.sin(ph + t / N * 2 * math.tau) * (2.2 + 0.8 * t / N))) for t in range(N + 1)]
    rad = [0.03 + 0.3 * math.sin(math.pi * t / N) ** 0.6 for t in range(N + 1)]
    m.tube(pts, rad, 4, lambda s, q: W if q in (0, 1) else G1, flat=0.3, ref=lambda t, pts=pts: (pts[t].x, 0, pts[t].z), spin=math.pi / 4)
    make("Power_Wind_" + part, m, "Cuong Phong: dai xoan quanh truc bay (dai 14, ban kinh 2.2 -> 3), goc o tam bong")
m = Mesh()      # manh nhon nho bay theo
m.cone((0, 0, 0), 0.16, (0, 0.75, 0), W, n=4); m.cone((0, 0, 0), 0.16, (0, -0.45, 0), G1, n=4)
make("Power_Shard", m, "manh nhon nho (dai 1.2), mui ve +Y")

# 3. HOA DIEM: luoi lua dang khoi (giot nuoc det, it mat), dau tron o +Y, ngon nhon keo ve -Y; tan lua
m = Mesh()
pts = [Vector((0, 0.5 - 2.6 * t / 6 + 0.0, 0.12 * math.sin(t * 1.3))) for t in range(7)]
cols = [C["luasang"], C["vangnhat"], C["lua"], C["cam"], C["do"], C["dotham"]]
m.tube(pts, [0.12, 0.5, 0.66, 0.56, 0.38, 0.2, 0.02], 6, lambda s, q: cols[min(s, 5)], flat=0.5, ref=lambda t: (0, 0, 1))
make("Power_Flame", m, "Hoa Diem: luoi lua giot nuoc det, dau tron o +Y, ngon ve -Y, dai 2.6")
m = Mesh()
m.ico((0, 0, 0), 0.3, lambda n, k: (C["lua"], C["do"], C["vangnhat"])[k % 3], sub=0, disp=lambda d: 0.7 + 0.3 * abs(math.sin(d.x * 5 + d.z * 3)))
make("Power_Ember", m, "tan lua: khoi nho nhieu canh")

# 4. VONG NUT DAT duoi chan tru: 10 vet nut toa tia gay khuc, day 0.08, loi trang (nhuom mau Khi) vien toi
m = Mesh()
dark = hexc("1A1C24")
for k in range(10):
    a = k * math.tau / 10 + rn.uniform(-0.12, 0.12)
    L = rn.uniform(2.0, 3.0)
    pts = []
    for s in range(5):
        r = 0.55 + (L - 0.55) * s / 4
        aa = a + (rn.uniform(-0.16, 0.16) if 0 < s < 4 else 0)
        pts.append(Vector((math.cos(aa) * r, math.sin(aa) * r, 0.05)))
    m.tube(pts, [0.2, 0.17, 0.13, 0.08, 0.012], 4, dark, flat=0.22, ref=lambda t: (0, 0, 1))
    m.tube([p + Vector((0, 0, 0.03)) for p in pts[:4]], [0.09, 0.075, 0.05, 0.01], 4, W, flat=0.3, ref=lambda t: (0, 0, 1))
m.torus((0, 0, 0.04), 0.6, 0.07, dark, seg=10, sides=4, flat=0.5)
make("Power_Crack", m, "vong nut dat ban kinh ~3, goc o tam tren mat dat; loi trang de nhuom mau Khi")

# 5. MANG VO CUA TRUM TUONG: 6 mang lon mep gay (tam ~4 x 3, day 1.2), mau trang hai sac de nhuom mau tuong
for i in range(6):
    m = Mesh()
    w, h, t = rn.uniform(3.2, 4.6), rn.uniform(2.4, 3.6), 1.2
    n = rn.randint(5, 7)
    ring = []
    for k in range(n):
        a = k * math.tau / n + rn.uniform(-0.25, 0.25)
        rr = rn.uniform(0.75, 1.0)
        ring.append((math.cos(a) * w / 2 * rr, math.sin(a) * h / 2 * rr))
    front = [(x, -t / 2, z) for (x, z) in ring]
    back = [(x * rn.uniform(0.8, 0.95), t / 2, z * rn.uniform(0.8, 0.95)) for (x, z) in ring]
    m.quad(front, W); m.quad(list(reversed(back)), G1)
    for k in range(n):
        j = (k + 1) % n
        m.quad([front[j], front[k], back[k], back[j]], G2 if k % 2 else G1)
    make("Boss_Chunk_%d" % (i + 1), m, "mang vo lon cua trum tuong (mat tuong o -Y), mau trang de nhuom mau tuong")

sc = bpy.context.scene
col = bpy.data.collections.new("TUYET_CHIEU"); sc.collection.children.link(col)
for i, (name, info) in enumerate(ITEMS.items()):
    col.objects.link(info["obj"]); info["obj"].location = ((i % 5) * 9, (i // 5) * 18, 1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    for i, (name, info) in enumerate(ITEMS.items()):
        ob = info["obj"]; ob.location = ((i % 5) * 40, (i // 5) * 40, 0); ob.select_set(True)
        info["export_at"] = list(ob.location)
    bpy.context.view_layer.objects.active = next(iter(ITEMS.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='OFF')
report = {"items": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in ITEMS.items()}, "tris_total": sum(i["tris"] for i in ITEMS.values())}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("KK_POWER", len(ITEMS), "mesh", report["tris_total"], "tris")
for n, i in ITEMS.items():
    print("  %-16s %5d tris  size %s min %s" % (n, i["tris"], i["size"], i["min"]))
