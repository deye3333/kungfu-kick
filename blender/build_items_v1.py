# Kungfu Kick - VAT PHAM THEO BAC: 7 giay, 7 bong, 6 Khi (aura), dao cu chi duong / trung bay, HLV tach 3 phan.
# Cung quy uoc voi build_map_v1.py: moi mon MOT mesh mau theo dinh ("Col"), don vi = stud, Z len tren,
# +Y = huong mui chan va huong bong bay, +X = ben PHAI cua nhan vat (trong game gan vao nhan vat phai xoay 180 do quanh truc dung,
# vi Roblox nhap FBX se lat X va nhan vat Roblox nhin ve -Z).
#   blender -b --factory-startup -P build_items_v1.py    -> kk_items.blend + anh tong the + icon tung mon + sheet
#   KK_EXPORT=1 them FBX + JSON ; KK_RENDER=0 bo qua render
import bpy, bmesh, math, os, json, random
from mathutils import Vector, Matrix, Euler

OUT_BLEND = r"F:\KungfuKick\blender\kk_items.blend"
OUT_IMG = r"F:\KungfuKick\concept\items_v1_overview.png"
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_Items.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_Items.json"
ICON_DIR = r"F:\KungfuKick\ui_assets\items"
for p in (os.path.dirname(OUT_IMG), os.path.dirname(OUT_FBX), ICON_DIR):
    os.makedirs(p, exist_ok=True)

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexc(h, k=1.0):
    return tuple(lin(min(int(h[i:i + 2], 16) / 255 * k, 1.0)) for i in (0, 2, 4)) + (1.0,)
def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3)) + (1.0,)
C = {k: hexc(v) for k, v in {
    "muc": "0B1020", "den": "20222B", "trang": "F4F1E8", "voi": "FFFFFF", "kem": "F2E3B8", "vang": "FFC531", "vangnhat": "FFE04A", "cam": "FF7A2F", "do": "E5383B",
    "dotham": "B81F2E", "xanh": "39B6FF", "xanhnhat": "CFEFFF", "tim": "8B6CFF", "timdam": "4B3A8F", "ngoc": "2FB7A6", "ngocdam": "1E8A80", "ngocnhat": "8FE8D8",
    "tre": "E3C86A", "trexanh": "8FBF5A", "tredam": "7A6230", "gai": "8A5A2B", "nau": "8A5A34", "naudam": "5C3A1E", "dong": "C8843C", "dongdam": "8E5A28", "dongsang": "E8B070",
    "sat": "9AA3B5", "satdam": "5E6678", "satsang": "CDD4E0", "nga": "F5ECD2", "than": "2A2422", "thandam": "17120F", "lua": "FF9A2E", "luasang": "FFE27A",
    "giong": "2B3A66", "giongdam": "1A2444", "set": "FFF3A0", "thach": "6A6078", "thachdam": "463E55", "tinhthe": "7FE6FF", "hong": "FF8AD8", "go": "9A6A3C", "godam": "6E4826",
    "da_ng": "F1C9A0", "xanhden": "1B2440", "xam": "8C93A8", "la": "3DAA57",
}.items()}

class Mesh:
    def __init__(self):
        self.v, self.f, self.c = [], [], []
    def quad(self, pts, col):
        b = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append([b + i for i in range(len(pts))]); self.c.append(col)
    def box(self, c, s, col, top=None, rot=None):
        """hop tam c, kich thuoc s; rot = (rx, ry, rz) do quanh tam"""
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        p = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        R = Euler([math.radians(a) for a in rot]).to_matrix() if rot else None
        cv = Vector(c)
        p = [tuple((R @ Vector(q) if R else Vector(q)) + cv) for q in p]
        for idx, cc in (((0, 3, 2, 1), col), ((4, 5, 6, 7), top or col), ((0, 1, 5, 4), col), ((1, 2, 6, 5), col), ((2, 3, 7, 6), col), ((3, 0, 4, 7), col)):
            self.quad([p[i] for i in idx], cc)
    def hexa(self, p, col, top=None):
        """khoi 8 dinh tuy y: p[0..3] day (nguoc chieu kim dong ho nhin tu tren), p[4..7] dinh"""
        for idx, cc in (((0, 3, 2, 1), col), ((4, 5, 6, 7), top or col), ((0, 1, 5, 4), col), ((1, 2, 6, 5), col), ((2, 3, 7, 6), col), ((3, 0, 4, 7), col)):
            self.quad([p[i] for i in idx], cc)
    def wedge(self, y0, y1, w0, w1, z0, zt0, zt1, col, top=None, x=0.0):
        """khoi mui giay: tu y0 (rong w0, cao zt0) thu ve y1 (rong w1, cao zt1), day o z0"""
        self.hexa([(x - w0 / 2, y0, z0), (x + w0 / 2, y0, z0), (x + w1 / 2, y1, z0), (x - w1 / 2, y1, z0),
                   (x - w0 / 2, y0, zt0), (x + w0 / 2, y0, zt0), (x + w1 / 2, y1, zt1), (x - w1 / 2, y1, zt1)], col, top)
    def frame(self, axis):
        a = Vector(axis).normalized()
        ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = a.cross(ref).normalized()
        return a, u, a.cross(u).normalized()
    def cyl(self, c, r, h, col, n=10, top=None, axis=(0, 0, 1), r1=None):
        a, u, w = self.frame(axis)
        r1 = r if r1 is None else r1
        c = Vector(c)
        lo = [c + (u * math.cos(i * math.tau / n) + w * math.sin(i * math.tau / n)) * r for i in range(n)]
        hi = [c + a * h + (u * math.cos(i * math.tau / n) + w * math.sin(i * math.tau / n)) * r1 for i in range(n)]
        self.quad(lo, col); self.quad(list(reversed(hi)), top or col)
        for i in range(n):
            j = (i + 1) % n
            self.quad([lo[j], lo[i], hi[i], hi[j]], col)
    def cone(self, c, r, tip, col, n=4, spin=0.0):
        c, tip = Vector(c), Vector(tip)
        a, u, w = self.frame(tip - c)
        ring = [c + (u * math.cos(spin + i * math.tau / n) + w * math.sin(spin + i * math.tau / n)) * r for i in range(n)]
        self.quad(ring, col)
        for i in range(n):
            self.quad([ring[(i + 1) % n], ring[i], tip], col)
    def ico(self, c, r, colfn, sub=1, disp=None):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub + 1, radius=1.0)   # sub 0 = 20 mat, 1 = 80, 2 = 320
        c = Vector(c)
        for i, f in enumerate(bm.faces):
            n = f.calc_center_median().normalized()
            pts = []
            for v in f.verts:
                d = v.co.normalized()
                pts.append(tuple(c + d * r * (disp(d) if disp else 1.0)))
            self.quad(pts, colfn(n, i) if callable(colfn) else colfn)
        bm.free()
    def uv(self, c, r, colfn, seg=16, rings=10, sc=(1, 1, 1)):
        c = Vector(c)
        def pt(i, j):
            th, ph = i * math.tau / seg, j * math.pi / rings
            return (c.x + math.sin(ph) * math.cos(th) * r * sc[0], c.y + math.sin(ph) * math.sin(th) * r * sc[1], c.z + math.cos(ph) * r * sc[2])
        for j in range(rings):
            for i in range(seg):
                col = colfn(i, j) if callable(colfn) else colfn
                if j == 0:
                    self.quad([pt(0, 0), pt(i, 1), pt(i + 1, 1)], col)
                elif j == rings - 1:
                    self.quad([pt(i, j), pt(0, rings), pt(i + 1, j)], col)
                else:
                    self.quad([pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)], col)
    def tube(self, pts, radii, n, col, flat=1.0, closed=False, ref=None, spin=0.0):
        """ong doc theo pts; radii = so hoac danh sach; flat = ti le det theo huong ref; ref(i) = vector tham chieu cua tiet dien"""
        pts = [Vector(p) for p in pts]
        N = len(pts)
        rings = []
        prev = None
        for i, p in enumerate(pts):
            if closed:
                t = (pts[(i + 1) % N] - pts[i - 1]).normalized()
            else:
                t = (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]).normalized()
            r0 = Vector(ref(i)) if ref else (prev if prev is not None else (Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))))
            a = (r0 - t * r0.dot(t))
            a = a.normalized() if a.length > 1e-6 else t.orthogonal().normalized()
            prev = a
            b = t.cross(a).normalized()
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            rings.append([p + a * math.cos(spin + k * math.tau / n) * r * flat + b * math.sin(spin + k * math.tau / n) * r for k in range(n)])
        segs = N if closed else N - 1
        for i in range(segs):
            A, B = rings[i], rings[(i + 1) % N]
            for k in range(n):
                j = (k + 1) % n
                self.quad([A[k], A[j], B[j], B[k]], col(i, k) if callable(col) else col)
        if not closed:
            c0 = col(0, 0) if callable(col) else col
            c1 = col(segs - 1, 0) if callable(col) else col
            self.quad(list(reversed(rings[0])), c0); self.quad(rings[-1], c1)
    def torus(self, c, R, r, col, seg=16, sides=4, normal=(0, 0, 1), flat=1.0):
        a, u, w = self.frame(normal)
        c = Vector(c)
        pts = [c + (u * math.cos(i * math.tau / seg) + w * math.sin(i * math.tau / seg)) * R for i in range(seg)]
        self.tube(pts, r, sides, col, flat=flat, closed=True, ref=lambda i: a, spin=math.pi / sides)
    def extrude(self, poly, d, col, side=None):
        """da giac phang poly (danh sach diem 3D) keo theo vector d"""
        d = Vector(d)
        a = [Vector(p) for p in poly]; b = [p + d for p in a]
        self.quad(list(reversed(a)), col); self.quad(b, col)
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.quad([a[i], a[j], b[j], b[i]], side or col)
    def merge(self, o, mat=None, flip=False):
        b = len(self.v)
        for p in o.v:
            q = Vector(p)
            if mat is not None:
                q = mat @ q
            self.v.append(tuple(q))
        for f, c in zip(o.f, o.c):
            idx = [b + i for i in f]
            self.f.append(list(reversed(idx)) if flip else idx); self.c.append(c)
        return self
    def mirror_x(self):
        m = Mesh()
        m.v = [(-x, y, z) for (x, y, z) in self.v]
        m.f = [list(reversed(f)) for f in self.f]; m.c = list(self.c)
        return m

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
MAT = bpy.data.materials.new("MauDinh")
MAT.use_nodes = True
nt = MAT.node_tree
bsdf = nt.nodes.get("Principled BSDF")
attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "Col"
nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.8

