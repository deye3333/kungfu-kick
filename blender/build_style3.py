# Kungfu Kick, STYLE v1 "Stylized & Cartoon": the start area pieces rebuilt with kk3_kit (batch AC8).
# Run: blender.exe -b --factory-startup -P build_style3.py
#   -> style3.blend + style3_report.json + style3_fbx/KK3_Town.fbx (buildings, props, trees, clouds), KK3_Walls.fbx (training walls 1-3),
#      KK3_StartArea.fbx (paving, sell kiosk, pitch sign)
# Every piece keeps the footprint, origin (centre of the base) and facing (-Y) of the piece it replaces, so positions, collision boxes
# and interaction areas in the game do not change: only the look does. Mesh names "KK2_<piece>__<group>" (the template builder splits by name).
import bpy, bmesh, os, sys, math, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kk3_kit import Kit3, PAL, export, tris  # noqa: E402

OUT = os.path.join(HERE, "style3_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
P = PAL
WINDOW = (0xFF, 0xE9, 0xA8)  # style v1.1: daytime windows are plain cream yellow, not Neon


def lantern(k, c, r=0.7):
    """round paper lantern with caps (glowing body)"""
    k.ball(P["lantern"], c, r, squash=(1, 1, 0.85), sub=1)
    k.cyl(P["gold"], (c[0], c[1], c[2] - r * 0.14), r * 1.03, r * 1.03, r * 0.28, n=8, bevel=0, glow=True)  # style v1.1: only a small glowing core band
    k.cyl(P["gold"], (c[0], c[1], c[2] + r * 0.7), r * 0.45, r * 0.45, r * 0.3, n=6, bevel=0)
    k.cyl(P["gold"], (c[0], c[1], c[2] - r * 1.0), r * 0.45, r * 0.45, r * 0.3, n=6, bevel=0)


def target(k, y, z, r=1.5):
    """training target on a front face at depth y: cream disc, red ring, cream, red bull (stacked discs)"""
    for i, (rad, col) in enumerate(((r, P["cream"]), (r * 0.82, P["red"]), (r * 0.56, P["cream"]), (r * 0.28, P["red"]))):
        k.rod(col, (0, y - 0.04 * i, z), (0, y - 0.04 * i - 0.14, z), rad, n=14, bevel=0)


# ================================================================ buildings (full size; MapV2.Layout scales them)
def shop():
    k = Kit3("Shop", 0.27)
    k.box(P["stone"], (0, 0, 0.5), (26, 15, 1.0), bevel=0.3)
    k.box(P["plaster"], (0, 1.2, 4.6), (21, 10, 7.2), bevel=0.08, seg=2)
    for sx in (-1, 1):
        k.cyl(P["roof_red"], (sx * 11.4, -5.6, 1.0), 0.8, 0.7, 7.4, n=8)
        k.box(P["gold"], (sx * 11.4, -5.6, 8.6), (2.0, 2.0, 0.6), bevel=0.3)
    k.box(P["wood"], (0, -5.0, 2.4), (17, 2.2, 2.8), bevel=0.15, seg=2)  # counter
    k.box(P["wood_d"], (0, -5.2, 3.9), (18, 3.0, 0.5), bevel=0.3)
    for i in range(7):  # striped awning
        k.beam(P["roof_red"] if i % 2 == 0 else P["cream"], (-9 + i * 3, -3.2, 8.2), (-9 + i * 3, -8.2, 6.4), 3.0, 0.5, bevel=0.3)
        k.ball(P["roof_red"] if i % 2 == 0 else P["cream"], (-9 + i * 3, -8.3, 6.2), 0.75, sub=1)
    k.roof(P["roof_red"], (0, 1.2, 8.2), 23, 14, 3.6, lift=1.6, thick=0.9, n=4, ridge=P["gold"])
    k.box(P["wood_d"], (0, -7.9, 8.4), (12.6, 0.8, 2.4), bevel=0.25)  # sign board (the game writes the name here)
    k.box(P["gold"], (0, -8.25, 8.4), (11.8, 0.2, 1.7), bevel=0.2)
    for sx in (-1, 1):
        k.box(WINDOW, (sx * 7.2, -4.0, 5.2), (3.0, 0.3, 2.6), bevel=0.2)  # warm windows
        lantern(k, (sx * 11.4, -7.0, 6.6), 0.8)
    return k.finish()


def dojo():
    k = Kit3("Dojo", 0.27)
    k.box(P["stone"], (0, 0, 0.6), (38, 18, 1.2), bevel=0.3)
    k.box(P["stone_d"], (0, -9.6, 0.3), (10, 3, 0.6), bevel=0.3)
    k.box(P["plaster"], (0, 1.5, 5.6), (31, 12, 8.8), bevel=0.06, seg=2)
    for i in range(6):
        x = -15.5 + i * 6.2
        k.cyl(P["roof_red"], (x, -6.2, 1.2), 0.85, 0.75, 8.6, n=8)
        k.box(P["gold"], (x, -6.2, 9.9), (2.2, 2.2, 0.6), bevel=0.3)
    k.box(P["wood_d"], (0, -4.7, 4.4), (5.2, 0.6, 6.4), bevel=0.1)  # door
    for sx in (-1, 1):
        k.box(WINDOW, (sx * 9.5, -4.6, 5.6), (5.0, 0.3, 3.0), bevel=0.15)
        lantern(k, (sx * 3.6, -7.2, 7.6), 0.8)
    k.roof(P["roof_teal"], (0, 1.2, 10.2), 35, 18, 4.2, lift=2.0, thick=1.0, n=3, ridge=P["gold"])
    k.box(P["plaster"], (0, 1.2, 14.6), (16, 6, 2.0), bevel=0.1)
    k.roof(P["roof_teal"], (0, 1.2, 15.6), 19, 9, 2.6, lift=1.4, thick=0.8, n=2, ridge=P["gold"])
    k.box(P["wood_d"], (0, -9.6, 9.4), (12.6, 0.8, 2.4), bevel=0.25)  # sign board
    k.box(P["gold"], (0, -9.95, 9.4), (11.8, 0.2, 1.7), bevel=0.2)
    return k.finish()


def shrine():
    k = Kit3("BeltShrine", 0.27)
    for i in range(3):  # steps towards the front
        k.box(P["stone"], (0, -9.5 - i * 3.6, 1.5 - i * 0.5), (16, 3.8, 3.0 - i * 1.0), bevel=0.12)
    k.box(P["stone"], (0, 0, 1.5), (30, 18, 3.0), bevel=0.12, seg=2)
    k.box(P["plaster"], (0, 2.0, 6.6), (20, 10, 7.2), bevel=0.08, seg=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(P["roof_red"], (sx * 11.5, 2 + sy * 6.2, 3.0), 0.9, 0.8, 7.6, n=8)
    k.box(P["wood_d"], (0, -3.1, 5.8), (5.0, 0.5, 5.6), bevel=0.1)
    k.roof(P["roof_red"], (0, 2.0, 10.6), 28, 18, 4.0, lift=2.0, thick=1.0, n=3, ridge=P["gold"])
    k.box(P["plaster"], (0, 2.0, 14.9), (12, 6, 2.0), bevel=0.1)
    k.roof(P["roof_red"], (0, 2.0, 16.0), 15, 9, 2.6, lift=1.4, thick=0.8, n=2, ridge=P["gold"])
    k.ball(P["gold"], (0, 2.0, 19.6), 1.0, sub=1)
    # front arch carrying the name board
    for sx in (-1, 1):
        k.cyl(P["roof_red"], (sx * 7.4, -14.3, 0.0), 0.8, 0.7, 12.4, n=8)
        k.ball(P["gold"], (sx * 7.4, -14.3, 13.0), 0.9, sub=1)
        lantern(k, (sx * 5.4, -14.6, 9.0), 0.8)
    k.box(P["roof_red"], (0, -14.3, 12.0), (18.5, 1.2, 1.3), bevel=0.3)
    k.box(P["wood_d"], (0, -14.3, 10.4), (13.6, 0.7, 1.5), bevel=0.25)
    # the belt: a big golden knot above the door
    k.rod(P["gold"], (-3.2, -3.6, 9.4), (3.2, -3.6, 9.4), 0.6, n=8)
    k.ball(P["gold"], (0, -3.9, 9.4), 1.0, sub=1)
    for sx in (-1, 1):
        k.beam(P["gold"], (sx * 0.5, -3.9, 9.0), (sx * 1.7, -3.9, 7.0), 0.9, 0.35)
    return k.finish()


def house(name, wall, roof_col, w, d):
    k = Kit3(name, 0.27)
    k.box(P["stone"], (0, 0, 0.4), (w, d, 0.8), bevel=0.3)
    k.box(wall, (0, 0.3, 3.6), (w - 2.4, d - 2.6, 5.8), bevel=0.08, seg=2)
    k.box(P["wood_d"], (-w * 0.2, -(d - 2.6) / 2 - 0.05, 2.6), (2.4, 0.4, 3.8), bevel=0.15)
    k.box(P["gold"], (w * 0.2, -(d - 2.6) / 2 - 0.05, 3.9), (2.6, 0.3, 2.2), bevel=0.2, glow=True)
    k.roof(roof_col, (0, 0.3, 6.3), w + 0.6, d + 0.6, 3.2, lift=1.3, thick=0.8, n=3, ridge=P["gold"])
    k.box(P["brick"], (w * 0.3, 1.5, 9.0), (1.6, 1.6, 2.6), bevel=0.2)
    return k.finish()


def village_gate():
    k = Kit3("VillageGate", 0.33)
    for sx in (-1, 1):
        k.box(P["stone"], (sx * 9.4, 0, 0.6), (3.4, 3.4, 1.2), bevel=0.25)
        k.cyl(P["roof_red"], (sx * 9.4, 0, 1.2), 1.0, 0.9, 10.4, n=8)
        k.ball(P["gold"], (sx * 9.4, 0, 12.6), 1.0, sub=1)
        lantern(k, (sx * 6.8, -0.6, 8.2), 0.8)
    k.box(P["wood_d"], (0, 0, 9.6), (22.5, 1.2, 1.2), bevel=0.3)
    k.box(P["roof_red"], (0, 0, 11.3), (25, 1.6, 1.4), bevel=0.3)
    k.roof(P["roof_teal"], (0, 0, 12.0), 26, 5, 1.6, lift=1.2, thick=0.7, n=3, ridge=P["gold"])
    return k.finish()


# ================================================================ props
def lamp_post():
    k = Kit3("LampPost", 0.07)
    k.cyl(P["stone"], (0, 0, 0), 0.7, 0.55, 0.6, n=8)
    k.cyl(P["wood_d"], (0, 0, 0.6), 0.26, 0.22, 6.6, n=6)
    k.beam(P["wood_d"], (0, 0, 6.6), (-1.4, 0, 6.9), 0.3, 0.3)
    k.rod(P["wood_d"], (-1.3, 0, 6.8), (-1.3, 0, 6.0), 0.07, n=5, bevel=0)
    lantern(k, (-1.3, 0, 5.2), 0.7)
    k.ball(P["gold"], (0, 0, 7.4), 0.35, sub=1)
    return k.finish()


def stone_lantern():
    k = Kit3("StoneLantern", 0.07)
    k.cyl(P["stone_d"], (0, 0, 0), 1.0, 0.8, 0.7, n=8)
    k.cyl(P["stone"], (0, 0, 0.7), 0.42, 0.38, 2.0, n=6)
    k.box(P["stone"], (0, 0, 2.95), (1.7, 1.7, 0.5), bevel=0.3)
    k.box(WINDOW, (0, 0, 3.75), (1.1, 1.1, 1.1), bevel=0.15)
    k.box(P["stone_d"], (0, 0, 4.6), (2.2, 2.2, 0.6), bevel=0.3, top=0.5)
    k.ball(P["stone"], (0, 0, 5.1), 0.3, sub=1)
    return k.finish()


def flag_pillar():
    k = Kit3("FlagPillar", 0.08)
    k.box(P["stone"], (0, 0, 0.8), (3.4, 3.4, 1.6), bevel=0.2)
    k.cyl(P["stone"], (0, 0, 1.6), 1.1, 0.9, 7.0, n=8)
    k.box(P["gold"], (0, 0, 9.0), (2.6, 2.6, 0.8), bevel=0.3)
    k.cyl(P["wood_d"], (0, 0, 9.4), 0.2, 0.16, 6.0, n=5)
    for i in range(3):
        k.box(P["roof_red"] if i != 1 else P["cream"], (1.7 + 0.1 * i, 0, 14.4 - i * 1.3), (3.2 - 0.4 * i, 0.3, 1.3), bevel=0.3)
    k.ball(P["gold"], (0, 0, 15.6), 0.4, sub=1)
    return k.finish()


def big_drum():
    k = Kit3("BigDrum", 0.08)
    for sx in (-1, 1):
        k.beam(P["wood_d"], (sx * 1.4, -1.0, 0), (sx * 1.4, 0, 2.2), 0.45, 0.45)
        k.beam(P["wood_d"], (sx * 1.4, 1.0, 0), (sx * 1.4, 0, 2.2), 0.45, 0.45)
    k.rod(P["roof_red"], (-1.3, 0, 3.0), (1.3, 0, 3.0), 2.0, n=12, bevel=0.15)
    for sx in (-1, 1):
        k.rod(P["cream"], (sx * 1.3, 0, 3.0), (sx * 1.45, 0, 3.0), 1.75, n=12, bevel=0)
        k.rod(P["gold"], (sx * 1.1, 0, 3.0), (sx * 1.3, 0, 3.0), 2.08, n=12, bevel=0)
    return k.finish()


def training_dummy():
    k = Kit3("TrainingDummy", 0.07)
    k.cyl(P["stone"], (0, 0.4, 0), 0.9, 0.7, 0.5, n=8)
    k.cyl(P["wood"], (0, 0.4, 0.5), 0.5, 0.45, 3.4, n=8)
    k.ball(P["wood"], (0, 0.4, 4.4), 0.7, sub=1)
    k.box(P["roof_red"], (0, 0.4, 4.5), (1.5, 1.5, 0.3), bevel=0.3)
    for z, s in ((3.2, 1), (2.2, -1), (1.4, 1)):
        k.rod(P["wood_d"], (0, 0.4, z), (s * 1.3, -0.6, z + 0.1), 0.16, n=6)
    return k.finish()


def weapon_rack():
    k = Kit3("WeaponRack", 0.07)
    for sx in (-1, 1):
        k.box(P["wood_d"], (sx * 2.5, 0, 2.0), (0.5, 1.2, 4.0), bevel=0.2)
        k.box(P["wood_d"], (sx * 2.5, 0, 0.25), (0.7, 1.8, 0.5), bevel=0.3)
    for z in (1.2, 3.6):
        k.box(P["wood"], (0, 0, z), (5.4, 0.5, 0.45), bevel=0.3)
    for i, col in enumerate((P["wood"], P["stone"], P["gold"], P["wood"])):
        x = -1.8 + i * 1.2
        k.rod(col, (x, -0.35, 0.3), (x, -0.35, 5.6), 0.14, n=6)
        k.ball(P["roof_red"] if i % 2 else P["stone"], (x, -0.35, 5.8), 0.3, sub=1)
    return k.finish()


def pine():
    k = Kit3("PineTree", 0.1)
    k.cyl(P["bark"], (0, 0, 0), 0.9, 0.7, 4.0, n=7)
    for i in range(4):
        r = 4.4 - i * 0.9
        k.cyl(P["leaf2"] if i % 2 == 0 else P["leaf"], (0, 0, 3.0 + i * 3.0), r, r * 0.25, 4.2, n=8, bevel=0.15)
    return k.finish()


def blossom():
    k = Kit3("BlossomTree", 0.1)
    k.rod(P["bark"], (0, 0, 0), (0.6, 0, 5.0), 0.8, 0.55, n=7)
    k.rod(P["bark"], (0.5, 0, 4.2), (-1.8, 0.4, 7.0), 0.45, 0.3, n=6)
    for x, y, z, r, col in ((0.8, 0, 8.0, 3.4, "blossom"), (-2.2, 0.5, 7.6, 2.4, "blossom2"), (2.6, -0.6, 6.8, 2.2, "blossom2"), (0.4, 1.2, 10.2, 2.2, "blossom")):
        k.ball(P[col], (x, y, z), r, squash=(1, 1, 0.82))
    return k.finish()


def round_tree():
    k = Kit3("RoundTree", 0.1)
    k.cyl(P["bark"], (0, 0, 0), 0.8, 0.6, 5.0, n=7)
    k.ball(P["leaf"], (0, 0, 8.0), 4.0, squash=(1, 1, 0.9))
    k.ball(P["leaf2"], (2.4, 0.6, 6.4), 2.2)
    k.ball(P["leaf2"], (-2.2, -0.6, 6.8), 2.0)
    return k.finish()


def bamboo():
    k = Kit3("BambooClump", 0.07)
    for i, (x, y, h) in enumerate(((-1.6, 0.6, 8.5), (-0.6, 1.4, 10.5), (-1.4, -0.3, 7.0), (-0.2, 0.3, 9.4), (0.4, 1.0, 6.4))):
        k.rod(P["bamboo"] if i % 2 else P["bamboo2"], (x, y, 0), (x + 0.3, y, h), 0.32, 0.26, n=6)
        k.ball(P["leaf"], (x + 0.4, y, h + 0.2), 1.1, squash=(1.2, 1.2, 0.6), sub=1)
    return k.finish()


def rock():
    k = Kit3("Rock", 0.07)
    k.ball(P["stone"], (0, 0, 0.9), 2.0, squash=(1.1, 0.75, 0.6), sub=1)
    k.ball(P["stone_d"], (1.4, 0.3, 0.6), 1.2, squash=(1.0, 0.8, 0.6), sub=1)
    return k.finish()


def cloud(name, blobs):
    k = Kit3(name, 0.0)  # far away: no outline
    for x, y, z, r in blobs:
        k.ball(P["white"], (x, y, z), r, squash=(1.15, 1.0, 0.7), sub=2)
    return k.finish()


# ================================================================ training walls 1-3 (5 wide, 6 high, 0.9 thick, target towards -Y)
W, H, T = 5.0, 6.0, 0.9


def wall_brick():
    k = Kit3("TrainWall1", 0.07)
    k.box(P["stone"], (0, 0, 0.25), (W + 1.2, T + 0.9, 0.5), bevel=0.3)
    k.box(P["mortar"], (0, 0, 0.5 + (H - 1.0) / 2), (W, T, H - 1.0), bevel=0.05)
    rows, cols = 5, 3
    bh, bw = (H - 1.2) / rows, W / cols
    for r in range(rows):
        off = 0 if r % 2 == 0 else bw / 2
        x = -W / 2 - off
        while x < W / 2 - 1e-6:
            x0, x1 = max(x, -W / 2), min(x + bw, W / 2)
            if x1 - x0 > 0.3:
                k.box(P["brick"] if (r + int(x * 3)) % 2 else P["brick2"], ((x0 + x1) / 2, 0, 0.6 + bh * (r + 0.5)), (x1 - x0 - 0.14, T + 0.16, bh - 0.14), bevel=0.18)
            x += bw
    for sx in (-1, 1):
        k.box(P["wood_d"], (sx * (W / 2 + 0.3), 0, H / 2), (0.6, T + 0.4, H), bevel=0.2)
    k.box(P["roof_red"], (0, 0, H + 0.1), (W + 1.9, T + 1.3, 0.8), bevel=0.3, top=0.7)
    k.box(P["gold"], (0, 0, H + 0.62), (W + 0.8, 0.5, 0.36), bevel=0.3)
    target(k, -T / 2 - 0.08, 2.7)
    return k.finish()


def wall_bamboo():
    k = Kit3("TrainWall2", 0.07)
    k.box(P["stone"], (0, 0, 0.25), (W + 1.2, T + 0.9, 0.5), bevel=0.3)
    n = 8
    for i in range(n):
        x = -W / 2 + (i + 0.5) * W / n
        h = H - 0.3 + 0.4 * math.sin(i * 1.9)
        k.cyl(P["bamboo"] if i % 2 == 0 else P["bamboo2"], (x, 0, 0.5), W / n / 2 - 0.02, W / n / 2 - 0.05, h - 0.5, n=7, bevel=0.2)
    for sx in (-1, 1):
        k.cyl(P["bamboo2"], (sx * (W / 2 + 0.4), 0, 0.4), 0.42, 0.38, H + 0.3, n=8)
        k.ball(P["gold"], (sx * (W / 2 + 0.4), 0, H + 0.9), 0.45, sub=1)
    for z in (1.2, 4.8):
        k.box(P["wood_d"], (0, -T / 2 - 0.1, z), (W + 1.1, 0.3, 0.4), bevel=0.3)
        k.box(P["wood_d"], (0, T / 2 + 0.1, z), (W + 1.1, 0.3, 0.4), bevel=0.3)
    target(k, -T / 2 - 0.3, 2.9, r=1.45)
    return k.finish()


def wall_gate():
    k = Kit3("TrainWall3", 0.07)
    k.box(P["stone"], (0, 0, 0.25), (W + 1.5, T + 1.1, 0.5), bevel=0.3)
    for sx in (-1, 1):
        k.cyl(P["roof_red"], (sx * (W / 2 + 0.3), 0, 0.5), 0.42, 0.38, H - 0.9, n=8)
        k.box(P["gold"], (sx * (W / 2 + 0.3), 0, H - 0.3), (1.1, 1.1, 0.36), bevel=0.3)
    for leaf in (-1, 1):
        k.box(P["wood"], (leaf * W / 4, 0, 0.5 + (H - 1.4) / 2), (W / 2 - 0.1, T * 0.6, H - 1.4), bevel=0.08)
        for z in (1.2, H - 1.5):
            for j in range(2):
                k.ball(P["gold"], (leaf * (0.6 + j * 1.2), -T * 0.3 - 0.05, z), 0.2, sub=1)
    k.box(P["wood_d"], (0, 0, H - 0.6), (W + 1.4, T + 0.3, 0.5), bevel=0.3)
    k.roof(P["roof_teal"], (0, 0, H - 0.3), W + 1.6, T + 2.0, 0.9, lift=0.7, thick=0.4, n=2, ridge=P["gold"])
    target(k, -T * 0.3 - 0.06, 2.8, r=1.4)
    return k.finish()


# ================================================================ start area: kiosk and capacity sign
def kiosk():
    k = Kit3("SellKiosk", 0.07)
    k.box(P["wood_d"], (0, 0, 0.2), (5.0, 3.0, 0.4), bevel=0.3)
    k.box(P["wood"], (0, -0.5, 1.5), (4.6, 1.5, 2.2), bevel=0.15, seg=2)
    k.box(P["cream"], (0, -0.6, 2.75), (5.0, 2.0, 0.34), bevel=0.3)
    for sx in (-1, 1):
        k.cyl(P["wood_d"], (sx * 2.2, 1.0, 0.4), 0.2, 0.18, 5.2, n=6)
        k.cyl(P["wood_d"], (sx * 2.2, -1.2, 2.9), 0.16, 0.14, 2.2, n=6)
    for i in range(5):  # striped awning with a scalloped edge
        col = P["roof_red"] if i % 2 == 0 else P["cream"]
        k.beam(col, (-2.0 + i * 1.0, 1.4, 5.9), (-2.0 + i * 1.0, -1.9, 4.9), 1.0, 0.3, bevel=0.3)
        k.ball(col, (-2.0 + i * 1.0, -1.95, 4.8), 0.5, sub=1)
    k.cyl(P["gold"], (-1.3, -0.6, 2.9), 0.42, 0.42, 0.6, n=8, bevel=0.2)  # coins
    k.cyl(P["gold"], (-0.5, -0.4, 2.9), 0.42, 0.42, 0.3, n=8, bevel=0.2)
    k.box(P["roof_red"], (1.2, -0.5, 3.3), (1.3, 1.0, 0.9), bevel=0.25)  # cash box
    k.box(P["gold"], (0, -1.28, 1.6), (1.8, 0.14, 1.0), bevel=0.25)
    return k.finish()


def pitch_sign():
    k = Kit3("PitchSign", 0.06)
    k.cyl(P["wood_d"], (0, 0.15, 0), 0.22, 0.2, 2.6, n=6)
    k.box(P["wood"], (0, 0, 3.5), (4.0, 0.5, 2.4), bevel=0.25, seg=2)
    k.box(P["navy"], (0, -0.24, 3.5), (3.3, 0.12, 1.7), bevel=0, glow="sign")  # the game writes "n/11" here
    k.ball(P["gold"], (-1.9, 0, 4.8), 0.3, sub=1)
    k.ball(P["gold"], (1.9, 0, 4.8), 0.3, sub=1)
    return k.finish()



# ================================================================ mini pitch module (replaces the map v1 module "MiniPitch"; placed at 0.8)
# Blender frame of the module: origin at the gate, the pitch runs towards +X (Roblox -X), Y across. Grass 30 x 44: x = 5 .. 35, y = -22 .. 22.
def mini_pitch():
    k = Kit3("MiniPitch", 0.12)
    for i in range(6):  # bright striped grass
        k.flat(P["pitch"] if i % 2 == 0 else P["pitch2"], [(5 + i * 5, -22, 0.03), (10 + i * 5, -22, 0.03), (10 + i * 5, 22, 0.03), (5 + i * 5, 22, 0.03)])
    k.flat(P["grass2"], [(1, -24.5, 0.01), (39, -24.5, 0.01), (39, 24.5, 0.01), (1, 24.5, 0.01)])  # apron under the fence
    z = 0.05
    for a, b in (((5, -22), (35, -22)), ((35, -22), (35, 22)), ((35, 22), (5, 22)), ((5, 22), (5, -22)), ((5, 0), (35, 0))):  # touch lines + halfway line
        k.line(P["chalk"], a, b, 0.5, z)
    for j in range(16):  # centre circle
        a0, a1 = 2 * math.pi * j / 16, 2 * math.pi * (j + 1) / 16
        k.line(P["chalk"], (20 + 4.5 * math.cos(a0), 4.5 * math.sin(a0)), (20 + 4.5 * math.cos(a1), 4.5 * math.sin(a1)), 0.5, z)
    for sy in (-1, 1):  # penalty boxes
        y0, y1 = sy * 22, sy * 16
        for a, b in (((13, y0), (13, y1)), ((13, y1), (27, y1)), ((27, y1), (27, y0))):
            k.line(P["chalk"], a, b, 0.5, z)
    # fence: chunky posts and one rail, gap for the gate at the front (x = 1)
    xs, ys = (1, 10.5, 20, 29.5, 39), (-24.5, -16.3, -8.2, 8.2, 16.3, 24.5)
    for x in xs:
        for sy in (-1, 1):
            k.cyl(P["cream"], (x, sy * 24.5, 0), 0.45, 0.4, 2.6, n=6, bevel=0.2)
    for y in ys[1:-1]:
        for x in (1, 39):
            k.cyl(P["cream"], (x, y, 0), 0.45, 0.4, 2.6, n=6, bevel=0.2)
    for sy in (-1, 1):
        k.beam(P["cream"], (1, sy * 24.5, 1.8), (39, sy * 24.5, 1.8), 0.4, 0.5)
        k.beam(P["cream"], (1, sy * 24.5, 1.8), (1, sy * 8.2, 1.8), 0.4, 0.5)
    k.beam(P["cream"], (39, -24.5, 1.8), (39, 24.5, 1.8), 0.4, 0.5)
    for sy in (-1, 1):  # gate posts with golden balls
        k.cyl(P["roof_red"], (1, sy * 5.6, 0), 0.9, 0.8, 8.2, n=8)
        k.ball(P["gold"], (1, sy * 5.6, 9.0), 1.0, sub=1)
        k.box(P["stone"], (1, sy * 5.6, 0.4), (2.4, 2.4, 0.8), bevel=0.25)
    for sy in (-1, 1):  # mini goals
        for x in (15.5, 24.5):
            k.cyl(P["white"], (x, sy * 22, 0), 0.28, 0.28, 3.4, n=6, bevel=0)
            k.beam(P["white"], (x, sy * 22, 3.3), (x, sy * 24.0, 0.2), 0.3, 0.3)
        k.beam(P["white"], (15.5, sy * 22, 3.4), (24.5, sy * 22, 3.4), 0.5, 0.5)
    for i in range(3):  # small stand behind the far touch line
        k.box(P["navy"] if i % 2 == 0 else P["cream"], (41.5 + i * 1.7, 0, 0.9 + i * 1.1), (1.9, 34, 1.8 + i * 2.2), bevel=0.08)
    k.box(P["wood_d"], (46.2, 0, 3.6), (0.8, 35, 7.2), bevel=0.15)
    return k.finish()


def mini_pitch_label():
    """the tinted part of the mini pitch (the game colours it with the pitch accent): gate beam, little roof, pennants"""
    k = Kit3("MiniPitchLabel", 0.12)
    wh = P["white"]
    k.box(wh, (1, 0, 7.6), (1.4, 13.6, 1.3), bevel=0.3)
    for i in range(3):
        k.box(wh, (1, 0, 8.5 + i * 0.5), (2.6 - i * 0.6, 15.0 - i * 3.6, 0.5), bevel=0.3)
    for sy in (-1, 1):
        k.box(wh, (1, sy * 24.5, 3.2), (0.3, 2.0, 1.2), bevel=0.3)
    return k.finish()


def player_pad():
    """the 11 position markers on a pitch (tinted by the game: open / locked)"""
    k = Kit3("PlayerPad", 0.04)
    k.cyl(P["white"], (0, 0, 0), 1.3, 1.2, 0.11, n=12, bevel=0.3)
    return k.finish()


def upgrade_pad():
    """the Coach's UPGRADE pad"""
    k = Kit3("UpgradePad", 0.07)
    k.box((0x4B, 0xE3, 0x6A), (0, 0, 0.13), (6.4, 6.4, 0.26), bevel=0.35)
    for i in range(3):
        y = -1.5 + i * 1.5
        k.beam(P["cream"], (-1.4, y - 0.7, 0.3), (0, y + 0.3, 0.3), 0.5, 0.12, bevel=0.3)
        k.beam(P["cream"], (1.4, y - 0.7, 0.3), (0, y + 0.3, 0.3), 0.5, 0.12, bevel=0.3)
    return k.finish()


# ================================================================ training balls 1-3 (radius 0.75, one mesh each)
def band(k, col, axis, r=0.77, w=0.1):
    a = Vector(axis).normalized()
    k.rod(col, tuple(-a * w / 2), tuple(a * w / 2), r, n=14, bevel=0)


def ball_leather():
    k = Kit3("TrainBall1", 0.05)
    k.ball((0xB8, 0x74, 0x3C), (0, 0, 0), 0.75)
    for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        band(k, P["wood_d"], axis)
    for d in ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1)):
        k.ball(P["cream"], tuple(Vector(d).normalized() * 0.72), 0.12, sub=1)
    return k.finish()


