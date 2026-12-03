# STYLE v1 effect meshes (batch AC11), built with kk3_kit. White / cream so the game tints them through MeshPart.Color.
#   Puff3    round cartoon dust puff (about 1 x 1 x 1), ink outline
#   Star3    chunky five-point star (about 1 across), ink outline
#   WindArc3 curved tapered wind streak, 2 tall along Roblox +Y (same convention as the old WindStreak cone), no outline (it is stretched thin)
# Run: blender -b --factory-startup -P build_vfx3.py
import bpy, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kk3_kit import Kit3, PAL, export, tris  # noqa: E402

WH = PAL["white"]


def puff():
    k = Kit3("Puff3", 0.05)
    for c, r in (((0, 0, 0), 0.34), ((0.26, 0.05, 0.08), 0.24), ((-0.24, -0.06, 0.1), 0.25), ((0.02, 0.1, 0.27), 0.22), ((-0.04, -0.2, -0.18), 0.2)):
        k.ball(WH, c, r, sub=1)
    return k.finish()


def star():
    k = Kit3("Star3", 0.05)
    k.ball(WH, (0, 0, 0), 0.26, squash=(1, 0.62, 1), sub=1)
    for i in range(5):
        a = math.pi / 2 + i * 2 * math.pi / 5
        tip = (0.5 * math.cos(a), 0, 0.5 * math.sin(a))
        k.rod(WH, (0.08 * math.cos(a), 0, 0.08 * math.sin(a)), tip, 0.2, 0.04, n=5, bevel=0)
    return k.finish()


def wind_arc():
    k = Kit3("WindArc3", 0)
    n = 5
    def pt(i):
        u = i / n
        return (0.22 * math.sin(u * math.pi), 0, -1 + 2 * u)
    for i in range(n):
        r0, r1 = 0.3 * (1 - i / n) + 0.04, 0.3 * (1 - (i + 1) / n) + 0.04
        k.rod(WH, pt(i), pt(i + 1), r0, r1, n=5, bevel=0)
    return k.finish()


flat = []
x = 0.0
for fn in (puff, star, wind_arc):
    objs = fn()
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    print("VFX3", objs[0]["kk_piece"], tris(objs), [round(hi[i] - lo[i], 3) for i in range(3)])
    flat += objs
export(flat, os.path.join(HERE, "style3_fbx", "KK3_Vfx.fbx"))
for o in flat:
    o.location.x = x
    x += 2
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "vfx3.blend"))
