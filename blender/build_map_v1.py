# Kungfu Kick Evolution - MAP "lang vo bong da" (bong da pha kungfu), phong cach khoi kieu Roblox simulator.
# Dung moi module thanh MOT mesh co mau theo dinh (vertex color "Col"), goc o tam day module, roi xep ban xem truoc.
#   blender -b --factory-startup -P build_map_v1.py            -> F:\KungfuKick\blender\kk_map.blend + anh tong the + FBX
# Truc Blender: X = -x cua game (Roblox nhap FBX se lat X), Y = d (doc lan, huong bong bay), Z = len tren. Don vi = stud.
import bpy, bmesh, math, os, json, random
from mathutils import Vector

OUT_BLEND = r"F:\KungfuKick\blender\kk_map.blend"
OUT_IMG = r"F:\KungfuKick\concept\map_v1_overview.png"
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_Map.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_Map.json"
os.makedirs(os.path.dirname(OUT_IMG), exist_ok=True)
os.makedirs(os.path.dirname(OUT_FBX), exist_ok=True)

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexc(h, k=1.0):
    return tuple(lin(min(int(h[i:i + 2], 16) / 255 * k, 1.0)) for i in (0, 2, 4)) + (1.0,)
C = {k: hexc(v) for k, v in {
    "co1": "3FA650", "co2": "48B85B", "voi": "FFFFFF", "muc": "0B1020", "xanhden": "1B2440", "vang": "FFC531", "xanhla": "4BE36A",
    "do": "E5383B", "xanh": "39B6FF", "khandai": "3A4A7A", "cam": "FF7A2F", "da": "D9B98A", "da2": "C9A673", "datoi": "8E7B63",
    "go": "9A6A3C", "godam": "6E4826", "ngoc": "2FB7A6", "trang": "F4F1E8", "xam": "8C93A8", "xamdam": "5A6178", "la1": "2E8F45", "la2": "3DAA57",
    "dadoi": "7FB38A", "doi2": "6BA07C", "da_ng": "F1C9A0", "den": "20222B", "hong": "FF8FB1", "tim": "8B6CFF",
}.items()}
WHITE = (1, 1, 1, 1)

class Mesh:
    """gom khoi vao mot mesh, moi mat mot mau"""
    def __init__(self):
        self.v, self.f, self.c = [], [], []
    def quad(self, pts, col):
        b = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append([b + i for i in range(len(pts))]); self.c.append(col)
    def box(self, c, s, col, top=None):
        """hop tam c, kich thuoc s; top = mau rieng cho mat tren"""
        x, y, z = c; hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        p = [(x - hx, y - hy, z - hz), (x + hx, y - hy, z - hz), (x + hx, y + hy, z - hz), (x - hx, y + hy, z - hz),
             (x - hx, y - hy, z + hz), (x + hx, y - hy, z + hz), (x + hx, y + hy, z + hz), (x - hx, y + hy, z + hz)]
        for idx, cc in (((0, 3, 2, 1), col), ((4, 5, 6, 7), top or col), ((0, 1, 5, 4), col), ((1, 2, 6, 5), col), ((2, 3, 7, 6), col), ((3, 0, 4, 7), col)):
            self.quad([p[i] for i in idx], cc)
    def frustum(self, c, s0, s1, h, col, top=None):
        """khoi thap cut: day s0 (x, y) o z = c.z, dinh s1 o z + h"""
        x, y, z = c
        a = [(x - s0[0] / 2, y - s0[1] / 2, z), (x + s0[0] / 2, y - s0[1] / 2, z), (x + s0[0] / 2, y + s0[1] / 2, z), (x - s0[0] / 2, y + s0[1] / 2, z)]
        b = [(x - s1[0] / 2, y - s1[1] / 2, z + h), (x + s1[0] / 2, y - s1[1] / 2, z + h), (x + s1[0] / 2, y + s1[1] / 2, z + h), (x - s1[0] / 2, y + s1[1] / 2, z + h)]
        self.quad([a[3], a[2], a[1], a[0]], col); self.quad(b, top or col)
        for i in range(4):
            j = (i + 1) % 4
            self.quad([a[i], a[j], b[j], b[i]], col)
    def cyl(self, c, r, h, col, n=10, top=None, axis="z", r1=None):
        x, y, z = c
        r1 = r if r1 is None else r1
        def pt(ang, rad, t):
            u, w = math.cos(ang) * rad, math.sin(ang) * rad
            return {"z": (x + u, y + w, z + t), "y": (x + u, y + t, z + w), "x": (x + t, y + u, z + w)}[axis]
        a = [pt(i * math.tau / n, r, 0) for i in range(n)]
        b = [pt(i * math.tau / n, r1, h) for i in range(n)]
        self.quad(list(reversed(a)), col); self.quad(b, top or col)
        for i in range(n):
            j = (i + 1) % n
            self.quad([a[i], a[j], b[j], b[i]], col)
    def roof(self, c, w, d, col, trim):
        """mai cong kieu vo duong: dien mai rong, goc mai vut len, thap mai, nóc vang"""
        x, y, z = c
        self.box((x, y, z + 0.25), (w + 3.0, d + 3.0, 0.5), trim)                    # dien mai
        self.frustum((x, y, z + 0.5), (w + 2.4, d + 2.4), (w * 0.55, d * 0.35), 3.2, col)
        self.frustum((x, y, z + 3.7), (w * 0.55, d * 0.35), (w * 0.42, 0.6), 1.3, col)
        self.box((x, y, z + 5.15), (w * 0.46, 0.8, 0.5), trim)                       # noc
        for sx in (-1, 1):
            for sy in (-1, 1):                                                       # goc mai vut len
                cx, cy = x + sx * (w / 2 + 1.5), y + sy * (d / 2 + 1.5)
                self.frustum((cx, cy, z + 0.5), (1.6, 1.6), (0.5, 0.5), 1.5, trim)
    def person(self, x, y, z, shirt, pose=0, scale=1.0, face=1):
        """nguoi khoi cao ~5 x scale; face = +1 quay mat ve +Y. pose 0 dung, 1 gio tay, 2 vo tay"""
        s = scale
        skin, pants = C["da_ng"], C["xanhden"]
        self.box((x - 0.5 * s, y, z + 1.0 * s), (0.9 * s, 0.9 * s, 2.0 * s), pants)
        self.box((x + 0.5 * s, y, z + 1.0 * s), (0.9 * s, 0.9 * s, 2.0 * s), pants)
        self.box((x, y, z + 3.0 * s), (2.0 * s, 1.0 * s, 2.0 * s), shirt)
        self.box((x, y, z + 4.6 * s), (1.2 * s, 1.2 * s, 1.2 * s), skin)
        self.box((x, y, z + 5.1 * s), (1.26 * s, 1.26 * s, 0.3 * s), C["godam"])
        if pose == 1:
            for sx in (-1, 1):
                self.box((x + sx * 1.5 * s, y, z + 4.6 * s), (0.9 * s, 0.9 * s, 2.0 * s), shirt)
        elif pose == 2:
            for sx in (-1, 1):
                self.box((x + sx * 0.7 * s, y + face * 0.9 * s, z + 3.4 * s), (0.8 * s, 1.6 * s, 0.8 * s), shirt)
        else:
            for sx in (-1, 1):
                self.box((x + sx * 1.5 * s, y, z + 3.0 * s), (0.9 * s, 0.9 * s, 2.0 * s), shirt)
    def tris(self):
        return sum(len(f) - 2 for f in self.f)