ITEMS = {}
def make(name, m, note="", smooth=False, group=None):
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
    if smooth:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(me); bm.free()
    me.materials.append(MAT)
    ob = bpy.data.objects.new(name, me)
    xs = [v[0] for v in m.v]; ys = [v[1] for v in m.v]; zs = [v[2] for v in m.v]
    ITEMS[name] = {"obj": ob, "tris": len(me.polygons), "size": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)],
                   "min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)], "origin": [0, 0, 0], "note": note, "group": group or name}
    return ob
rn = random.Random(11)

# ================================================================ GIAY
# Ban chan R15 khoi: 1 x 1 day 0.3, goc o tam DAY ban chan; ong chan 1 x 1 phia tren. Than giay boc kin chan, mui dai them 0.5 ve +Y,
# co cao 0.55 om ong chan (z 0.3 -> 0.85), de la vanh quanh chan, day o z = 0. Ban phai; ban trai = lat guong X.
def shoe_base(m, body, sole, collar, sole_h=0.1, toe=None, toe_top=None):
    m.box((0, 0.24, sole_h / 2), (1.22, 1.68, sole_h), sole)                          # de: y -0.6 .. 1.08
    m.box((0, 0, sole_h + (0.42 - sole_h) / 2), (1.14, 1.14, 0.42 - sole_h), body)    # than boc ban chan
    m.wedge(0.57, 1.03, 1.1, 0.86, sole_h, 0.42, 0.27, toe or body, toe_top)          # mui
    m.box((0, 0, 0.635), (1.16, 1.16, 0.43), collar)                                  # co giay z 0.42 .. 0.85
