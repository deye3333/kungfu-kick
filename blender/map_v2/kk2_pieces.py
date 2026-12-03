# Kungfu Kick Evolution - map lang vo ban 2, cac mon (phan U1a).
# Moi ham tra ve danh sach object; goc toa do cua mon nam o giua day, mat truoc huong -Y.
import math
from kk2_kit import Kit, C


def dojo(name="VoDuong"):
    """Vo duong: nen da 2 bac, hien cot son do, tuong vua, cua so song go, 2 tang mai ngoi."""
    k = Kit(name, 11)
    W, D = 17.0, 9.0          # nua rong, nua sau cua nen
    PH = 2.0                  # cao nen
    # nen da
    k.box("stone", C["stone_d"], (0, 0, 0.5), (2 * W + 2, 2 * D + 2, 1.0))
    k.box("stone", C["stone"], (0, 0, 1.5), (2 * W, 2 * D, 1.0))
    k.box("stone", C["stone_l"], (0, 0, PH - 0.1), (2 * W + 0.5, 2 * D + 0.5, 0.25))
    k.steps((0, -D - 0.25, PH), 11.0, 3, rise=0.5, run=1.1)
    for sx in (-1, 1):       # tay vin bac thang
        k.box("stone", C["stone"], (sx * 6.1, -D - 2.0, 1.0), (1.0, 3.6, 2.0))
        k.box("stone", C["stone_l"], (sx * 6.1, -D - 2.0, 2.15), (1.3, 3.9, 0.3))
        k.lathe("stone", C["stone_l"], (sx * 6.1, -D - 3.2, 2.3), [(0.45, 0), (0.6, 0.4), (0.45, 0.8), (0.1, 1.1)], 8)
    # lan can da quanh nen (chua loi bac thang)
    k.ao_base = PH
    def rail(x0, y0, x1, y1):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round(L / 3.4)))
        for i in range(n + 1):
            t = i / n
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            k.box("stone", C["stone_l"], (px, py, PH + 0.75), (0.5, 0.5, 1.5))
            k.box("stone", C["stone"], (px, py, PH + 1.6), (0.7, 0.7, 0.25), top=0.5)
        k.seg("stone", C["stone"], (x0, y0, PH + 1.15), (x1, y1, PH + 1.15), 0.28, 0.3)
        k.seg("stone", C["stone"], (x0, y0, PH + 0.45), (x1, y1, PH + 0.45), 0.24, 0.3)
    e = 0.45
    rail(-W + e, -D + e, -6.9, -D + e); rail(6.9, -D + e, W - e, -D + e)
    rail(-W + e, D - e, W - e, D - e)
    rail(-W + e, -D + e, -W + e, D - e); rail(W - e, -D + e, W - e, D - e)
    # cot hien (6 cot truoc) va cot tuong
    CH = 11.0
    xs = [-13.5, -8.1, -2.9, 2.9, 8.1, 13.5]
    for x in xs:
        k.column(x, -D + 2.2, PH, CH)
        k.column(x, D - 2.2, PH, CH, r=0.6)
    for y in (-2.0, 2.4):
        for x in (-13.5, 13.5):
            k.column(x, y, PH, CH, r=0.6)
    # tuong: mat truoc lui vao 3.4 (hien), 3 mat con lai
    yf, yb, xw = -D + 5.6, D - 2.2, 13.5
    k.box("wood", C["wood_d"], (0, yf, PH + 1.0), (2 * xw, 0.5, 2.0))              # chan tuong go
    for i in range(5):
        x0, x1 = xs[i], xs[i + 1]
        cx, w = (x0 + x1) / 2, (x1 - x0)
        if i == 2:
            # cua chinh: khung, 2 canh mo he, ben trong toi
            k.box("wood", C["black"], (cx, yf + 0.3, PH + 4.0), (w - 0.6, 0.2, 8.0))
            k.box("wood", C["lacquer_d"], (cx, yf - 0.1, PH + 8.3), (w, 0.7, 0.7))
            for sx in (-1, 1):
                k.box("wood", C["lacquer_d"], (cx + sx * (w / 2 - 0.3), yf - 0.1, PH + 4.0), (0.6, 0.7, 8.0))
                hx = cx + sx * (w / 2 - 0.6)
                ang = sx * -1.05
                dx, dy = math.cos(ang) * 1.25 * -sx, -abs(math.sin(ang)) * 1.25
                k.box("wood", C["lacquer"], (hx + dx, yf - 0.3 + dy, PH + 4.0), (2.5, 0.25, 7.6), rz=math.atan2(dy, dx))
                for zz in (2.2, 4.0, 5.8):
                    k.box("gold", C["gold"], (hx + dx * 1.2, yf - 0.45 + dy * 1.2, PH + zz), (0.3, 0.3, 0.3), rz=math.atan2(dy, dx))
        else:
            k.box("plaster", C["plaster"], (cx, yf + 0.1, PH + 5.4), (w, 0.4, 6.8))
            k.lattice((cx, yf - 0.15, PH + 5.2), w - 1.6, 4.6, "x", nx=5, nz=4)
    for sx in (-1, 1):
        k.box("plaster", C["plaster"], (sx * xw, (yf + yb) / 2, PH + 4.5), (0.4, yb - yf, 9.0))
        k.box("wood", C["wood_d"], (sx * (xw + 0.03), (yf + yb) / 2, PH + 1.0), (0.5, yb - yf, 2.0))
        k.lattice((sx * (xw + 0.25), (yf + yb) / 2, PH + 5.4), 4.6, 4.0, "y", nx=4, nz=3, face=sx)
    k.box("plaster", C["plaster_d"], (0, yb, PH + 4.5), (2 * xw, 0.4, 9.0))
    # xa ngang (dai xanh, dau bit vang) va bien hieu
    zb = PH + CH - 1.5
    for y in (-D + 2.2, D - 2.2):
        k.box("wood", C["beam_b"], (0, y, zb - 0.9), (2 * 13.5 + 1.4, 0.55, 0.9))
        k.box("wood", C["beam_g"], (0, y, zb - 0.2), (2 * 13.5 + 2.4, 0.7, 0.5))
        for sx in (-1, 1):
            k.box("gold", C["gold"], (sx * (13.5 + 1.35), y, zb - 0.2), (0.3, 0.8, 0.6))
    for sx in (-1, 1):
        k.box("wood", C["beam_b"], (sx * 13.5, 0, zb - 0.9), (0.55, 2 * D - 4.4, 0.9))
        k.box("wood", C["beam_g"], (sx * 13.5, 0, zb - 0.2), (0.7, 2 * D - 3.4, 0.5))
    k.box("wood", C["black"], (0, -D + 1.75, zb - 2.4), (7.4, 0.35, 2.3))
    k.box("gold", C["gold"], (0, -D + 1.7, zb - 2.4), (7.9, 0.2, 2.8))
    # den long hien
    for x in (-10.8, -5.5, 5.5, 10.8):
        k.lantern((x, -D + 1.2, zb - 1.3), 0.75, 1.5)
    # duoi keo (hang dau keo duoi mai)
    zr = PH + CH
    for i in range(27):
        x = -19.5 + 39 * i / 26
        for y in (-D - 2.0, D + 2.0):
            k.seg("wood", C["lacquer"], (x, y * 0.72, zr + 0.55), (x, y, zr + 0.05), 0.3, 0.35)
    for j in range(13):
        y = -9.6 + 19.2 * j / 12
        for x in (-20.6, 20.6):
            k.seg("wood", C["lacquer"], (x * 0.8, y, zr + 0.55), (x, y, zr + 0.05), 0.3, 0.35)
    # mai duoi
    k.ao_base = zr
    k.roof((0, 0, zr + 0.35), W + 5.0, D + 4.2, 5.6, lift=2.6)
    # tang co mai (tang 2 thap)
    z2 = zr + 5.2
    k.box("plaster", C["plaster"], (0, 0, z2 + 1.4), (22, 8.4, 3.2))
    k.box("wood", C["lacquer_d"], (0, 0, z2 + 3.1), (22.8, 9.2, 0.5))
    k.box("wood", C["beam_g"], (0, 0, z2 + 0.2), (22.6, 9.0, 0.5))
    for i in range(6):
        x = -9.5 + 19 * i / 5
        for sy in (-1, 1):
            k.box("wood", C["lacquer"], (x, sy * 4.25, z2 + 1.6), (0.5, 0.3, 3.0))
    for i in range(5):
        x = -7.6 + 3.8 * i
        k.lattice((x, -4.32, z2 + 1.7), 2.6, 1.9, "x", nx=3, nz=2, depth=0.2)
    k.ao_base = z2 + 3.3
    k.roof((0, 0, z2 + 3.4), 15.5, 8.6, 5.0, lift=2.4)
    return k.finish()


