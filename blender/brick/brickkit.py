# brickkit.py -- Kungfu Kick Evolution, art style v2 "Brick", sample A (approved by Nhat 2026-12-02 14:34).
# Needs Blender 5.x (bpy, numpy). 1 unit = 1 stud, Z up, front of a piece = -Y, origin = centre of its base.
# THE LOOK
#   * everything sits on a 1-stud grid; a face shows studs only when both of its sides are whole studs
#   * studs are a TEXTURE (ColorMap overlay + NormalMap), never geometry. UV = studs / 8 (one tile = 8 x 8 studs)
#   * flat saturated colours, no outlines, no gradients; colour lives in the corner attribute "Col" (linear float)
#   * NEVER scale a brick mesh in Studio (a stud must stay 1 stud): rebuild the piece at its final size instead
# OUTPUT per piece: KKB_<name>__stud (plain stud map), KKB_<name>__chk4 (stud map with a 4-stud checker),
#                   KKB_<name>__neon_<HEX> (Roblox Neon, colour from the name, no SurfaceAppearance)
import bpy, math, random, struct, zlib, os
import numpy as np

TILE = 8.0
SPLIT = False                          # True = one mesh per colour (KKB_<name>__stud@RRGGBB, white vertex colour): only if vertex colours fail in Roblox
FLAT = (1.0 / TILE, 1.0 / TILE)        # a texel between studs, in a light checker cell: used by faces without studs
P = dict(grassA='#52D934', grassB='#45CB29', pitchA='#2FBA4B', pitchB='#27AB41', laneA='#5EDD3C', laneB='#50CE30',
         topA='#8BE944', topB='#7CDD39', dirtA='#A0603A', dirtB='#8E5230', padA='#FF9A22', padB='#FFC531',
         woodA='#E0AB70', woodB='#CF985B', woodD='#8E5B30', woodE='#7C4E28', white='#F6F8FC', whiteB='#DDE3EE',
         stoneA='#AAB2C4', stoneB='#98A1B5', dark='#2E3344', darkB='#3A4056', redA='#EC4440', redB='#D63430',
         gold='#FFCB3D', goldB='#F2B62A', leafA='#2FA84A', leafB='#278F3F', bambooA='#7ACF3A', bambooB='#62B92E',
         cream='#FFF1D6', creamB='#F4E1BE', slotA='#C9F7B4', slotB='#B5EE9E', yel='#FFE14A', cyan='#3CE7FF',
         pink='#FF4FA3', lime='#7CFF5A', sky='#43BBFF',
         hbA='#7E93B8', hbB='#6C82A8', hbTopA='#5FD6C6', hbTopB='#50C7B7', hbLaneA='#63D4B0', hbLaneB='#55C5A2')


def lin(h):
    h = h.lstrip('#'); f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def _whole(a): return a >= 1 - 1e-6 and abs(a - round(a)) < 1e-6


def _cuts(a, b, c):
    out = [a]; k = math.floor(a / c + 1e-9) + 1
    while k * c < b - 1e-9: out.append(k * c); k += 1
    return out + [b]