SHOE_NOTES = ["Giay Vai", "Giay Tre", "Giay Da Trau", "Giay Sat", "Giay Ho", "Giay Rong", "Giay Phuong"]
def shoe(i):
    m = Mesh()
    if i == 0:      # vai den, de trang, vien co trang
        shoe_base(m, C["den"], C["trang"], C["den"])
        m.box((0, 0, 0.83), (1.2, 1.2, 0.07), C["trang"])
        m.box((0, 0.8, 0.36), (0.5, 0.3, 0.03), C["thandam"], rot=(-18, 0, 0))
    elif i == 1:    # nan tre dan hai tong, day gai, la tre
        shoe_base(m, C["tre"], C["tredam"], C["tre"], toe=C["tre"])
        for k in range(4):                                                            # nan doc hai ben + nan ngang (dan)
            y = -0.42 + k * 0.28
            for sx in (-1, 1):
                m.box((sx * 0.575, y, 0.27), (0.03, 0.13, 0.32), C["trexanh"])
            m.box((0, y, 0.425), (1.0, 0.13, 0.03), C["trexanh"] if k % 2 == 0 else C["tredam"])
        for k in range(3):
            m.box((-0.3 + k * 0.3, 0.8, 0.36 - 0.0), (0.12, 0.46, 0.03), C["trexanh"] if k % 2 else C["tredam"], rot=(-18, 0, 0))
        for sy in (-1, 1):
            m.box((0, sy * 0.585, 0.27), (0.9, 0.03, 0.1), C["tredam"])
        for z in (0.56, 0.7):                                                         # day gai quan co chan
            m.box((0, 0, z), (1.24, 1.24, 0.07), C["gai"])
        m.box((0.66, 0.0, 0.62), (0.08, 0.1, 0.1), C["gai"])
        m.box((0.63, -0.25, 0.3), (0.04, 0.5, 0.2), C["la"], rot=(25, 0, 0))             # la tre ben hong ngoai
    elif i == 2:    # da trau, chi khau, mui boc dong, quai khoa
        shoe_base(m, C["nau"], C["naudam"], C["nau"], sole_h=0.16)
        m.wedge(0.78, 1.05, 1.02, 0.9, 0.16, 0.37, 0.29, C["dong"], C["dongsang"])        # mui boc dong
        for k in range(5):                                                            # chi khau kem doc duong may
            m.box((-0.4 + k * 0.2, 0.57, 0.43), (0.1, 0.04, 0.03), C["kem"])
            for sx in (-1, 1):
                m.box((sx * 0.575, -0.4 + k * 0.2, 0.3), (0.03, 0.1, 0.04), C["kem"])
        m.box((0, 0.3, 0.45), (1.22, 0.2, 0.06), C["naudam"])                          # quai ngang mu
        m.box((0.3, 0.3, 0.49), (0.2, 0.26, 0.05), C["dong"])                           # khoa
        m.box((0, 0, 0.82), (1.2, 1.2, 0.08), C["naudam"])
    elif i == 3:    # giap sat: 3 tam xep lop tren mui, dinh tan, che ong quyen loe, gai got
        shoe_base(m, C["sat"], C["satdam"], C["sat"], sole_h=0.13)
        for k in range(3):
            m.box((0, 0.5 + k * 0.2, 0.44 - k * 0.055), (1.18 - k * 0.1, 0.3, 0.06), C["satsang"] if k % 2 == 0 else C["sat"], rot=(-16, 0, 0))
        for sx in (-1, 1):
            for k in range(4):
                m.box((sx * 0.585, -0.4 + k * 0.27, 0.3), (0.05, 0.08, 0.08), C["satsang"])  # dinh tan
        m.hexa([(-0.6, -0.6, 0.6), (0.6, -0.6, 0.6), (0.6, 0.6, 0.6), (-0.6, 0.6, 0.6),
                (-0.72, -0.66, 0.98), (0.72, -0.66, 0.98), (0.72, 0.78, 1.08), (-0.72, 0.78, 1.08)], C["satdam"], C["sat"])   # che ong quyen loe
        m.box((0, 0.74, 0.86), (0.5, 0.06, 0.3), C["satsang"], rot=(-8, 0, 0))
        for sx in (-0.3, 0.3):
            m.cone((sx, -0.58, 0.3), 0.13, (sx, -0.95, 0.42), C["satsang"], n=4)         # gai got
    elif i == 4:    # ho: cam van den, mui trang 3 vuot nga, vien long trang rang cua
        shoe_base(m, C["cam"], C["den"], C["cam"], toe=C["voi"])
        for sx in (-1, 1):
            for k in range(3):
                m.box((sx * 0.578, -0.34 + k * 0.32, 0.3), (0.03, 0.1, 0.36), C["den"], rot=(sx * 0 + 20, 0, 0))
                m.box((sx * 0.588, -0.3 + k * 0.32, 0.64), (0.03, 0.09, 0.3), C["den"], rot=(-20, 0, 0))
        for k in range(3):
            m.box((0, -0.3 + k * 0.3, 0.428), (0.7 - 0.0, 0.08, 0.03), C["den"])
        for k in (-1, 0, 1):                                                          # 3 vuot nga
            m.cone((k * 0.27, 0.98, 0.24), 0.1, (k * 0.3, 1.32, 0.06), C["nga"], n=4)
        for k in range(4):                                                            # long trang rang cua quanh co
            for (cx, cy) in ((-0.45 + k * 0.3, 0.6), (-0.45 + k * 0.3, -0.6), (0.6, -0.45 + k * 0.3), (-0.6, -0.45 + k * 0.3)):
                m.cone((cx, cy, 0.8), 0.16, (cx * 1.12, cy * 1.12, 1.06), C["voi"], n=4)
        m.box((0, 0, 0.8), (1.24, 1.24, 0.1), C["voi"])
    elif i == 5:    # rong: vay xanh ngoc noi hang, vien vang, mui vang 2 sung, 3 vay song mu
        shoe_base(m, C["ngoc"], C["ngocdam"], C["ngoc"], toe=C["ngoc"])
        m.box((0, 0.24, 0.13), (1.26, 1.72, 0.06), C["vang"])                           # vien vang o de
        m.box((0, 0, 0.82), (1.22, 1.22, 0.09), C["vang"])                              # vien vang o co
        for sx in (-1, 1):                                                            # vay noi tung hang
            for r in range(3):
                for k in range(4):
                    cc = C["ngocnhat"] if (r + k) % 2 == 0 else C["ngocdam"]
                    z = 0.24 + r * 0.19
                    m.box((sx * 0.585, -0.42 + k * 0.28 + (r % 2) * 0.1, z), (0.05, 0.2, 0.14), cc, rot=(0, sx * 14, 0))
        m.wedge(0.8, 1.06, 1.0, 0.84, 0.1, 0.37, 0.29, C["vang"], C["vangnhat"])          # mui boc vang
        for sx in (-1, 1):                                                            # hai sung cong ve sau
            m.tube([(sx * 0.4, 0.92, 0.3), (sx * 0.5, 0.82, 0.5), (sx * 0.56, 0.62, 0.66), (sx * 0.58, 0.38, 0.72)], [0.09, 0.075, 0.05, 0.012], 4, C["vangnhat"])
        for k in range(3):                                                            # 3 vay doc song mu
            y = 0.5 - k * 0.28
            m.extrude([(-0.03, y + 0.12, 0.42 - 0.0), (-0.03, y - 0.14, 0.42), (-0.03, y - 0.1, 0.62 - k * 0.02)], (0.06, 0, 0), C["vang"])
    else:           # phuong: do tham phu long vu vang, canh 3 long o got ngoai, mui mo vang, co vang co ngoc
        shoe_base(m, C["dotham"], C["vang"], C["vang"], toe=C["dotham"])
        for sx in (-1, 1):                                                            # long vu vang 2 hang
            for r in range(2):
                for k in range(4):
                    y = -0.4 + k * 0.27 + r * 0.1
                    z = 0.2 + r * 0.13
                    m.extrude([(sx * 0.57, y - 0.13, z + 0.07), (sx * 0.57, y + 0.05, z + 0.1), (sx * 0.57, y + 0.16, z), (sx * 0.57, y + 0.05, z - 0.07)],
                              (sx * 0.035, 0, 0), C["vang"] if r == 0 else C["cam"])
        m.cone((0, 1.0, 0.24), 0.2, (0, 1.42, 0.14), C["vang"], n=4, spin=math.pi / 4)     # mui hinh mo
        m.box((0, 0.86, 0.33), (0.6, 0.3, 0.05), C["vangnhat"], rot=(-18, 0, 0))
        for k, cc in enumerate((C["do"], C["cam"], C["vangnhat"])):                    # canh 3 long o got phia ngoai (+X)
            L = 0.95 - k * 0.14
            ang = math.radians(28 + k * 24)
            d = Vector((0.18, -math.cos(ang), math.sin(ang)))
            base = Vector((0.6, -0.42, 0.34 + k * 0.05))
            tip = base + d * L
            side = Vector((0, math.sin(ang), math.cos(ang))) * 0.13
            m.extrude([base - side, base + side, base + d * L * 0.6 + side * 1.2, tip, base + d * L * 0.6 - side * 1.2], (0.05, 0, 0), cc)
        m.ico((0, 0.6, 0.66), 0.11, C["xanh"], sub=1)                                    # vien ngoc
        m.box((0, 0, 0.84), (1.2, 1.2, 0.05), C["vangnhat"])
    return m
for i in range(7):
    m = shoe(i)
    make("Shoe_%d_R" % i, m, SHOE_NOTES[i] + " (phai), goc o tam day ban chan", group="shoe_%d" % i)
    make("Shoe_%d_L" % i, m.mirror_x(), SHOE_NOTES[i] + " (trai)", group="shoe_%d" % i)