MODULES = {}
def make(name, m, note=""):
    me = bpy.data.meshes.new(name)
    me.from_pydata(m.v, [], m.f)
    col = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    i = 0
    for poly, c in zip(me.polygons, m.c):
        for _ in poly.loop_indices:
            col.data[i].color = c
            i += 1
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.materials.append(MAT)
    ob = bpy.data.objects.new(name, me)
    xs = [v[0] for v in m.v]; ys = [v[1] for v in m.v]; zs = [v[2] for v in m.v]
    MODULES[name] = {"obj": ob, "tris": len(me.polygons), "size": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
                     "min": [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)], "note": note}
    return ob

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
MAT = bpy.data.materials.new("MauDinh")
MAT.use_nodes = True
nt = MAT.node_tree
bsdf = nt.nodes.get("Principled BSDF")
attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "Col"
nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.85
rn = random.Random(5)
SHIRTS = [C["do"], C["xanh"], C["vang"], C["xanhla"], C["cam"], C["trang"], C["tim"], C["hong"]]

# ---------------------------------------------------------------- 1. lan sut: tam co 120 x 40, soc dam nhat moi 10, vach voi hai mep
m = Mesh()
for i in range(4):
    m.box((0, -15 + i * 10, -0.5), (120, 10, 1.0), C["co1"] if i % 2 == 0 else C["co2"])
for sx in (-1, 1):
    m.box((sx * 59.4, 0, 0.02), (0.8, 40, 0.06), C["voi"])
    m.box((sx * 66, 0, -0.5), (12, 40, 1.0), C["da2"])                               # loi di lat da 12 stud giua lan va san mini
    for iy in range(4):
        m.box((sx * 66, -15 + iy * 10, 0.02), (11.2, 9.4, 0.05), C["da"])
    m.box((sx * 111, 0, -0.5), (78, 40, 1.0), C["la2"])                              # tham co ngoai (san mini, khan dai, cay dat len tren)
    m.box((sx * 72.3, 0, 0.25), (0.6, 40, 0.5), C["datoi"])                          # bo via thap ngan loi di voi tham co
make("LanCo", m, "tam nen 300 x 40: lan co 120 o giua (soc moi 10), loi di da 12 hai ben, tham co ngoai; mat tren o z = 0; xep noi tiep doc lan")

# ---------------------------------------------------------------- 2. quang truong lat da 120 x 70 (tam o giua), o da hai tong
m = Mesh()
m.box((0, 0, -0.5), (120, 70, 1.0), C["da2"])
for ix in range(12):
    for iy in range(7):
        if (ix + iy) % 2 == 0:
            m.box((-55 + ix * 10, -30 + iy * 10, 0.02), (9.6, 9.6, 0.05), C["da"])
