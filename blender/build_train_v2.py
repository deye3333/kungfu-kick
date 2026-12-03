# Kungfu Kick: TRAINING action v2 (batch Z2): kick the ball against a practice wall, the ball rebounds to the foot, four kick styles.
# Review in Blender first; nothing is exported to the game here.
# Run:  blender.exe -b --factory-startup -P build_train_v2.py      -> writes train_v2.blend + train_v2_report.json next to this file
# The R15 block rig, the keying helpers and the closed-form leg IK are taken from build_train.py (same folder, not modified).
# Axes: Blender X = right, Y = forward (towards the wall), Z = up. Units = studs.
#
# Action "Train_WallDrill" (armature), 30 FPS, 120 frames = 4 reps of 30 frames (1 rep per second), frame 121 = frame 1:
#   rep a  frames   1- 30  Drill_Instep      right instep drive, low and hard                 Hit at 12
#   rep b  frames  31- 60  Drill_Inside      left inside-foot push                            Hit at 42
#   rep c  frames  61- 90  Drill_Volley      right-foot volley at thigh / hip height          Hit at 72
#   rep d  frames  91-120  Drill_KungfuSide  kung-fu side kick (right) on a ball at knee height  Hit at 102
# Action "Ball_WallDrill" (ball object): leaves the foot on each Hit frame, reaches the wall 7 frames later (markers "Wall"),
# bounces once on the ground on the way back and arrives at the next kicking foot exactly on the next Hit frame.
import bpy, os, sys, math, json
from math import radians
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "build_train.py"), encoding="utf-8").read()
_rig = _src.split("# ---------------------------------------------------------------- the drill")[0]
_ik = _src.split("# ---------------------------------------------------------------- leg IK: solve and bake every frame")[1].split("\n\nbake_legs()")[0]
exec(compile(_rig, "build_train.py (rig)", "exec"))  # scene, arm, arm_data, BONES, key_rot, key_loc, key_foot, make_mat, A, B, FPS ...

OUT_BLEND = os.path.join(HERE, "train_v2.blend")
REP = 30
REPS = ["Drill_Instep", "Drill_Inside", "Drill_Volley", "Drill_KungfuSide"]
TOTAL = REP * len(REPS)  # 120
HIT_AT = 12  # contact frame inside each rep
WALL_AFTER = 7  # frames from the foot to the wall
R = 0.75  # ball radius (the game ball is 1.5 studs across)
WALL_Y = 7.0  # front face of the practice wall
G = 60.0  # visual gravity for the ball arcs (studs / s^2)
scene.frame_start = 1
scene.frame_end = TOTAL + 1