# ================================================================ BONG (duong kinh 1.5, goc o tam; khong gan duoi vao mesh)
BR = 0.75
BALL_NOTES = ["Bong Da", "Bong May", "Bong Dong", "Bong Ngoc", "Bong Lua", "Bong Sam", "Bong Sao Bang"]
ICO12 = [Vector(v).normalized() for v in ((0, 1, 1.618), (0, -1, 1.618), (1, 1.618, 0), (-1, 1.618, 0), (1.618, 0, 1), (-1.618, 0, 1))]   # 6 truc dinh cua khoi 20 mat
def ball(i):
    m = Mesh()
    if i == 0:      # da nau khau tay 18 mui: 6 mat khoi lap phuong, moi mat 3 dai, huong dai xen ke; duong may lom sam
        m.ico((0, 0, 0), BR * 0.955, C["naudam"], sub=2)
        axes = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
                ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
        G = 6
        for fi, (n, u, w) in enumerate(axes):
            n, u, w = Vector(n), Vector(u), Vector(w)
            for s in range(3):
                shade = C["nau"] if (s + fi) % 2 == 0 else mix(C["nau"], C["dong"], 0.35)
                lo, hi = -1 + s * 2 / 3, -1 + (s + 1) * 2 / 3
                cs = (lo + hi) / 2
                def P(a, b):
                    a2 = cs + (a - cs) * 0.9; b2 = b * 0.955                             # co dai lai cho ho duong may
                    return tuple((n + u * a2 + w * b2).normalized() * BR)
                for k in range(G):
                    b0, b1 = -1 + k * 2 / G, -1 + (k + 1) * 2 / G
                    for j in range(2):
                        a0, a1 = lo + j * (hi - lo) / 2, lo + (j + 1) * (hi - lo) / 2
                        pts = [P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)]
                        if (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[3]) - Vector(pts[0])).dot(Vector(pts[0])) < 0:
                            pts.reverse()
                        m.quad(pts, shade)
        for k in range(7):                                                            # mot hang day khau mau kem
            a = -0.5 + k * 0.167
            d = Vector((a, 0.23, 1)).normalized()
            m.box(tuple(d * (BR + 0.004)), (0.035, 0.15, 0.03), C["kem"], rot=(math.degrees(-math.atan2(d.y, d.z)), math.degrees(math.atan2(d.x, d.z)), 0))
    elif i == 1:    # 6 dai may dan theo 6 vong tron lon, nhap nho tren duoi o cho giao nhau, loi sam ben trong
        m.ico((0, 0, 0), BR * 0.72, C["tredam"], sub=1)
        for bi, n in enumerate(ICO12):
            a = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = n.cross(a).normalized()
            S = 28
            pts, refs = [], []
            for k in range(S):
                th = k * math.tau / S
                d = a * math.cos(th) + b * math.sin(th)
                rr = BR * (0.94 + 0.045 * math.sin(th * 5 + bi * 1.3))                   # 10 cho giao nhau moi vong: len xuong xen ke
                pts.append(d * rr); refs.append(n)
            cc = C["tre"] if bi % 2 == 0 else mix(C["tre"], C["gai"], 0.3)
            m.tube(pts, 0.04, 4, cc, flat=2.6, closed=True, ref=lambda k, refs=refs: refs[k], spin=math.pi / 4)
    elif i == 2:    # dong duc: dai xich dao + 2 dai chi tuyen noi, dinh tan, num hoa van o hai cuc
        m.uv((0, 0, 0), BR * 0.97, lambda a, b: C["dong"] if (b in (2, 7)) is False else C["dongdam"], seg=16, rings=10)
        m.torus((0, 0, 0), BR * 0.985, 0.055, C["dongsang"], seg=20, sides=4, flat=1.5)
        for z in (-0.42, 0.42):
            m.torus((0, 0, z), math.sqrt(BR * BR - z * z) * 0.99, 0.045, C["dongsang"], seg=16, sides=4, flat=1.4)
        for k in range(10):
            th = k * math.tau / 10
            d = Vector((math.cos(th), math.sin(th), 0))
            m.cone(tuple(d * BR * 1.0), 0.05, tuple(d * (BR + 0.075)), C["vangnhat"], n=4)
        for s in (1, -1):
            m.cyl((0, 0, s * BR * 0.9), 0.24, s * 0.1, C["dongsang"], n=8, r1=0.16)
            m.cone((0, 0, s * (BR * 0.9 + 0.1)), 0.1, (0, 0, s * (BR + 0.14)), C["vangnhat"], n=6)
    elif i == 3:    # ngoc xanh mai giac, vong vang nghieng, loi sang ben trong
        cols = [C["ngoc"], C["ngocnhat"], C["ngocdam"], mix(C["ngoc"], C["voi"], 0.35)]
        m.ico((0, 0, 0), BR * 0.94, lambda n, k: cols[(k * 7 + int(n.z * 3)) % 4], sub=1)
        m.ico((0, 0, 0), BR * 0.45, C["luasang"], sub=1)
        m.torus((0, 0, 0), BR * 1.0, 0.06, C["vang"], seg=20, sides=4, normal=(0.35, 0.2, 1), flat=1.6)
    elif i == 4:    # vo than den chia mang noi, khe nut do cam sang (cau nen sang nam duoi)
        m.ico((0, 0, 0), BR * 0.9, lambda n, k: C["lua"] if k % 3 else C["luasang"], sub=2)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for k, f in enumerate(bm.faces):
            cen = f.calc_center_median()
            out = [(cen + (v.co - cen) * 0.8).normalized() * BR for v in f.verts]
            inn = [p.normalized() * BR * 0.9 for p in out]
            cc = C["than"] if k % 2 else C["thandam"]
            m.quad(out, cc)
            for a in range(3):
                b = (a + 1) % 3
                m.quad([out[b], out[a], inn[a], inn[b]], C["do"])
        bm.free()
    elif i == 5:    # cau may giong xanh den loi lom, 5 tia set vang trang gay khuc noi tren mat
        r5 = random.Random(5)
        bump = {}
        def disp(d):
            key = (round(d.x, 3), round(d.y, 3), round(d.z, 3))
            if key not in bump:
                bump[key] = 0.9 + 0.1 * (math.sin(d.x * 7 + 1) * math.sin(d.y * 6 + 2) * math.sin(d.z * 8) * 0.5 + 0.5) + r5.uniform(-0.015, 0.015)
            return bump[key]
        m.ico((0, 0, 0), BR, lambda n, k: C["giong"] if (k * 5) % 3 else C["giongdam"], sub=2, disp=disp)
        for b in range(5):
            th = b * math.tau / 5 + 0.4
            pts = []
            for k in range(6):
                ph = 0.5 + k * 0.42
                off = (0.22 if k % 2 else -0.22) * (1 if b % 2 else -1)
                d = Vector((math.sin(ph) * math.cos(th + off), math.sin(ph) * math.sin(th + off), math.cos(ph))).normalized()
                pts.append(d * (BR * 1.03))
            m.tube(pts, [0.05, 0.065, 0.055, 0.06, 0.045, 0.012], 3, C["set"] if b % 2 else C["voi"], ref=lambda k, pts=pts: pts[k])
    else:           # da thien thach giac canh xam tim, 6 ho lom long sang, tinh the xanh nho ra
        r6 = random.Random(6)
        bump = {}
        def disp(d):
            key = (round(d.x, 3), round(d.y, 3), round(d.z, 3))
            if key not in bump:
                bump[key] = r6.uniform(0.84, 0.99)
            return bump[key]
        m.ico((0, 0, 0), BR, lambda n, k: (C["thach"], C["thachdam"], mix(C["thach"], C["tim"], 0.3))[k % 3], sub=2, disp=disp)
        for d in ((0.2, 0.3, 1), (1, 0.1, 0.2), (-0.7, 0.6, 0.3), (0.3, -1, 0.1), (-0.4, -0.5, -0.8), (0.5, 0.7, -0.6)):
            d = Vector(d).normalized()
            m.torus(tuple(d * BR * 0.93), 0.17, 0.05, C["thachdam"], seg=8, sides=3, normal=tuple(d))
            m.cone(tuple(d * BR * 0.95), 0.15, tuple(d * BR * 0.8), C["tinhthe"], n=8)       # long ho sang (non lom vao trong)
            m.cyl(tuple(d * BR * 0.9), 0.15, 0.02, C["voi"], n=8, axis=tuple(d))
        for d, L in (((-1, -0.2, 0.5), 0.5), ((0.6, -0.5, 0.7), 0.42), ((0.1, 1, 0.5), 0.46), ((-0.3, 0.2, -1), 0.4), ((0.9, 0.5, -0.3), 0.36)):
            d = Vector(d).normalized()
            base, mid, tip = d * BR * 0.8, d * (BR + L * 0.45), d * (BR + L)
            m.cyl(tuple(base), 0.1, (mid - base).length, C["tinhthe"], n=5, axis=tuple(d), r1=0.13)
            m.cone(tuple(mid), 0.13, tuple(tip), C["xanhnhat"], n=5)
    return m