m.box((0, 34.6, 0.04), (120, 0.8, 0.08), C["voi"])                                   # vach sut o mep truoc quang truong
make("QuangTruong", m, "quang truong lat da 120 x 70; mep +Y la vach sut (d = 0)")

# ---------------------------------------------------------------- 3. vo dai sut: buc thap co doc, hoa tiet bong va vet lua
m = Mesh()
m.cyl((0, 0, 0), 8.5, 0.55, C["xanhden"], n=16, top=C["xanhden"], r1=7.2)             # vanh doc de di len
m.cyl((0, 0, 0.55), 7.2, 0.05, C["vang"], n=16)
m.cyl((0, 0, 0.6), 6.6, 0.02, C["do"], n=16)
m.cyl((0, 0, 0.62), 2.6, 0.02, C["voi"], n=14)                                        # qua bong o giua
m.cyl((0, 0, 0.64), 1.0, 0.02, C["muc"], n=5)
for k in range(5):
    ang = k * math.tau / 5 + 0.3
    m.box((math.cos(ang) * 1.9, math.sin(ang) * 1.9, 0.645), (0.7, 0.7, 0.02), C["muc"])
for k in range(8):                                                                    # vet lua toa ra
    ang = k * math.tau / 8
    cx, cy = math.cos(ang) * 4.6, math.sin(ang) * 4.6
    a, b = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))
    p = [(cx - a[0] * 1.2 + b[0] * 0.7, cy - a[1] * 1.2 + b[1] * 0.7, 0.66), (cx - a[0] * 1.2 - b[0] * 0.7, cy - a[1] * 1.2 - b[1] * 0.7, 0.66), (cx + a[0] * 1.6, cy + a[1] * 1.6, 0.66)]
    m.quad(p, C["vang"] if k % 2 else C["cam"])
make("VoDaiSut", m, "vo dai sut tron ban kinh 8.5, cao 0.6, co vanh doc; dat giua vach sut")

# ---------------------------------------------------------------- 4. gian vo duong mo mat truoc (dung chung cho Vo duong HLV va Tiem giay bong)
def hall(roof_col, kind):
    m = Mesh()
    W, D = 26.0, 16.0
    m.box((0, 0, 0.3), (W + 2, D + 2, 0.6), C["datoi"], top=C["da"])                  # nen
    m.box((0, -D / 2 - 1.6, 0.15), (10, 1.4, 0.3), C["datoi"], top=C["da"])           # bac len (mat truoc la -Y: quay ve giua quang truong do MapBuilder xoay)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl((sx * (W / 2 - 1), sy * (D / 2 - 1), 0.6), 0.75, 8.4, C["do"], n=8)
            m.box((sx * (W / 2 - 1), sy * (D / 2 - 1), 0.9), (2.0, 2.0, 0.6), C["datoi"])
    m.box((0, D / 2 - 0.6, 4.8), (W - 2, 0.6, 8.4), C["trang"])                       # tuong sau
    for sx in (-1, 1):
        m.box((sx * (W / 2 - 0.6), 2.0, 4.8), (0.6, D - 5, 8.4), C["trang"])          # hai tuong ben (ngan hon de mo mat truoc)
        m.box((sx * (W / 2 - 0.6), 2.0, 2.2), (0.7, D - 5, 0.5), C["godam"])
    m.box((0, 0, 9.3), (W + 0.6, D + 0.6, 0.6), C["godam"])                           # xa
    m.roof((0, 0, 9.6), W, D, roof_col, C["vang"])
    m.box((0, -D / 2 - 0.2, 8.2), (12, 0.4, 2.2), C["xanhden"])                       # bien hieu (gan SurfaceGui)
    m.box((0, -D / 2 - 0.45, 8.2), (12.6, 0.2, 2.8), C["vang"])
    if kind == "hlv":
        m.box((0, -1.5, 1.7), (12, 2.2, 2.2), C["go"], top=C["godam"])                # quay
        m.box((0, -1.5, 2.9), (12.6, 2.8, 0.25), C["vang"])
        for i in range(5):                                                            # gia de bong / cup sau quay
            m.box((-8 + i * 4, D / 2 - 1.5, 3.0 + (i % 2) * 2.2), (2.6, 1.2, 0.3), C["godam"])
            m.cyl((-8 + i * 4, D / 2 - 1.5, 3.15 + (i % 2) * 2.2), 0.7, 1.2, C["voi"] if i % 2 else C["vang"], n=8)
    else:
        for t in range(3):                                                            # ke trung bay 3 tang (de trong cho model giay, bong)
            m.box((0, D / 2 - 1.6, 1.6 + t * 2.3), (W - 5, 1.8, 0.3), C["go"], top=C["godam"])
        for sx in (-1, 1):
            m.box((sx * 7, -2.0, 1.2), (5, 3, 1.2), C["go"], top=C["xanh"])           # buc trung bay
    return m
