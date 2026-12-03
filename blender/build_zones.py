# Kungfu Kick: scenery of the 10 club zones along the kick lane (batch AC2). Built with the map v2 kit, then brought to STYLE v1 by kk3_post.stylize
# (batch AC10: bevel on the simple pieces, brighter colours, ink outline as an inverted hull -> the MeshParts must be single-sided).
# Run:  blender.exe -b --factory-startup -P build_zones.py   -> zones.blend + zones_report.json + zones_fbx/KK2_Zones.fbx (ONE file, every piece)
# Every piece is a set of meshes "KK2_<piece>__<group>" around the origin (centre of the base on the ground, front towards -Y);
# the template builder in Studio splits the single asset by mesh name. Groups "main" and "accent" are near-white: the game tints them
# with the two club colours (MeshPart.Color), so one gate / flag / lamp mesh serves all ten clubs.
# The big props stand BEHIND the stands (which are 11.8 studs tall), so they are tall and bold: 14 to 34 studs.
import bpy, bmesh, os, sys, math, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "map_v2"))
from kk2_kit import Kit, C  # noqa: E402
sys.path.insert(0, HERE)
from kk3_post import stylize  # noqa: E402  (STYLE v1 pass, batch AC10)

OUT = os.path.join(HERE, "zones_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
WHITE = (238, 238, 238)
P = dict(sand=(232, 204, 140), sand_d=(206, 172, 108), snow=(244, 248, 255), snow_d=(206, 220, 240), brick=(150, 70, 52), brick_d=(112, 50, 40),
         coal=(44, 42, 46), iron=(84, 90, 104), iron_l=(140, 148, 162), fire=(255, 150, 50), reef=(48, 50, 62), reef_l=(78, 82, 98),
         storm=(96, 104, 128), bolt=(255, 236, 110), sail=(244, 238, 222), thatch=(196, 160, 84), thatch_d=(160, 124, 60), palm=(64, 150, 84),
         palm_d=(44, 118, 70), rock=(150, 146, 140), sandstone=(214, 160, 100), sandstone_d=(182, 126, 76), cloud=(250, 250, 255), cloud_d=(214, 222, 244),
         glow=(255, 244, 190), water=(110, 196, 232), hull=(60, 92, 140), tent=(236, 222, 190), tent_d=(190, 72, 52))


def sh(col, s):
    return tuple(min(255, int(v * s)) for v in col)


def ring_pts(cx, cy, z, r, n, rot=0.0):
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n), z) for i in range(n)]


def cone(k, mat, col, c, r, h, n=8):
    k.cyl(mat, col, c, r, 0.02, h, n=n)


def gable(k, mat, col, c, w, d, h, over=0.6):
    """simple gabled roof along X: two sloping slabs meeting at a ridge; c = centre of the eaves line"""
    for s in (-1, 1):
        k.seg(mat, col, (c[0], c[1] + s * (d / 2 + over), c[2]), (c[0], c[1], c[2] + h), w + 2 * over, 0.45)


# ================================================================ generic club-coloured pieces
def zone_gate():
    """STYLE v1 cartoon gate spanning the lane at the start of a zone: fat round columns 116 apart, a curved beam (46 clear at the columns,
    higher in the middle), golden balls, and the sign board for the club name hanging in the middle"""
    k = Kit("ZoneGate", seed=101)
    half, clear = 58.0, 46.0
    for sx in (-1, 1):
        px = sx * half
        k.cyl("stone", C["stone_l"], (px, 0, 0), 6.2, 5.4, 2.6, n=12)
        k.cyl("stone", C["stone"], (px, 0, 2.6), 4.6, 4.2, 1.4, n=12)
        k.cyl("main", WHITE, (px, 0, 4.0), 3.3, 2.9, clear - 1.0, n=12)
        for z in (10.0, clear - 5):
            k.cyl("accent", WHITE, (px, 0, z), 3.7, 3.7, 1.8, n=12)
        k.cyl("accent", WHITE, (px, 0, clear + 3.0), 4.4, 3.6, 2.4, n=12)
        k.blob("gold", C["gold"], (px, 0, clear + 8.0), 3.4, sub=2, noise=0.0)
    n = 14
    def arc(i):  # curved beam: rises 9 studs towards the middle
        u = -1 + 2 * i / n
        return (u * (half + 4), 0, clear + 2.2 + 9.0 * (1 - u * u))
    for i in range(n):
        p0, p1 = arc(i), arc(i + 1)
        k.seg("main", WHITE, p0, p1, 4.4, 4.0)
        q0, q1 = (p0[0], 0, p0[2] + 3.4), (p1[0], 0, p1[2] + 3.4)
        k.seg("accent", WHITE, q0, q1, 3.0, 1.8)
    for i in (2, 4, 7, 10, 12):
        p = arc(i)
        k.blob("gold", C["gold"], (p[0], 0, p[2] + 5.6), 1.5, sub=1, noise=0.0)
    # sign board hanging under the beam (the game writes the club name on it), with a thick golden frame
    k.box("sign", (26, 30, 48), (0, 0, clear - 2.6), (46, 1.0, 7.0))
    for z in (clear - 6.5, clear + 1.3):
        k.box("gold", C["gold"], (0, 0, z), (48.4, 1.8, 1.2))
    for sx in (-1, 1):
        k.box("gold", C["gold"], (sx * 23.8, 0, clear - 2.6), (1.2, 1.8, 9.0))
        k.seg("wood", C["wood_d"], (sx * 18, 0, clear + 1.6), (sx * 18, 0, clear + 9.5), 1.0, 1.0)
    return k.finish()


def zone_flag():
    """tall flag by the lane edge: pole, club-coloured cloth and pennant"""
    k = Kit("ZoneFlag", seed=102)
    k.cyl("stone", C["stone_d"], (0, 0, 0), 1.0, 0.8, 0.7, n=8)
    k.cyl("wood", C["wood_d"], (0, 0, 0.7), 0.22, 0.18, 14.3, n=6)
    k.blob("gold", C["gold"], (0, 0, 15.2), 0.38, sub=1, noise=0.0)
    k.seg("wood", C["wood_d"], (0, 0, 14.2), (-3.4, 0, 14.2), 0.2, 0.2)
    n = 6
    for i in range(n):  # cloth in six strips with a slight wave
        z1 = 14.0 - i * 1.5
        sway = 0.25 * math.sin(i * 1.1)
        k.box("main", WHITE, (-1.75, sway, z1 - 0.75), (3.1, 0.14, 1.52))
    k.box("accent", WHITE, (-1.75, 0.1, 9.6), (3.3, 0.2, 0.7))
    k.box("accent", WHITE, (-1.75, 0.1, 13.6), (3.3, 0.2, 0.7))
    k.seg("accent", WHITE, (-0.4, 0.3, 5.0), (-1.75, 0.3, 3.4), 0.14, 1.2, 0.14, 0.1)
    k.seg("accent", WHITE, (-3.1, 0.3, 5.0), (-1.75, 0.3, 3.4), 0.14, 1.2, 0.14, 0.1)
    return k.finish()