class Piece:
    def __init__(s, name): s.name = name; s.g = {}

    def _quad(s, grp, pts, uvs, hexc):
        col = lin(hexc)
        if SPLIT and not grp.startswith('neon_'): grp += '@' + hexc.lstrip('#').upper(); col = (1.0, 1.0, 1.0, 1.0)
        v, f, uv, c = s.g.setdefault(grp, ([], [], [], []))
        i = len(v); v.extend(pts); f.append((i, i + 1, i + 2, i + 3)); uv.extend(uvs); c.extend([col] * 4)

    def _rect(s, pt, p0, p1, q0, q1, flip, C, st, grp):
        c1, c2, cell = C; oka, okb = _whole(p1 - p0), _whole(q1 - q0)
        tex = bool(c2) and cell >= 4 and grp is None; geo = bool(c2) and 0 < cell < 4
        full = st and oka and okb; su = -1.0 if flip else 1.0
        pm = 4 * math.floor((p0 + p1) / 8) + 1; qm = 4 * math.floor((q0 + q1) / 8) + 1   # a stud line inside the checker cell

        def uv(p, q):
            if full: return (su * p / TILE, q / TILE)
            if tex and st: return (su * (p if oka else pm) / TILE, (q if okb else qm) / TILE)   # thin side: checker, no studs
            return FLAT
        ps = _cuts(p0, p1, cell) if geo else [p0, p1]; qs = _cuts(q0, q1, cell) if geo else [q0, q1]
        g = grp or ('chk4' if tex else 'stud')
        for i in range(len(ps) - 1):
            for j in range(len(qs) - 1):
                pa, pb, qa, qb = ps[i], ps[i + 1], qs[j], qs[j + 1]
                odd = geo and (math.floor((pa + pb) / 2 / cell) + math.floor((qa + qb) / 2 / cell)) % 2
                cs = [(pa, qa), (pb, qa), (pb, qb), (pa, qb)]
                if flip: cs = [cs[1], cs[0], cs[3], cs[2]]
                s._quad(g, [pt(p, q) for p, q in cs], [uv(p, q) for p, q in cs], c2 if odd else c1)

    def box(s, x0, y0, z0, x1, y1, z1, c1, c2=None, cell=0, studs=True, top=None, bottom=False, grp=None):
        """Axis-aligned brick. c2 + cell = two-tone checker: cell 1 or 2 is cut into the mesh, cell 4 comes from the chk4
        texture (c2 is then only a hint, the texture darkens c1). studs: True / 'top' / False. top=(c1, c2, cell) recolours
        the top face. bottom=True adds the underside (needed when the brick overhangs)."""
        C = (c1, c2, cell); T = tuple(top) if top else C
        fx, fy, fz = x0 - math.floor(x0), y0 - math.floor(y0), z0 - math.floor(z0)
        X0, X1, Y0, Y1, Z0, Z1 = x0 - fx, x1 - fx, y0 - fy, y1 - fy, z0 - fz, z1 - fz
        side = studs is True
        s._rect(lambda p, q: (p + fx, q + fy, z1), X0, X1, Y0, Y1, False, T, studs is not False, grp)
        if bottom: s._rect(lambda p, q: (p + fx, q + fy, z0), X0, X1, Y0, Y1, True, C, False, grp)
        s._rect(lambda p, q: (x1, p + fy, q + fz), Y0, Y1, Z0, Z1, False, C, side, grp)
        s._rect(lambda p, q: (x0, p + fy, q + fz), Y0, Y1, Z0, Z1, True, C, side, grp)
        s._rect(lambda p, q: (p + fx, y1, q + fz), X0, X1, Z0, Z1, True, C, side, grp)
        s._rect(lambda p, q: (p + fx, y0, q + fz), X0, X1, Z0, Z1, False, C, side, grp)

    def nbox(s, x0, y0, z0, x1, y1, z1, hexc):
        s.box(x0, y0, z0, x1, y1, z1, '#FFFFFF', studs=False, bottom=True, grp='neon_' + hexc.lstrip('#').upper())

    def disc(s, r, z0, z1, c1, c2):
        n = int(r) + 1
        for i in range(-n, n):
            j0 = None
            for j in range(-n, n + 1):
                ins = j < n and math.hypot(i + .5, j + .5) < r
                if ins and j0 is None: j0 = j
                if not ins and j0 is not None: s.box(i, j0, z0, i + 1, j, z1, c1, c2, 1); j0 = None

    def stats(s):
        out = {}
        for k in sorted(s.g):
            v, f, uv, c = s.g[k]
            out[k] = (len(f), round(sum(x + 2 * y + 3 * z for x, y, z in v), 2), round(sum(a + 2 * b for a, b in uv), 2),
                      round(sum(r + g + b for r, g, b, _ in c), 2))
        return out

    def build(s, coll=None):
        obs = []
        for k in sorted(s.g):
            v, f, uv, c = s.g[k]
            me = bpy.data.meshes.new('KKB_%s__%s' % (s.name, k)); me.from_pydata(v, [], f); me.update()
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', [x for t in uv for x in t])
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', [x for t in c for x in t])
            ob = bpy.data.objects.new(me.name, me); (coll or bpy.context.scene.collection).objects.link(ob); obs.append(ob)
        return obs