make("VoDuongHLV", hall(C["ngoc"], "hlv"), "vo duong HLV 28 x 18, mat truoc mo o phia -Y; co quay va bien hieu")
make("TiemGiayBong", hall(C["do"], "shop"), "tiem giay va bong 28 x 18, mat truoc mo o phia -Y; co ke trong")
m = Mesh()
m.box((0, 0, 0.1), (6.4, 6.4, 0.2), C["vang"])
m.box((0, 0, 0.22), (5.6, 5.6, 0.06), C["xanhla"])
for k in range(3):
    m.quad([(-1.4, -1.6 + k * 1.2, 0.26), (1.4, -1.6 + k * 1.2, 0.26), (0, -0.6 + k * 1.2, 0.26)], C["voi"])
make("DemNangCap", m, "o dem NANG CAP 6.4 x 6.4 dat truoc quay HLV")

# ---------------------------------------------------------------- 5. den len dai: cong nho co chieng lon va gia treo dai
m = Mesh()
m.box((0, 0, 0.3), (22, 8, 0.6), C["datoi"], top=C["da"])
for sx in (-1, 1):
    m.cyl((sx * 8, 0, 0.6), 1.0, 10, C["do"], n=8)
    m.box((sx * 8, 0, 1.0), (2.8, 2.8, 0.8), C["datoi"])
m.box((0, 0, 10.9), (21, 1.6, 0.9), C["godam"])
m.roof((0, 0, 11.3), 20, 3.0, C["ngoc"], C["vang"])
m.box((0, 0, 8.6), (15, 0.8, 0.7), C["godam"])
m.cyl((0, -0.3, 5.2), 2.6, 0.5, C["vang"], n=16, axis="y")                            # chieng
m.cyl((0, -0.35, 5.2), 1.1, 0.6, C["cam"], n=12, axis="y")
for sx in (-1, 1):
    m.box((sx * 1.6, 0, 7.6), (0.15, 0.15, 1.6), C["muc"])
m.box((0, 2.4, 3.2), (12, 0.3, 0.3), C["godam"])                                       # gia treo dai
for sx in (-1, 1):
    m.box((sx * 6, 2.4, 1.9), (0.4, 0.4, 2.8), C["godam"])
for i, cc in enumerate(("trang", "vang", "cam", "xanhla", "xanh", "tim", "do", "muc")):
    m.box((-4.9 + i * 1.4, 2.4, 2.3), (0.8, 0.12, 1.6), C[cc])
make("DenLenDai", m, "den len dai 22 x 8, cao ~17: cong co chieng va gia treo 8 dai mau")

# ---------------------------------------------------------------- 6. san mini 46 x 56: X = ra xa lan (cong o X = 0), Y = doc lan
def mini_stadium():
    base, acc = Mesh(), Mesh()
    base.box((23, 0, -0.5), (46, 56, 1.0), C["da2"], top=C["da"])                     # nen da
    for i in range(6):                                                                # mat co 30 (X) x 44 (Y), soc
        base.box((20, -18.33 + i * 7.33, 0.03), (30, 7.33, 0.06), C["co1"] if i % 2 == 0 else C["co2"])
    L = 0.25
    for (cx, cy, sx, sy) in ((20, -22, 30, L), (20, 22, 30, L), (5, 0, L, 44), (35, 0, L, 44), (20, 0, 30, L)):
        base.box((cx, cy, 0.08), (sx, sy, 0.04), C["voi"])
    base.cyl((20, 0, 0.07), 4.0, 0.03, C["voi"], n=20); base.cyl((20, 0, 0.08), 3.75, 0.03, C["co1"], n=20)
    for sy in (-1, 1):                                                                # vong cam + khung thanh hai dau
        base.box((20, sy * 19.5, 0.085), (14, L, 0.04), C["voi"])
        for sx in (-1, 1):
            base.box((20 + sx * 7, sy * 20.75, 0.085), (L, 2.5, 0.04), C["voi"])
            base.box((20 + sx * 3.5, sy * 22.6, 1.5), (0.3, 0.3, 3.0), C["voi"])
        base.box((20, sy * 22.6, 3.0), (7.3, 0.3, 0.3), C["voi"])
        base.box((20, sy * 23.6, 1.5), (7.0, 0.1, 3.0), C["xam"])
    # 11 vi tri dung 4-4-2 (dia nho tren co), thu mon o dau -Y
    spots = [(20, -19)] + [(8 + i * 8, -11) for i in range(4)] + [(8 + i * 8, 0) for i in range(4)] + [(14, 11), (26, 11)]
    # khan dai bac thang phia xa lan (X 37..45), dai 44
    for t in range(4):
        base.box((38.5 + t * 2.0, 0, 0.75 + t * 1.5), (2.0, 44, 1.5 + 0.0), C["khandai"])
        base.box((38.5 + t * 2.0, 0, 1.55 + t * 1.5), (1.4, 43, 0.14), (C["vang"], C["cam"], C["xanhla"], C["vang"])[t])
    base.box((45.6, 0, 4.0), (0.8, 46, 8.0), C["xanhden"])
    acc.box((45.6, 0, 8.3), (1.0, 46, 0.6), WHITE)
    for sy in (-1, 1):
        base.box((41.5, sy * 22.6, 3.4), (8, 0.6, 6.8), C["xanhden"])
    # hang rao thap quanh san + cong vao phia lan (X = 0)
    for sy in (-1, 1):
        base.box((18, sy * 27.4, 0.9), (36, 0.5, 1.8), C["trang"]); acc.box((18, sy * 27.4, 1.9), (36, 0.7, 0.3), WHITE)
        base.box((0.6, sy * 17.5, 0.9), (0.5, 20, 1.8), C["trang"]); acc.box((0.6, sy * 17.5, 1.9), (0.7, 20, 0.3), WHITE)
    for sy in (-1, 1):
        base.cyl((0.8, sy * 6, 0), 1.1, 9.0, C["do"], n=8)
        base.box((0.8, sy * 6, 0.5), (3.0, 3.0, 1.0), C["datoi"])
    base.box((0.8, 0, 9.4), (1.8, 15, 0.8), C["godam"])
    m_roof = Mesh(); m_roof.roof((0.8, 0, 9.8), 2.6, 14.0, WHITE, C["vang"])
    for f, cc in zip(m_roof.f, m_roof.c):                                             # mai cong: phan mau trang vao mesh nhan (to mau theo chu san), vien vang vao mesh nen
        tgt = acc if cc == WHITE else base
        tgt.quad([m_roof.v[i] for i in f], cc)
    base.box((0.2, 0, 7.0), (0.4, 11, 2.6), C["xanhden"])                             # bien ten chu san (gan SurfaceGui), quay ve lan (-X)
    base.box((0.5, 0, 7.0), (0.3, 11.6, 3.2), C["vang"])
    # bang ghe du bi + cho trung bay cau thu dang dung
    for sy in (-1, 1):
        base.box((3.2, sy * 14, 0.6), (1.4, 9, 0.3), C["go"]); base.box((2.6, sy * 14, 1.3), (0.3, 9, 1.4), C["go"])
        acc.box((3.0, sy * 14, 3.4), (2.6, 9.6, 0.25), WHITE)
        for e in (-1, 1):
            base.box((3.0, sy * 14 + e * 4.6, 1.7), (0.25, 0.25, 3.4), C["xam"])
    return base, acc, spots