def ball_rattan():
    k = Kit3("TrainBall2", 0.05)
    k.ball((0xE8, 0xC8, 0x78), (0, 0, 0), 0.75)
    for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, -1, 0), (0, 1, 1), (0, 1, -1), (1, 0, 1), (1, 0, -1)):
        band(k, P["wood"], axis, r=0.775, w=0.08)
    return k.finish()


def ball_dojo():
    k = Kit3("TrainBall3", 0.05)
    k.ball(P["white"], (0, 0, 0), 0.75)
    band(k, P["red"], (0, 0, 1), r=0.78, w=0.34)
    band(k, P["gold"], (0, 0, 1), r=0.8, w=0.1)
    for sz in (-1, 1):
        k.ball(P["red"], (0, 0, sz * 0.6), 0.32, squash=(1, 1, 0.6), sub=1)
    return k.finish()


def roblox_box(objs):
    """bounding box of a piece in ROBLOX axes (Blender x, y, z -> Roblox -x, z, y): centre and size, for MapKit.Style3Modules"""
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    return "size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f)" % (s[0], s[2], s[1], -c[0], c[2], c[1])


# ================================================================ build and export
TOWN = [shop, dojo, shrine, lambda: house("House0", P["plaster"], P["roof_red"], 17, 12.5), lambda: house("House1", P["sand"], P["roof_teal"], 16.5, 12),
        lambda: house("House2", P["plaster"], P["wood_d"], 14, 11.5), village_gate, lamp_post, stone_lantern, flag_pillar, big_drum, training_dummy, weapon_rack,
        pine, blossom, round_tree, bamboo, rock,
        lambda: cloud("CloudA", [(0, 0, 0, 14), (-13, 1, -2, 10), (12, -1, -1, 11), (3, 2, 5, 9)]),
        lambda: cloud("CloudB", [(0, 0, 0, 11), (10, 0, -1, 8), (-9, 1, -1.5, 7)]),
        lambda: cloud("CloudC", [(0, 0, 0, 16), (-15, 0, -3, 11), (14, 1, -2, 12), (-4, 2, 6, 10), (7, -1, 5, 8)])]