for i in range(7):
    make("Ball_%d" % i, ball(i), BALL_NOTES[i] + ", duong kinh 1.5, goc o tam", smooth=i in (0, 1, 2), group="ball_%d" % i)

# ================================================================ KHI (aura). Goc o mat dat duoi chan nhan vat (cao ~5.2). Khoi 3D co be day.
AURA_NOTES = ["", "Khi Gio", "Khi Lua", "Khi Sam", "Khi Ho", "Khi Rong", "Khi Than"]
def helix(z0, z1, r0, r1, turns, phase, n, sign=1):
    return [Vector((math.cos(phase + sign * t / n * turns * math.tau) * (r0 + (r1 - r0) * t / n), math.sin(phase + sign * t / n * turns * math.tau) * (r0 + (r1 - r0) * t / n),
                    z0 + (z1 - z0) * t / n)) for t in range(n + 1)]
# 1. Khi Gio: 4 dai gio xoan quanh chan va ong chan; 2 mesh quay nguoc chieu
for part, sign in (("A", 1), ("B", -1)):
    m = Mesh()
    for k in range(2):
        N = 22
        pts = helix(0.2, 2.2, 1.6, 1.1, 0.8, k * math.pi + (0 if sign == 1 else math.pi / 2), N, sign)
        rad = [0.02 + 0.16 * math.sin(math.pi * t / N) ** 0.7 for t in range(N + 1)]
        m.tube(pts, rad, 4, lambda s, q: C["voi"] if q in (0, 1) else C["xanhnhat"], flat=0.32, ref=lambda t, pts=pts: (pts[t].x, pts[t].y, 0), spin=math.pi / 4)
    make("Aura_1_" + part, m, "Khi Gio: 2 dai gio xoan (mesh %s quay %s)" % (part, "thuan" if sign == 1 else "nguoc"), group="aura_1")
# 2. Khi Lua: vong 9 luoi lua quanh than (5 lon, 4 nho) + vanh than hong duoi dat
def flame(m, ang, R, z0, h, w):
    d = Vector((math.cos(ang), math.sin(ang), 0)); t = Vector((-d.y, d.x, 0))
    base = d * R + Vector((0, 0, z0))
    pts = [base, base + Vector((0, 0, h * 0.35)) + d * 0.12 + t * 0.05, base + Vector((0, 0, h * 0.7)) - d * 0.04 - t * 0.1, base + Vector((0, 0, h)) + d * 0.1 + t * 0.12]
    cols = [C["vangnhat"], C["cam"], C["do"]]
    m.tube(pts, [w * 0.7, w, w * 0.62, 0.02], 5, lambda s, q: cols[min(s, 2)], flat=0.6, ref=lambda k: tuple(d))
mA, mB, mC = Mesh(), Mesh(), Mesh()
for k in range(9):
    ang = k * math.tau / 9
    if k % 2 == 0:
        flame(mA, ang, 1.5, 2.0, 1.9, 0.5)
    else:
        flame(mB, ang, 1.5, 2.1, 1.3, 0.38)
mC.torus((0, 0, 0.06), 1.5, 0.11, lambda s, q: C["do"] if s % 2 else C["lua"], seg=18, sides=4, flat=1.8)
for k in range(9):
    ang = k * math.tau / 9 + 0.2
    mC.cone((math.cos(ang) * 1.5, math.sin(ang) * 1.5, 0.08), 0.12, (math.cos(ang) * 1.55, math.sin(ang) * 1.55, 0.5), C["vangnhat"], n=4)
make("Aura_2_A", mA, "Khi Lua: 5 luoi lua lon", group="aura_2"); make("Aura_2_B", mB, "Khi Lua: 4 luoi lua nho", group="aura_2"); make("Aura_2_C", mC, "Khi Lua: vanh than hong duoi dat", group="aura_2")
# 3. Khi Sam: 6 tia dien gay khuc xanh tim loi trang chay quanh nguoi, chia A / B de bat tat luan phien + hat tia lua dien
r3 = random.Random(3)
for part in ("A", "B"):
    m = Mesh()
    for k in range(3):
        ang0 = (k * 2 + (0 if part == "A" else 1)) * math.tau / 6
        pts = []
        for s in range(8):
            a = ang0 + s * 0.3 + r3.uniform(-0.12, 0.12)
            rr = 1.45 + (0.28 if s % 2 else -0.2) + r3.uniform(-0.08, 0.08)
            pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, 0.5 + k * 0.5 + s * 0.52 + (0.2 if s % 2 else -0.15))))
        m.tube(pts, [0.03, 0.1, 0.08, 0.11, 0.08, 0.1, 0.07, 0.015], 3, C["tim"] if k % 2 == 0 else C["xanh"])
        m.tube(pts[1:-1], 0.045, 3, C["voi"], spin=math.pi / 3)
        m.ico(tuple(pts[-1] + Vector((0.1, 0.1, 0.2))), 0.09, C["voi"], sub=0)
        m.ico(tuple(pts[3] * 1.12), 0.07, C["xanhnhat"], sub=0)
    make("Aura_3_" + part, m, "Khi Sam: 3 tia dien + tia lua (nhom %s, bat tat luan phien)" % part, group="aura_3")
# 4. Khi Ho: dau ho khoi cach dieu sau lung tren vai + hai bo ba vet vuot cam vong quanh than
m = Mesh()
hy, hz = -1.6, 4.2
m.box((0, hy, hz), (2.5, 1.4, 2.1), C["cam"])                                            # so
m.box((0, hy + 0.85, hz - 0.45), (1.5, 0.5, 1.0), C["voi"])                               # mom trang
m.box((0, hy + 1.12, hz - 0.2), (0.5, 0.12, 0.3), C["den"])                               # mui
m.box((0, hy + 1.11, hz - 0.75), (1.0, 0.1, 0.22), C["dotham"])                           # mieng
for sx in (-1, 1):
    m.box((sx * 0.72, hy + 0.72, hz + 0.38), (0.62, 0.1, 0.36), C["vangnhat"], rot=(0, sx * -12, 0))  # mat vang
    m.box((sx * 0.72, hy + 0.78, hz + 0.38), (0.16, 0.06, 0.34), C["den"])                 # con nguoi
    m.box((sx * 0.72, hy + 0.74, hz + 0.66), (0.8, 0.14, 0.14), C["den"], rot=(0, sx * 16, 0))      # may
    m.hexa([(sx * 0.62 - 0.4, hy - 0.3, hz + 1.05), (sx * 0.62 + 0.4, hy - 0.3, hz + 1.05), (sx * 0.62 + 0.4, hy + 0.3, hz + 1.05), (sx * 0.62 - 0.4, hy + 0.3, hz + 1.05),
            (sx * 0.95 - 0.12, hy - 0.1, hz + 1.75), (sx * 0.95 + 0.12, hy - 0.1, hz + 1.75), (sx * 0.95 + 0.12, hy + 0.1, hz + 1.75), (sx * 0.95 - 0.12, hy + 0.1, hz + 1.75)], C["cam"], C["den"])   # tai
    m.box((sx * 0.7, hy + 0.22, hz + 1.25), (0.34, 0.08, 0.34), C["hong"])
    m.box((sx * 1.38, hy + 0.1, hz - 0.5), (0.5, 1.0, 0.7), C["voi"])                       # long ma
    for k in range(3):                                                                 # van den hai ben + tren tran
        m.box((sx * 1.262, hy + 0.1, hz + 0.75 - k * 0.5), (0.03, 1.0 - k * 0.12, 0.16), C["den"])
    m.cone((sx * 0.5, hy + 1.05, hz - 0.85), 0.14, (sx * 0.5, hy + 1.1, hz - 1.4), C["voi"], n=4)   # nanh