_b, _a, MINI_SPOTS = mini_stadium()
make("SanMini", _b, "san mini 46 x 56: cong o X = 0 quay ve lan, mat co 30 x 44, khan dai o X 37..46")
make("SanMini_Nhan", _a, "phan mau nhan cua san mini (trang, to mau bang MeshPart.Color): mai cong, vien rao, mai che ghe, dia vi tri")

# ---------------------------------------------------------------- 7. khan dai doc lan: doan 40 x 14, 5 bac; hang khan gia rieng
m = Mesh()
seat = (C["vang"], C["cam"], C["xanhla"], C["vang"], C["cam"])
for t in range(5):
    m.box((0, 1.2 + t * 2.4, 0.9 + t * 1.8), (40, 2.4, 1.8 + 0.0), C["khandai"])
    m.box((0, 1.2 + t * 2.4, 1.86 + t * 1.8), (39, 1.5, 0.14), seat[t])
    for k in range(-2, 3):
        m.box((k * 8, 0.3 + t * 2.4, 1.3 + t * 1.8), (0.4, 0.5, 1.0), C["xanhden"])
m.box((0, 12.6, 5.6), (40, 1.0, 11.2), C["xanhden"])
m.box((0, 12.6, 11.5), (40.4, 1.4, 0.6), C["vang"])
for sx in (-1, 1):
    m.box((sx * 19.7, 6.2, 4.6), (0.6, 12.4, 9.2), C["xanhden"])
m.box((0, -0.3, 0.9), (40, 0.6, 1.8), C["trang"]); m.box((0, -0.3, 1.9), (40.2, 0.8, 0.3), C["do"])
make("KhanDai", m, "doan khan dai 40 (X) x 14 (Y), 5 bac cao dan ve +Y, mat quay ve -Y; bac t co mat ghe o y = 1.2 + 2.4t, z = 1.93 + 1.8t")
for name, pose_fn in (("KhanGia_A", lambda i: 0), ("KhanGia_B", lambda i: 1), ("KhanGia_C", lambda i: 2 if i % 2 else 1)):
    m = Mesh()
    for i in range(9):
        m.person(-16 + i * 4, 0, 0, SHIRTS[(i * 3 + len(name)) % len(SHIRTS)], pose_fn(i), scale=0.62, face=-1)
    make(name, m, "mot hang 9 khan gia (cao ~3.3) gop mot mesh, goc o chan; A dung, B gio tay, C vo tay / gio tay xen ke")

# ---------------------------------------------------------------- 8. do trang tri
m = Mesh()
m.cyl((0, 0, 0), 0.7, 4.2, C["godam"], n=7, r1=0.5)
for (dx, dy, dz, r, cc) in ((0, 0, 4.0, 3.2, "la1"), (1.2, 0.6, 5.8, 2.6, "la2"), (-1.0, -0.6, 6.6, 2.2, "la1"), (0.2, 0.2, 7.9, 1.6, "la2")):
    m.frustum((dx, dy, dz), (r * 1.6, r * 1.6), (r * 2.0, r * 2.0), r * 0.5, C[cc]); m.frustum((dx, dy, dz + r * 0.5), (r * 2.0, r * 2.0), (r * 1.0, r * 1.0), r * 0.8, C[cc])