# ---------------------------------------------------------------- the four kicks (written for a RIGHT-foot kick; "L" reps are mirrored)
HOME = {"Right": (0.5, 0.0, A), "Left": (-0.5, 0.0, A)}
BASE_HIPS = ((0.0, 0.0, 1.93), (-3, 0, 0))
# per style: hips {frame: (pos, rot)}, kicking foot {frame: (ankle, toe pitch, yaw)}, support foot yaw {frame: yaw}, upper body FK
STYLES = {
    "Drill_Instep": {
        "side": "Right",
        "hips": {3: ((-0.10, -0.05, 1.92), (-6, -10, 2)), 8: ((-0.16, 0.10, 1.90), (-8, -18, 4)), 12: ((-0.18, 0.30, 1.92), (-2, 14, 5)), 15: ((-0.16, 0.36, 1.95), (4, 22, 4)), 21: ((-0.04, 0.06, 1.93), (-3, 2, 1)), 26: ((0.0, 0.0, 1.87), (-5, 0, 0))},
        "foot": {2: (HOME["Right"], 0, -8), 5: ((0.58, -0.70, 0.62), -30, -6), 8: ((0.56, -0.92, 1.02), -62, -4), 10: ((0.50, -0.20, 0.66), -46, 0), 11: ((0.47, 0.30, 0.50), -36, 0), 12: ((0.42, 0.92, 0.46), -30, 0), 13: ((0.42, 1.20, 0.66), -26, 0), 15: ((0.44, 1.30, 1.00), -12, 0), 19: ((0.50, 0.50, 0.50), -10, -4), 22: (HOME["Right"], 0, -8)},
        "support_yaw": {1: 8, 8: 14, 12: 22, 16: 18, 22: 8},
        "fk": {
            "UpperTorso": {3: (-4, 12, 0), 8: (-6, 22, -3), 12: (6, -16, -4), 16: (8, -20, -2), 22: (-3, 0, 0)},
            "Head": {8: (4, -10, 0), 12: (-6, 8, 0), 22: (0, 0, 0)},
            "RightUpperArm": {3: (20, 0, -18), 8: (48, 0, -30), 12: (-30, 0, -38), 16: (-36, 0, -30), 22: (8, 0, -10)},
            "RightLowerArm": {3: (40, 0, 0), 8: (50, 0, 0), 12: (24, 0, 0), 22: (30, 0, 0)},
            "LeftUpperArm": {3: (-10, 0, 22), 8: (-34, 0, 40), 12: (40, 0, 46), 16: (52, 0, 36), 22: (8, 0, 10)},
            "LeftLowerArm": {3: (30, 0, 0), 8: (20, 0, 0), 12: (50, 0, 0), 22: (30, 0, 0)},
        },
        "ball_z": R, "wall_z": 1.55, "ground_y": 4.3,
    },
    "Drill_Inside": {
        "side": "Left",  # written as a right-foot kick, mirrored at build time
        "hips": {4: ((-0.12, 0.0, 1.90), (-4, -6, 2)), 9: ((-0.16, 0.12, 1.88), (-5, -14, 3)), 12: ((-0.16, 0.22, 1.89), (-3, -20, 3)), 16: ((-0.12, 0.20, 1.91), (-2, -12, 2)), 21: ((-0.03, 0.04, 1.93), (-3, 0, 0)), 26: ((0.0, 0.0, 1.88), (-5, 0, 0))},
        "foot": {2: (HOME["Right"], 0, -8), 5: ((0.66, -0.42, 0.42), -8, -50), 8: ((0.64, -0.50, 0.46), -6, -70), 10: ((0.52, 0.10, 0.34), 0, -78), 11: ((0.46, 0.36, 0.32), 2, -80), 12: ((0.38, 0.74, 0.33), 4, -80), 14: ((0.36, 1.00, 0.42), 6, -74), 18: ((0.46, 0.50, 0.40), 0, -40), 21: (HOME["Right"], 0, -8)},
        "support_yaw": {1: 8, 12: 14, 21: 8},
        "fk": {
            "UpperTorso": {4: (-3, 6, 0), 9: (-4, 12, -2), 12: (-2, -6, -2), 21: (-3, 0, 0)},
            "Head": {9: (6, -6, 0), 12: (6, 4, 0), 21: (0, 0, 0)},
            "RightUpperArm": {4: (10, 0, -16), 9: (24, 0, -24), 12: (-12, 0, -26), 21: (8, 0, -10)},
            "RightLowerArm": {4: (34, 0, 0), 12: (28, 0, 0), 21: (30, 0, 0)},
            "LeftUpperArm": {4: (0, 0, 18), 9: (-14, 0, 28), 12: (22, 0, 30), 21: (8, 0, 10)},
            "LeftLowerArm": {4: (30, 0, 0), 12: (40, 0, 0), 21: (30, 0, 0)},
        },
        "ball_z": R, "wall_z": 1.20, "ground_y": 4.6,
    },
    "Drill_Volley": {
        "side": "Right",
        "hips": {4: ((-0.12, -0.04, 1.93), (2, -8, 3)), 9: ((-0.18, 0.02, 1.96), (8, -14, 6)), 12: ((-0.20, 0.10, 1.98), (14, 10, 8)), 15: ((-0.18, 0.12, 1.98), (12, 18, 6)), 21: ((-0.04, 0.02, 1.93), (-2, 2, 1)), 26: ((0.0, 0.0, 1.87), (-5, 0, 0))},
        "foot": {2: (HOME["Right"], 0, -8), 5: ((0.66, -0.55, 0.70), -35, -6), 8: ((0.78, -0.30, 1.30), -70, -4), 10: ((0.74, 0.36, 1.42), -58, 4), 11: ((0.66, 0.70, 1.48), -34, 8), 12: ((0.50, 1.16, 1.60), -14, 10), 13: ((0.42, 1.30, 1.78), -4, 12), 15: ((0.42, 1.10, 1.70), -20, 8), 19: ((0.52, 0.40, 0.80), -30, -2), 22: (HOME["Right"], 0, -8)},
        "support_yaw": {1: 8, 9: 18, 12: 30, 16: 24, 22: 8},
        "fk": {
            "UpperTorso": {4: (0, 8, 0), 9: (4, 18, -6), 12: (8, -14, -10), 16: (6, -18, -6), 22: (-3, 0, 0)},
            "Head": {9: (-4, -8, 2), 12: (-10, 6, 4), 22: (0, 0, 0)},
            "RightUpperArm": {4: (16, 0, -22), 9: (40, 0, -44), 12: (-26, 0, -52), 16: (-30, 0, -40), 22: (8, 0, -10)},
            "RightLowerArm": {4: (36, 0, 0), 9: (30, 0, 0), 12: (16, 0, 0), 22: (30, 0, 0)},
            "LeftUpperArm": {4: (-6, 0, 30), 9: (-20, 0, 58), 12: (30, 0, 64), 16: (36, 0, 50), 22: (8, 0, 10)},
            "LeftLowerArm": {4: (26, 0, 0), 9: (14, 0, 0), 12: (30, 0, 0), 22: (30, 0, 0)},
        },
        "ball_z": 1.62, "wall_z": 3.0, "ground_y": 4.0,
    },
    "Drill_KungfuSide": {
        "side": "Right",
        "hips": {4: ((-0.14, 0.0, 1.92), (0, 20, 4)), 8: ((-0.24, 0.10, 1.96), (2, 52, 10)), 12: ((-0.30, 0.26, 1.98), (4, 74, 16)), 15: ((-0.26, 0.18, 1.97), (3, 60, 12)), 20: ((-0.08, 0.04, 1.93), (-2, 14, 3)), 23: ((0.0, 0.0, 1.93), (-3, 0, 0)), 27: ((0.0, 0.0, 1.87), (-5, 0, 0))},
        "foot": {2: (HOME["Right"], 0, -8), 5: ((0.56, -0.10, 0.70), -20, 20), 8: ((0.36, 0.22, 1.28), -10, 56), 10: ((0.30, 0.66, 1.26), 0, 76), 11: ((0.27, 0.98, 1.23), 4, 84), 12: ((0.22, 1.42, 1.18), 6, 88), 13: ((0.24, 1.30, 1.20), 4, 86), 15: ((0.34, 0.62, 1.26), -4, 70), 19: ((0.52, 0.12, 0.60), -14, 20), 22: (HOME["Right"], 0, -8)},
        "support_yaw": {1: 8, 6: 30, 12: 62, 16: 50, 22: 8},
        "fk": {
            "UpperTorso": {4: (-2, -8, -4), 8: (0, -20, -14), 12: (2, -30, -22), 15: (0, -22, -16), 22: (-3, 0, 0)},
            "Head": {8: (0, -24, 6), 12: (0, -40, 10), 22: (0, 0, 0)},
            "RightUpperArm": {4: (26, 0, -20), 8: (40, 10, -40), 12: (20, 0, -70), 16: (30, 0, -44), 22: (8, 0, -10)},
            "RightLowerArm": {4: (60, 0, 0), 8: (70, 0, 0), 12: (20, 0, 0), 22: (30, 0, 0)},
            "LeftUpperArm": {4: (40, 0, 14), 8: (58, 0, 18), 12: (64, -10, 24), 16: (56, 0, 18), 22: (8, 0, 10)},
            "LeftLowerArm": {4: (80, 0, 0), 8: (96, 0, 0), 12: (100, 0, 0), 22: (30, 0, 0)},
        },
        "ball_z": 1.18, "wall_z": 2.0, "ground_y": 4.2,
    },
}
READY = {"UpperTorso": (-3, 0, 0), "Head": (0, 0, 0), "RightUpperArm": (8, 0, -10), "RightLowerArm": (30, 0, 0), "LeftUpperArm": (8, 0, 10), "LeftLowerArm": (30, 0, 0), "LeftHand": (0, 0, 0), "RightHand": (0, 0, 0)}


