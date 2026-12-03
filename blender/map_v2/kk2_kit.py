# Kungfu Kick Evolution - map lang vo ban 2, bo dung hinh (kit) bang bmesh.
# Don vi: 1 don vi Blender = 1 stud. Z la truc dung. Mat truoc cua cong trinh huong ve -Y.
# Moi mon tach thanh nhieu mesh theo nhom vat lieu de gan Material cua Roblox:
#   roof = mai ngoi, plaster = tuong vua, wood = go, stone = da, fabric = vai,
#   gold = kim loai vang, paper = giay den, leaf = tan la, bark = than cay
# Mau nam trong vertex colour "Col" (goc mat), to bong nhe theo huong mat va do cao.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

MATS = ("roof", "plaster", "wood", "stone", "fabric", "gold", "paper", "leaf", "bark")

C = dict(
    roof=(58, 86, 92), roof_ridge=(40, 58, 64), roof_red=(142, 52, 40),
    plaster=(236, 226, 204), plaster_d=(214, 200, 172),
    lacquer=(158, 38, 30), lacquer_d=(118, 28, 24), wood=(124, 84, 52), wood_d=(84, 56, 36),
    wood_l=(170, 128, 84), beam_g=(42, 110, 96), beam_b=(40, 76, 128),
    stone=(168, 164, 154), stone_d=(128, 126, 120), stone_l=(196, 192, 182),
    gold=(232, 184, 72), red_cloth=(196, 40, 36), cream=(246, 236, 208), black=(34, 30, 30),
    paper=(255, 226, 150), paper_red=(226, 58, 44),
    leaf=(74, 138, 66), leaf_d=(52, 108, 58), leaf_l=(118, 168, 72), blossom=(238, 150, 170),
    bark=(96, 70, 50), bamboo=(120, 160, 72), bamboo_d=(92, 132, 60),
)