make("Cay", m, "cay khoi cao ~9.6")
m = Mesh()
m.cyl((0, 0, 0), 0.25, 13, C["godam"], n=6); m.cyl((0, 0, 13), 0.5, 0.5, C["vang"], n=6)
m.box((1.3, 0, 9.2), (2.2, 0.12, 6.4), C["do"]); m.box((1.3, 0, 12.5), (2.6, 0.2, 0.3), C["vang"]); m.box((1.3, 0, 5.9), (2.6, 0.2, 0.3), C["vang"])
m.cyl((1.3, -0.08, 8.4), 0.75, 0.05, C["voi"], n=10, axis="y"); m.cyl((1.3, -0.1, 8.75), 0.3, 0.05, C["muc"], n=5, axis="y")
m.box((0, 0, 0.3), (1.4, 1.4, 0.6), C["datoi"])
make("CoPhuon", m, "co phuon cao 13.5, la co do vien vang co hinh bong")
m = Mesh()
m.box((0, 0, 0.3), (1.6, 1.6, 0.6), C["datoi"]); m.cyl((0, 0, 0.6), 0.3, 6.4, C["godam"], n=6); m.box((0.9, 0, 6.8), (2.2, 0.3, 0.3), C["godam"])
m.cyl((1.7, 0, 4.6), 0.9, 1.8, C["do"], n=8); m.cyl((1.7, 0, 6.4), 0.6, 0.25, C["vang"], n=8); m.cyl((1.7, 0, 4.35), 0.6, 0.25, C["vang"], n=8)
m.box((1.7, 0, 3.9), (0.12, 0.12, 0.9), C["vang"])
make("DenLong", m, "cot den long cao 7")
m = Mesh()
m.box((0, 0, 0.25), (1.2, 1.2, 0.5), C["datoi"]); m.cyl((0, 0, 0.5), 0.25, 2.4, C["xanhden"], n=6); m.box((0, 0, 3.2), (0.9, 0.9, 0.9), C["vang"]); m.frustum((0, 0, 3.65), (1.3, 1.3), (0.3, 0.3), 0.6, C["do"])
make("CotDen", m, "cot den thap cao 4.2 (ngoai mep lan)")

# ---------------------------------------------------------------- 9. tru moc tuong: 10 x 4 x 34 o hai mep lan, co bien so tuong
m = Mesh()
m.box((0, 0, 1.0), (10, 4.6, 2.0), C["datoi"])
m.box((0, 0, 17.0), (9, 3.6, 30.0), C["xam"])
for z in (6, 12, 18, 24, 30):
    m.box((0, 0, z), (9.3, 3.9, 0.5), C["xamdam"])
m.box((0, 0, 32.6), (10.4, 5.0, 1.2), C["vang"]); m.frustum((0, 0, 33.2), (9, 4), (2, 1), 2.2, C["do"])
m.box((0, -1.95, 26.5), (7.4, 0.3, 4.6), C["xanhden"]); m.box((0, -1.85, 26.5), (8.0, 0.2, 5.2), C["vang"])
make("TruTuong", m, "tru da moc tuong 10 x 4.6 x 35; bien so o mat -Y cao 26.5 (gan SurfaceGui)")

# ---------------------------------------------------------------- 10. HLV (NPC khoi, mot mesh) + cau thu 6 mesh (dau, than, 2 tay, 2 chan), mau ao trang de to bang Color
m = Mesh()
m.person(0, 0, 0, C["trang"], 2, 1.0, face=-1)
m.box((0, 0, 5.35), (1.5, 1.5, 0.35), C["do"]); m.box((0, -0.7, 5.25), (1.2, 0.5, 0.15), C["do"])     # mu luoi trai
m.box((0, -0.55, 3.6), (0.5, 0.2, 0.5), C["vang"]); m.box((0, 0, 2.15), (2.1, 1.1, 0.35), C["muc"])   # coi + dai den
make("HLV", m, "HLV khoi cao ~5.5, khoanh tay, mat quay ve -Y")
# HLV tach 3 phan (dot I) de dau quay theo nguoi choi; cung dang voi mesh "HLV" o tren. Ban dang dung trong game nam trong goi KK_Items (build_items_v1.py).
m = Mesh()
m.box((-0.5, 0, 1.0), (0.9, 0.9, 2.0), C["xanhden"]); m.box((0.5, 0, 1.0), (0.9, 0.9, 2.0), C["xanhden"])
for _sx in (-0.5, 0.5):
    m.box((_sx, -0.15, 0.16), (0.94, 1.25, 0.32), C["muc"])
make("HLV_Chan", m, "HLV: hai chan + giay, goc o mat dat")
m = Mesh()
m.box((0, 0, 3.0), (2.0, 1.0, 2.0), C["trang"])
for _sx in (-1, 1):
    m.box((_sx * 0.7, -0.9, 3.4), (0.8, 1.6, 0.8), C["trang"])