def mirror_name(name):
    return name.replace("Right", "\0").replace("Left", "Right").replace("\0", "Left")


def mx(p):
    return (-p[0], p[1], p[2])


for i, style_name in enumerate(REPS):
    st = STYLES[style_name]
    r0 = i * REP  # frame r0 + n, n = 1..30
    flip = st["side"] == "Left"
    kick, support = ("Left", "Right") if flip else ("Right", "Left")
    sgn = -1 if flip else 1
    # ready pose on the first frame of the rep (and on frame 121 after the last rep)
    key_loc("LowerTorso", r0 + 1, BASE_HIPS[0])
    key_rot("LowerTorso", r0 + 1, BASE_HIPS[1])
    for name, e in READY.items():
        key_rot(name, r0 + 1, e)
    key_foot("Right", r0 + 1, HOME["Right"], 0, -8)
    key_foot("Left", r0 + 1, HOME["Left"], 0, 8)
    for n, (pos, rot) in sorted(st["hips"].items()):
        key_loc("LowerTorso", r0 + n, mx(pos) if flip else pos)
        key_rot("LowerTorso", r0 + n, (rot[0], rot[1] * sgn, rot[2] * sgn))
    for n, (pos, pitch, yaw) in sorted(st["foot"].items()):
        key_foot(kick, r0 + n, mx(pos) if flip else pos, pitch, yaw * sgn)
    for n, yaw in sorted(st["support_yaw"].items()):  # the support foot stays on its spot and only pivots
        key_foot(support, r0 + n, HOME[support], 0, yaw * sgn)
    key_foot(support, r0 + 28, HOME[support], 0, 8 * sgn)
    for name, keys in st["fk"].items():
        for n, e in sorted(keys.items()):
            key_rot(mirror_name(name) if flip else name, r0 + n, (e[0], e[1] * sgn, e[2] * sgn))
    for name, e in READY.items():  # back to ready before the small bounce at the end of the rep
        key_rot(name, r0 + 24, e)