def zone_lamp():
    """lane-edge lamp: stone post, club-coloured cap, glowing paper body"""
    k = Kit("ZoneLamp", seed=103)
    k.cyl("stone", C["stone_d"], (0, 0, 0), 0.9, 0.7, 0.6, n=8)
    k.cyl("stone", C["stone"], (0, 0, 0.6), 0.34, 0.3, 3.4, n=6)
    k.box("accent", WHITE, (0, 0, 4.15), (1.7, 1.7, 0.3))
    k.box("paper", C["paper"], (0, 0, 5.0), (1.2, 1.2, 1.4))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        k.box("wood", C["black"], (sx * 0.62, sy * 0.62, 5.0), (0.14, 0.14, 1.5))
    k.box("main", WHITE, (0, 0, 5.95), (2.3, 2.3, 0.45), top=0.5)
    k.blob("gold", C["gold"], (0, 0, 6.4), 0.22, sub=1, noise=0.0)
    return k.finish()


# ================================================================ zone 1: Bamboo Village
def z1_stilt_house():
    k = Kit("Z1StiltHouse", seed=111)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl("wood", C["bamboo_d"], (sx * 4.2, sy * 3.2, 0), 0.4, 0.36, 7.0, n=6)
    k.box("wood", C["wood_l"], (0, 0, 7.2), (10.5, 8.2, 0.5))  # floor
    for sx in (-1, 1):  # bamboo plank walls
        for i in range(7):
            k.box("wood", C["bamboo"] if i % 2 else C["bamboo_d"], (sx * 4.6, -3.0 + i * 1.0, 10.0), (0.4, 0.92, 5.2))
    for i in range(9):
        k.box("wood", C["bamboo"] if i % 2 else C["bamboo_d"], (-4.0 + i * 1.0, 3.5, 10.0), (0.92, 0.4, 5.2))
        if abs(-4.0 + i * 1.0) > 1.2:
            k.box("wood", C["bamboo_d"] if i % 2 else C["bamboo"], (-4.0 + i * 1.0, -3.5, 10.0), (0.92, 0.4, 5.2))
    k.box("wood", C["black"], (0, -3.3, 9.4), (2.2, 0.3, 4.0))  # doorway
    gable(k, "fabric", P["thatch"], (0, 0, 12.4), 11.5, 8.6, 5.0, over=1.4)
    k.seg("fabric", P["thatch_d"], (-6.6, 0, 17.4), (6.6, 0, 17.4), 1.0, 0.8)
    for i in range(6):  # ladder
        k.seg("wood", C["wood_d"], (-0.8, -4.2 - i * 0.55, 0.8 + i * 1.1), (0.8, -4.2 - i * 0.55, 0.8 + i * 1.1), 0.25, 0.25)
    for sx in (-1, 1):
        k.seg("wood", C["wood_d"], (sx * 0.9, -7.2, 0), (sx * 0.9, -3.8, 7.2), 0.3, 0.3)
    return k.finish()


def z1_mortar():
    k = Kit("Z1RiceMortar", seed=112)
    k.lathe("stone", C["stone"], (0, 0, 0), [(3.0, 0.0), (3.6, 1.6), (4.6, 5.0), (4.2, 5.4), (3.2, 5.4), (2.4, 2.4)], n=10)
    k.cyl("stone", C["stone_d"], (0, 0, 2.2), 2.4, 2.4, 0.3, n=10)
    k.seg("wood", C["wood"], (1.2, 0, 4.0), (5.5, 0, 14.5), 1.1, 1.1, 0.8, 0.8)  # pestle resting in the bowl
    k.cyl("wood", C["wood_d"], (5.0, 0, 13.2), 1.2, 1.0, 1.6, n=8)
    for i in range(5):  # bamboo clump beside it
        a = i * 1.3
        k.seg("wood", C["bamboo"] if i % 2 else C["bamboo_d"], (-6 + math.cos(a) * 1.2, 2 + math.sin(a) * 1.2, 0), (-6 + math.cos(a) * 2.6, 2 + math.sin(a) * 2.6, 16 + i * 1.5), 0.6, 0.6, 0.35, 0.35)
        k.blob("leaf", C["leaf_l"], (-6 + math.cos(a) * 2.8, 2 + math.sin(a) * 2.8, 16.5 + i * 1.5), 2.0, sub=1, squash=(1.2, 1.2, 0.6))
    return k.finish()


def z1_fence():
    k = Kit("Z1BambooFence", seed=113)
    for i in range(13):
        x = -9 + i * 1.5
        h = 9.0 + 1.6 * math.sin(i * 1.7)
        k.cyl("wood", C["bamboo"] if i % 2 else C["bamboo_d"], (x, 0, 0), 0.55, 0.5, h, n=6)
        cone(k, "wood", C["wood_l"], (x, 0, h), 0.5, 0.9, n=6)
    for z in (2.6, 6.8):
        k.seg("wood", C["wood"], (-10, -0.6, z), (10, -0.6, z), 0.5, 0.6)
    for sx in (-1, 1):
        k.cyl("wood", C["wood_d"], (sx * 10.4, 0, 0), 0.8, 0.7, 13.0, n=8)
        k.seg("fabric", C["red_cloth"], (sx * 10.4, -0.9, 12.4), (sx * 10.4, -0.9, 7.4), 0.2, 2.2)  # hanging cloth strip
        k.lathe("paper", C["paper"], (sx * 10.4, -1.6, 5.0), [(0.3, 0), (0.9, 0.5), (1.0, 1.3), (0.9, 2.1), (0.3, 2.6)], n=8)
    return k.finish()


# ================================================================ zone 2: Harbor Dockers
def z2_crates():
    k = Kit("Z2CrateStack", seed=121)
    spots = [(-4, 0, 0, 6, 0.1), (3, 0.5, 0, 6, -0.15), (-0.5, 0.2, 6, 5.4, 0.3), (8.5, -0.5, 0, 4.4, 0.4), (-9.5, 1, 0, 4.8, -0.3), (-3.6, 0.4, 11.4, 4.2, -0.2), (3.4, 0.6, 6, 4.4, 0.5)]
    for i, (x, y, z, s, rz) in enumerate(spots):
        col = (C["wood"], C["wood_l"], C["wood_d"])[i % 3]
        k.box("wood", col, (x, y, z + s / 2), (s, s, s), rz=rz)
        k.box("wood", sh(col, 0.72), (x, y, z + s / 2), (s + 0.3, s * 0.2, s + 0.3), rz=rz)
        k.box("wood", sh(col, 0.72), (x, y, z + s / 2), (s * 0.2, s + 0.3, s + 0.3), rz=rz)
    k.cyl("wood", C["wood_d"], (9.5, 4, 0), 1.6, 1.6, 4.2, n=10)  # barrel
    for z in (0.8, 3.2):
        k.cyl("iron", P["iron"], (9.5, 4, z), 1.7, 1.7, 0.35, n=10)
    return k.finish()