m.box((0, -0.55, 3.6), (0.5, 0.2, 0.5), C["vang"]); m.box((0, 0, 2.15), (2.1, 1.1, 0.35), C["muc"])
make("HLV_Than", m, "HLV: than + tay khoanh + coi + dai den, goc o mat dat")
m = Mesh()
m.box((0, 0, 0.6), (1.2, 1.2, 1.2), C["da_ng"]); m.box((0, 0, 1.1), (1.26, 1.26, 0.3), C["godam"])
m.box((0, 0, 1.35), (1.5, 1.5, 0.35), C["do"]); m.box((0, -0.7, 1.25), (1.2, 0.5, 0.15), C["do"])
make("HLV_Dau", m, "HLV: dau + toc + mu, goc o co (dat tai z = 4.0)")
def part(name, boxes, note):
    m = Mesh()
    for (c, s, cc) in boxes:
        m.box(c, s, cc)
    make(name, m, note)
part("CT_Dau", [((0, 0, 0), (1.2, 1.2, 1.2), C["da_ng"]), ((0, 0.05, 0.55), (1.26, 1.3, 0.35), C["godam"])], "cau thu: dau 1.2, goc o tam")
part("CT_Than", [((0, 0, 0), (2.0, 1.0, 2.0), WHITE), ((0, 0, -0.85), (2.04, 1.04, 0.3), C["xanhden"])], "cau thu: than 2 x 1 x 2 mau trang (to mau ao bang Color), goc o tam")
for side in ("Trai", "Phai"):
    part("CT_Tay" + side, [((0, 0, 0.35), (0.9, 0.9, 1.3), WHITE), ((0, 0, -0.65), (0.86, 0.86, 0.7), C["da_ng"])], "cau thu: tay 0.9 x 0.9 x 2, tay ao trang, goc o tam")
    part("CT_Chan" + side, [((0, 0, 0.6), (0.92, 0.92, 0.8), C["xanhden"]), ((0, 0, 0.0), (0.84, 0.84, 0.5), C["da_ng"]), ((0, 0, -0.45), (0.9, 0.9, 0.5), C["voi"]), ((0, -0.15, -0.85), (0.94, 1.25, 0.32), C["muc"])],
         "cau thu: chan 0.9 x 0.9 x 2 co quan dui, tat, giay; goc o tam")

# qua bong khoi: cau da dien mat phang, mang den xen ke
m = Mesh()
_bm = bmesh.new(); bmesh.ops.create_icosphere(_bm, subdivisions=2, radius=1.0)
for _f in _bm.faces:
    _c = _f.calc_center_median().normalized()
    _dark = any(_c.dot(Vector(d).normalized()) > 0.93 for d in ((0, 0, 1), (0, 0, -1), (0.89, 0, 0.45), (-0.89, 0, -0.45), (0.28, 0.85, 0.45), (-0.28, -0.85, -0.45),
                                                             (-0.72, 0.53, 0.45), (0.72, -0.53, -0.45), (-0.72, -0.53, 0.45), (0.72, 0.53, -0.45), (0.28, -0.85, 0.45), (-0.28, 0.85, -0.45)))
    m.quad([tuple(v.co) for v in _f.verts], C["muc"] if _dark else C["voi"])
_bm.free()
make("Bong", m, "qua bong ban kinh 1 (scale theo co bong), mang den trang")
m = Mesh()
m.cyl((0, 0, 0), 1.3, 0.06, C["voi"], n=12); m.cyl((0, 0, 0.06), 1.0, 0.05, WHITE, n=12)
make("DiaViTri", m, "dia danh dau vi tri dung cua cau thu tren san mini (ban kinh 1.3)")

# ---------------------------------------------------------------- 11. phong nen: doi nui + mai vo duong xam = Mesh()
for (x, y, s, h, cc) in ((0, 0, 120, 46, "dadoi"), (70, 12, 90, 34, "doi2"), (-75, 8, 100, 40, "doi2"), (-20, 30, 80, 60, "dadoi")):
    m.frustum((x, y, 0), (s, s * 0.7), (s * 0.55, s * 0.4), h * 0.6, C[cc]); m.frustum((x, y, h * 0.6), (s * 0.55, s * 0.4), (s * 0.15, s * 0.1), h * 0.4, C[cc])
m.box((20, -6, 30), (22, 12, 9), C["trang"]); m.roof((20, -6, 34.5), 22, 12, C["do"], C["vang"])
m.box((-52, -4, 26), (16, 10, 8), C["trang"]); m.roof((-52, -4, 30), 16, 10, C["ngoc"], C["vang"])
make("PhongNui", m, "cum doi nui + 2 mai vo duong lam phong xa, rong ~230, cao ~60")

# ---------------------------------------------------------------- xep ban xem truoc (bo cuc that) + render anh tong the
sc = bpy.context.scene
preview = bpy.data.collections.new("XEM_TRUOC"); sc.collection.children.link(preview)
library = bpy.data.collections.new("MODULE"); sc.collection.children.link(library)
PLACED = []
def place(name, x, d, rot_deg=0.0, z=0.0, color=None):
    """x, d theo toa do GAME; Blender X = -x"""
    src = MODULES[name]["obj"]
    ob = bpy.data.objects.new("P_" + name, src.data)
    ob.location = (-x, d, z)
    ob.rotation_euler = (0, 0, math.radians(rot_deg))
    preview.objects.link(ob)
    PLACED.append({"module": name, "x": x, "d": d, "rot": rot_deg, "z": z})
    return ob