for k in (-1, 0, 1):
    m.box((k * 0.42, hy + 0.35, hz + 1.06), (0.16, 0.9 - abs(k) * 0.25, 0.04), C["den"])
    m.box((k * 0.42, hy + 0.705, hz + 0.86), (0.16, 0.03, 0.4 - abs(k) * 0.12), C["den"])
make("Aura_4_Head", m, "Khi Ho: dau ho khoi hien sau lung tren vai", group="aura_4")
m = Mesh()
for s, zc in ((1, 2.9), (-1, 1.7)):
    for k in range(3):
        N = 10
        pts = []
        for t in range(N + 1):
            a = (0.5 if s == 1 else 3.6) + s * t / N * 1.5
            pts.append(Vector((math.cos(a) * 1.75, math.sin(a) * 1.75, zc + (k - 1) * 0.36 + (t / N - 0.5) * 0.9 * s)))
        rad = [0.015 + 0.13 * math.sin(math.pi * t / N) ** 0.8 for t in range(N + 1)]
        m.tube(pts, rad, 4, lambda q, w: C["cam"] if w < 2 else C["vangnhat"], flat=0.45, ref=lambda t, pts=pts: (pts[t].x, pts[t].y, 0), spin=math.pi / 4)
make("Aura_4_Claws", m, "Khi Ho: hai bo ba vet vuot cam vong quanh than", group="aura_4")
# 5. Khi Rong: rong xanh ngoc quan 2.2 vong tu z 0.3 toi 5.6, than ong 6 canh thuon ve duoi, bung nhat, vay lung va sung vang, dau o tren cung
m = Mesh()
N = 46
pts = helix(0.3, 5.3, 1.75, 1.35, 2.2, 0.6, N)
rad = [0.07 + 0.3 * min(1.0, t / (N * 0.45)) * (1.0 if t < N - 4 else 0.9) for t in range(N + 1)]
def dragon_col(s, q):
    if q in (2, 3):
        return C["ngocnhat"]                                                           # bung nhat (mat huong vao trong / xuong)
    return C["ngoc"] if s % 2 == 0 else C["ngocdam"]
m.tube(pts, rad, 6, dragon_col, ref=lambda t: (pts[t].x, pts[t].y, 0))
for t in range(3, N - 2, 2):                                                          # vay lung vang doc than (phia ngoai)
    p = pts[t]; out = Vector((p.x, p.y, 0)).normalized(); tan = (pts[t + 1] - pts[t - 1]).normalized()
    b = p + out * rad[t] * 0.85
    m.extrude([b - tan * 0.16, b + tan * 0.12, b + out * (0.12 + rad[t] * 0.55) - tan * 0.1], tuple(out.cross(tan).normalized() * 0.05), C["vang"])
hp = pts[-1]; tan = (pts[-1] - pts[-3]).normalized(); out = Vector((hp.x, hp.y, 0)).normalized()
side = tan.cross(Vector((0, 0, 1))).normalized(); up = side.cross(tan).normalized()
def HB(c, s, col):                                                                    # hop theo he truc dau rong (tan = huong mom)
    R = Matrix((side, tan, up)).transposed()
    sub = Mesh(); sub.box((0, 0, 0), s, col)
    m.merge(sub, Matrix.Translation(hp + side * c[0] + tan * c[1] + up * c[2]) @ R.to_4x4())
HB((0, 0.3, 0.05), (0.8, 1.0, 0.66), C["ngoc"]); HB((0, 0.95, -0.06), (0.56, 0.6, 0.4), C["ngocdam"]); HB((0, 0.95, -0.3), (0.5, 0.56, 0.12), C["ngocnhat"])
for sx in (-1, 1):
    HB((sx * 0.3, 0.5, 0.36), (0.16, 0.2, 0.1), C["vangnhat"]); HB((sx * 0.2, 1.22, 0.14), (0.1, 0.1, 0.08), C["den"])
    b = hp + side * sx * 0.28 + tan * 0.05 + up * 0.36
    m.tube([b, b + up * 0.35 - tan * 0.2 + side * sx * 0.1, b + up * 0.62 - tan * 0.55 + side * sx * 0.16], [0.09, 0.065, 0.012], 4, C["vang"])   # sung
    w0 = hp + side * sx * 0.3 + tan * 1.2 - up * 0.05
    m.tube([w0, w0 + side * sx * 0.35 + tan * 0.3, w0 + side * sx * 0.5 - tan * 0.1 - up * 0.2], [0.035, 0.028, 0.008], 3, C["vangnhat"])        # rau
    HB((sx * 0.42, 0.3, -0.05), (0.06, 0.5, 0.36), C["vang"])
make("Aura_5", m, "Khi Rong: rong quan 2.2 vong quanh nguoi, dau o tren cung", group="aura_5")
# 6. Khi Than: vang hao quang sau dau + vong sen 12 canh duoi chan + 6 tinh the vang quanh hong
m = Mesh()
hc = Vector((0, -0.75, 4.9))
m.torus(tuple(hc), 1.0, 0.09, C["vang"], seg=24, sides=4, normal=(0, 1, 0), flat=1.3)
m.torus(tuple(hc), 0.72, 0.045, C["vangnhat"], seg=20, sides=4, normal=(0, 1, 0))
for k in range(16):
    a = k * math.tau / 16
    d = Vector((math.cos(a), 0, math.sin(a)))
    L = 0.85 if k % 2 == 0 else 0.45
    m.cone(tuple(hc + d * 1.08), 0.11 if k % 2 == 0 else 0.08, tuple(hc + d * (1.08 + L)), C["vangnhat"] if k % 2 == 0 else C["vang"], n=4)
make("Aura_6_Halo", m, "Khi Than: vang hao quang sau dau (vong + 16 tia)", group="aura_6")
m = Mesh()
m.cyl((0, 0, 0.02), 1.15, 0.06, C["vang"], n=12, top=C["vangnhat"])
for k in range(12):
    a = k * math.tau / 12
    d = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-d.y, d.x, 0))
    p0, p1, p2 = d * 1.0, d * 1.6, d * 2.0
    cc = C["hong"] if k % 2 == 0 else C["voi"]
    m.hexa([tuple(p0 - t * 0.2 + Vector((0, 0, 0.02))), tuple(p0 + t * 0.2 + Vector((0, 0, 0.02))), tuple(p1 + t * 0.36 + Vector((0, 0, 0.1))), tuple(p1 - t * 0.36 + Vector((0, 0, 0.1))),
            tuple(p0 - t * 0.2 + Vector((0, 0, 0.14))), tuple(p0 + t * 0.2 + Vector((0, 0, 0.14))), tuple(p1 + t * 0.36 + Vector((0, 0, 0.3))), tuple(p1 - t * 0.36 + Vector((0, 0, 0.3)))], cc)
    m.extrude([tuple(p1 - t * 0.36 + Vector((0, 0, 0.1))), tuple(p1 + t * 0.36 + Vector((0, 0, 0.1))), tuple(p2 + Vector((0, 0, 0.46)))], (0, 0, 0.2), cc, C["vangnhat"])