class Kit:
    def __init__(self, name, seed=1):
        self.name = name
        self.bms = {}
        self.rng = random.Random(seed)
        self.M = Matrix.Identity(4)
        self.ao_base = 0.0

    # ---- low level -------------------------------------------------
    def bm(self, mat):
        if mat not in self.bms:
            b = bmesh.new()
            b.loops.layers.color.new("Col")
            self.bms[mat] = b
        return self.bms[mat]

    def _paint(self, b, faces, col, jitter=0.04):
        lay = b.loops.layers.color["Col"]
        for f in faces:
            f.normal_update()
            nz = f.normal.z
            j = 1.0 + self.rng.uniform(-jitter, jitter)
            for l in f.loops:
                h = l.vert.co.z - self.ao_base
                ao = 0.80 + 0.20 * max(0.0, min(1.0, h / 3.0))
                s = (0.80 + 0.20 * max(nz, -0.4)) * ao * j
                l[lay] = (min(1, col[0] / 255 * s), min(1, col[1] / 255 * s), min(1, col[2] / 255 * s), 1.0)

    def faces_from(self, mat, col, verts, quads, jitter=0.04):
        b = self.bm(mat)
        vs = [b.verts.new(self.M @ Vector(v)) for v in verts]
        fs = []
        for q in quads:
            try:
                fs.append(b.faces.new([vs[i] for i in q]))
            except ValueError:
                pass
        self._paint(b, fs, col, jitter)
        return fs

    # ---- primitives ------------------------------------------------
    def box(self, mat, col, c, s, rz=0.0, top=1.0):
        """Hop tam c, kich thuoc s; top < 1 thi mat tren thu nho lai (dang chop cut)."""
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        cr, sr = math.cos(rz), math.sin(rz)
        v = []
        for z, k in ((-hz, 1.0), (hz, top)):
            for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
                x, y = x * k, y * k
                v.append((c[0] + x * cr - y * sr, c[1] + x * sr + y * cr, c[2] + z))
        q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.faces_from(mat, col, v, q)

    def seg(self, mat, col, p0, p1, w, h, w1=None, h1=None):
        """Thanh hop noi p0 toi p1, rong w, cao h (thu nho toi w1, h1 o dau p1)."""
        p0, p1 = Vector(p0), Vector(p1)
        d = (p1 - p0)
        if d.length < 1e-6:
            return
        d.normalize()
        up = Vector((0, 0, 1))
        side = d.cross(up)
        if side.length < 1e-4:
            side = Vector((1, 0, 0))
        side.normalize()
        upv = side.cross(d).normalized()
        w1 = w if w1 is None else w1
        h1 = h if h1 is None else h1
        v = []
        for p, ww, hh in ((p0, w, h), (p1, w1, h1)):
            for a, bb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v.append(tuple(p + side * (a * ww / 2) + upv * (bb * hh / 2)))
        q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.faces_from(mat, col, v, q)

    def cyl(self, mat, col, c, r0, r1, h, n=8, caps=True, rot=0.0):
        """Tru dung, day o c (tam day), ban kinh day r0, dinh r1."""
        v = []
        for z, r in ((0, r0), (h, r1)):
            for i in range(n):
                a = rot + 2 * math.pi * i / n
                v.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + z))
        q = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if caps:
            q.append(tuple(range(n, 2 * n)))
            q.append(tuple(reversed(range(n))))
        return self.faces_from(mat, col, v, q)

    def lathe(self, mat, col, c, prof, n=8):
        """Xoay bien dang [(r, z), ...] quanh truc dung tai c."""
        v = []
        for r, z in prof:
            for i in range(n):
                a = 2 * math.pi * i / n
                v.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + z))
        q = []
        for k in range(len(prof) - 1):
            for i in range(n):
                q.append((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i))
        q.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
        q.append(tuple(reversed(range(n))))
        return self.faces_from(mat, col, v, q)

    def blob(self, mat, col, c, r, sub=2, squash=(1, 1, 1), noise=0.18, col2=None):
        """Khoi tron meo (tan la, da)."""
        b = self.bm(mat)
        res = bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1.0)
        vs = res["verts"]
        ph = [self.rng.uniform(0, 6.28) for _ in range(6)]
        for v in vs:
            p = v.co.copy()
            k = 1 + noise * (math.sin(p.x * 3.1 + ph[0]) * math.sin(p.y * 2.7 + ph[1]) + 0.6 * math.sin(p.z * 4.3 + ph[2] + p.x * 2))
            p = p * k
            v.co = self.M @ Vector((c[0] + p.x * r * squash[0], c[1] + p.y * r * squash[1], c[2] + p.z * r * squash[2]))
        fs = set()
        for v in vs:
            fs.update(v.link_faces)
        fs = list(fs)
        if col2:
            lo = [f for f in fs if f.calc_center_median().z < (self.M @ Vector(c)).z]
            hi = [f for f in fs if f not in set(lo)]
            self._paint(b, hi, col, 0.07)
            self._paint(b, lo, col2, 0.07)
        else:
            self._paint(b, fs, col, 0.07)

    # ---- kien truc -------------------------------------------------
    def roof_h(self, x, y, a, b, H, lift, p=1.35):
        d = max(0.0, min(a - abs(x), b - abs(y)))
        t = max(0.0, abs(x) / a + abs(y) / b - 1.0)
        return H * (d / b) ** p + lift * t * t

    def roof(self, c, a, b, H, lift=2.2, step=1.5, col=None, ridge_col=None, amp=0.5, thick=0.7, finial=True):
        """Mai ngoi 4 mai, vong xuong va hat goc. c = tam o cao do mep mai; a, b = nua chieu dai, nua chieu rong."""
        col = col or C["roof"]
        ridge_col = ridge_col or C["roof_ridge"]
        nx = max(4, int(round(2 * a / step / 2)) * 2)
        ny = max(4, int(round(2 * b / step / 2)) * 2)
        v, idx = [], {}
        for j in range(ny + 1):
            for i in range(nx + 1):
                x = -a + 2 * a * i / nx
                y = -b + 2 * b * j / ny
                z = self.roof_h(x, y, a, b, H, lift)
                front = (b - abs(y)) < (a - abs(x))
                d = min(a - abs(x), b - abs(y))
                if d > 0.01 and ((i % 2 == 1) if front else (j % 2 == 1)):
                    z += amp
                idx[(i, j)] = len(v)
                v.append((c[0] + x, c[1] + y, c[2] + z))
        q = []
        for j in range(ny):
            for i in range(nx):
                q.append((idx[(i, j)], idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
        self.faces_from("roof", col, v, q, jitter=0.06)
        # diem mep mai (vong quanh) de lam dien mai va mat duoi
        ring = [(i, 0) for i in range(nx + 1)] + [(nx, j) for j in range(1, ny + 1)] + \
               [(i, ny) for i in range(nx - 1, -1, -1)] + [(0, j) for j in range(ny - 1, 0, -1)]
        top = [v[idx[k]] for k in ring]
        low = [(p[0], p[1], p[2] - thick) for p in top]
        n = len(ring)
        vv = top + low + [(c[0], c[1], c[2] - thick)]
        qq = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        self.faces_from("wood", C["lacquer_d"], vv, qq)
        self.faces_from("wood", C["wood_d"], vv, [(n + (i + 1) % n, n + i, 2 * n) for i in range(n)])
        # bo noc va 4 bo chay
        r = a - b
        zt = c[2] + H
        hl = max(0.8, min(2.4, 0.16 * b))
        self.seg("roof", ridge_col, (c[0] - r - 0.4, c[1], zt + 0.35), (c[0] + r + 0.4, c[1], zt + 0.35), 1.1, 1.3)
        self.box("gold", C["gold"], (c[0], c[1], zt + 1.5), (1.2, 1.2, 1.0), top=0.4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts = []
                for k in range(9):
                    t = k / 8
                    x = sx * (r + (a - r) * t)
                    y = sy * (b * t)
                    pts.append((c[0] + x, c[1] + y, c[2] + self.roof_h(x, y, a, b, H, lift) + 0.45))
                for k in range(8):
                    self.seg("roof", ridge_col, pts[k], pts[k + 1], 0.8, 0.9)
                if finial:
                    self.horn(pts[-1], (sx * a / math.hypot(a, b), sy * b / math.hypot(a, b)), hl, C["roof_ridge"])
            if finial:
                self.horn((c[0] + sx * (r + 0.4), c[1], zt + 0.6), (sx, 0), hl * 1.1, C["gold"], mat="gold")

    def horn(self, p, dxy, L, col, mat="roof"):
        """Dau dao cong len."""
        pts = [Vector(p)]
        ang = 0.25
        for k in range(4):
            ang += 0.38
            st = L / 4
            pts.append(pts[-1] + Vector((dxy[0] * math.cos(ang) * st, dxy[1] * math.cos(ang) * st, math.sin(ang) * st)))
        for k in range(4):
            w0 = 0.3 * L * (1 - k / 4.6)
            w1 = 0.3 * L * (1 - (k + 1) / 4.6)
            self.seg(mat, col, pts[k], pts[k + 1], w0, w0, w1, w1)

    def column(self, x, y, z, h, r=0.7, col=None, n=10):
        col = col or C["lacquer"]
        self.lathe("stone", C["stone_l"], (x, y, z), [(r * 1.7, 0), (r * 1.7, 0.35), (r * 1.35, 0.6), (r * 1.15, 0.9)], n)
        self.cyl("wood", col, (x, y, z + 0.9), r, r * 0.92, h - 0.9 - 1.3, n, caps=False)
        self.cyl("gold", C["gold"], (x, y, z + h - 1.75), r * 1.02, r * 1.02, 0.25, n, caps=False)
        # dau cong (dougong) don gian: 2 tang thanh go bat cheo
        self.box("wood", C["beam_g"], (x, y, z + h - 1.05), (r * 2.6, r * 2.6, 0.5))
        self.box("wood", C["lacquer_d"], (x, y, z + h - 0.55), (r * 4.4, r * 1.3, 0.5))
        self.box("wood", C["lacquer_d"], (x, y, z + h - 0.55), (r * 1.3, r * 4.4, 0.5))
        self.box("wood", C["beam_b"], (x, y, z + h - 0.12), (r * 3.4, r * 3.4, 0.3))

    def lattice(self, c, w, h, axis="x", nx=4, nz=3, depth=0.25, face=-1):
        """O cua so go co song; axis = huong chay cua mat cua so; face = phia nhin (-1 la -Y hoac -X)."""
        def bx(u, z, su, sz, mat, col, dd=depth, off=0.0):
            if axis == "x":
                self.box(mat, col, (c[0] + u, c[1] + face * off, c[2] + z), (su, dd, sz))
            else:
                self.box(mat, col, (c[0] + face * off, c[1] + u, c[2] + z), (dd, su, sz))
        bx(0, 0, w, h, "paper", C["cream"], 0.08)
        f = 0.35
        bx(0, h / 2 - f / 2, w, f, "wood", C["wood_d"], depth, 0.05)
        bx(0, -h / 2 + f / 2, w, f, "wood", C["wood_d"], depth, 0.05)
        bx(-w / 2 + f / 2, 0, f, h, "wood", C["wood_d"], depth, 0.05)
        bx(w / 2 - f / 2, 0, f, h, "wood", C["wood_d"], depth, 0.05)
        for i in range(1, nx):
            bx(-w / 2 + w * i / nx, 0, 0.14, h - 2 * f, "wood", C["wood"], depth * 0.6, 0.05)
        for k in range(1, nz):
            bx(0, -h / 2 + h * k / nz, w - 2 * f, 0.14, "wood", C["wood"], depth * 0.6, 0.05)

    def lantern(self, c, r=0.7, h=1.4, col=None):
        """Den long treo: c la diem treo phia tren."""
        col = col or C["paper_red"]
        z = c[2]
        self.cyl("wood", C["black"], (c[0], c[1], z - 0.5), 0.04, 0.04, 0.5, 4, caps=False)
        self.cyl("gold", C["gold"], (c[0], c[1], z - 0.7), r * 0.5, r * 0.5, 0.2, 8)
        self.lathe("paper", col, (c[0], c[1], z - 0.7 - h), [(r * 0.5, 0), (r * 0.9, h * 0.2), (r, h * 0.5), (r * 0.9, h * 0.8), (r * 0.5, h)], 8)
        self.cyl("gold", C["gold"], (c[0], c[1], z - 0.9 - h), r * 0.5, r * 0.5, 0.2, 8)
        self.cyl("fabric", C["gold"], (c[0], c[1], z - 1.6 - h), 0.05, 0.14, 0.7, 4)

    def banner(self, x, y, z, h=14, w=3.2, col=None, edge=None, sway=0.5):
        """Cot co doc: cot go + la co vai luon nhe."""
        col = col or C["red_cloth"]
        edge = edge or C["gold"]
        self.lathe("stone", C["stone"], (x, y, z), [(0.9, 0), (0.9, 0.5), (0.5, 0.9)], 8)
        self.cyl("wood", C["wood_d"], (x, y, z + 0.9), 0.22, 0.16, h - 0.9, 6)
        self.lathe("gold", C["gold"], (x, y, z + h), [(0.16, 0), (0.34, 0.3), (0.05, 0.9)], 6)
        self.seg("wood", C["wood_d"], (x, y, z + h - 0.8), (x + w + 0.5, y, z + h - 0.8), 0.14, 0.14)
        n = 7
        top = z + h - 0.9
        L = h * 0.62
        v = []
        for k in range(n + 1):
            t = k / n
            off = sway * math.sin(t * 3.4) * t
            for u in (0.35, w + 0.35):
                v.append((x + u, y + off + 0.1 * (u - 0.35) * t, top - L * t))
        q = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)]
        q += [tuple(reversed(f)) for f in q]
        fs = self.faces_from("fabric", col, v, q, jitter=0.03)
        # vien vang duoi
        k = n
        self.seg("fabric", edge, v[2 * k], v[2 * k + 1], 0.12, 0.5)

    def steps(self, c, w, n, rise=0.5, run=1.0, dirv=(0, -1)):
        """Bac thang da: c = diem giua mep nen (cao do mat nen); n bac di xuong theo dirv, nen cao rise*(n+1)."""
        ground = c[2] - rise * (n + 1)
        for k in range(n):
            top = c[2] - rise * (k + 1)
            d = run * (k + 0.5)
            col = C["stone_l"] if k % 2 == 0 else C["stone"]
            ctr = (c[0] + dirv[0] * d, c[1] + dirv[1] * d, (top + ground) / 2)
            size = (w, run, top - ground) if dirv[0] == 0 else (run, w, top - ground)
            self.box("stone", col, ctr, size)

    # ---- xuat thanh object ------------------------------------------
    def finish(self, location=(0, 0, 0), collection=None):
        objs = []
        for mat, b in self.bms.items():
            if not b.faces:
                b.free()
                continue
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0005)
            me = bpy.data.meshes.new("KK2_%s__%s" % (self.name, mat))
            b.to_mesh(me)
            b.free()
            ob = bpy.data.objects.new(me.name, me)
            ob.location = location
            ob["kk_mat"] = mat
            ob["kk_piece"] = self.name
            (collection or bpy.context.scene.collection).objects.link(ob)
            m = bpy.data.materials.get("KKP_" + mat)
            if m:
                me.materials.append(m)
            objs.append(ob)
        self.bms = {}
        return objs