for i in range(-2, 9):
    place("LanCo", 0, 20 + i * 40)                                                   # lan co tu d = -80 toi 360 (ban xem truoc)
place("QuangTruong", 0, -35, z=0.02)
place("VoDaiSut", 0, -2, z=0.04)
place("VoDuongHLV", -40, -30, rot_deg=-90, z=0.04)                                    # mat mo quay ve giua quang truong
place("DemNangCap", -24, -30, z=0.06)
place("HLV", -38, -30, rot_deg=-90, z=0.66)
place("TiemGiayBong", 40, -30, rot_deg=90, z=0.04)
place("DenLenDai", 0, -62, rot_deg=180, z=0.04)
ACCENT = ["E5383B", "39B6FF", "FFC531", "4BE36A", "8B6CFF", "FF7A2F"]
k = 0
for side in (1, -1):
    for dc in (-60, 0, 60):
        # Blender: module X+ = ra xa lan. Ben phai game (x > 0) la Blender X am -> xoay 180 do.
        rot = 180 if side == 1 else 0
        place("SanMini", side * 72, dc, rot_deg=rot)
        place("SanMini_Nhan", side * 72, dc, rot_deg=rot)
        k += 1
for dc in range(120, 361, 40):
    for side in (1, -1):
        rot = 90 if side == 1 else -90                                               # khan dai quay mat vao lan
        place("KhanDai", side * 64, dc, rot_deg=rot)
        for t in range(0, 5, 2):
            place(("KhanGia_A", "KhanGia_B", "KhanGia_C")[(t + dc // 40) % 3], side * (64 + 1.2 + t * 2.4), dc, rot_deg=rot, z=1.93 + t * 1.8)
        if dc % 80 == 0:
            place("CoPhuon", side * 62.5, dc + 20); place("DenLong", side * 62.5, dc - 20, rot_deg=0 if side == 1 else 180)
        else:
            place("CotDen", side * 62.5, dc + 20)
        place("Cay", side * (84 + (dc % 80) * 0.1), dc + 6)
for n_wall, dw in enumerate((100, 200, 320), 1):                                      # tru moc tuong (ban xem truoc; trong game lay tu bang khoang cach)
    for side in (1, -1):
        place("TruTuong", side * 55, dw)
for side in (1, -1):
    for dq in (-66, -34, -4):
        place("DenLong", side * 58, dq, rot_deg=0 if side == 1 else 180)
    place("CoPhuon", side * 20, -66); place("Cay", side * 56, -72)
place("PhongNui", 0, 520); place("PhongNui", -190, 300, rot_deg=70); place("PhongNui", 190, 300, rot_deg=-70)
for name, info in MODULES.items():
    library.objects.link(info["obj"])
    info["obj"].location = (0, 0, -500)                                              # ban goc cat duoi dat, khong vao anh

world = bpy.data.worlds.new("Troi"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = hexc("7CCBFF"); world.node_tree.nodes["Background"].inputs[1].default_value = 1.1
sc.world = world
sun_d = bpy.data.lights.new("Sun", 'SUN'); sun_d.energy = 4.0
sun = bpy.data.objects.new("Sun", sun_d); sun.rotation_euler = (math.radians(48), 0, math.radians(-32)); sc.collection.objects.link(sun)
cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 30; cam_d.clip_end = 3000
cam = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(cam)
cam.location = (170, -190, 150)
tgt = bpy.data.objects.new("CamTarget", None); tgt.location = (0, 40, 0); sc.collection.objects.link(tgt)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
try:
    sc.view_settings.view_transform = "Standard"
except Exception:
    pass
sc.render.filepath = OUT_IMG
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
if os.environ.get("KK_RENDER", "1") == "1":
    bpy.ops.render.render(write_still=True)

# ---------------------------------------------------------------- xuat FBX cac module (moi module mot mesh, xep cach nhau 300 stud)
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    for i, (name, info) in enumerate(MODULES.items()):
        ob = info["obj"]
        ob.location = ((i % 6) * 320, (i // 6) * 320, 0)
        ob.select_set(True)
        info["export_at"] = list(ob.location)
    bpy.context.view_layer.objects.active = next(iter(MODULES.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='FACE')   # 0.01: Roblox doc FBX theo cm, mesh qua 2048 stud se bi bop nho
    for info in MODULES.values():
        info["obj"].location = (0, 0, -500)
report = {"modules": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in MODULES.items()}, "placed": PLACED, "mini_spots": MINI_SPOTS,
          "accent": ACCENT, "tris_modules": sum(i["tris"] for i in MODULES.values())}
json.dump(report, open(OUT_JSON, "w"), indent=1, ensure_ascii=False)
print("KK_MAP", len(MODULES), "modules", report["tris_modules"], "tris;", "placed", len(PLACED), "| max module tris", max(i["tris"] for i in MODULES.values()))