# ------------------------------------------------------------------ textures (shared by every brick mesh)
def _png(path, a):
    h, w, c = a.shape; raw = b''.join(bytes([0]) + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(bytes([137, 80, 78, 71, 13, 10, 26, 10]) + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0))
                + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def make_textures(out, n=1024, bump=0.07, dark=0.16, ring_a=0.17, flip_g=False):
    """kkb_stud_color.png + kkb_chk4_color.png: black RGBA overlays, darkening strength in alpha (SurfaceAppearance AlphaMode
    Overlay: the ring around each stud, and the dark checker cells). kkb_stud_normal.png: tangent space, OpenGL (+Y up).
    kkb_rough.png: flat 0.5. Returns pixel sums for checking. If studs look pressed IN instead of raised in Studio, rebuild
    with flip_g=True. ring_a = ring darkness, dark = checker darkness, bump = stud height."""
    os.makedirs(out, exist_ok=True)
    t = (np.arange(n) + 0.5) / n * TILE                      # studs; index 0 = v 0 = bottom row of the image
    f = np.abs(t - np.floor(t) - 0.5); fu, fv = np.meshgrid(f, f)
    d = (fu ** 5 + fv ** 5) ** 0.2; r = 0.285                # rounded square
    sm = lambda x, a, b: (lambda y: y * y * (3 - 2 * y))(np.clip((x - a) / (b - a), 0, 1))
    h = 1 - sm(d, r - 0.035, r + 0.035); ring = 1 - sm(np.abs(d - (r + 0.045)), 0, 0.075)
    cu, cv = np.meshgrid(np.floor(t / 4), np.floor(t / 4)); res = {}
    for name, k in (('kkb_stud_color', 0.0), ('kkb_chk4_color', (cu + cv) % 2)):
        a = 1 - (1 - ring_a * ring) * (1 - dark * k); z = np.zeros_like(a)
        img = np.stack([z, z, z, a], -1)[::-1]
        img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8); _png(os.path.join(out, name + '.png'), img); res[name] = int(img.sum())
    dv, du = np.gradient(h, TILE / n)
    nx, ny = -bump * du, -bump * dv * (-1 if flip_g else 1); l = np.sqrt(nx * nx + ny * ny + 1)
    img = (np.stack([nx / l, ny / l, 1 / l], -1)[::-1] * 0.5 + 0.5)
    img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8); _png(os.path.join(out, 'kkb_stud_normal.png'), img); res['kkb_stud_normal'] = int(img.sum())
    _png(os.path.join(out, 'kkb_rough.png'), np.full((16, 16, 3), 128, np.uint8)); return res


# ------------------------------------------------------------------ pieces
def tree():
    p = Piece('Tree'); p.box(-1, -1, 0, 1, 1, 4, P['woodD'], P['woodE'], 1)
    for r, z0, z1, c in ((4, 4, 6, 2), (3, 6, 8, 2), (2, 8, 10, 2), (1, 10, 11, 1)):
        p.box(-r, -r, z0, r, r, z1, P['leafA'], P['leafB'], c, bottom=(r == 4))
    return p