def gate(name="CongLang"):
    """Cong lang 3 gian: 4 tru da go, 3 mai ngoi nho, bien ten."""
    k = Kit(name, 23)
    xs = (-12.5, -5.5, 5.5, 12.5)
    hs = (11.0, 15.0, 15.0, 11.0)
    for x, h in zip(xs, hs):
        k.box("stone", C["stone_d"], (x, 0, 0.6), (3.0, 3.0, 1.2))
        k.box("stone", C["stone_l"], (x, 0, 1.45), (2.5, 2.5, 0.5), top=0.85)
        k.box("wood", C["lacquer"], (x, 0, 1.7 + (h - 1.7) / 2), (1.3, 1.3, h - 1.7))
        k.box("gold", C["gold"], (x, 0, 3.0), (1.42, 1.42, 0.3))
        k.box("gold", C["gold"], (x, 0, h - 1.2), (1.42, 1.42, 0.3))
        for sy in (-1, 1):   # tru chong xien
            k.seg("wood", C["lacquer_d"], (x, sy * 2.6, 1.3), (x, sy * 0.5, 5.2), 0.5, 0.5)
            k.box("stone", C["stone"], (x, sy * 2.7, 0.7), (1.2, 1.2, 1.4), top=0.7)
    def span(x0, x1, z, sign=True):
        cx, w = (x0 + x1) / 2, x1 - x0
        k.box("wood", C["beam_b"], (cx, 0, z), (w + 2.2, 0.9, 1.0))
        k.box("wood", C["beam_g"], (cx, 0, z + 1.5), (w + 3.0, 1.0, 0.8))
        k.box("wood", C["lacquer_d"], (cx, 0, z + 0.75), (w - 1.0, 0.5, 0.7))
        if sign:
            k.box("gold", C["gold"], (cx, 0, z - 1.75), (7.2, 0.5, 2.5))
            k.box("wood", C["black"], (cx, 0, z - 1.75), (6.6, 0.62, 1.9))
        for i in range(int(w // 1.6)):
            x = x0 + 1.2 + i * 1.6
            if x < x1 - 0.8:
                k.box("wood", C["lacquer"], (x, 0, z + 2.25), (0.5, 1.6, 0.7))
    span(xs[1], xs[2], 12.2)
    span(xs[0], xs[1], 8.4, False)
    span(xs[2], xs[3], 8.4, False)
    k.ao_base = 14.5
    k.roof((0, 0, 15.1), 8.6, 3.4, 2.6, lift=1.6, step=1.2, amp=0.4, thick=0.5)
    k.ao_base = 10.5
    for sx in (-1, 1):
        k.M = __import__("mathutils").Matrix.Translation((sx * 9.4, 0, 0))
        k.roof((0, 0, 11.2), 5.6, 3.0, 2.2, lift=1.4, step=1.2, amp=0.4, thick=0.5)
    k.M = __import__("mathutils").Matrix.Identity(4)
    for x in (-9.0, 9.0):
        k.lantern((x, -0.9, 7.8), 0.6, 1.2)
    for x in (-2.6, 2.6):
        k.lantern((x, -0.9, 9.2), 0.7, 1.4)
    return k.finish()


def kick_pillar(name="TruCo"):
    """Tru co lon 2 ben vach sut: tru da cham, dai vang, den, la co dai."""
    k = Kit(name, 5)
    k.box("stone", C["stone_d"], (0, 0, 0.5), (4.4, 4.4, 1.0))
    k.box("stone", C["stone"], (0, 0, 1.4), (3.6, 3.6, 0.8), top=0.88)
    k.lathe("stone", C["stone_l"], (0, 0, 1.8), [(1.5, 0), (1.5, 0.6), (1.1, 1.0), (1.0, 12.0), (1.3, 12.4), (1.3, 13.0), (0.9, 13.4)], 8)
    for z in (4.5, 8.0, 11.0):
        k.cyl("gold", C["gold"], (0, 0, z), 1.12, 1.12, 0.35, 8, caps=False)
    for i in range(8):       # ranh cham doc than tru
        a = 2 * math.pi * (i + 0.5) / 8
        k.box("stone", C["stone_d"], (1.0 * math.cos(a), 1.0 * math.sin(a), 6.4), (0.14, 0.5, 2.6), rz=a)
    k.box("wood", C["lacquer_d"], (0, 0, 15.6), (2.6, 2.6, 0.4))
    k.box("paper", C["paper"], (0, 0, 16.6), (1.9, 1.9, 1.7))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("wood", C["lacquer"], (sx * 1.0, sy * 1.0, 16.6), (0.3, 0.3, 2.0))
    k.ao_base = 17.4
    k.roof((0, 0, 17.6), 2.6, 2.6, 1.6, lift=1.0, step=1.3, amp=0.3, thick=0.4, finial=False)
    k.cyl("stone", C["stone"], (0, 0, 15.1), 0.9, 1.3, 0.4, 8)
    k.ao_base = 0
    k.seg("wood", C["wood_d"], (0, 0, 14.6), (4.4, 0, 14.6), 0.2, 0.2)
    n, L, w = 8, 10.5, 3.0
    v = []
    for i in range(n + 1):
        t = i / n
        off = 0.6 * math.sin(t * 3.0) * t
        for u in (1.3, 1.3 + w):
            v.append((u, off + 0.12 * (u - 1.3) * t, 14.5 - L * t))
    q = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
    q += [tuple(reversed(f)) for f in q]
    k.faces_from("fabric", C["red_cloth"], v, q, jitter=0.03)
    k.seg("fabric", C["gold"], v[-2], v[-1], 0.14, 0.6)
    return k.finish()


def lantern_post(name="CotDen"):
    k = Kit(name, 7)
    k.lathe("stone", C["stone"], (0, 0, 0), [(0.8, 0), (0.8, 0.5), (0.45, 0.9)], 8)
    k.cyl("wood", C["wood_d"], (0, 0, 0.9), 0.24, 0.2, 7.3, 6)
    k.seg("wood", C["wood_d"], (-1.9, 0, 7.6), (1.9, 0, 7.6), 0.22, 0.22)
    for sx in (-1, 1):
        k.seg("wood", C["wood_d"], (sx * 0.2, 0, 6.6), (sx * 1.3, 0, 7.5), 0.16, 0.16)
        k.lantern((sx * 1.6, 0, 7.5), 0.55, 1.1)
    k.box("roof", C["roof_ridge"], (0, 0, 8.3), (1.0, 1.0, 0.5), top=0.2)
    return k.finish()


def stone_lantern(name="DenDa"):
    k = Kit(name, 9)
    k.lathe("stone", C["stone_d"], (0, 0, 0), [(1.1, 0), (1.1, 0.4), (0.8, 0.6), (0.4, 0.9), (0.36, 2.6), (0.9, 2.9), (0.9, 3.2)], 6)
    k.box("paper", C["paper"], (0, 0, 3.75), (1.0, 1.0, 1.1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("stone", C["stone"], (sx * 0.55, sy * 0.55, 3.75), (0.25, 0.25, 1.1))
    k.lathe("stone", C["stone_d"], (0, 0, 4.3), [(1.5, 0), (1.3, 0.25), (0.5, 0.9), (0.2, 1.0), (0.3, 1.3), (0.05, 1.6)], 6)
    return k.finish()


def drum(name="TrongLon"):
    """Trong lon tren gia go."""
    k = Kit(name, 13)
    for sx in (-1, 1):
        k.seg("wood", C["lacquer_d"], (sx * 2.1, -1.2, 0), (sx * 2.1, 0, 3.2), 0.4, 0.4)
        k.seg("wood", C["lacquer_d"], (sx * 2.1, 1.2, 0), (sx * 2.1, 0, 3.2), 0.4, 0.4)
        k.box("wood", C["lacquer_d"], (sx * 2.1, 0, 0.2), (0.5, 3.2, 0.4))
    k.seg("wood", C["lacquer_d"], (-2.1, 0, 0.9), (2.1, 0, 0.9), 0.3, 0.3)
    # than trong nam ngang theo truc Y (mat trong huong -Y)
    n = 12
    prof = [(1.75, -1.3), (2.05, -0.6), (2.1, 0.0), (2.05, 0.6), (1.75, 1.3)]
    v = []
    for r, y in prof:
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append((r * math.cos(a), y, 3.2 + r * math.sin(a)))
    q = []
    for s in range(len(prof) - 1):
        for i in range(n):
            q.append((s * n + i, (s + 1) * n + i, (s + 1) * n + (i + 1) % n, s * n + (i + 1) % n))
    k.faces_from("wood", C["lacquer"], v, q)
    for y, sgn in ((-1.3, -1), (1.3, 1)):
        ring = [(1.75 * math.cos(2 * math.pi * i / n), y, 3.2 + 1.75 * math.sin(2 * math.pi * i / n)) for i in range(n)]
        f = [tuple(range(n))] if sgn < 0 else [tuple(reversed(range(n)))]
        k.faces_from("fabric", C["cream"], ring, f)
        for i in range(n):
            a = 2 * math.pi * i / n
            k.box("gold", C["gold"], (1.85 * math.cos(a), y - sgn * 0.25, 3.2 + 1.85 * math.sin(a)), (0.22, 0.22, 0.22))
    return k.finish()


def dummy(name="MocNhan"):
    """Moc nhan tap vo."""
    k = Kit(name, 17)
    k.box("wood", C["wood_d"], (0, 0, 0.2), (2.4, 2.4, 0.4))
    k.cyl("wood", C["wood_l"], (0, 0, 0.4), 0.48, 0.44, 5.0, 8)
    k.cyl("wood", C["wood_d"], (0, 0, 5.4), 0.5, 0.3, 0.3, 8)
    for z, a in ((4.5, 0.5), (4.5, -0.5), (3.3, 0.0)):
        d = (math.sin(a), -math.cos(a))
        k.seg("wood", C["wood"], (d[0] * 0.3, d[1] * 0.3, z), (d[0] * 1.9, d[1] * 1.9, z + 0.15), 0.26, 0.26, 0.18, 0.18)
    k.seg("wood", C["wood"], (0, -0.3, 1.9), (0, -1.4, 1.2), 0.3, 0.3)
    k.seg("wood", C["wood"], (0, -1.4, 1.2), (0, -1.9, 0.5), 0.3, 0.3)
    k.cyl("fabric", C["red_cloth"], (0, 0, 2.4), 0.5, 0.5, 0.35, 8, caps=False)
    return k.finish()


def weapon_rack(name="GiaBinhKhi"):
    k = Kit(name, 19)
    for sx in (-1, 1):
        k.box("wood", C["wood_d"], (sx * 2.6, 0, 0.2), (0.5, 2.0, 0.4))
        k.box("wood", C["lacquer_d"], (sx * 2.6, 0, 2.3), (0.35, 0.35, 4.2))
        k.box("gold", C["gold"], (sx * 2.6, 0, 4.5), (0.5, 0.5, 0.25), top=0.4)
    for z in (1.3, 3.6):
        k.box("wood", C["lacquer_d"], (0, 0, z), (5.2, 0.3, 0.3))
    for i, x in enumerate((-1.9, -1.1, -0.3, 0.5, 1.3, 2.0)):
        top = 6.0 + 0.5 * math.sin(i * 1.7)
        k.seg("wood", C["wood_l"], (x, -0.28, 0.3), (x, -0.22, top), 0.14, 0.14)
        if i % 3 == 0:      # giao
            k.seg("gold", C["stone_l"], (x, -0.22, top), (x, -0.22, top + 1.0), 0.3, 0.08, 0.02, 0.08)
            k.cyl("fabric", C["red_cloth"], (x, -0.22, top - 0.5), 0.2, 0.08, 0.5, 5, caps=False)
        elif i % 3 == 1:    # con / chuy
            k.lathe("gold", C["gold"], (x, -0.22, top - 0.1), [(0.1, 0), (0.32, 0.25), (0.32, 0.55), (0.1, 0.8)], 6)
        else:               # dao
            k.seg("gold", C["stone_l"], (x, -0.22, top), (x + 0.15, -0.22, top + 1.4), 0.5, 0.07, 0.15, 0.05)
    return k.finish()


def tree(name="CayTung", kind="pine", seed=3):
    """Cay: pine = tung tan tang; blossom = cay hoa dao; round = cay tan tron."""
    k = Kit(name, seed)
    r = k.rng
    if kind == "pine":
        pts = [(0, 0, 0)]
        for i in range(5):
            p = pts[-1]
            pts.append((p[0] + r.uniform(-0.9, 0.9), p[1] + r.uniform(-0.9, 0.9), p[2] + 2.6))
        for i in range(5):
            w0, w1 = 1.3 - i * 0.2, 1.3 - (i + 1) * 0.2
            k.seg("bark", C["bark"], pts[i], pts[i + 1], w0, w0, w1, w1)
        for i in range(2, 6):
            p = pts[i]
            for j in range(2 if i < 5 else 1):
                a = r.uniform(0, 6.28)
                d = r.uniform(1.5, 3.2) if i < 5 else 0
                c = (p[0] + d * math.cos(a), p[1] + d * math.sin(a), p[2] + r.uniform(-0.3, 0.6))
                if d:
                    k.seg("bark", C["bark"], p, c, 0.4, 0.4, 0.2, 0.2)
                k.blob("leaf", C["leaf_d"], c, r.uniform(2.6, 3.6), 2, (1.3, 1.3, 0.4), 0.22, col2=C["leaf"])
    else:
        h = 5.5 if kind == "blossom" else 6.5
        top = (r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), h)
        mid = (top[0] * 0.3 + 0.5, top[1] * 0.3, h * 0.5)
        k.seg("bark", C["bark"], (0, 0, 0), mid, 1.3, 1.3, 0.9, 0.9)
        k.seg("bark", C["bark"], mid, top, 0.9, 0.9, 0.6, 0.6)
        hi, lo = (C["blossom"], C["leaf"]) if kind == "blossom" else (C["leaf_l"], C["leaf"])
        for i in range(5):
            a = 6.28 * i / 5 + r.uniform(-0.4, 0.4)
            d = r.uniform(2.2, 3.4)
            c = (top[0] + d * math.cos(a), top[1] + d * math.sin(a), h + r.uniform(0.2, 1.6))
            k.seg("bark", C["bark"], top, c, 0.5, 0.5, 0.2, 0.2)
            k.blob("leaf", hi, c, r.uniform(2.4, 3.2), 2, (1, 1, 0.8), 0.28, col2=lo)
        k.blob("leaf", hi, (top[0], top[1], h + 2.6), 3.5, 2, (1, 1, 0.85), 0.28, col2=lo)
    return k.finish()


def bamboo(name="BuiTre", seed=4):
    k = Kit(name, seed)
    r = k.rng
    for i in range(9):
        a, d = r.uniform(0, 6.28), r.uniform(0.2, 2.2)
        x, y = d * math.cos(a), d * math.sin(a)
        h = r.uniform(11, 17)
        lean = (r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08))
        nseg = 5
        for s in range(nseg):
            z0, z1 = h * s / nseg, h * (s + 1) / nseg
            p0 = (x + lean[0] * z0 * (z0 / h), y + lean[1] * z0 * (z0 / h), z0)
            p1 = (x + lean[0] * z1 * (z1 / h), y + lean[1] * z1 * (z1 / h), z1)
            col = C["bamboo"] if s % 2 == 0 else C["bamboo_d"]
            k.seg("bark", col, p0, p1, 0.34, 0.34, 0.3, 0.3)
        for t in (0.72, 0.86, 1.0):
            z = h * t
            c = (x + lean[0] * z * t + r.uniform(-0.8, 0.8), y + lean[1] * z * t + r.uniform(-0.8, 0.8), z)
            k.blob("leaf", C["leaf_l"], c, r.uniform(1.3, 1.9), 1, (1.3, 1.3, 0.5), 0.2, col2=C["leaf"])
    return k.finish()


def rock(name="Da", seed=6, s=1.0):
    k = Kit(name, seed)
    r = k.rng
    k.blob("stone", C["stone"], (0, 0, 1.1 * s), 2.2 * s, 2, (1.2, 0.9, 0.7), 0.35, col2=C["stone_d"])
    k.blob("stone", C["stone_l"], (1.9 * s, 0.6 * s, 0.6 * s), 1.2 * s, 1, (1.1, 1, 0.7), 0.3, col2=C["stone_d"])
    k.blob("leaf", C["leaf"], (-1.6 * s, -1.0 * s, 0.3), 1.0 * s, 1, (1.2, 1.2, 0.45), 0.25)
    return k.finish()



def shop(name="Tiem"):
    """Tiem: nha 1 tang mai ngoi do, quay go phia truoc, mai hien vai soc, ke hang, bien treo."""
    k = Kit(name, 31)
    W, D, PH, CH = 11.0, 7.0, 1.0, 8.5
    k.box("stone", C["stone_d"], (0, 0, 0.25), (2 * W + 1.6, 2 * D + 1.6, 0.5))
    k.box("stone", C["stone_l"], (0, 0, 0.75), (2 * W, 2 * D, 0.5))
    k.steps((0, -D, PH), 8.0, 1, rise=0.5, run=1.2)
    k.ao_base = PH
    xs = [-9.0, -3.2, 3.2, 9.0]
    for x in xs:
        k.column(x, -D + 1.6, PH, CH, r=0.55, col=C["wood"])
        k.column(x, D - 1.6, PH, CH, r=0.55, col=C["wood"])
    yb = D - 1.6
    k.box("plaster", C["plaster_d"], (0, yb, PH + CH / 2 - 0.6), (18, 0.4, CH - 1.2))
    for sx in (-1, 1):
        k.box("plaster", C["plaster"], (sx * 9.0, 0, PH + CH / 2 - 0.6), (0.4, 2 * D - 3.2, CH - 1.2))
        k.lattice((sx * 9.25, 1.0, PH + 4.6), 4.0, 3.2, "y", nx=4, nz=3, face=sx)
    # quay hang hinh chu U
    k.box("wood", C["wood_d"], (0, -D + 2.6, PH + 1.5), (12.4, 1.6, 3.0))
    k.box("wood", C["wood_l"], (0, -D + 2.5, PH + 3.1), (13.0, 2.2, 0.3))
    for i in range(6):
        k.box("wood", C["wood"], (-5.2 + i * 2.08, -D + 1.76, PH + 1.5), (1.6, 0.12, 2.2))
    # ke hang phia sau: 3 tang, hang hoa (giay, bong, hop)
    for z in (2.6, 4.6, 6.4):
        k.box("wood", C["wood"], (0, yb - 0.9, PH + z), (16.0, 1.4, 0.25))
    cols = [C["red_cloth"], C["gold"], C["beam_b"], C["beam_g"], C["cream"], C["blossom"]]
    r = k.rng
    for zi, z in enumerate((2.6, 4.6, 6.4)):
        for i in range(9):
            x = -7.2 + i * 1.8
            c = cols[(i + zi * 2) % len(cols)]
            t = (i + zi) % 3
            if t == 0:
                k.blob("fabric", c, (x, yb - 0.9, PH + z + 0.72), 0.6, 1, (1, 1, 1), 0.0)
            elif t == 1:
                k.box("fabric", c, (x, yb - 0.9, PH + z + 0.5), (1.1, 0.8, 0.75), rz=r.uniform(-0.3, 0.3))
            else:
                k.box("fabric", c, (x - 0.2, yb - 0.9, PH + z + 0.33), (1.2, 0.5, 0.4), rz=0.2)
                k.box("fabric", c, (x - 0.55, yb - 0.9, PH + z + 0.7), (0.5, 0.5, 0.5), rz=0.2)
    # tren quay: can, hop, den
    k.box("gold", C["gold"], (4.4, -D + 2.5, PH + 3.5), (1.2, 0.9, 0.5))
    k.lathe("paper", C["paper"], (-4.6, -D + 2.5, PH + 3.25), [(0.3, 0), (0.45, 0.4), (0.3, 0.9), (0.1, 1.0)], 6)
    # xa va bien
    zb = PH + CH - 1.5
    for y in (-D + 1.6, D - 1.6):
        k.box("wood", C["wood_d"], (0, y, zb - 0.6), (19.6, 0.5, 0.8))
    k.box("gold", C["gold"], (0, -D + 1.2, zb - 0.9), (6.6, 0.2, 2.2))
    k.box("wood", C["black"], (0, -D + 1.15, zb - 0.9), (6.1, 0.3, 1.7))
    # mai hien vai soc do kem, co diem ren
    y0, y1, z0, z1 = -D + 1.3, -D - 3.2, zb - 2.2, zb - 4.0
    n = 10
    for i in range(n):
        xa, xb = -9.6 + 19.2 * i / n, -9.6 + 19.2 * (i + 1) / n
        col = C["red_cloth"] if i % 2 == 0 else C["cream"]
        v = [(xa, y0, z0), (xb, y0, z0), (xb, y1, z1), (xa, y1, z1), (xa, y1, z1 - 0.8), ((xa + xb) / 2, y1, z1 - 1.25), (xb, y1, z1 - 0.8)]
        q = [(0, 1, 2, 3), (3, 2, 1, 0), (3, 2, 6, 5, 4), (4, 5, 6, 2, 3)]
        k.faces_from("fabric", col, v, q, jitter=0.02)
    for x in (-9.4, 9.4):
        k.seg("wood", C["wood_d"], (x, -D - 3.0, 0), (x, -D - 3.0, z1 + 0.1), 0.28, 0.28)
        k.lantern((x, -D - 3.3, z1 - 0.2), 0.5, 1.0, C["paper"])
    # thung, hom truoc tiem
    for (x, y, s) in ((-12.2, -D - 0.5, 1.0), (-13.4, -D + 1.4, 0.8), (12.6, -D - 0.8, 0.9)):
        k.lathe("wood", C["wood"], (x, y, 0), [(0.9 * s, 0), (1.1 * s, 0.9 * s), (0.9 * s, 1.9 * s)], 8)
        k.cyl("gold", C["stone_d"], (x, y, 0.45 * s), 1.03 * s, 1.08 * s, 0.15, 8, caps=False)
    k.box("wood", C["wood_l"], (13.6, -D + 1.3, 0.8), (1.6, 1.6, 1.6), rz=0.3)
    k.ao_base = PH + CH
    k.roof((0, 0, PH + CH + 0.3), W + 3.6, D + 3.2, 5.0, lift=2.2, col=C["roof_red"], ridge_col=C["lacquer_d"])
    return k.finish()


def shrine(name="DenLenDai"):
    """Den Len Dai: nen da cao 3 cap, bac thang dai, dinh 8 cot 2 tang mai, cong lon, gia dai."""
    k = Kit(name, 37)
    k.box("stone", C["stone_d"], (0, -1, 1.0), (40, 30, 2.0))
    k.box("stone", C["stone"], (0, 1, 3.0), (34, 22, 2.0))
    k.box("stone", C["stone_l"], (0, 1, 4.85), (34.6, 22.6, 0.3))
    k.box("stone", C["stone"], (0, 1, 5.5), (26, 18, 1.0))
    k.box("stone", C["stone_l"], (0, 1, 6.05), (26.5, 18.5, 0.25))
    k.steps((0, -8.0, 6.04), 12.0, 11, rise=0.5, run=1.0)
    for sx in (-1, 1):
        k.seg("stone", C["stone"], (sx * 6.7, -8.0, 6.3), (sx * 6.7, -19.0, 0.8), 1.2, 1.6)
        k.lathe("stone", C["stone_l"], (sx * 6.7, -19.6, 0), [(1.0, 0), (1.0, 1.6), (0.7, 2.0), (0.9, 2.5), (0.6, 3.1), (0.1, 3.4)], 8)
        k.lathe("stone", C["stone_d"], (sx * 15.0, -8.0, 5.0), [(1.3, 0), (1.3, 0.4), (0.9, 0.6), (0.45, 0.9), (0.4, 2.4), (1.0, 2.7), (1.0, 3.0)], 6)
        k.box("paper", C["paper"], (sx * 15.0, -8.0, 8.5), (1.1, 1.1, 1.0))
        k.lathe("stone", C["stone_d"], (sx * 15.0, -8.0, 9.0), [(1.6, 0), (1.3, 0.3), (0.5, 0.9), (0.1, 1.5)], 6)
    k.ao_base = 6.0
    CH = 12.0
    for x in (-10.5, -3.6, 3.6, 10.5):
        for y in (-5.6, 7.6):
            k.column(x, y, 6.0, CH, r=0.75)
    zb = 6.0 + CH - 1.5
    for y in (-5.6, 7.6):
        k.box("wood", C["beam_b"], (0, y, zb - 0.9), (22.6, 0.6, 0.9))
        k.box("wood", C["beam_g"], (0, y, zb - 0.2), (23.6, 0.75, 0.5))
    for x in (-10.5, 10.5):
        k.box("wood", C["beam_b"], (x, 1.0, zb - 0.9), (0.6, 13.2, 0.9))
    k.box("gold", C["gold"], (0, -6.0, zb - 2.6), (8.4, 0.2, 2.8))
    k.box("wood", C["black"], (0, -6.05, zb - 2.6), (7.9, 0.3, 2.3))
    # cong lon o giua
    for sx in (-1, 1):
        k.box("wood", C["lacquer_d"], (sx * 3.4, 3.0, 9.6), (0.6, 0.6, 7.2))
        k.box("stone", C["stone"], (sx * 3.4, 3.0, 6.3), (1.4, 2.4, 0.6))
    k.box("wood", C["lacquer_d"], (0, 3.0, 13.4), (8.6, 0.7, 0.7))
    k.horn((4.3, 3.0, 13.4), (1, 0), 1.6, C["gold"], mat="gold"); k.horn((-4.3, 3.0, 13.4), (-1, 0), 1.6, C["gold"], mat="gold")
    n = 16
    prof = [(0.0, -0.25), (0.9, -0.3), (2.3, -0.12), (2.6, 0.12), (2.6, 0.3)]
    v = []
    for rr, yy in prof:
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append((rr * math.cos(a), 3.0 + yy, 10.0 + rr * math.sin(a)))
    q = []
    for s in range(len(prof) - 1):
        for i in range(n):
            q.append((s * n + i, s * n + (i + 1) % n, (s + 1) * n + (i + 1) % n, (s + 1) * n + i))
    q.append(tuple(reversed(range((len(prof) - 1) * n, len(prof) * n))))
    k.faces_from("gold", C["gold"], v, q)
    for sx in (-1, 1):
        k.seg("fabric", C["red_cloth"], (sx * 1.6, 3.0, 12.2), (sx * 1.9, 3.0, 13.1), 0.12, 0.12)
    # gia dai: 6 dai mau treo 2 ben
    belts = [(245, 245, 240), (240, 200, 60), (230, 130, 40), (70, 160, 80), (60, 110, 200), (40, 36, 36)]
    for sx in (-1, 1):
        x0 = sx * 7.4
        k.box("wood", C["wood_d"], (x0, 4.0, 10.6), (4.6, 0.3, 0.3))
        for xx in (-2.1, 2.1):
            k.box("wood", C["wood_d"], (x0 + xx, 4.0, 8.3), (0.3, 0.3, 4.6))
            k.box("wood", C["wood_d"], (x0 + xx, 4.0, 6.15), (0.6, 1.6, 0.3))
        for i in range(3):
            c = belts[i + (0 if sx < 0 else 3)]
            xx = x0 - 1.3 + i * 1.3
            k.box("fabric", c, (xx, 4.0, 10.62), (0.7, 0.42, 0.42))
            k.box("fabric", c, (xx - 0.15, 3.82, 9.3), (0.34, 0.08, 2.4), rz=0.0)
            k.box("fabric", c, (xx + 0.15, 3.82, 9.0), (0.34, 0.08, 3.0))
    for x in (-7.0, 7.0):
        k.lantern((x, -5.9, zb - 1.3), 0.8, 1.6)
    zr = 6.0 + CH
    for i in range(21):
        x = -15.0 + 30 * i / 20
        for y, s in ((-10.0, -1), (12.0, 1)):
            k.seg("wood", C["lacquer"], (x, 1.0 + (y - 1.0) * 0.72, zr + 0.55), (x, y, zr + 0.05), 0.3, 0.35)
    k.ao_base = zr
    k.M = __import__("mathutils").Matrix.Translation((0, 1.0, 0))
    k.roof((0, 0, zr + 0.35), 16.5, 11.6, 6.0, lift=3.0)
    k.box("plaster", C["plaster"], (0, 0, zr + 7.0), (16, 8, 3.0))
    k.box("wood", C["beam_g"], (0, 0, zr + 5.75), (16.6, 8.6, 0.5))
    k.box("wood", C["lacquer_d"], (0, 0, zr + 8.6), (16.8, 8.8, 0.5))
    for i in range(4):
        k.lattice((-5.4 + 3.6 * i, -4.1, zr + 7.2), 2.4, 1.8, "x", nx=3, nz=2, depth=0.2)
    k.ao_base = zr + 8.8
    k.roof((0, 0, zr + 8.9), 12.0, 7.8, 5.0, lift=2.6)
    k.M = __import__("mathutils").Matrix.Identity(4)
    return k.finish()


def house(name="Nha", variant=0):
    """Nha dan lam nen: 0 = nha thap mai xam, 1 = nha 2 tang co ban cong, 2 = nha kho mai rom mau nau."""
    k = Kit(name, 41 + variant)
    W, D = (8.0, 5.5) if variant != 2 else (6.5, 5.0)
    H1 = 7.0
    rc = (C["roof"], C["roof_red"], (150, 118, 70))[variant]
    k.box("stone", C["stone_d"], (0, 0, 0.4), (2 * W + 1, 2 * D + 1, 0.8))
    k.ao_base = 0.8
    wall = C["plaster"] if variant != 2 else C["wood_l"]
    wm = "plaster" if variant != 2 else "wood"
    k.box(wm, wall, (0, 0, 0.8 + H1 / 2), (2 * W, 2 * D, H1))
    k.box("wood", C["wood_d"], (0, 0, 1.5), (2 * W + 0.2, 2 * D + 0.2, 1.4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("wood", C["wood_d"], (sx * W, sy * D, 0.8 + H1 / 2), (0.7, 0.7, H1))
    k.box("wood", C["wood_d"], (0, 0, 0.8 + H1 - 0.3), (2 * W + 0.3, 2 * D + 0.3, 0.6))
    k.box("wood", C["wood"], (-W * 0.45, -D - 0.1, 3.4), (2.8, 0.3, 5.2))
    k.box("wood", C["wood_d"], (-W * 0.45, -D - 0.18, 3.4), (0.2, 0.3, 5.2))
    k.lattice((W * 0.4, -D - 0.12, 4.6), 3.6, 2.8, "x", nx=4, nz=3)
    for sx in (-1, 1):
        k.lattice((sx * (W + 0.12), 0, 4.6), 3.2, 2.6, "y", nx=3, nz=3, face=sx)
    z = 0.8 + H1
    if variant == 1:
        k.ao_base = z
        k.roof((0, 0, z + 0.2), W + 2.4, D + 2.4, 1.6, lift=1.2, col=rc, finial=False)
        k.box("plaster", C["plaster"], (0, 0, z + 1.2 + 3.0), (2 * W - 3, 2 * D - 2.5, 6.0))
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box("wood", C["wood_d"], (sx * (W - 1.5), sy * (D - 1.25), z + 4.2), (0.6, 0.6, 6.0))
        k.box("wood", C["wood_d"], (0, -D + 0.6, z + 2.6), (2 * W - 2, 0.25, 0.25))
        for i in range(9):
            k.box("wood", C["wood"], (-W + 1.6 + i * (2 * W - 3.2) / 8, -D + 0.6, z + 2.0), (0.2, 0.2, 1.2))
        k.lattice((0, -D + 1.15, z + 4.6), 4.4, 2.8, "x", nx=5, nz=3)
        z += 7.2
        k.ao_base = z
        k.roof((0, 0, z + 0.2), W + 0.6, D + 0.8, 4.2, lift=1.8, col=rc)
    else:
        k.ao_base = z
        k.roof((0, 0, z + 0.2), W + 2.6, D + 2.6, 4.6, lift=1.8 if variant == 0 else 0.6, col=rc, finial=(variant == 0),
               ridge_col=None if variant == 0 else C["wood_d"])
    k.lantern((-W * 0.45 + 2.2, -D - 0.7, 6.6), 0.5, 1.0)
    return k.finish()


PIECES = [
    ("VoDuong", dojo, {}), ("CongLang", gate, {}), ("TruCo", kick_pillar, {}),
    ("CotDen", lantern_post, {}), ("DenDa", stone_lantern, {}), ("TrongLon", drum, {}),
    ("MocNhan", dummy, {}), ("GiaBinhKhi", weapon_rack, {}),
    ("CayTung", tree, dict(kind="pine", seed=3)), ("CayDao", tree, dict(kind="blossom", seed=8)),
    ("CayTron", tree, dict(kind="round", seed=12)), ("BuiTre", bamboo, {}), ("Da", rock, {}),
    ("Tiem", shop, {}), ("DenLenDai", shrine, {}),
    ("Nha0", house, dict(variant=0)), ("Nha1", house, dict(variant=1)), ("Nha2", house, dict(variant=2)),
]