make("Aura_6_Lotus", m, "Khi Than: vong sen 12 canh duoi chan (ban kinh 2)", group="aura_6")
m = Mesh()
for k in range(6):
    a = k * math.tau / 6
    c = Vector((math.cos(a) * 1.75, math.sin(a) * 1.75, 2.3 + (0.25 if k % 2 else -0.15)))
    m.cone(tuple(c), 0.2, tuple(c + Vector((0, 0, 0.5))), C["vangnhat"], n=5)
    m.cone(tuple(c), 0.2, tuple(c - Vector((0, 0, 0.36))), C["vang"], n=5)
make("Aura_6_Crystals", m, "Khi Than: 6 tinh the vang bay quanh hong", group="aura_6")

# ================================================================ DAO CU
m = Mesh()       # mui ten 3D map chi xuong, vang vien sam, cao ~2.4, goc o MUI nhon (duoi cung)
def arrow_poly(k, y):
    return [(0, y, 0.0 - (k - 1) * 0.12), (-0.95 * k, y, 1.05), (-0.42 * k, y, 1.05 + (k - 1) * 0.1), (-0.42 * k, y, 2.3 + (k - 1) * 0.1), (0.42 * k, y, 2.3 + (k - 1) * 0.1), (0.42 * k, y, 1.05 + (k - 1) * 0.1), (0.95 * k, y, 1.05)]
def fan(mm, poly, d, col):       # da giac lom: tach than + dau
    head = [poly[0], poly[1], poly[6]]; shaft = [poly[2], poly[3], poly[4], poly[5]]
    mm.extrude(list(reversed(head)), d, col); mm.extrude(list(reversed(shaft)), d, col)
fan(m, arrow_poly(1.0, -0.3), (0, 0.6, 0), C["vang"])
fan(m, arrow_poly(1.16, -0.17), (0, 0.34, 0), C["naudam"])
fan(m, arrow_poly(0.7, -0.34), (0, 0.68, 0), C["vangnhat"])
make("Arrow_Guide", m, "mui ten chi xuong, cao ~2.4, goc o mui nhon", group="arrow_guide")
m = Mesh()       # chu V day dat tren dat, mui chi ve +Y
for (k, z0, h, cc) in ((1.0, 0.0, 0.16, C["naudam"]), (0.84, 0.16, 0.06, C["vang"])):
    pts = [(0, 0.9 * k, z0), (-1.1 * k, -0.35 * k, z0), (-1.1 * k, -0.9 * k, z0), (0, 0.25 * k - 0.1 * (1 - k), z0), (1.1 * k, -0.9 * k, z0), (1.1 * k, -0.35 * k, z0)]
    m.extrude([pts[0], pts[1], pts[2], pts[3]], (0, 0, h), cc); m.extrude([pts[0], pts[3], pts[4], pts[5]], (0, 0, h), cc)
make("Arrow_Chevron", m, "chu V day dat tren dat de rai thanh duong, mui chi ve +Y", group="arrow_chevron")
m = Mesh()       # be trung bay tron: de, tru, mat, vien vang
m.cyl((0, 0, 0), 0.9, 0.16, C["godam"], n=12, r1=0.82); m.cyl((0, 0, 0.16), 0.5, 0.7, C["go"], n=10, r1=0.42)
m.cyl((0, 0, 0.86), 0.62, 0.1, C["vang"], n=12, r1=0.9); m.cyl((0, 0, 0.96), 0.9, 0.14, C["dotham"], n=12, top=C["do"])
m.torus((0, 0, 1.06), 0.9, 0.05, C["vangnhat"], seg=12, sides=4)
make("Shop_Pedestal", m, "be trung bay tron cao ~1.1, ban kinh ~0.9, goc o tam day", group="shop_pedestal")
m = Mesh()       # ke go 3 tang ~6 x 1.2 x 4
for sx in (-1, 1):
    m.box((sx * 2.92, 0, 2.0), (0.16, 1.2, 4.0), C["godam"])
m.box((0, 0.56, 2.0), (5.7, 0.08, 4.0), C["go"])
for z in (0.1, 1.4, 2.7, 3.94):
    m.box((0, 0, z), (5.84, 1.2, 0.14), C["go"] if z < 3.9 else C["godam"], top=C["kem"] if z < 3.9 else None)
m.box((0, 0, 4.06), (6.2, 1.36, 0.12), C["do"]); m.box((0, -0.62, 4.06), (6.24, 0.1, 0.16), C["vang"])
make("Shop_Shelf", m, "ke go 3 tang 6 x 1.2 x 4, goc o tam day, mat truoc huong -Y", group="shop_shelf")
m = Mesh()       # bang gia treo nho (mat -Y de gan SurfaceGui)
m.box((0, 0, 0), (1.6, 0.1, 0.8), C["kem"]); m.box((0, 0.02, 0), (1.76, 0.08, 0.96), C["godam"])
for sx in (-1, 1):
    m.box((sx * 0.55, 0, 0.72), (0.05, 0.05, 0.5), C["gai"])
m.box((0, 0, 0.98), (1.3, 0.08, 0.08), C["gai"])
make("Shop_Tag", m, "bang gia treo 1.6 x 0.8, goc o tam bang, mat chu huong -Y", group="shop_tag")

# ================================================================ HLV tach 3 phan (giu dang cu trong build_map_v1.py: nguoi khoi khoanh tay, mat quay ve -Y)
skin, pants, shirt = C["da_ng"], C["xanhden"], C["trang"]
m = Mesh()
m.box((-0.5, 0, 1.0), (0.9, 0.9, 2.0), pants); m.box((0.5, 0, 1.0), (0.9, 0.9, 2.0), pants)
for sx in (-0.5, 0.5):
    m.box((sx, -0.15, 0.16), (0.94, 1.25, 0.32), C["muc"])
make("HLV_Chan", m, "HLV: hai chan + giay, goc o mat dat", group="hlv")
m = Mesh()
m.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt)
for sx in (-1, 1):
    m.box((sx * 0.7, -0.9, 3.4), (0.8, 1.6, 0.8), shirt)
m.box((0, -0.55, 3.6), (0.5, 0.2, 0.5), C["vang"]); m.box((0, 0, 2.15), (2.1, 1.1, 0.35), C["muc"])
make("HLV_Than", m, "HLV: than + tay khoanh + coi + dai den, goc o mat dat", group="hlv")
m = Mesh()       # dau: goc o CO (z = 0 la day dau) de quay quanh co
m.box((0, 0, 0.6), (1.2, 1.2, 1.2), skin); m.box((0, 0, 1.1), (1.26, 1.26, 0.3), C["godam"])
m.box((0, 0, 1.35), (1.5, 1.5, 0.35), C["do"]); m.box((0, -0.7, 1.25), (1.2, 0.5, 0.15), C["do"])
for sx in (-1, 1):
    m.box((sx * 0.28, -0.61, 0.66), (0.16, 0.04, 0.2), C["muc"])
make("HLV_Dau", m, "HLV: dau + toc + mu luoi trai, goc o co (dat tai z = 4.0 tren than)", group="hlv")