# frame 121 = frame 1
key_loc("LowerTorso", TOTAL + 1, BASE_HIPS[0])
key_rot("LowerTorso", TOTAL + 1, BASE_HIPS[1])
for name, e in READY.items():
    key_rot(name, TOTAL + 1, e)
key_foot("Right", TOTAL + 1, HOME["Right"], 0, -8)
key_foot("Left", TOTAL + 1, HOME["Left"], 0, 8)

exec(compile(_ik, "build_train.py (leg IK)", "exec"))  # defines bake_legs()
bake_legs()
action = arm.animation_data.action
action.name = "Train_WallDrill"
action.use_fake_user = True
bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------- foot measurements used to place the ball
def bone_world(name, tail=False):
    pb = arm.pose.bones[name]
    return (arm.matrix_world @ (pb.tail if tail else pb.head)).copy()


def foot_distance(side, point):
    """distance from `point` to the foot segment ankle -> toe tip"""
    a, b = bone_world(side + "Foot"), bone_world(side + "Foot", tail=True)
    ab = b - a
    t = max(0.0, min(1.0, (point - a).dot(ab) / ab.length_squared))
    return (point - (a + ab * t)).length


HITS = []  # per rep: frame, side, ball centre at contact
for i, style_name in enumerate(REPS):
    st = STYLES[style_name]
    f = i * REP + HIT_AT
    scene.frame_set(f)
    bpy.context.view_layer.update()
    side = st["side"]
    toe = bone_world(side + "Foot", tail=True)
    ankle = bone_world(side + "Foot")
    mid = (toe + ankle) / 2
    # the ball sits just in front of the foot at the style's height, touching it: walk forward until the gap equals the radius
    c = Vector((mid.x, min(ankle.y, toe.y), st["ball_z"]))
    while foot_distance(side, c) < R + 0.01:
        c.y += 0.005
    HITS.append({"frame": f, "side": side, "pos": c.copy(), "style": style_name})

# ---------------------------------------------------------------- practice wall (Blender-made, same kit and palette as map v2)
sys.path.insert(0, os.path.join(HERE, "map_v2"))
from kk2_kit import Kit, C  # noqa: E402

WALL_W, WALL_H, WALL_T = 5.0, 6.0, 0.9  # narrow enough to sit inside one player slot with a 1 stud margin (see SLOT below)
k = Kit("TrainingWall", seed=21)
k.box("stone", C["stone_d"], (0, 0, 0.2), (WALL_W + 1.2, WALL_T + 0.8, 0.4))  # stone footing
rows, cols = 11, 4
bh, bw = (WALL_H - 0.4 - 0.5) / rows, WALL_W / cols
for r in range(rows):  # running-bond brick courses, each brick its own block with a mortar gap
    off = 0.0 if r % 2 == 0 else bw / 2
    x = -WALL_W / 2 - off
    while x < WALL_W / 2 - 1e-6:
        x0, x1 = max(x, -WALL_W / 2), min(x + bw, WALL_W / 2)
        if x1 - x0 > 0.08:
            shade = (0.92 + 0.16 * ((r * 7 + int((x + 9) * 3)) % 5) / 4)
            col = tuple(min(255, int(v * shade)) for v in C["roof_red"])
            k.box("stone", col, ((x0 + x1) / 2, 0, 0.4 + bh * (r + 0.5)), (x1 - x0 - 0.05, WALL_T, bh - 0.05))
        x += bw