def z2_crane():
    k = Kit("Z2DockCrane", seed=122)
    k.box("stone", C["stone_d"], (0, 0, 1.0), (10, 10, 2.0), top=0.85)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.seg("wood", C["wood_d"], (sx * 3.6, sy * 3.6, 2.0), (sx * 1.2, sy * 1.2, 22.0), 1.0, 1.0, 0.7, 0.7)
    for z in (8.0, 15.0):
        for sy in (-1, 1):
            k.seg("wood", C["wood"], (-3.0, sy * (3.0 - z * 0.1), z), (3.0, sy * (3.0 - z * 0.1), z), 0.5, 0.6)
    k.box("wood", C["wood"], (0, 0, 22.6), (4.2, 4.2, 1.2))
    k.seg("wood", C["wood_l"], (0, 0, 23.0), (0, -17, 31.0), 1.3, 1.3, 0.8, 0.8)  # jib
    k.seg("wood", C["wood_l"], (0, 0, 23.0), (0, 7, 26.0), 1.2, 1.2)  # counter jib
    k.box("iron", P["iron"], (0, 7.5, 24.4), (3.2, 3.2, 3.2))  # counterweight
    k.seg("fabric", C["cream"], (0, 0, 29.0), (0, -17, 31.0), 0.22, 0.22)
    k.seg("fabric", C["cream"], (0, 0, 29.0), (0, 7, 26.0), 0.22, 0.22)
    k.seg("wood", C["wood_d"], (0, 0, 22.0), (0, 0, 29.4), 0.9, 0.9)
    k.seg("fabric", C["cream"], (0, -17, 31.0), (0, -17, 13.0), 0.22, 0.22)  # hoist rope with a crate on the hook
    k.box("wood", C["wood"], (0, -17, 10.6), (4.4, 4.4, 4.4), rz=0.4)
    k.box("iron", P["iron_l"], (0, -17, 13.0), (0.7, 0.7, 0.9))
    return k.finish()


