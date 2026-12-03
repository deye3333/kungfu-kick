# build_fx_impact.py -- batch AF2: the meshes of the GROUND IMPACT effect (client\ImpactFX.lua), all in ONE FBX.
# Run headless:  blender -b --factory-startup -P F:\KungfuKick\blender\brick\build_fx_impact.py
# Output: roblox_assets\brick\KKB_FX_Impact.fbx (templates are built from it by tools\BuildImpactFX.lua).
#   stud pieces, white vertex colour, NEVER scaled, coloured in game with MeshPart.Color:
#     FXBrick1 1x1x1, FXBrick2 2x2x1, FXPillar 2x2x4 (stud texture), FXChip 0.5 cube (no studs)
#   unit pieces, white, scaled in game through MeshPart.Size (group "fx": no texture, material and colour set in game):
#     FXCrack  jagged ridge, 1 long (Blender +Y = Roblox +Z), 1 wide, 1 high        FXRing   flat ring, radius 1, 24 segments
#     FXDome   faceted half dome shell, radius 1 (seen from both sides)             FXColumn 8-sided column shell, radius 1, 1 high
#     FXDust   cube of 1                                                             FXDirt   flat disc, radius 1, 24 sides
import sys, bpy, math
sys.path.insert(0, r'F:\KungfuKick\blender\brick')
bpy.ops.wm.read_factory_settings(use_empty=True)
import brickkit as K

OUT = r'F:\KungfuKick\roblox_assets\brick'
W = '#FFFFFF'


class Raw:
    """A free-form white mesh (group "fx"): verts + faces of any size."""
    def __init__(s, name): s.name = name; s.v = []; s.f = []

    def face(s, *pts):
        i = len(s.v); s.v.extend(pts); s.f.append(tuple(range(i, i + len(pts))))

    def build(s, coll=None):
        me = bpy.data.meshes.new('KKB_%s__fx' % s.name); me.from_pydata(s.v, [], s.f); me.update()
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', [K.FLAT[i % 2] for i in range(len(me.loops) * 2)])
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', [1.0] * (len(me.loops) * 4))
        ob = bpy.data.objects.new(me.name, me); (coll or bpy.context.scene.collection).objects.link(ob)
        return [ob]


def brick(name, hw, h, studs=True):
    p = K.Piece(name); p.box(-hw, -hw, 0, hw, hw, h, W, studs=studs, bottom=True); return p


def crack():
    # a ridge with a zigzag crest, wide at the start, a point at the end; counter-clockwise faces seen from outside
    p = Raw('FXCrack'); xs = (0.0, 0.22, -0.18, 0.12, -0.08, 0.0); n = len(xs) - 1
    for i in range(n):
        y0, y1 = i / n, (i + 1) / n; w0, w1 = 0.5 * (1 - y0 * 0.85), 0.5 * (1 - y1 * 0.85)
        h0, h1 = 1.0 - 0.5 * y0, 1.0 - 0.5 * y1
        if i == n - 1: w1, h1 = 0.0, 0.25
        c0, c1 = (xs[i], y0, h0), (xs[i + 1], y1, h1)
        p.face((xs[i] + w0, y0, 0), (xs[i + 1] + w1, y1, 0), c1, c0)            # +X slope
        p.face((xs[i + 1] - w1, y1, 0), (xs[i] - w0, y0, 0), c0, c1)            # -X slope
    p.face((xs[0] - 0.5, 0, 0), (xs[0] + 0.5, 0, 0), (xs[0], 0, 1.0))           # start cap
    return p


def circle(r, z, n, i): a = 2 * math.pi * i / n; return (r * math.cos(a), r * math.sin(a), z)


def ring(n=24, r0=0.8, h=0.12):
    p = Raw('FXRing')
    for i in range(n):
        a, b = i, i + 1
        p.face(circle(1, h, n, a), circle(1, h, n, b), circle(r0, h, n, b), circle(r0, h, n, a))        # top
        p.face(circle(1, 0, n, a), circle(1, 0, n, b), circle(1, h, n, b), circle(1, h, n, a))          # outer wall
        p.face(circle(r0, 0, n, b), circle(r0, 0, n, a), circle(r0, h, n, a), circle(r0, h, n, b))      # inner wall
    return p


def dome(n=12, rings=4):
    p = Raw('FXDome')
    for j in range(rings):
        t0, t1 = math.pi / 2 * j / rings, math.pi / 2 * (j + 1) / rings
        for i in range(n):
            q = [circle(math.cos(t0), math.sin(t0), n, i), circle(math.cos(t0), math.sin(t0), n, i + 1),
                 circle(math.cos(t1), math.sin(t1), n, i + 1), circle(math.cos(t1), math.sin(t1), n, i)]
            if j == rings - 1: q = q[:3]
            p.face(*q); p.face(*[(x * .96, y * .96, z * .96) for x, y, z in reversed(q)])               # outside and inside
    return p


def column(n=8):
    p = Raw('FXColumn')
    for i in range(n):
        q = [circle(1, 0, n, i), circle(1, 0, n, i + 1), circle(1, 1, n, i + 1), circle(1, 1, n, i)]
        p.face(*q); p.face(*[(x * .94, y * .94, z) for x, y, z in reversed(q)])
    return p


def dirt(n=24, h=0.1):
    p = Raw('FXDirt')
    p.face(*[circle(1, h, n, i) for i in range(n)])
    for i in range(n): p.face(circle(1, 0, n, i), circle(1, 0, n, i + 1), circle(1, h, n, i + 1), circle(1, h, n, i))
    return p


def dust():
    p = Raw('FXDust'); a = .5
    for ax in range(3):
        for sg in (-1, 1):
            q = []
            for u, v in ((-a, -a), (a, -a), (a, a), (-a, a)):
                c = [0, 0, 0]; c[ax] = sg * a; c[(ax + 1) % 3] = u; c[(ax + 2) % 3] = v; q.append(tuple(c))
            p.face(*(q if sg > 0 else reversed(q)))
    return p


pieces = [brick('FXBrick1', .5, 1), brick('FXBrick2', 1, 1), brick('FXPillar', 1, 4), brick('FXChip', .25, .5, studs=False),
          crack(), ring(), dome(), column(), dust(), dirt()]
names = K.export_fbx(pieces, OUT + r'\KKB_FX_Impact.fbx')
total = 0
for nm in names:
    me = bpy.data.objects[nm].data; me.calc_loop_triangles(); t = len(me.loop_triangles); total += t
    xs, ys, zs = zip(*[v.co[:] for v in me.vertices])
    print('FX %-22s tris %4d size %.2f %.2f %.2f' % (nm, t, max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys)))
print('TRIS_TOTAL', total, 'MESHES', len(names))
bpy.ops.wm.save_as_mainfile(filepath=r'F:\KungfuKick\blender\brick\kk_fx_impact.blend')