k.box("plaster", C["plaster_d"], (0, 0, 0.4 + (WALL_H - 0.9) / 2), (WALL_W - 0.02, WALL_T - 0.12, WALL_H - 0.9))  # mortar core behind the bricks
for sx in (-1, 1):  # timber posts
    k.box("wood", C["wood_d"], (sx * (WALL_W / 2 + 0.25), 0, WALL_H / 2), (0.5, WALL_T + 0.3, WALL_H))
k.box("wood", C["lacquer"], (0, 0, WALL_H - 0.25), (WALL_W + 1.3, WALL_T + 0.4, 0.5))  # lacquered top beam
k.box("roof", C["roof"], (0, 0, WALL_H + 0.25), (WALL_W + 1.9, WALL_T + 1.3, 0.5), top=0.72)  # tiled cap
k.box("roof", C["roof_ridge"], (0, 0, WALL_H + 0.6), (WALL_W + 1.5, 0.5, 0.25))
# painted target on the front face (-Y): white disc, red ring, red bull's eye; thin plates that sit proud of the bricks
TARGET_Z = 2.6


def disc(col, r0, r1, depth, mat="plaster", n=24):
    y0, y1 = -WALL_T / 2 - depth, -WALL_T / 2 - depth + 0.03
    v, q = [], []
    for j in range(n):
        a = 2 * math.pi * j / n
        ca, sa = math.cos(a), math.sin(a)
        v += [(r0 * ca, y0, TARGET_Z + r0 * sa), (r1 * ca, y0, TARGET_Z + r1 * sa), (r0 * ca, y1, TARGET_Z + r0 * sa), (r1 * ca, y1, TARGET_Z + r1 * sa)]
    for j in range(n):
        a0, a1 = 4 * j, 4 * ((j + 1) % n)
        q.append((a0, a0 + 1, a1 + 1, a1))  # front
        q.append((a0 + 1, a0 + 3, a1 + 3, a1 + 1))  # outer rim
        if r0 > 1e-6:
            q.append((a0 + 2, a0, a1, a1 + 2))  # inner rim
    k.faces_from(mat, col, v, q, jitter=0.02)


disc(C["cream"], 0.0, 1.8, 0.04)
disc(C["paper_red"], 1.15, 1.5, 0.06, mat="fabric")
disc(C["paper_red"], 0.0, 0.5, 0.06, mat="fabric")
wall_parts = k.finish()
wall_root = bpy.data.objects.new("TrainingWall", None)
wall_root.empty_display_size = 0.5
wall_root.location = (0, WALL_Y + WALL_T / 2, 0)  # front face at y = WALL_Y
scene.collection.objects.link(wall_root)
wall_tris = 0
for o in wall_parts:
    o.parent = wall_root
    o.hide_select = True
    o.data.calc_loop_triangles()
    wall_tris += len(o.data.loop_triangles)
    m = make_mat("Wall_" + o["kk_mat"], (0.8, 0.8, 0.8))
    try:  # show the vertex colours in the viewport
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        m.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    except Exception:
        pass
    o.data.materials.append(m)

# ---------------------------------------------------------------- the ball: the game's own ball mesh, with its own Action
ball = None
ITEMS = os.path.join(HERE, "kk_items.blend")
if os.path.exists(ITEMS):
    try:
        with bpy.data.libraries.load(ITEMS, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n == "Ball_0"]
        ball = dst.objects[0] if dst.objects else None
    except Exception:
        ball = None
ball_note = "game ball mesh Ball_0 from kk_items.blend"
if ball is None:
    ball = bpy.data.objects.new("Ball", None)
    ball.empty_display_type = "SPHERE"
    ball.empty_display_size = R
    ball_note = "Empty sphere (kk_items.blend / Ball_0 not found)"
else:
    ball.parent = None
    ball.name = "Ball"
    size = max(ball.dimensions) if max(ball.dimensions) > 1e-6 else 1.5
    s = 2 * R / size
    ball.scale = (ball.scale[0] * s, ball.scale[1] * s, ball.scale[2] * s)
if ball.name not in scene.collection.objects:
    scene.collection.objects.link(ball)
base_scale = tuple(ball.scale)
ball.rotation_mode = "XYZ"