def bamboo(h=12):
    p = Piece('Bamboo%d' % h)
    for k in range(0, h, 2): p.box(-.5, -.5, k, .5, .5, k + 2, P['bambooA'] if (k // 2) % 2 == 0 else P['bambooB'])
    for k, ax, sg in ((h - 2, 'x', 1), (h - 5, 'y', -1), (h - 7, 'x', -1)):
        if k < 2: continue
        a0, a1 = (.5, 3.5) if sg > 0 else (-3.5, -.5)
        if ax == 'x': p.box(a0, -.5, k, a1, .5, k + 1, P['leafA'], P['leafB'], 1, bottom=True)
        else: p.box(-.5, a0, k, .5, a1, k + 1, P['leafA'], P['leafB'], 1, bottom=True)
    p.box(-1.5, -1.5, h, 1.5, 1.5, h + 1, P['leafA'], P['leafB'], 1, bottom=True); return p


def lantern(h=6):
    p = Piece('Lantern%d' % h); p.box(-.5, -.5, 0, .5, .5, h, P['dark'], P['darkB'], 1)
    p.box(-1.5, -1.5, h, 1.5, 1.5, h + .5, P['gold'], studs=False, bottom=True)
    p.box(-1, -1, h + .5, 1, 1, h + 2.5, P['redA'], P['redB'], 1)
    p.nbox(-1.02, -.4, h + 1.1, 1.02, .4, h + 1.9, P['yel']); p.nbox(-.4, -1.02, h + 1.1, .4, 1.02, h + 1.9, P['yel'])
    p.box(-1.5, -1.5, h + 2.5, 1.5, 1.5, h + 3, P['gold'], studs=False, bottom=True)
    p.box(-.5, -.5, h + 3, .5, .5, h + 4, P['dark']); return p


def rock():
    p = Piece('Rock'); S = (P['stoneA'], P['stoneB'], 1)
    p.box(-2, -2, 0, 2, 2, 2, *S); p.box(-1, -1, 2, 2, 1, 3, *S); p.box(-3, 0, 0, -2, 2, 1, *S); p.box(2, -2, 0, 3, 0, 1, *S); return p


def flag(c='redA'):
    p = Piece('Flag_' + c); p.box(-.5, -.5, 0, .5, .5, 9, P['dark'], P['darkB'], 1)
    p.box(.5, -.15, 7, 3.5, .15, 9, P[c], studs=False, bottom=True); return p


def cloud(w=30):
    p = Piece('Cloud%d' % w); W = (P['white'], P['whiteB'], 4)
    p.box(-w, -8, 8, w, 8, 16, *W, bottom=True); p.box(-w // 2, -8, 16, w // 2 + 8, 8, 24, *W, bottom=True)
    p.box(-w - 10, -8, 0, w // 3, 8, 8, *W, bottom=True); return p


def pitch(w=44, d=32, slots=None, gate=5, name=None):
    """Mini pitch: slab, lines, goal (back, +Y), fence, kungfu gate + capacity sign (front, -Y). w and d = whole even studs.
    slots = list of (x, y) centres of the 2 x 2 player pads; gate = half width of the gate opening."""
    p = Piece(name or 'Pitch%dx%d' % (w, d)); x0, x1, g, b = -w // 2, w // 2, -d // 2, d // 2
    WD, WH, RD, GD = (P['woodA'], P['woodB'], 1), (P['white'], P['whiteB'], 1), (P['redA'], P['redB'], 1), (P['gold'], P['goldB'], 1)
    p.box(x0, g, 0, x1, b, .25, P['pitchA'], P['pitchB'], 4)

    def ln(xa, ya, xb, yb): p.box(xa, ya, .25, xb, yb, .31, P['white'])
    ln(x0 + 1, b - 2, x1 - 1, b - 1); ln(x0 + 1, g + 1, x1 - 1, g + 2)
    ln(x0 + 1, g + 2, x0 + 2, b - 2); ln(x1 - 2, g + 2, x1 - 1, b - 2); ln(x0 + 2, -1, x1 - 2, 0)
    for i in range(-6, 6):
        for j in range(-6, 7):
            if j and 4.5 <= math.hypot(i + .5, j) < 5.5: ln(i, j - 1, i + 1, j)
    ln(-9, b - 9, 9, b - 8); ln(-9, b - 8, -8, b - 2); ln(8, b - 8, 9, b - 2)
    for gx in (-5, 4): p.box(gx, b - 1, .25, gx + 1, b, 4.25, *WH)                       # goal
    p.box(-5, b - 1, 4.25, 5, b, 5.25, *WH, bottom=True)
    for px in list(range(x0 - 1, x1 - 1, 4)) + [x1]:                                     # fence posts
        p.box(px, b, 0, px + 1, b + 1, 4, *WD)
        if not (-gate - 1 < px < gate): p.box(px, g - 1, 0, px + 1, g, 4, *WD)
    for k in range(b - 4, g, -4):
        p.box(x0 - 1, k, 0, x0, k + 1, 4, *WD); p.box(x1, k, 0, x1 + 1, k + 1, 4, *WD)
    p.box(x0 - 1, b + .25, 2, x1 + 1, b + .75, 3, *WD, bottom=True)                      # rails
    p.box(x0 - 1, g - .75, 2, -gate, g - .25, 3, *WD, bottom=True); p.box(gate, g - .75, 2, x1 + 1, g - .25, 3, *WD, bottom=True)
    p.box(x0 - .75, g - 1, 2, x0 - .25, b + 1, 3, *WD, bottom=True); p.box(x1 + .25, g - 1, 2, x1 + .75, b + 1, 3, *WD, bottom=True)
    for gx in (-gate, gate - 1): p.box(gx, g - 1, 0, gx + 1, g, 7, *RD)                  # kungfu gate
    p.box(-gate - 1, g - 1, 7, gate + 1, g, 8, *RD, bottom=True)
    p.box(-gate - 2, g - 1.5, 8, gate + 2, g + .5, 8.5, P['dark'], studs=False, bottom=True)
    for gx in (-gate - 3, gate + 1): p.box(gx, g - 1.5, 8.5, gx + 2, g + .5, 9.5, *GD, bottom=True)
    p.box(-gate, g - 1.5, 8.5, gate, g + .5, 9, P['dark'], studs=False)
    p.box(-3, g - .8, 9, 3, g - .2, 12, P['gold'], studs=False)                          # capacity sign: text by SurfaceGui on the board
    p.box(-2.7, g - .9, 9.3, 2.7, g - .8, 11.7, P['dark'], studs=False)
    if slots is None: slots = [(0, 12), (-12, 6), (-4, 6), (4, 6), (12, 6), (-12, -5), (-4, -5), (4, -5), (12, -5), (-5, -11), (5, -11)]
    for sx, sy in slots: p.box(sx - 1, sy - 1, .25, sx + 1, sy + 1, .33, P['slotA'], P['slotB'], 1)
    return p


def train_wall(name='TrainWall1', a='stoneA', b='white', t=('redA', 'redB')):
    """Training wall 6 x 1 x 6 with a brick bullseye on the front (-Y). Other tiers: same shape, other colours."""
    p = Piece(name); p.box(-3, -.5, 0, 3, .5, 6, P[a], P[b], 1)
    for i in range(6):
        for k in range(6):
            dd = math.hypot(i - 2.5, k - 2.5)
            if dd < .8 or 1.6 <= dd < 2.6: p.box(i - 3, -.65, k, i - 2, -.5, k + 1, P[t[0]], P[t[1]], 1)
    return p


def upgrade_pad(r=2.05):
    p = Piece('UpgradePad'); p.disc(r, 0, .4, P['yel'], P['gold']); return p


def sell_stall():
    p = Piece('SellStall'); WD = (P['woodA'], P['woodB'], 1); DK = (P['woodD'], P['woodE'], 1)
    for px, py in ((-3, 1), (2, 1), (-3, -2), (2, -2)): p.box(px, py, 0, px + 1, py + 1, 5, *WD)
    p.box(-3, -2, 0, 3, -1, 2, *DK); p.box(-2, 1, 0, 2, 2, 4, *DK)
    for j in range(6):
        for i in range(8):
            p.box(i - 4, 2 - j, 6 - j * .5, i - 3, 3 - j, 7 - j * .5, P['redA'] if i % 2 == 0 else P['white'], bottom=True)
    p.box(-3, 2.2, 7, 3, 2.8, 9, P['gold'], studs=False); p.box(-2.7, 2.1, 7.3, 2.7, 2.2, 8.7, P['dark'], studs=False)   # SELL board
    return p


def kick_pad(w=34, d=6):
    """Kick pad; +Y is the lane side (white Neon edge there)."""
    p = Piece('KickPad'); p.box(-w / 2, -d / 2, 0, w / 2, d / 2, .25, P['padA'], P['padB'], 2)
    p.nbox(-w / 2, d / 2, 0, w / 2, d / 2 + .5, .45, '#FFFFFF'); return p


def pedestal():
    p = Piece('Pedestal'); p.box(-1, -1, 0, 1, 1, 2, P['white'], P['whiteB'], 1); return p


def house(name='Shop', hw=8, hd=8, H=9, roof=('redA', 'redB'), wall=('cream', 'creamB'), sign=True, shelf=True):
    """Brick house, open front at -Y. hw, hd = half width / half depth of the floor, H = wall height. sign = dark board over the
    entrance (text by SurfaceGui). shelf = three display pedestals inside the entrance."""
    p = Piece(name); z1 = .5 + H; WL = (P[wall[0]], P[wall[1]], 2); RF = (P[roof[0]], P[roof[1]], 1); GD = (P['gold'], P['goldB'], 1)
    p.box(-hw, -hd, 0, hw, hd, .5, P['woodA'], P['woodB'], 2); p.box(-hw, hd - 1, .5, hw, hd, z1, *WL)
    for xa, xb, pa, pb in ((hw - 1, hw, hw - 2, hw), (-hw, -hw + 1, -hw, -hw + 2)):
        p.box(xa, -hd + 6, .5, xb, hd - 1, z1, *WL); p.box(pa, -hd, .5, pb, -hd + 2, z1, *RF)
    for k, ins in enumerate((0, 2, 4, 6)):
        c = (roof[1], roof[0]) if k % 2 == 0 else roof
        p.box(-hw - 2 + ins, -hd - 2 + ins, z1 + k, hw + 2 - ins, hd + 2 - ins, z1 + k + 1, P[c[0]], P[c[1]], 2, bottom=True)
    for cx in (-hw - 2, hw + 2):
        for cy in (-hd - 2, hd + 2): p.box(cx - 1, cy - 1, z1 + 1, cx + 1, cy + 1, z1 + 2, *GD, bottom=True)
    p.box(-2, -4, z1 + 4, 2, 4, z1 + 5, *GD)
    if sign:
        p.box(-hw + 1, -hd - 3, z1 + 1, hw - 1, -hd - 2, z1 + 5, P['dark'], P['darkB'], 1)
        for z in (z1 + .5, z1 + 5): p.box(-hw + .5, -hd - 3.3, z, hw - .5, -hd - 2, z + .5, P['gold'], studs=False, bottom=True)
    if shelf:
        for px in (-4, 0, 4): p.box(px - 1, -hd + 3, .5, px + 1, -hd + 5, 2.5, P['white'], P['whiteB'], 1)
    return p


def drips(p, axis, fixed, a0, a1, ztop, sign, pal, rng):
    """Jagged grass overhang on a cliff face. axis 'x': the face runs along x at y = fixed; sign = outward normal (+1 / -1)."""
    a = a0; depth = rng.choice((2, 4))
    while a < a1:
        w = min(rng.choice((2, 2, 4)), a1 - a); depth = max(2, min(6, depth + rng.choice((-2, 0, 2, 2, -2))))
        t0, t1 = (fixed, fixed + .3) if sign > 0 else (fixed - .3, fixed)
        if axis == 'x': p.box(a, t0, ztop - depth, a + w, t1, ztop, pal[0], pal[1], 2)
        else: p.box(t0, a, ztop - depth, t1, a + w, ztop, pal[0], pal[1], 2)
        a += w


def start_area(X=136, Yb=-96, bank=60, h=8, name='StartArea', seed=11):
    """Plaza ground from x = -X..X, y = Yb..0 (y = 0 is the kick line, the lane starts at +Y) with cliffs h studs high on the
    left, right and back. All of X, Yb, bank must be multiples of 4 so the checker lines up."""
    p = Piece(name); rng = random.Random(seed); T = (P['topA'], P['topB'])
    p.box(-X, Yb, -2, X, 0, 0, P['grassA'], P['grassB'], 4)
    for xa, xb, ya, yb in ((-X - bank, -X, Yb - bank, 0), (X, X + bank, Yb - bank, 0), (-X, X, Yb - bank, Yb)):
        p.box(xa, ya, 0, xb, yb, h, P['dirtA'], P['dirtB'], 4, top=(T[0], T[1], 4))
    drips(p, 'x', Yb, -X, X, h, 1, T, rng); drips(p, 'y', -X, Yb, 0, h, 1, T, rng); drips(p, 'y', X, Yb, 0, h, -1, T, rng)
    return p


def test_ground():
    p = Piece('TestGround'); p.box(-16, -16, -2, 16, 16, 0, P['grassA'], P['grassB'], 4)
    p.box(-16, 16, 0, 16, 24, 8, P['dirtA'], P['dirtB'], 4, top=(P['topA'], P['topB'], 4)); drips(p, 'x', 16, -16, 16, 8, -1, (P['topA'], P['topB']), random.Random(3))
    return p


TESTS = (tree, bamboo, lantern, rock, flag, cloud, pitch, train_wall, upgrade_pad, sell_stall, kick_pad, pedestal, house, start_area, test_ground)


def selftest():
    """One line per piece. The numbers must equal the table that came with this script (same on every machine)."""
    for fn in TESTS: p = fn(); print('KKB', p.name, p.stats())


def export_fbx(pieces, path):
    """Builds the pieces at the origin and writes one FBX (same settings as kk2/kk3). Returns the object names."""
    for o in bpy.context.view_layer.objects: o.select_set(False)
    obs = [o for p in pieces for o in p.build()]
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=0.01, apply_unit_scale=True, colors_type='SRGB', mesh_smooth_type='FACE')
    return [o.name for o in obs]
# END-OF-BRICKKIT
