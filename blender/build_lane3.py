# Kick lane pieces in STYLE v1 (batch AC10), built with kk3_kit. Same names, origins and footprints as the pieces they replace:
#   GrassLane (map v1 module, 300 x 40 tile, grass surface at the origin), Stand (map v1 module), WallPillar (the mark post, tinted with the club colour),
#   Wall_Brick_Full and Frame_Boss (The Wall and its frame, built at their FINAL in-game size: 120 x 64 wall; the game stretches the
#   template to that size, so the data tables carry the size divided by the stretch).
# Blender (x, y, z) -> Roblox (-x, z, y); front = Blender -Y (Roblox -Z, the side the ball comes from).
# Run: blender -b --factory-startup -P build_lane3.py
import bpy, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kk3_kit import Kit3, PAL, export, tris  # noqa: E402

P = PAL


def grass_lane():
    k = Kit3("GrassLane", 0)
    k.box(P["grass2"], (0, 0, -0.51), (300, 40, 0.98), bevel=0)  # the grass surface is at the module origin (z = 0), like the old tile
    for i in range(4):  # stripes across the lane, 10 studs each along the kick direction
        y0 = -20 + i * 10
        k.flat(P["grass"] if i % 2 == 0 else P["grass2"], [(-150, y0, 0.0), (150, y0, 0.0), (150, y0 + 10, 0.0), (-150, y0 + 10, 0.0)])
    for sx in (-1, 1):
        k.line(P["chalk"], (sx * 50, -20), (sx * 50, 20), 0.7, 0.03)  # touch lines of the lane
        for i in range(4):  # a tick every 10 studs
            y = max(-20 + i * 10, -19.775)
            k.line(P["chalk"], (sx * 50, y), (sx * 45, y), 0.45, 0.03)
    return k.finish()


def stand():
    k = Kit3("Stand", 0.12)
    for i in range(4):  # four chunky terraces rising towards the back
        k.box(P["navy"] if i % 2 == 0 else P["cream"], (0, 1.0 + i * 2.9, 1.1 + i * 1.25), (39.6, 3.2, 2.2 + i * 2.5), bevel=0.25)
    k.box(P["wood_d"], (0, 12.5, 5.9), (40.0, 1.4, 11.6), bevel=0.3)  # back wall
    k.box(P["roof_red"], (0, 12.3, 11.2), (40.2, 1.9, 1.0), bevel=0.3)  # red top rail
    return k.finish()


def wall_pillar():
    """mark post: near-white so the game can tint it with the club colour; flat front panel for the distance sign (26.5 up)"""
    k = Kit3("WallPillar", 0.16)
    wh, cr = P["white"], P["cream"]
    k.box(cr, (0, 0, 1.5), (10.2, 4.8, 3.0), bevel=0.6)
    k.box(wh, (0, 0, 17.0), (7.6, 4.3, 28.0), bevel=0.8)
    k.box(cr, (0, 0, 9.0), (8.4, 4.7, 1.4), bevel=0.3)
    k.box(cr, (0, 0, 32.2), (10.0, 4.8, 2.4), bevel=0.7)
    k.ball(wh, (0, 0, 33.6), 1.75, squash=(1, 1, 1), sub=1)
    return k.finish()


def the_wall():
    """The Wall: giant cartoon bricks on a mortar slab, rounded cap. 120 wide, 64 tall."""
    k = Kit3("Wall_Brick_Full", 0.2)
    k.box(P["mortar"], (0, 0, 31.0), (119.6, 2.4, 62.0), bevel=0.3)
    rows, bw = 6, 20.0
    rh = 61.0 / rows
    for r in range(rows):
        z = 0.6 + rh * (r + 0.5)
        off = 0 if r % 2 == 0 else bw / 2
        x = -60 + (0 if off == 0 else -off)
        i = 0
        while x < 60 - 0.01:
            x0, x1 = max(x, -60), min(x + bw, 60)
            if x1 - x0 > 1:
                col = P["brick"] if (i + r) % 2 == 0 else P["brick2"]
                k.box(col, ((x0 + x1) / 2, -1.25, z), (x1 - x0 - 0.9, 1.1, rh - 0.9), bevel=0.45)  # bricks on the face the ball comes from
            x += bw
            i += 1
    k.box(P["cream"], (0, 0, 62.7), (119.8, 4.4, 2.6), bevel=1.0)  # rounded cap
    return k.finish()


def wall_frame():
    """frame of The Wall at its final size: two fat round pillars with golden balls and a curved beam over the wall"""
    k = Kit3("Frame_Boss", 0.2)
    for sx in (-1, 1):
        px = sx * 63.0
        k.cyl(P["stone"], (px, 0, 0), 5.6, 5.0, 3.0, n=10, bevel=0.5)
        k.cyl(P["roof_red"], (px, 0, 3.0), 3.4, 3.0, 66.0, n=10, bevel=0.4)
        k.cyl(P["gold"], (px, 0, 30.0), 3.7, 3.7, 1.6, n=10, bevel=0.3)
        k.cyl(P["gold"], (px, 0, 62.0), 3.9, 3.9, 1.8, n=10, bevel=0.3)
        k.ball(P["gold"], (px, 0, 72.4), 3.6, sub=1)
    n = 10
    def arc(i):
        u = -1 + 2 * i / n
        return (u * 64.0, 0, 67.0 + 7.0 * (1 - u * u))
    for i in range(n):
        k.beam(P["roof_red"], arc(i), arc(i + 1), 3.6, 3.4, bevel=0.5)
    for i in (2, 5, 8):
        p = arc(i)
        k.ball(P["gold"], (p[0], 0, p[2] + 3.2), 1.9, sub=1)
    return k.finish()


def roblox_box(objs, div=(1, 1, 1)):
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    return "size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f)" % (s[0] / div[0], s[2] / div[1], s[1] / div[2], -c[0] / div[0], c[2] / div[1], c[1] / div[2])


flat = []
x = 0.0
for fn, div in ((grass_lane, (1, 1, 1)), (stand, (1, 1, 1)), (wall_pillar, (1, 1, 1)), (the_wall, (1, 1, 3)), (wall_frame, (1.2, 1.6, 1))):
    objs = fn()
    print("LANE3", objs[0]["kk_piece"], "= {", roblox_box(objs, div), ", tris = %d }," % tris(objs))
    flat += objs
export(flat, os.path.join(HERE, "style3_fbx", "KK3_Lane.fbx"))
for o in flat:
    o.location.x = x
    x += 140
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "lane3.blend"))