def arc(p0, p1, f0, f1, f, gravity=True):
    """position at frame f on a ballistic arc from p0 (frame f0) to p1 (frame f1): linear in x, y; parabola under G in z"""
    T = (f1 - f0) / FPS
    t = (f - f0) / FPS
    u = t / T
    p = p0.lerp(p1, u)
    if gravity:
        vz = (p1.z - p0.z + 0.5 * G * T * T) / T
        p.z = p0.z + vz * t - 0.5 * G * t * t
    return p


# key points of one full cycle (frames continue past 120 so the last return reaches the first kick of the next cycle)
SEGS = []  # (f0, f1, p0, p1, gravity)
WALL_FRAMES, GROUND_FRAMES = [], []
for i, h in enumerate(HITS):
    st = STYLES[h["style"]]
    nxt = HITS[(i + 1) % len(HITS)]
    f0 = h["frame"]
    fw = f0 + WALL_AFTER
    f1 = f0 + REP
    p_wall = Vector((h["pos"].x * 0.35, WALL_Y - R, st["wall_z"]))
    rolling_out = abs(st["ball_z"] - R) < 1e-6 and st["wall_z"] <= R + 0.5
    SEGS.append((f0, fw, h["pos"], p_wall, not rolling_out))
    # way back: one ground bounce, then on to the next kicking foot
    fg = fw + 9
    p_ground = Vector((nxt["pos"].x * 0.7, st["ground_y"], R))
    SEGS.append((fw, fg, p_wall, p_ground, True))
    SEGS.append((fg, f1, p_ground, nxt["pos"], True))
    WALL_FRAMES.append(fw)
    GROUND_FRAMES.append(fg)


def ball_at(f):
    for ff in (f, f + TOTAL, f - TOTAL):
        for f0, f1, p0, p1, grav in SEGS:
            if f0 <= ff <= f1:
                p = arc(p0, p1, f0, f1, ff, grav)
                p.z = max(p.z, R)  # never below the ground
                return p
    return HITS[0]["pos"].copy()


spin = 0.0
prev = ball_at(1)
ball_low, ball_wall_gap, ball_jump = 1e9, 1e9, 0.0
for f in range(1, TOTAL + 2):
    p = ball_at(f)
    step = p - prev
    ball_jump = max(ball_jump, step.length)
    spin += (step.y / R)  # rolls forward on the way out, backward on the way back
    prev = p
    ball.location = p
    ball.rotation_euler = (-spin, 0, 0)
    sq = 1.0
    cyc = ((f - 1) % TOTAL) + 1
    if cyc in WALL_FRAMES:
        sq = 0.72  # squashed flat against the wall for one frame
    elif (cyc - 1) in WALL_FRAMES or (cyc + 1) in WALL_FRAMES:
        sq = 0.9
    ball.scale = (base_scale[0] * (1 + (1 - sq) * 0.5), base_scale[1] * sq, base_scale[2] * (1 + (1 - sq) * 0.5))
    ball.keyframe_insert("location", frame=f)
    ball.keyframe_insert("rotation_euler", frame=f)
    ball.keyframe_insert("scale", frame=f)
    ball_low = min(ball_low, p.z - R)
    ball_wall_gap = min(ball_wall_gap, WALL_Y - (p.y + R))
# frame 121 must equal frame 1 exactly (rotation: same orientation is not required for a sphere, but keep the spin continuous)
ball.animation_data.action.name = "Ball_WallDrill"
ball.animation_data.action.use_fake_user = True
for fc in ball.animation_data.action.fcurves if hasattr(ball.animation_data.action, "fcurves") else []:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"

for h in HITS:
    scene.timeline_markers.new("Hit", frame=h["frame"])
    try:
        action.pose_markers.new("Hit").frame = h["frame"]
    except Exception:
        pass
for fw in WALL_FRAMES:
    scene.timeline_markers.new("Wall", frame=((fw - 1) % TOTAL) + 1)
for i, name in enumerate(REPS):
    scene.timeline_markers.new(name, frame=i * REP + 1)

