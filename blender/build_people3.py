# People and backdrop in STYLE v1 (batch AC13), built with kk3_kit. Same names and origins as the map v1 modules they replace.
#   PlayerTorso / PlayerHead / PlayerArmLeft / PlayerArmRight / PlayerLegLeft / PlayerLegRight / PitchBall: the footballers on the mini pitches.
#     Normal human proportions (same block sizes as before), rounded, thin ink outline 0.045. The torso and the sleeves are white so the game
#     tints them with the club colour; the legs carry white shorts and socks (tinted towards the secondary colour), the head keeps its own colours.
#   Spectator_A / _B / _C: one row of 9 simple rounded spectators (A standing, B arms up, C mixed), shirts in the style palette, NO outline (far away).
#   MountainBackdrop: soft round hills, light green and light blue, no outline.
# Blender (x, y, z) -> Roblox (-x, z, y); front = Blender -Y.   Run: blender -b --factory-startup -P build_people3.py
import bpy, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kk3_kit import Kit3, PAL, export, tris  # noqa: E402

P = PAL
WH = (0xFF, 0xFF, 0xFF)
SKIN = (0xF2, 0xC0, 0x94)
HAIR = (0x4A, 0x32, 0x28)
BOOT = (0x2A, 0x24, 0x40)
OL = 0.045


def torso():
    k = Kit3("PlayerTorso", OL)
    k.box(WH, (0, 0, 0), (1.96, 0.98, 1.96), bevel=0.3)
    k.box((0xE6, 0xE6, 0xEC), (0, 0, -0.82), (2.0, 1.02, 0.3), bevel=0.1)  # hem band
    return k.finish()


def head():
    k = Kit3("PlayerHead", OL)
    k.box(SKIN, (0, 0, 0), (1.16, 1.16, 1.16), bevel=0.32)
    k.box(HAIR, (0, 0.08, 0.42), (1.22, 1.12, 0.4), bevel=0.16)
    for sx in (-1, 1):
        k.ball(P["ink"], (sx * 0.26, -0.58, 0.02), 0.09, sub=1)
    return k.finish()


def arm(name):
    k = Kit3(name, OL)
    k.box(WH, (0, 0, 0.55), (0.84, 0.84, 0.86), bevel=0.24)  # sleeve
    k.box(SKIN, (0, 0, -0.3), (0.7, 0.7, 1.0), bevel=0.22)
    return k.finish()


def leg(name):
    k = Kit3(name, OL)
    k.box(WH, (0, 0.16, 0.66), (0.9, 0.88, 0.66), bevel=0.2)  # shorts
    k.box(SKIN, (0, 0.16, 0.14), (0.7, 0.7, 0.5), bevel=0.18)
    k.box(WH, (0, 0.16, -0.42), (0.74, 0.74, 0.66), bevel=0.2)  # sock
    k.box(BOOT, (0, -0.04, -0.84), (0.84, 1.16, 0.3), bevel=0.12)  # boot, toe forward
    return k.finish()


def pitch_ball():
    k = Kit3("PitchBall", OL)
    k.ball(WH, (0, 0, 0), 0.92, sub=2)
    for d in ((0, 0, 1), (0, 0, -1), (0.89, 0, 0.45), (-0.89, 0, 0.45), (0.28, 0.85, 0.45), (0.28, -0.85, 0.45), (-0.28, 0.85, -0.45), (-0.28, -0.85, -0.45), (0.72, 0.53, -0.45), (0.72, -0.53, -0.45)):
        k.ball(P["ink"], (d[0] * 0.8, d[1] * 0.8, d[2] * 0.8), 0.24, sub=1)
    return k.finish()


SHIRTS = [P["roof_red"], P["roof_teal"], P["gold"], P["leaf"], P["zone"], P["cream"], P["blossom"], (0x6F, 0xE3, 0xFF)]


def spectators(name, pose_of):
    k = Kit3(name, 0)
    for i in range(9):
        x = -16 + i * 4
        shirt = SHIRTS[(i * 3 + len(name)) % len(SHIRTS)]
        pose = pose_of(i)
        k.box(P["navy"], (x, 0, 0.5), (1.3, 0.62, 1.0), bevel=0)  # legs (batch AD1: no bevels on the rows, they are far away and many)
        k.box(shirt, (x, 0, 1.55), (1.5, 0.66, 1.25), bevel=0)  # body
        k.ball(SKIN, (x, 0, 2.62), 0.5, sub=1)
        for sx in (-1, 1):
            if pose == 0:  # arms down
                k.beam(shirt, (x + sx * 0.92, 0, 2.0), (x + sx * 1.0, 0, 1.1), 0.36, 0.36, bevel=0)
            elif pose == 1:  # arms up
                k.beam(shirt, (x + sx * 0.9, 0, 2.0), (x + sx * 1.25, 0, 3.1), 0.36, 0.36, bevel=0)
            else:  # clapping in front
                k.beam(shirt, (x + sx * 0.9, 0, 2.0), (x + sx * 0.3, -0.6, 2.2), 0.36, 0.36, bevel=0)
    return k.finish()


def mountains():
    k = Kit3("MountainBackdrop", 0)
    g1, g2, b1, b2 = (0xA8, 0xE6, 0x9A), (0x8F, 0xD9, 0x8A), (0xA9, 0xD8, 0xF5), (0x8F, 0xC6, 0xEE)
    for c, r, sq, col in (((-70, 20, 0), 46, (1.2, 0.7, 1.0), b2), ((40, 30, 0), 60, (1.2, 0.7, 0.98), b1), ((110, 10, 0), 34, (1.2, 0.8, 0.9), b2),
                          ((-30, -10, 0), 36, (1.4, 0.8, 0.8), g1), ((60, -20, 0), 30, (1.5, 0.8, 0.7), g2), ((-95, -15, 0), 24, (1.4, 0.9, 0.8), g2), ((5, -30, 0), 20, (1.6, 0.8, 0.7), g1)):
        k.ball(col, c, r, squash=sq, sub=2)
    return k.finish()


def roblox_box(objs):
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    return "size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f)" % (s[0], s[2], s[1], -c[0], c[2], c[1])


flat = []
x = 0.0
for fn in (torso, head, lambda: arm("PlayerArmLeft"), lambda: arm("PlayerArmRight"), lambda: leg("PlayerLegLeft"), lambda: leg("PlayerLegRight"), pitch_ball,
           lambda: spectators("Spectator_A", lambda i: 0), lambda: spectators("Spectator_B", lambda i: 1), lambda: spectators("Spectator_C", lambda i: 2 if i % 2 else 1), mountains):
    objs = fn()
    if objs[0]["kk_piece"] == "MountainBackdrop":  # hills are cut flat at the ground: drop everything below z = 0
        for o in objs:
            for v in o.data.vertices:
                if v.co.z < 0:
                    v.co.z = 0
    print("PEOPLE3\t%s = { %s }, -- %d tris" % (objs[0]["kk_piece"], roblox_box(objs), tris(objs)))
    flat += objs
export(flat, os.path.join(HERE, "style3_fbx", "KK3_People.fbx"))
for o in flat:
    o.location.x = x
    x += 6
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "people3.blend"))
