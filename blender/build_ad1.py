# Batch AD1 pieces, built with kk3_kit:
#   LaneFloor   300 x 2,000 lane floor (grass surface at the origin, 10-stud stripes, chalk touch lines and ticks every 10 studs):
#               three of them cover 6,000 studs, so the lane never shows a gap however far the ball flies. No outline.
#   EquipSign   big 3D shop sign: dark wood board in a golden frame on two posts; the flat "sign" group carries the text EQUIPMENT (SurfaceGui).
#   Pillar3     effect mesh: soft tapering light pillar, 1 wide x 2 tall along Roblox +Y (same convention as the other effect meshes), no outline.
# Blender (x, y, z) -> Roblox (-x, z, y); front = Blender -Y.   Run: blender -b --factory-startup -P build_ad1.py
import bpy, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kk3_kit import Kit3, PAL, export, tris  # noqa: E402

P = PAL


def lane_floor():
    k = Kit3("LaneFloor", 0)
    k.box(P["grass2"], (0, 0, -0.51), (300, 2000, 0.98), bevel=0)
    for i in range(200):
        y0 = -1000 + i * 10
        if i % 2 == 0:  # the slab top is the darker stripe; only the lighter stripes are drawn
            k.flat(P["grass"], [(-150, y0, 0.0), (150, y0, 0.0), (150, y0 + 10, 0.0), (-150, y0 + 10, 0.0)])
        for sx in (-1, 1):
            k.line(P["chalk"], (sx * 50, y0 + 0.2), (sx * 45, y0 + 0.2), 0.45, 0.03)
    for sx in (-1, 1):
        k.line(P["chalk"], (sx * 50, -1000), (sx * 50, 1000), 0.7, 0.03)
    return k.finish()


def equip_sign():
    k = Kit3("EquipSign", 0.14)
    for sx in (-1, 1):
        k.cyl(P["wood_d"], (sx * 9.2, 0, 0), 0.7, 0.6, 9.6, n=8, bevel=0.2)
        k.ball(P["gold"], (sx * 9.2, 0, 10.2), 0.9, sub=1)
    k.box(P["gold"], (0, 0, 7.0), (20.4, 1.0, 5.4), bevel=0.4)
    k.box((0x3A, 0x24, 0x18), (0, -0.2, 7.0), (19.0, 1.0, 4.2), bevel=0.2)
    k.flat_sign = True
    # the text plate: a flat quad just in front of the board, facing -Y
    k.box((0x3A, 0x24, 0x18), (0, -0.74, 7.0), (18.2, 0.06, 3.6), bevel=0, glow="sign")
    return k.finish()


def pillar():
    k = Kit3("Pillar3", 0)
    k.cyl(P["white"], (0, 0, -1), 0.5, 0.32, 2.0, n=10, bevel=0)
    return k.finish()


def roblox_box(objs):
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    return "size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f)" % (s[0], s[2], s[1], -c[0], c[2], c[1])


flat = []
for fn in (lane_floor, equip_sign, pillar):
    objs = fn()
    print("AD1\t%s = { %s }, -- %d tris, meshes %s" % (objs[0]["kk_piece"], roblox_box(objs), tris(objs), [o.name for o in objs]))
    flat += objs
export(flat, os.path.join(HERE, "style3_fbx", "KK3_AD1.fbx"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ad1.blend"))