# ---------------------------------------------------------------- the player's slot (numbers from src/shared/TeamConfig.lua, not guessed)
# One slot = one mini pitch: grass 30 (across, pitch x) x 44 (along, pitch z), TeamConfig.PlotSize; the six pitches are 60 studs apart.
# The 11 team pads use pitch z from -19 to 11, so the free strip is the front of the pitch (z 13.5 .. 22). The drill is laid ACROSS the pitch
# in that strip: Blender X = 17.5 - pitch z, Blender Y = pitch x + 5 (the player stands at pitch x = -5, z = 17.5 and kicks towards +x).
SLOT_X = (17.5 - 22.0, 17.5 + 22.0)  # Blender X range of the slot (pitch z 22 .. -22)
SLOT_Y = (-15.0 + 5.0, 15.0 + 5.0)  # Blender Y range of the slot (pitch x -15 .. 15)
PADS = [(-4, 11), (3.5, -1), (0, -19), (4, 11), (-3.5, -1), (-3.5, -12), (3.5, -12), (-10.5, 0), (10.5, 0), (-10.5, -11), (10.5, -11)]  # TeamConfig.Pads (x, z)
PAD_HALF = 1.3  # MapData PlayerPad is 2.6 studs across
bm_slot = bpy.data.meshes.new("SlotBounds")
bm_slot.from_pydata([(SLOT_X[0], SLOT_Y[0], 0.02), (SLOT_X[1], SLOT_Y[0], 0.02), (SLOT_X[1], SLOT_Y[1], 0.02), (SLOT_X[0], SLOT_Y[1], 0.02)], [(0, 1), (1, 2), (2, 3), (3, 0)], [])
slot_obj = bpy.data.objects.new("SlotBounds", bm_slot)
slot_obj.display_type = "WIRE"
slot_obj.hide_render = True
slot_obj.hide_select = True
slot_obj.show_in_front = True
scene.collection.objects.link(slot_obj)
for n, (px, pz) in enumerate(PADS):
    e = bpy.data.objects.new("TeamPad_%02d" % (n + 1), None)
    e.empty_display_type = "CIRCLE"
    e.empty_display_size = PAD_HALF
    e.rotation_euler = (radians(90), 0, 0)
    e.location = (17.5 - pz, px + 5.0, 0.03)
    e.hide_render = True
    e.hide_select = True
    scene.collection.objects.link(e)

