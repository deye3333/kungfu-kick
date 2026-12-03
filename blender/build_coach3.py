# Coach in STYLE v1 (batch AC9): the three meshes of the code-animated Coach (legs, body, head) rebuilt with kk3_kit.
# Orange gi, black belt, white headband. Same origins as the old item meshes: legs and body = the ground under the feet, head = the neck (4.0 up).
# Blender (x, y, z) -> Roblox (-x, z, y); the Coach faces Blender -Y (Roblox -Z).
# Run: blender -b --factory-startup -P build_coach3.py
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kk3_kit import Kit3, PAL, export, tris  # noqa: E402

P = PAL
GI = (0xFF, 0x8A, 0x2E)
GI_D = (0xE8, 0x6A, 0x1C)
SKIN = (0xF2, 0xC0, 0x94)
HAIR = (0x3A, 0x2A, 0x24)
BELT = (0x24, 0x20, 0x38)
OL = 0.06


def legs():
    k = Kit3("Coach_Legs", OL)
    for sx in (-1, 1):
        k.box(GI, (sx * 0.5, 0.1, 1.15), (0.86, 0.9, 1.7), bevel=0.18)  # trouser leg
        k.box(GI_D, (sx * 0.5, 0.1, 0.42), (0.94, 0.98, 0.24), bevel=0.08)  # cuff
        k.box(BELT, (sx * 0.5, -0.08, 0.16), (0.88, 1.2, 0.32), bevel=0.12)  # shoe
    return k.finish()


def body():
    k = Kit3("Coach_Body", OL)
    k.box(GI, (0, 0.1, 3.0), (2.0, 1.1, 2.0), bevel=0.3)  # torso
    k.box(BELT, (0, 0.1, 2.25), (2.08, 1.18, 0.34), bevel=0.1)  # black belt
    k.box(BELT, (0.3, -0.52, 1.98), (0.3, 0.16, 0.6), bevel=0.06)  # belt tails
    k.box(BELT, (-0.05, -0.52, 2.02), (0.3, 0.16, 0.5), bevel=0.06)
    k.beam(P["cream"], (-0.55, -0.5, 3.95), (0.1, -0.5, 2.5), 0.22, 0.14, bevel=0.05)  # lapels (V)
    k.beam(P["cream"], (0.55, -0.5, 3.95), (-0.1, -0.5, 2.5), 0.22, 0.14, bevel=0.05)
    for sx in (-1, 1):  # folded arms across the chest
        k.box(GI, (sx * 0.92, -0.2, 3.35), (0.5, 0.9, 0.9), bevel=0.2)
        k.beam(GI, (sx * 0.9, -0.75, 3.15 + sx * 0.12), (-sx * 0.35, -0.95, 3.15 + sx * 0.12), 0.5, 0.5, bevel=0.2)
        k.ball(SKIN, (-sx * 0.5, -1.0, 3.15 + sx * 0.12), 0.3, sub=1)
    return k.finish()


def head():
    k = Kit3("Coach_Head", OL)
    k.box(SKIN, (0, 0, 0.7), (1.4, 1.4, 1.4), bevel=0.3)
    k.box(HAIR, (0, 0.12, 1.3), (1.5, 1.34, 0.42), bevel=0.18)  # hair
    k.box(P["white"], (0, 0, 1.02), (1.5, 1.5, 0.24), bevel=0.06)  # headband
    k.beam(P["white"], (0.2, 0.74, 1.02), (0.5, 0.95, 0.55), 0.2, 0.08, bevel=0.03)  # knot tails at the back
    k.beam(P["white"], (0.1, 0.74, 1.02), (0.05, 0.95, 0.5), 0.2, 0.08, bevel=0.03)
    for sx in (-1, 1):
        k.ball(P["ink"], (sx * 0.32, -0.7, 0.72), 0.11, sub=1)  # eyes
        k.beam(HAIR, (sx * 0.5, -0.72, 0.95 - 0.02), (sx * 0.14, -0.72, 0.88), 0.1, 0.08, bevel=0.02)  # stern brows
    k.box(HAIR, (0, -0.72, 0.38), (0.7, 0.1, 0.16), bevel=0.05)  # moustache
    return k.finish()


def roblox_box(objs):
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    return "size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f)" % (s[0], s[2], s[1], -c[0], c[2], c[1])


flat = []
for fn in (legs, body, head):
    objs = fn()
    print("ITEM", objs[0]["kk_piece"], "= {", roblox_box(objs), ", tris = %d }," % tris(objs))
    flat += objs
out = os.path.join(HERE, "style3_fbx")
export(flat, os.path.join(out, "KK3_Coach.fbx"))
x = 0.0
for o in flat:
    o.location.x = x
    x += 1.2
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "coach3.blend"))