WALLS = [wall_brick, wall_bamboo, wall_gate]
START = [kiosk, pitch_sign]
PITCH = [mini_pitch, mini_pitch_label, player_pad, upgrade_pad]
BALLS = [ball_leather, ball_rattan, ball_dojo]
report = {}
x = 0.0


def run(fns, fbx):
    global x
    objs_all = []
    for fn in fns:
        objs = fn()
        name = objs[0]["kk_piece"]
        lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
        report[name] = {"tris": tris(objs), "size": [round(hi[i] - lo[i], 1) for i in range(3)], "meshes": [o.name for o in objs]}
        print("STYLE3", name, report[name]["tris"], report[name]["size"])
        objs_all.append((objs, hi[0] - lo[0]))
    flat = [o for objs, _ in objs_all for o in objs]
    export(flat, os.path.join(OUT, fbx))
    for objs, w in objs_all:
        for o in objs:
            o.location.x = x + w / 2
        x += w + 5
    return flat


run(TOWN, "KK3_Town.fbx")
run(WALLS, "KK3_Walls.fbx")
start_objs = run(START, "KK3_StartKit.fbx")
pitch_objs = run(PITCH, "KK3_Pitch.fbx")
run(BALLS, "KK3_Balls.fbx")
for name in ("MiniPitch", "MiniPitchLabel", "PlayerPad", "UpgradePad"):
    print("MODULE", name, "{", roblox_box([o for o in pitch_objs if o["kk_piece"] == name]), "},")
with open(os.path.join(HERE, "style3_report.json"), "w") as fh:
    json.dump(report, fh, indent=1)
print("STYLE3 total", sum(v["tris"] for v in report.values()), "pieces", len(report), "max", max(v["tris"] for v in report.values()))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "style3.blend"))