# ground, light, camera
gm = bpy.data.meshes.new("Ground")
gm.from_pydata([(SLOT_X[0] - 6, SLOT_Y[0] - 6, 0), (SLOT_X[1] + 6, SLOT_Y[0] - 6, 0), (SLOT_X[1] + 6, SLOT_Y[1] + 6, 0), (SLOT_X[0] - 6, SLOT_Y[1] + 6, 0)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new("Ground", gm)
gm.materials.append(make_mat("Grass", (0.30, 0.55, 0.32)))
ground.hide_select = True
scene.collection.objects.link(ground)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.rotation_euler = (radians(50), 0, radians(-140))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.location = (7.0, -7.5, 4.6)
look = Vector((0.0, 3.2, 1.8))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 32
scene.collection.objects.link(cam)
scene.camera = cam


# ---------------------------------------------------------------- checks (numbers)
def sole_low(side):
    pb = arm.pose.bones[side + "Foot"]
    M = arm.matrix_world @ pb.matrix @ arm_data.bones[side + "Foot"].matrix_local.inverted()
    sx = -1 if side == "Left" else 1
    c, s = Vector((sx * 0.5, 0, 0.156)), Vector((1.01, 1.0, 0.31))
    low = 1e9
    for dx in (-0.5, 0.5):
        for dy in (-0.5, 0.5):
            for dz in (-0.5, 0.5):
                low = min(low, (M @ Vector((c.x + dx * s.x, c.y + dy * s.y, c.z + dz * s.z))).z)
    return low


names = [b[0] for b in BONES if not b[0].startswith("IK_")]
snap, ball_snap = {}, {}
low = {"Left": 1e9, "Right": 1e9}
slide = {}
ankle_speed = {}
prev_ankle = {}
for f in range(1, TOTAL + 2):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    if f in (1, TOTAL + 1):
        snap[f] = {n: arm.pose.bones[n].matrix.copy() for n in names}
        ball_snap[f] = ball.matrix_world.translation.copy()
    rep = min((f - 1) // REP, len(REPS) - 1)
    support = "Right" if STYLES[REPS[rep]]["side"] == "Left" else "Left"
    for side in ("Left", "Right"):
        low[side] = min(low[side], sole_low(side))
        a = bone_world(side + "Foot")
        if side in prev_ankle:
            ankle_speed[(f, side)] = (a - prev_ankle[side]).length * FPS
        prev_ankle[side] = a
    d = (bone_world(support + "Foot") - Vector(HOME[support])).length
    slide[REPS[rep]] = max(slide.get(REPS[rep], 0.0), d)
hit_rows = []
for h in HITS:
    scene.frame_set(h["frame"])
    bpy.context.view_layer.update()
    gap = foot_distance(h["side"], ball.matrix_world.translation.copy())
    window = {f: ankle_speed.get((f, h["side"]), 0.0) for f in range(h["frame"] - 4, h["frame"] + 4)}
    hit_rows.append({"style": h["style"], "frame": h["frame"], "foot": h["side"], "foot_to_ball_centre": round(gap, 3), "ball_centre": [round(v, 2) for v in h["pos"]],
                     "ankle_speed_at_hit": round(window[h["frame"]], 1), "peak_speed_frame": max(window, key=window.get)})
loop_pos = max((snap[1][n].translation - snap[TOTAL + 1][n].translation).length for n in names)
loop_rot = max(math.degrees(snap[1][n].to_quaternion().rotation_difference(snap[TOTAL + 1][n].to_quaternion()).angle) for n in names)
report = {
    "armature_action": action.name,
    "ball_action": ball.animation_data.action.name,
    "fps": FPS,
    "frames": TOTAL,
    "loop_mismatch_body_position_studs": round(loop_pos, 5),
    "loop_mismatch_body_rotation_deg": round(loop_rot, 4),
    "loop_mismatch_ball_studs": round((ball_snap[1] - ball_snap[TOTAL + 1]).length, 5),
    "hits": hit_rows,
    "wall_frames": [((f - 1) % TOTAL) + 1 for f in WALL_FRAMES],
    "ground_bounce_frames": [((f - 1) % TOTAL) + 1 for f in GROUND_FRAMES],
    "ball_lowest_gap_to_ground": round(ball_low, 4),
    "ball_smallest_gap_to_wall": round(ball_wall_gap, 4),
    "ball_longest_step_per_frame": round(ball_jump, 3),
    "support_ankle_max_slide_by_rep": {k2: round(v, 5) for k2, v in slide.items()},
    "foot_lowest_z": {k2: round(v, 4) for k2, v in low.items()},
    "wall": {"object": "TrainingWall", "size": [WALL_W, WALL_T, WALL_H], "triangles": wall_tris, "front_face_y": WALL_Y},
    "ball": ball_note,
}
# margins to the slot edge and to the nearest team pad over the whole loop (player bones, ball, wall)
def edge_margin(x, y, pad=0.0):
    return min(x - pad - SLOT_X[0], SLOT_X[1] - (x + pad), y - pad - SLOT_Y[0], SLOT_Y[1] - (y + pad))


def pad_gap(x, y, pad=0.0):
    return min(math.hypot(x - (17.5 - pz), y - (px + 5.0)) - PAD_HALF - pad for px, pz in PADS)


margin = {"player": 1e9, "ball": 1e9, "wall": 1e9}
pad_clear = {"player": 1e9, "ball": 1e9, "wall": 1e9}
wall_pts = []
for o in wall_parts:
    for corner in o.bound_box:
        wall_pts.append(o.matrix_world @ Vector(corner))
bpy.context.view_layer.update()
wall_pts = [o.matrix_world @ Vector(corner) for o in wall_parts for corner in o.bound_box]
for p in wall_pts:
    margin["wall"] = min(margin["wall"], edge_margin(p.x, p.y))
    pad_clear["wall"] = min(pad_clear["wall"], pad_gap(p.x, p.y))
for f in range(1, TOTAL + 1):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    for n in names:
        for tail in (False, True):
            p = bone_world(n, tail)
            margin["player"] = min(margin["player"], edge_margin(p.x, p.y, 0.55))  # 0.55 = half a body block around the bone
            pad_clear["player"] = min(pad_clear["player"], pad_gap(p.x, p.y, 0.55))
    b = ball.matrix_world.translation
    margin["ball"] = min(margin["ball"], edge_margin(b.x, b.y, R))
    pad_clear["ball"] = min(pad_clear["ball"], pad_gap(b.x, b.y, R))
report["slot"] = {"source": "TeamConfig.PlotSize: one mini pitch, grass 30 x 44 studs; pitches 60 studs apart", "blender_x_range": SLOT_X, "blender_y_range": SLOT_Y,
                  "min_margin_to_slot_edge": {k2: round(v, 3) for k2, v in margin.items()}, "min_gap_to_team_pads": {k2: round(v, 3) for k2, v in pad_clear.items()}}
with open(os.path.join(HERE, "train_v2_report.json"), "w") as fh:    json.dump(report, fh, indent=1)
for key, v in report.items():
    print("TRAIN2", key, v)

scene.frame_end = TOTAL  # loop range 1..120
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("TRAIN2 saved", OUT_BLEND)