def z2_boat():
    k = Kit("Z2Sailboat", seed=123)
    for sx in (-1, 1):  # wooden cradle
        k.seg("wood", C["wood_d"], (sx * 5, -2.6, 0), (sx * 5, 0, 3.2), 0.9, 0.9)
        k.seg("wood", C["wood_d"], (sx * 5, 2.6, 0), (sx * 5, 0, 3.2), 0.9, 0.9)
    # hull: stacked tapered slabs
    for i, (w, l, z) in enumerate(((3.0, 15, 3.2), (4.6, 18, 4.4), (5.6, 20, 5.6))):
        k.box("wood", P["hull"] if i < 2 else C["cream"], (0, 0, z), (l, w, 1.25), top=1.06)
    k.seg("wood", P["hull"], (9.6, 0, 4.4), (13.0, 0, 7.0), 2.0, 1.4, 0.4, 0.8)  # bow
    k.box("wood", C["wood_l"], (0, 0, 6.3), (17.5, 4.8, 0.3))  # deck
    k.box("wood", C["wood"], (-5.5, 0, 7.2), (4.0, 3.2, 1.8))  # cabin
    k.cyl("wood", C["wood_d"], (1.5, 0, 6.3), 0.4, 0.3, 20.0, n=6)  # mast
    k.seg("wood", C["wood_d"], (1.5, 0, 9.0), (-7.5, 0, 9.6), 0.3, 0.3)  # boom
    verts = [(1.2, 0.0, 25.4), (1.2, 0.0, 9.8), (-7.2, 0.3, 10.2), (1.2, 0.25, 25.4), (1.2, 0.25, 9.8), (-7.2, 0.55, 10.2)]
    k.faces_from("fabric", P["sail"], verts, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    verts = [(2.0, 0.0, 24.0), (2.0, 0.0, 8.0), (10.5, 0.2, 7.2), (2.0, 0.25, 24.0), (2.0, 0.25, 8.0), (10.5, 0.45, 7.2)]
    k.faces_from("fabric", C["red_cloth"], verts, [(2, 1, 0), (3, 4, 5), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    k.cyl("wood", C["wood_d"], (-11.5, 4, 0), 0.9, 0.7, 4.0, n=8)  # mooring post with rope
    k.cyl("fabric", C["cream"], (-11.5, 4, 2.2), 1.1, 1.1, 0.9, n=8)
    return k.finish()


# ================================================================ zone 3: Samba Coast
def z3_palm():
    k = Kit("Z3PalmTree", seed=131)
    k.blob("sand", P["sand"], (0, 0, 0.3), 5.0, sub=1, squash=(1.2, 1.2, 0.22), noise=0.05)
    pts = [(0, 0, 0), (0.8, 0, 6), (2.2, 0, 12), (4.2, 0, 17.5), (6.6, 0, 22.0)]
    for i in range(len(pts) - 1):
        k.seg("bark", C["bark"] if i % 2 else sh(C["bark"], 1.2), pts[i], pts[i + 1], 1.5 - i * 0.2, 1.5 - i * 0.2, 1.3 - i * 0.2, 1.3 - i * 0.2)
    top = Vector(pts[-1])
    for j in range(8):
        a = j * math.pi / 4
        mid = top + Vector((math.cos(a) * 5.5, math.sin(a) * 5.5, 1.6))
        end = top + Vector((math.cos(a) * 10.5, math.sin(a) * 10.5, -3.0))
        k.seg("leaf", P["palm"] if j % 2 else P["palm_d"], tuple(top), tuple(mid), 0.5, 2.6, 0.4, 3.0)
        k.seg("leaf", P["palm_d"] if j % 2 else P["palm"], tuple(mid), tuple(end), 0.4, 3.0, 0.2, 0.4)
    for j in range(3):
        k.blob("bark", (120, 84, 44), (top.x + math.cos(j * 2.1) * 0.9, top.y + math.sin(j * 2.1) * 0.9, top.z - 0.8), 0.85, sub=1, noise=0.0)
    return k.finish()


def z3_hut():
    k = Kit("Z3BeachHut", seed=132)
    k.blob("sand", P["sand"], (0, 0, 0.3), 9.0, sub=1, squash=(1.2, 1.0, 0.1), noise=0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl("wood", C["wood_l"], (sx * 5, sy * 4, 0), 0.5, 0.45, 9.0, n=6)
    k.box("wood", C["wood"], (0, -4, 3.6), (10.8, 1.6, 0.6))  # bar counter
    k.box("wood", C["wood_d"], (0, -4, 1.8), (10.2, 1.0, 3.2))
    k.cyl("fabric", P["thatch"], (0, 0, 8.6), 9.5, 6.0, 2.4, n=10)  # layered thatch roof
    k.cyl("fabric", P["thatch_d"], (0, 0, 10.6), 6.6, 3.0, 2.6, n=10)
    cone(k, "fabric", P["thatch"], (0, 0, 12.8), 3.4, 3.4, n=10)
    for i, col in enumerate(((255, 96, 110), (255, 210, 63), (31, 168, 160), (255, 150, 70))):  # festival bunting
        k.box("fabric", col, (-3.6 + i * 2.4, -4.9, 7.2), (1.4, 0.15, 1.6), top=0.2)
    k.seg("fabric", C["cream"], (-5, -4.9, 8.0), (5, -4.9, 8.0), 0.15, 0.15)
    for sx in (-1, 1):  # stools
        k.cyl("wood", C["wood_l"], (sx * 3, -6.6, 0), 0.9, 0.9, 2.2, n=8)
    return k.finish()


def z3_boards():
    k = Kit("Z3SurfDrums", seed=133)
    k.blob("sand", P["sand"], (0, 0, 0.3), 8.0, sub=1, squash=(1.3, 0.9, 0.12), noise=0.05)
    cols = ((255, 96, 110), (255, 210, 63), (31, 168, 160))
    for i, col in enumerate(cols):  # surfboards stuck in the sand
        x = -6 + i * 3.6
        lean = 0.5 - i * 0.5
        k.seg("ball", col, (x, 0, 0.4), (x + lean, 1.0, 7.5), 3.2, 0.5, 3.4, 0.5)
        k.seg("ball", col, (x + lean, 1.0, 7.5), (x + lean * 1.8, 1.8, 13.5), 3.4, 0.5, 0.8, 0.4)
        k.seg("ball", C["cream"], (x + lean * 0.5, 0.2, 2.5), (x + lean * 1.5, 1.2, 11.5), 0.6, 0.6)
    for x, r, h, col in ((5.5, 2.4, 4.6, (255, 150, 70)), (9.4, 1.8, 3.6, (31, 168, 160))):  # festival drums
        k.cyl("wood", col, (x, 0, 0.5), r * 0.8, r, h, n=10)
        k.cyl("fabric", C["cream"], (x, 0, h + 0.5), r * 1.04, r * 1.04, 0.3, n=10)
        for z in (1.2, h):
            k.cyl("gold", C["gold"], (x, 0, z), r * 1.02, r * 1.02, 0.3, n=10)
    return k.finish()


# ================================================================ zone 4: Northern Foundry
def z4_chimney():
    k = Kit("Z4Chimney", seed=141)
    k.box("brick", P["brick_d"], (0, 0, 2.0), (9, 9, 4.0), top=0.9)
    rows = 9
    for i in range(rows):
        r0, r1 = 3.6 - i * 0.2, 3.6 - (i + 1) * 0.2
        k.cyl("brick", P["brick"] if i % 2 else sh(P["brick"], 1.15), (0, 0, 4.0 + i * 2.9), r0, r1, 2.9, n=10, rot=i * 0.3)
    k.cyl("brick", P["brick_d"], (0, 0, 30.1), 2.4, 2.4, 1.2, n=10)
    k.cyl("paper", P["fire"], (0, 0, 31.0), 1.6, 1.6, 0.5, n=10)  # glowing mouth
    for i, (x, z, r) in enumerate(((0.8, 34.0, 2.6), (2.2, 37.5, 3.2), (4.4, 41.0, 3.8))):  # smoke puffs
        k.blob("cloud", (176, 176, 184), (x, 0, z), r, sub=1, squash=(1.1, 1.0, 0.8), noise=0.1)
    for z in (9.0, 18.0, 26.0):
        k.cyl("iron", P["iron"], (0, 0, z), 3.7 - z * 0.066, 3.7 - z * 0.066, 0.5, n=10)
    return k.finish()


def z4_forge():
    k = Kit("Z4Forge", seed=142)
    k.box("brick", P["brick_d"], (0, 0, 3.5), (13, 10, 7.0))
    k.box("brick", P["brick"], (0, 0, 8.6), (11, 8.4, 3.2), top=0.7)
    k.box("brick", P["brick_d"], (2.5, 0, 13.4), (3.4, 3.4, 6.8))
    k.box("iron", P["iron"], (2.5, 0, 17.0), (4.0, 4.0, 0.6))
    k.box("wood", C["black"], (0, -4.9, 3.6), (6.4, 0.6, 4.8))  # fire mouth with glowing coals
    k.box("paper", P["fire"], (0, -5.1, 2.6), (5.4, 0.4, 2.4))
    k.box("paper", (255, 216, 90), (0, -5.25, 2.2), (3.4, 0.3, 1.2))
    k.box("iron", P["iron"], (0, -5.2, 5.9), (7.4, 0.8, 0.7))
    k.box("iron", P["iron"], (-9.5, -2, 1.3), (3.4, 2.2, 2.6), top=0.6)  # anvil
    k.box("iron", P["iron_l"], (-9.5, -2, 3.0), (5.2, 2.0, 1.0))
    k.seg("wood", C["wood"], (-8.0, -2, 3.8), (-6.0, -2, 6.6), 0.4, 0.4)
    k.box("iron", P["iron"], (-5.7, -2, 6.9), (1.6, 1.0, 1.0))
    return k.finish()


def z4_gear():
    k = Kit("Z4GearCoal", seed=143)
    cz, r = 9.0, 7.5
    n = 12
    for j in range(n):  # big gear standing on edge: rim segments and teeth
        a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
        k.seg("iron", P["iron"], (r * math.cos(a0), 0, cz + r * math.sin(a0)), (r * math.cos(a1), 0, cz + r * math.sin(a1)), 2.2, 2.4)
        am = (a0 + a1) / 2
        k.seg("iron", P["iron_l"], ((r + 0.6) * math.cos(am), 0, cz + (r + 0.6) * math.sin(am)), ((r + 2.6) * math.cos(am), 0, cz + (r + 2.6) * math.sin(am)), 2.0, 2.2, 2.0, 1.4)
    for j in range(4):
        a = j * math.pi / 4
        k.seg("iron", P["iron"], (-r * math.cos(a), 0, cz - r * math.sin(a)), (r * math.cos(a), 0, cz + r * math.sin(a)), 1.4, 1.2)
    k.seg("iron", P["iron_l"], (0, -1.6, cz), (0, 1.6, cz), 3.2, 3.2)
    k.box("stone", C["stone_d"], (0, 0, 0.6), (8, 5, 1.2))
    for x, y, s in ((10, -2, 3.4), (13, 1, 2.6), (8.5, 2.5, 2.4), (11.5, -0.5, 2.2)):  # coal heap
        k.blob("coal", P["coal"], (x, y, s * 0.5), s, sub=1, squash=(1.2, 1.1, 0.75), noise=0.2)
    k.blob("paper", P["fire"], (11.2, -2.6, 2.2), 0.7, sub=1, noise=0.1)
    return k.finish()


# ================================================================ zone 5: Alpine Eagles
def z5_pine():
    k = Kit("Z5SnowPine", seed=151)
    k.cyl("bark", C["bark"], (0, 0, 0), 1.3, 0.9, 6.0, n=7)
    for i in range(5):
        z = 4.0 + i * 4.2
        r = 7.6 - i * 1.4
        k.cyl("leaf", C["leaf_d"] if i % 2 else (40, 98, 70), (0, 0, z), r, r * 0.3, 4.8, n=8, rot=i * 0.4)
        k.cyl("snow", P["snow"], (0, 0, z + 3.0), r * 0.62, r * 0.2, 2.2, n=8, rot=i * 0.4)
    cone(k, "snow", P["snow"], (0, 0, 24.6), 1.6, 3.2, n=8)
    k.blob("snow", P["snow_d"], (0, 0, 0.4), 4.6, sub=1, squash=(1.2, 1.2, 0.22), noise=0.05)
    return k.finish()


def z5_chalet():
    k = Kit("Z5Chalet", seed=152)
    k.box("stone", C["stone"], (0, 0, 1.6), (15, 11, 3.2))
    for i in range(6):
        k.box("wood", C["wood"] if i % 2 else C["wood_d"], (0, 0, 3.8 + i * 1.1), (14.4, 10.4, 1.05))
    gable(k, "wood", C["wood_d"], (0, 0, 10.0), 15.5, 10.4, 7.0, over=2.0)
    for s in (-1, 1):
        k.seg("snow", P["snow"], (0, s * 7.2, 10.2), (0, s * 0.3, 17.2), 19.5, 0.5)
    k.box("wood", C["wood_l"], (0, -5.4, 13.0), (5.0, 0.4, 5.0), top=0.1)  # gable infill
    k.box("wood", C["black"], (0, -5.3, 5.6), (2.6, 0.4, 4.4))  # door
    for sx in (-1, 1):
        k.box("paper", C["paper"], (sx * 4.6, -5.3, 6.4), (2.2, 0.3, 2.0))
        k.box("wood", C["lacquer"], (sx * 4.6, -5.5, 5.1), (2.8, 0.7, 0.6))  # flower box
    k.box("stone", C["stone_d"], (4.6, 2.0, 16.0), (2.2, 2.2, 6.0))
    k.box("snow", P["snow"], (4.6, 2.0, 19.3), (2.8, 2.8, 0.7))
    return k.finish()


def z5_eagle():
    k = Kit("Z5EagleRock", seed=153)
    k.blob("stone", P["rock"], (0, 0, 4.0), 7.5, sub=2, squash=(1.2, 1.0, 0.9), noise=0.22, col2=C["stone_d"])
    k.blob("snow", P["snow"], (-0.5, 0, 9.0), 5.0, sub=1, squash=(1.2, 1.0, 0.35), noise=0.08)
    k.blob("stone", C["stone_d"], (7.5, 2, 1.8), 3.2, sub=1, squash=(1.1, 1.0, 0.8), noise=0.2)
    # stone eagle with spread wings
    k.box("stone", C["stone_l"], (0, 0, 11.6), (2.6, 2.6, 2.4), top=0.8)
    k.blob("stone", C["stone_l"], (0, 0, 14.6), 1.9, sub=1, squash=(0.9, 1.0, 1.5), noise=0.03)
    k.blob("stone", C["stone_l"], (0, -0.6, 17.6), 1.1, sub=1, noise=0.02)
    k.seg("gold", C["gold"], (0, -1.4, 17.5), (0, -2.5, 16.9), 0.5, 0.5, 0.1, 0.1)  # beak
    for sx in (-1, 1):
        k.seg("stone", C["stone_l"], (sx * 1.0, 0.3, 15.6), (sx * 5.0, 0.6, 18.6), 0.7, 3.4, 0.6, 2.6)
        k.seg("stone", C["stone"], (sx * 5.0, 0.6, 18.6), (sx * 9.0, 0.8, 16.8), 0.6, 2.6, 0.3, 0.8)
    return k.finish()


# ================================================================ zone 6: Desert Falcons
def z6_dune():
    k = Kit("Z6DunePalm", seed=161)
    k.blob("sand", P["sand"], (0, 0, 1.0), 13.0, sub=2, squash=(1.3, 0.8, 0.4), noise=0.1, col2=P["sand_d"])
    k.blob("sand", P["sand_d"], (9, 3, 0.6), 7.0, sub=1, squash=(1.3, 0.9, 0.3), noise=0.08)
    pts = [(-4, 0, 3.5), (-4.6, 0, 9), (-4.2, 0, 14), (-3.0, 0, 18)]
    for i in range(len(pts) - 1):
        k.seg("bark", (150, 110, 70), pts[i], pts[i + 1], 1.4, 1.4, 1.2, 1.2)
    top = Vector(pts[-1])
    for j in range(7):
        a = j * 2 * math.pi / 7
        mid = top + Vector((math.cos(a) * 4.0, math.sin(a) * 4.0, 1.4))
        end = top + Vector((math.cos(a) * 7.6, math.sin(a) * 7.6, -2.6))
        k.seg("leaf", (120, 150, 70), tuple(top), tuple(mid), 0.4, 2.0, 0.4, 2.4)
        k.seg("leaf", (96, 128, 60), tuple(mid), tuple(end), 0.4, 2.4, 0.2, 0.3)
    return k.finish()


def z6_tent():
    k = Kit("Z6Tent", seed=162)
    n = 8
    base = ring_pts(0, 0, 0.0, 8.5, n)
    eave = ring_pts(0, 0, 6.5, 8.0, n)
    v = base + eave + [(0, 0, 14.0)]
    q = []
    for i in range(n):
        j = (i + 1) % n
        if i != 5:  # one open side (the door, towards -Y)
            q.append((i, j, n + j, n + i))
        q.append((n + i, n + j, 2 * n))
    k.faces_from("fabric", P["tent"], v, q)
    for i in range(n):  # coloured stripe panels on the roof
        a0, a1 = eave[i], eave[(i + 1) % n]
        if i % 2 == 0:
            k.faces_from("fabric", P["tent_d"], [(a0[0] * 1.01, a0[1] * 1.01, 6.56), (a1[0] * 1.01, a1[1] * 1.01, 6.56), (0, 0, 14.1)], [(0, 1, 2)])
    k.cyl("wood", C["wood_d"], (0, 0, 0), 0.4, 0.3, 15.6, n=6)
    k.seg("fabric", P["tent_d"], (0, 0, 15.4), (2.8, 0, 14.8), 0.12, 1.4, 0.12, 0.2)  # pennant
    for i in range(n):
        if i % 2 == 0:
            p = ring_pts(0, 0, 0.0, 12.0, n)[i]
            k.seg("fabric", C["cream"], eave[i], p, 0.16, 0.16)
            k.cyl("wood", C["wood_d"], (p[0], p[1], 0), 0.3, 0.2, 1.0, n=5)
    k.box("fabric", (150, 60, 50), (0, -9.5, 0.12), (7, 5, 0.24))  # rug in front of the door
    return k.finish()


def z6_pillar():
    k = Kit("Z6SandstonePillar", seed=163)
    k.box("stone", P["sandstone_d"], (0, 0, 1.0), (9, 9, 2.0), top=0.88)
    for i in range(6):
        k.cyl("stone", P["sandstone"] if i % 2 else sh(P["sandstone"], 1.1), (0, 0, 2.0 + i * 3.4), 3.0, 2.9, 3.3, n=8, rot=i * 0.2)
    k.box("stone", P["sandstone_d"], (0, 0, 23.0), (7.6, 7.6, 1.4), top=1.2)
    k.box("stone", P["sandstone"], (0, 0, 24.3), (9, 9, 1.2))
    k.blob("gold", C["gold"], (0, 0, 26.6), 1.8, sub=1, squash=(1, 1, 1.2), noise=0.0)  # sun orb
    # a broken second column and rubble
    for i in range(2):
        k.cyl("stone", sh(P["sandstone"], 0.95), (11, 2, i * 3.4), 2.6, 2.5, 3.3, n=8)
    k.cyl("stone", P["sandstone"], (15, -2, 0), 2.5, 2.4, 2.6, n=8)
    k.blob("sand", P["sand"], (8, -1, 0.4), 9.0, sub=1, squash=(1.4, 0.9, 0.12), noise=0.05)
    return k.finish()


# ================================================================ zone 7: Royal Capital
def z7_wall_tower():
    k = Kit("Z7WallTower", seed=171)
    k.box("stone", C["stone"], (-9, 0, 6.0), (20, 5, 12.0))  # curtain wall with battlements
    k.box("stone", C["stone_l"], (-9, 0, 12.4), (21, 6, 0.8))
    for i in range(6):
        k.box("stone", C["stone_l"], (-17.6 + i * 3.4, -2.3, 14.0), (2.0, 1.4, 2.4))
    k.cyl("stone", C["stone_l"], (6, 0, 0), 6.0, 5.4, 20.0, n=10)  # round watchtower
    k.cyl("stone", C["stone"], (6, 0, 20.0), 6.8, 6.8, 1.4, n=10)
    for j in range(10):
        if j % 2 == 0:
            a = 2 * math.pi * j / 10
            k.box("stone", C["stone_l"], (6 + 6.2 * math.cos(a), 6.2 * math.sin(a), 22.6), (2.2, 2.2, 2.6), rz=a)
    cone(k, "roof", (60, 80, 150), (6, 0, 21.4), 5.6, 9.0, n=10)
    k.cyl("wood", C["wood_d"], (6, 0, 30.2), 0.2, 0.2, 4.0, n=5)
    k.seg("fabric", C["red_cloth"], (6, 0, 33.6), (9.4, 0, 33.0), 0.12, 1.6, 0.12, 0.3)
    k.box("wood", C["black"], (6, -5.7, 3.0), (3.0, 0.8, 6.0))  # door
    for z in (10.0, 16.0):
        k.box("wood", C["black"], (6, -5.6, z), (1.0, 0.6, 2.4))  # arrow slits
    return k.finish()


def z7_fountain():
    k = Kit("Z7Fountain", seed=172)
    k.cyl("stone", C["stone_l"], (0, 0, 0), 10.0, 10.0, 2.2, n=12)
    k.cyl("stone", C["stone"], (0, 0, 2.2), 10.4, 10.4, 0.6, n=12)
    k.cyl("water", P["water"], (0, 0, 2.0), 9.0, 9.0, 0.5, n=12)
    k.lathe("stone", C["stone_l"], (0, 0, 2.0), [(1.6, 0), (1.2, 4.0), (5.0, 6.0), (5.2, 6.8), (1.0, 6.6), (0.9, 10.0), (3.0, 11.4), (3.1, 12.0), (0.6, 11.8), (0.5, 14.5)], n=10)
    k.cyl("water", P["water"], (0, 0, 8.5), 4.6, 4.6, 0.3, n=10)
    k.cyl("water", P["water"], (0, 0, 13.7), 2.6, 2.6, 0.3, n=10)
    k.lathe("water", (190, 230, 250), (0, 0, 16.5), [(0.3, 0), (0.9, 1.5), (0.4, 3.5), (0.05, 5.0)], n=8)  # jet
    k.blob("gold", C["gold"], (0, 0, 16.6), 0.8, sub=1, noise=0.0)
    for j in range(6):  # falling arcs from the upper bowl
        a = j * math.pi / 3
        k.seg("water", (190, 230, 250), (2.8 * math.cos(a), 2.8 * math.sin(a), 13.7), (4.4 * math.cos(a), 4.4 * math.sin(a), 8.8), 0.5, 0.3)
    return k.finish()


def z7_flagpole():
    k = Kit("Z7RoyalFlag", seed=173)
    k.box("stone", C["stone"], (0, 0, 1.0), (8, 8, 2.0), top=0.8)
    k.box("stone", C["stone_l"], (0, 0, 2.6), (5, 5, 1.2))
    k.cyl("gold", C["gold"], (0, 0, 3.2), 0.6, 0.4, 30.0, n=8)
    k.lathe("gold", C["gold"], (0, 0, 33.2), [(0.4, 0), (1.2, 0.8), (0.6, 1.8), (0.05, 3.4)], n=8)
    for i in range(7):  # big banner in strips with a wave
        x0 = -0.6 - i * 1.7
        k.box("fabric", (60, 80, 150) if i % 2 else (84, 106, 180), (x0 - 0.85, 0.35 * math.sin(i * 1.0), 26.5), (1.72, 0.16, 9.0 - i * 0.25))
    k.box("gold", C["gold"], (-6.6, 0.2, 30.9), (12.2, 0.3, 0.6))
    for i in range(3):  # gold crown-like emblem made of simple blocks (no real crest)
        k.box("gold", C["gold"], (-5.0 - i * 1.4, -0.2, 26.5 + (1.0 if i == 1 else 0)), (0.9, 0.2, 2.6 + (1.0 if i == 1 else 0)), top=0.3)
    for sx in (-1, 1):
        k.box("stone", C["stone_l"], (sx * 6, 0, 1.6), (2.4, 2.4, 3.2), top=0.7)
        k.lathe("paper", C["paper"], (sx * 6, 0, 3.4), [(0.3, 0), (0.9, 0.5), (1.0, 1.3), (0.9, 2.1), (0.3, 2.6)], n=8)
    return k.finish()


# ================================================================ zone 8: Thunder Bay Storm
def z8_lighthouse():
    k = Kit("Z8Lighthouse", seed=181)
    k.blob("dark", P["reef"], (0, 0, 2.0), 8.5, sub=1, squash=(1.2, 1.1, 0.5), noise=0.2)
    for i in range(6):
        r0, r1 = 4.6 - i * 0.35, 4.6 - (i + 1) * 0.35
        k.cyl("plaster", (240, 240, 244) if i % 2 == 0 else (60, 90, 160), (0, 0, 4.0 + i * 4.0), r0, r1, 4.0, n=10)
    k.cyl("iron", P["iron"], (0, 0, 28.0), 3.6, 3.6, 0.7, n=10)
    k.cyl("paper", P["bolt"], (0, 0, 28.7), 2.0, 2.0, 3.4, n=8)  # lamp room
    for j in range(8):
        a = 2 * math.pi * j / 8 + 0.39
        k.box("iron", P["iron"], (2.1 * math.cos(a), 2.1 * math.sin(a), 30.4), (0.3, 0.3, 3.4))
    cone(k, "roof", (60, 90, 160), (0, 0, 32.1), 3.2, 3.4, n=10)
    k.blob("gold", C["gold"], (0, 0, 35.8), 0.5, sub=1, noise=0.0)
    k.box("wood", C["black"], (0, -4.4, 6.0), (2.2, 0.6, 3.8))
    return k.finish()


def z8_reef():
    k = Kit("Z8BlackReef", seed=182)
    for x, y, r, h in ((0, 0, 5.0, 16), (5.5, 2, 3.6, 10), (-5.5, 1, 4.0, 12), (2, -4, 3.0, 7), (-3, -3.5, 2.6, 6), (9.5, -1, 2.6, 5)):
        k.cyl("dark", P["reef"], (x, y, 0), r, r * 0.35, h, n=6, rot=x * 0.3)
        k.cyl("dark", P["reef_l"], (x + 0.4, y, h * 0.55), r * 0.6, r * 0.12, h * 0.6, n=5, rot=x * 0.5 + 1)
    k.blob("water", (150, 200, 230), (0, -1, 0.3), 12.0, sub=1, squash=(1.2, 0.9, 0.06), noise=0.03)  # foam at the foot
    return k.finish()


def z8_rod():
    k = Kit("Z8LightningRod", seed=183)
    k.box("stone", C["stone_d"], (0, 0, 1.2), (7, 7, 2.4), top=0.8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.seg("iron", P["iron"], (sx * 2.6, sy * 2.6, 2.4), (0, 0, 22.0), 0.6, 0.6, 0.4, 0.4)
    for z in (8.0, 14.0):
        k.box("iron", P["iron_l"], (0, 0, z), (5.2 - z * 0.2, 5.2 - z * 0.2, 0.5))
    k.cyl("iron", P["iron_l"], (0, 0, 22.0), 0.3, 0.1, 9.0, n=6)
    k.blob("gold", C["gold"], (0, 0, 24.0), 1.0, sub=1, noise=0.0)
    # low storm cloud with a glowing bolt reaching the rod
    for x, y, z, r in ((0, 0, 38, 6.5), (6, 1, 37, 5.0), (-6, -1, 37.5, 5.2), (2.5, 0, 41, 4.4), (-3, 1, 40.5, 4.0)):
        k.blob("cloud", P["storm"], (x, y, z), r, sub=1, squash=(1.3, 1.0, 0.6), noise=0.1)
    zig = [(1.5, 35.5), (-1.2, 33.8), (0.9, 33.2), (-0.6, 31.4)]
    for i in range(3):
        (x0, z0), (x1, z1) = zig[i], zig[i + 1]
        k.seg("paper", P["bolt"], (x0, 0, z0), (x1, 0, z1), 0.5, 1.1, 0.5, 0.5)
    return k.finish()


# ================================================================ zone 9: Dragon Gate United
def z9_pagoda():
    k = Kit("Z9Pagoda", seed=191)
    k.box("stone", C["stone"], (0, 0, 1.0), (16, 16, 2.0), top=0.9)
    z = 2.0
    for i in range(4):
        w = 11.0 - i * 2.0
        k.box("plaster", C["lacquer"], (0, 0, z + 2.4), (w, w, 4.8))
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box("gold", C["gold"], (sx * w / 2, sy * w / 2, z + 2.4), (0.7, 0.7, 4.8))
        k.box("paper", C["paper"], (0, -w / 2 - 0.05, z + 2.6), (w * 0.4, 0.2, 2.4))
        k.box("roof", C["roof"], (0, 0, z + 5.4), (w + 5.5, w + 5.5, 1.3), top=0.6)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.seg("roof", C["roof"], (sx * (w / 2 + 2.2), sy * (w / 2 + 2.2), z + 5.2), (sx * (w / 2 + 3.6), sy * (w / 2 + 3.6), z + 6.6), 1.0, 0.6, 0.4, 0.3)
        z += 6.4
    cone(k, "roof", C["roof_ridge"], (0, 0, z - 0.4), 2.4, 2.6, n=8)
    k.lathe("gold", C["gold"], (0, 0, z + 2.0), [(0.3, 0), (0.9, 0.6), (0.4, 1.4), (0.7, 2.0), (0.05, 4.0)], n=8)
    return k.finish()


def z9_pillar():
    k = Kit("Z9DragonPillar", seed=192)
    teal, teal_l = (52, 170, 180), (110, 222, 226)
    k.cyl("stone", C["stone"], (0, 0, 0), 4.2, 3.6, 2.4, n=10)
    k.cyl("wood", C["lacquer"], (0, 0, 2.4), 2.4, 2.2, 20.0, n=10)
    k.cyl("gold", C["gold"], (0, 0, 22.4), 3.0, 3.4, 1.4, n=10)
    prev = None
    steps, turns = 30, 3.0
    for s in range(steps + 1):
        u = s / steps
        a = u * turns * 2 * math.pi - math.pi / 2
        p = (3.0 * math.cos(a), 3.0 * math.sin(a), 3.4 + u * 17.5)
        if prev:
            k.seg("plaster", teal if s % 2 else teal_l, prev, p, 1.7 - 0.5 * u, 1.7 - 0.5 * u)
            if s % 3 == 0:
                k.box("gold", C["gold"], (p[0] * 1.3, p[1] * 1.3, p[2] + 0.7), (0.6, 0.6, 1.0), top=0.2)
        prev = p
    k.blob("plaster", teal_l, (0.4, -3.4, 22.4), 2.0, sub=1, squash=(0.9, 1.5, 0.8), noise=0.05)
    for e in (-1, 1):
        k.box("gold", C["gold"], (e * 0.9, -3.2, 24.2), (0.4, 0.4, 1.8), top=0.2)
    k.blob("paper", P["fire"], (0.4, -6.0, 22.0), 0.9, sub=1, noise=0.0)  # pearl of fire
    for sx in (-1, 1):  # red lanterns on a bracket
        k.seg("wood", C["black"], (0, 0, 16), (sx * 5.5, 0, 16), 0.4, 0.4)
        k.lathe("paper", C["paper_red"], (sx * 5.5, 0, 12.4), [(0.4, 0), (1.3, 0.7), (1.5, 1.7), (1.3, 2.7), (0.4, 3.4)], n=8)
    return k.finish()


def z9_burner():
    k = Kit("Z9IncenseBurner", seed=193)
    k.box("stone", C["stone"], (0, 0, 1.0), (12, 12, 2.0), top=0.85)
    for j in range(3):
        a = j * 2 * math.pi / 3 + 0.5
        k.seg("gold", sh(C["gold"], 0.8), (4.0 * math.cos(a), 4.0 * math.sin(a), 2.0), (3.0 * math.cos(a), 3.0 * math.sin(a), 6.0), 1.4, 1.4, 1.0, 1.0)
    k.lathe("gold", (190, 140, 60), (0, 0, 5.4), [(2.6, 0), (5.0, 1.6), (5.6, 4.0), (4.8, 6.0), (5.2, 6.6), (4.2, 6.8)], n=10)
    k.cyl("coal", P["coal"], (0, 0, 11.6), 4.2, 4.2, 0.4, n=10)
    k.blob("paper", P["fire"], (0, 0, 12.2), 1.6, sub=1, squash=(1, 1, 0.5), noise=0.1)
    for sx in (-1, 1):
        k.seg("gold", C["gold"], (sx * 5.2, 0, 10.0), (sx * 7.0, 0, 12.6), 0.8, 0.8)
        k.seg("gold", C["gold"], (sx * 7.0, 0, 12.6), (sx * 5.4, 0, 14.4), 0.8, 0.8)
    for i, (x, z, r) in enumerate(((0.5, 15.5, 1.6), (1.4, 19.0, 2.2), (0.4, 23.0, 2.8))):  # incense smoke
        k.blob("cloud", (214, 214, 224), (x, 0, z), r, sub=1, squash=(1, 1, 1.2), noise=0.12)
    return k.finish()


# ================================================================ zone 10: Celestial Phoenix
def z10_island():
    k = Kit("Z10FloatingIsland", seed=201)
    k.blob("stone", P["rock"], (0, 0, 16.0), 9.0, sub=2, squash=(1.2, 1.0, 0.55), noise=0.2, col2=C["stone_d"])
    k.lathe("stone", C["stone_d"], (0, 0, 0), [(0.2, 4.5), (2.4, 8.0), (5.0, 12.0), (7.5, 15.5)], n=8)
    k.blob("leaf", C["leaf_l"], (0, 0, 20.0), 8.6, sub=1, squash=(1.2, 1.0, 0.22), noise=0.06)
    k.cyl("bark", C["bark"], (2, 0, 20.5), 0.7, 0.5, 5.0, n=6)
    k.blob("leaf", C["blossom"], (2, 0, 27.0), 3.6, sub=1, squash=(1.1, 1.1, 0.8), noise=0.12)
    k.box("stone", (246, 246, 252), (-3.5, 0, 22.4), (3.0, 3.0, 3.2), top=0.7)  # small white shrine
    cone(k, "gold", C["gold"], (-3.5, 0, 24.0), 2.6, 2.4, n=4)
    for x, y, z, r in ((-8, 2, 9, 4.2), (7, -2, 7, 3.6), (0, 3, 3.5, 4.6), (-3, -3, 2.5, 3.4)):  # clouds under the island
        k.blob("cloud", P["cloud"], (x, y, z), r, sub=1, squash=(1.3, 1.0, 0.6), noise=0.08, col2=P["cloud_d"])
    return k.finish()


def z10_phoenix():
    k = Kit("Z10PhoenixStatue", seed=202)
    gold, gold_l, gold_d = C["gold"], (255, 214, 110), (190, 140, 44)
    k.cyl("stone", (246, 246, 252), (0, 0, 0), 6.0, 5.2, 2.4, n=10)
    k.cyl("stone", (224, 226, 240), (0, 0, 2.4), 3.6, 3.2, 6.0, n=10)
    k.cyl("gold", gold, (0, 0, 8.4), 4.0, 4.0, 0.7, n=10)
    k.blob("gold", gold, (0, 0, 13.0), 2.8, sub=1, squash=(0.9, 1.1, 1.5), noise=0.03)  # body
    k.seg("gold", gold, (0, -0.8, 15.6), (0, -2.2, 19.5), 1.4, 1.4, 0.9, 0.9)  # neck
    k.blob("gold", gold_l, (0, -2.6, 20.2), 1.2, sub=1, noise=0.02)
    k.seg("gold", gold_d, (0, -3.4, 20.2), (0, -5.0, 19.4), 0.6, 0.6, 0.1, 0.1)
    for i in range(3):  # crest
        k.seg("gold", gold_l, (0, -2.2, 21.0), ((i - 1) * 0.9, -1.0, 23.2), 0.3, 0.5, 0.1, 0.1)
    for sx in (-1, 1):  # raised wings in three feather rows
        for i in range(3):
            k.seg("gold", (gold, gold_l, gold_d)[i], (sx * 1.6, 0.4 + i * 0.4, 14.5 - i * 0.6), (sx * (9.0 - i * 1.6), 1.2 + i * 0.4, 24.0 - i * 3.2), 0.7, 3.8, 0.4, 0.6)
    for i in range(5):  # long tail feathers sweeping down behind
        x = (i - 2) * 1.5
        k.seg("gold", gold_l if i % 2 else gold, (x * 0.3, 1.6, 11.6), (x, 6.5, 6.0), 0.5, 1.6, 0.4, 1.2)
        k.seg("paper", (255, 190, 90), (x, 6.5, 6.0), (x * 1.3, 9.0, 2.6), 0.4, 1.2, 0.3, 2.0)
    return k.finish()


def z10_light():
    k = Kit("Z10LightPillar", seed=203)
    k.cyl("stone", (246, 246, 252), (0, 0, 0), 5.0, 4.4, 1.8, n=10)
    k.cyl("gold", C["gold"], (0, 0, 1.8), 3.6, 3.6, 0.7, n=10)
    k.cyl("paper", P["glow"], (0, 0, 2.5), 1.8, 1.2, 30.0, n=8)  # beam of light
    for j in range(6):
        a = j * math.pi / 3
        k.seg("stone", (246, 246, 252), (3.6 * math.cos(a), 3.6 * math.sin(a), 2.5), (3.0 * math.cos(a), 3.0 * math.sin(a), 8.0 + (j % 2) * 3.0), 1.2, 1.2, 0.6, 0.6)
        k.blob("gold", C["gold"], (3.0 * math.cos(a), 3.0 * math.sin(a), 8.6 + (j % 2) * 3.0), 0.7, sub=1, noise=0.0)
    for z, r in ((14.0, 4.0), (22.0, 3.2)):  # gold rings floating around the beam
        for j in range(12):
            a0, a1 = 2 * math.pi * j / 12, 2 * math.pi * (j + 1) / 12
            k.seg("gold", C["gold"], (r * math.cos(a0), r * math.sin(a0), z), (r * math.cos(a1), r * math.sin(a1), z), 0.5, 0.5)
    for x, y, z, r in ((5, 1, 1.6, 3.4), (-5, -1, 1.4, 3.6), (0, 5, 1.2, 3.0), (1, -5, 1.4, 3.2)):
        k.blob("cloud", P["cloud"], (x, y, z), r, sub=1, squash=(1.3, 1.0, 0.55), noise=0.08, col2=P["cloud_d"])
    return k.finish()


PIECES = [("ZoneGate", zone_gate), ("ZoneFlag", zone_flag), ("ZoneLamp", zone_lamp),
          ("Z1StiltHouse", z1_stilt_house), ("Z1RiceMortar", z1_mortar), ("Z1BambooFence", z1_fence),
          ("Z2CrateStack", z2_crates), ("Z2DockCrane", z2_crane), ("Z2Sailboat", z2_boat),
          ("Z3PalmTree", z3_palm), ("Z3BeachHut", z3_hut), ("Z3SurfDrums", z3_boards),
          ("Z4Chimney", z4_chimney), ("Z4Forge", z4_forge), ("Z4GearCoal", z4_gear),
          ("Z5SnowPine", z5_pine), ("Z5Chalet", z5_chalet), ("Z5EagleRock", z5_eagle),
          ("Z6DunePalm", z6_dune), ("Z6Tent", z6_tent), ("Z6SandstonePillar", z6_pillar),
          ("Z7WallTower", z7_wall_tower), ("Z7Fountain", z7_fountain), ("Z7RoyalFlag", z7_flagpole),
          ("Z8Lighthouse", z8_lighthouse), ("Z8BlackReef", z8_reef), ("Z8LightningRod", z8_rod),
          ("Z9Pagoda", z9_pagoda), ("Z9DragonPillar", z9_pillar), ("Z9IncenseBurner", z9_burner),
          ("Z10FloatingIsland", z10_island), ("Z10PhoenixStatue", z10_phoenix), ("Z10LightPillar", z10_light)]
report = {}
allobjs = []
x = 0.0
built = []
for name, fn in PIECES:
    objs = fn()
    raw = sum(len(o.data.polygons) for o in objs) * 2
    small = name in ("ZoneFlag", "ZoneLamp")  # repeated many times: outline only, thin
    thin = "Palm" in name  # thin tapering fronds: a bevel or a thick hull turns them black
    stylize(objs, outline=0.0 if small else 0.08 if thin else 0.2 if name == "ZoneGate" else 0.16, bevel=0.0 if small or thin or raw > 520 or name == "Z7Fountain" else 0.22)
    lo, hi = [1e9] * 3, [-1e9] * 3
    tris = 0
    for o in objs:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        for v in o.data.vertices:
            for i in range(3):
                lo[i] = min(lo[i], v.co[i])
                hi[i] = max(hi[i], v.co[i])
        m = bpy.data.materials.new("M_" + o.name)
        m.use_nodes = True
        try:
            attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            m.node_tree.links.new(attr.outputs["Color"], m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
        except Exception:
            pass
        o.data.materials.append(m)
    report[name] = {"tris": tris, "groups": sorted(o["kk_mat"] for o in objs), "size": [round(hi[i] - lo[i], 1) for i in range(3)], "min": [round(v, 1) for v in lo], "max": [round(v, 1) for v in hi]}
    built.append((name, objs, hi[0] - lo[0]))
    allobjs += objs
    print("ZONES", name, report[name]["tris"], report[name]["size"], report[name]["groups"])
bpy.ops.object.select_all(action="DESELECT")
for o in allobjs:
    o.select_set(True)
bpy.context.view_layer.objects.active = allobjs[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK3_Zones.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
for name, objs, w in built:  # lined up in the .blend for review
    for o in objs:
        o.location.x = x + w / 2
    x += w + 6
with open(os.path.join(HERE, "zones_report.json"), "w") as fh:
    json.dump(report, fh, indent=1)
print("ZONES total tris", sum(v["tris"] for v in report.values()), "pieces", len(report))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "zones.blend"))
print("ZONES saved")