# ================================================================ ban trung bay + anh tong the + icon
sc = bpy.context.scene
table = bpy.data.collections.new("BAN_TRUNG_BAY"); sc.collection.children.link(table)
SHOW = {}
def show(name, loc, rot=180.0):       # xoay 180 do de mat truoc (mui giay, mat nhan vat) quay ve camera
    ob = ITEMS[name]["obj"]
    table.objects.link(ob)
    ob.location = loc; ob.rotation_euler = (0, 0, math.radians(rot))
    SHOW.setdefault(ITEMS[name]["group"], []).append(ob)
def mannequin(loc, key):
    mm = Mesh()
    g = hexc("B8BFD0")
    mm.box((-0.5, 0, 1.15), (0.9, 0.9, 1.7), g); mm.box((0.5, 0, 1.15), (0.9, 0.9, 1.7), g); mm.box((0, 0, 3.0), (2.0, 1.0, 2.0), g)
    mm.box((0, 0, 4.6), (1.2, 1.2, 1.2), g)
    for sx in (-1.5, 1.5):
        mm.box((sx, 0, 3.0), (0.9, 0.9, 2.0), g)
    for sx in (-0.5, 0.5):
        mm.box((sx, 0, 0.15), (1.0, 1.0, 0.3), g)
    me = bpy.data.meshes.new("Mannequin"); me.from_pydata(mm.v, [], mm.f)
    col = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    i = 0
    for poly, c in zip(me.polygons, mm.c):
        for _ in poly.loop_indices:
            col.data[i].color = c; i += 1
    me.materials.append(MAT)
    ob = bpy.data.objects.new("Mannequin_" + key, me); ob.location = loc
    table.objects.link(ob)
    SHOW.setdefault(key + "_dummy", []).append(ob)
    return ob
for i in range(7):
    show("Shoe_%d_R" % i, (i * 3.0 + 0.7, 0, 0)); show("Shoe_%d_L" % i, (i * 3.0 - 0.7, 0, 0))
    show("Ball_%d" % i, (i * 3.0, 4.0, 0.75))
for i in range(1, 7):
    x = (i - 1) * 7.0 - 8.0
    for name, info in ITEMS.items():
        if info["group"] == "aura_%d" % i:
            show(name, (x, 13.0, 0))
    mannequin((x, 13.0, 0), "aura_%d" % i)
show("Arrow_Guide", (22.5, 0, 0)); show("Arrow_Chevron", (22.5, 4.0, 0)); show("Shop_Pedestal", (26.0, 0, 0)); show("Shop_Tag", (26.0, 4.0, 1.5)); show("Shop_Shelf", (30.0, 8.0, 0), 0)
show("HLV_Chan", (36.0, 13.0, 0)); show("HLV_Than", (36.0, 13.0, 0)); show("HLV_Dau", (36.0, 13.0, 4.0))
gm = Mesh(); gm.box((14, 7, -0.05), (60, 34, 0.1), hexc("B9B4A8"))
gme = bpy.data.meshes.new("San"); gme.from_pydata(gm.v, [], gm.f)
gcol = gme.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
for d in gcol.data:
    d.color = hexc("B9B4A8")
gme.materials.append(MAT)
ground = bpy.data.objects.new("San", gme); table.objects.link(ground)

world = bpy.data.worlds.new("Troi"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = hexc("BFD8F0"); world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sc.world = world
sun_d = bpy.data.lights.new("Sun", 'SUN'); sun_d.energy = 3.6
sun = bpy.data.objects.new("Sun", sun_d); sun.rotation_euler = (math.radians(50), 0, math.radians(-28)); sc.collection.objects.link(sun)
cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 35; cam_d.clip_end = 500
cam = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(cam)
tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.view_settings.view_transform = "Standard"
except Exception:
    pass
cam.location = (15, -24, 20); tgt.location = (15, 6.0, 1.5)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.filepath = OUT_IMG
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
ICONS = ["shoe_%d" % i for i in range(7)] + ["ball_%d" % i for i in range(7)] + ["aura_%d" % i for i in range(1, 7)]
if os.environ.get("KK_RENDER", "1") == "1":
    bpy.ops.render.render(write_still=True)
    # icon tung mon: nen trong suot, camera truc giao, chi hien mon do (Khi hien kem nguoi mau xam)
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 256
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    cam_d.type = 'ORTHO'
    every = [o for o in table.objects]
    for key in ICONS:
        objs = SHOW[key] + SHOW.get(key + "_dummy", [])
        if key.startswith("shoe"):
            objs = [o for o in objs if o.name.endswith("_R")]
        for o in every:
            o.hide_render = o not in objs
        lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
        for o in objs:
            for corner in o.bound_box:
                w = o.matrix_world @ Vector(corner) if o.matrix_world.translation.length > 0 or True else Vector(corner)
                w = Matrix.Translation(o.location) @ Euler(o.rotation_euler).to_matrix().to_4x4() @ Vector(corner)
                lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z))); hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
        cen = (lo + hi) / 2
        d = Vector((0.75, -1.0, 0.55)).normalized() if not key.startswith("aura") else Vector((0.45, -1.0, 0.3)).normalized()
        tgt.location = cen; cam.location = cen + d * 40
        cam_d.ortho_scale = max((hi - lo).length * 0.86, 0.5)
        sc.render.filepath = os.path.join(ICON_DIR, key + ".png")
        bpy.ops.render.render(write_still=True)
    for o in every:
        o.hide_render = False
    # ghep sheet 1024 x 1024: luoi 5 cot x 4 hang, moi o 204 x 204 (thu tu ICONS, tu trai qua phai, tren xuong duoi)
    import numpy as np
    CELL = 204
    sheet = np.zeros((1024, 1024, 4), dtype=np.float32)
    idx = (np.arange(CELL) * 256 / CELL).astype(int)
    for n, key in enumerate(ICONS):
        img = bpy.data.images.load(os.path.join(ICON_DIR, key + ".png"))
        px = np.array(img.pixels[:], dtype=np.float32).reshape(256, 256, 4)       # hang 0 = duoi cung
        small = px[idx][:, idx]
        col, row = n % 5, n // 5
        y0 = 1024 - (row + 1) * CELL
        sheet[y0:y0 + CELL, col * CELL:(col + 1) * CELL] = small
        bpy.data.images.remove(img)
    out = bpy.data.images.new("ItemsSheet", 1024, 1024, alpha=True)
    out.pixels = sheet.ravel().tolist()
    out.filepath_raw = os.path.join(ICON_DIR, "items_sheet.png"); out.file_format = 'PNG'; out.save()

# ================================================================ xuat FBX (moi mon mot mesh, xep cach nhau 40 stud) + JSON
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    keep = {}
    for i, (name, info) in enumerate(ITEMS.items()):
        ob = info["obj"]
        keep[name] = (tuple(ob.location), tuple(ob.rotation_euler))
        ob.location = ((i % 8) * 40, (i // 8) * 40, 0); ob.rotation_euler = (0, 0, 0)
        ob.select_set(True)
        info["export_at"] = list(ob.location)
    bpy.context.view_layer.objects.active = next(iter(ITEMS.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='OFF')
    for name, (loc, rot) in keep.items():
        ITEMS[name]["obj"].location = loc; ITEMS[name]["obj"].rotation_euler = rot
report = {"items": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in ITEMS.items()}, "icons": ICONS, "icon_cell": 204, "icon_cols": 5,
          "tris_total": sum(i["tris"] for i in ITEMS.values())}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("KK_ITEMS", len(ITEMS), "mesh", report["tris_total"], "tris")
for n, i in ITEMS.items():
    print("  %-18s %5d tris  size %s" % (n, i["tris"], i["size"]))
