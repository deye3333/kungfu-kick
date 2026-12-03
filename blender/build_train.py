# Kungfu Kick: TRAINING action for the R15 block rig (batch Z1). Review in Blender first; nothing is exported to the game here.
# Run:  blender.exe -b --factory-startup -P build_train.py        -> writes train_v1.blend next to this file
# Axes: Blender X = right, Y = forward (the dummy is in front), Z = up. Units = studs. Same rig and proportions as build_kick_v3.py
# (joint positions measured from StarterCharacter). Legs: two-bone IK solved in closed form and baked every frame, so the planted
# foot never slides and the knee always bends forward.
#
# Action "Train_KickDrill": 30 FPS, loop of exactly 30 frames (1 rep per second, like the training station).
#   1  guard stance (left foot forward)      4  right foot leaves the ground        8  chamber: thigh leads, shin folded
#   12 CONTACT: low right roundhouse kick into the dummy, the shin snaps out on this frame (marker "Hit")
#   16 re-chamber                            24 foot planted, back in guard          31 = frame 1 (loop range is 1..30)
import bpy, os, math, json
from math import radians
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_BLEND = os.path.join(HERE, "train_v1.blend")
MAP_BLEND = os.path.join(HERE, "map_v2", "out", "kk_map_v2.blend")  # holds the training dummy mesh of the station (KK2_MocNhan__*)
FPS = 30
LOOP = 30  # frames per rep
HIT = 12  # contact frame
A = 0.209  # ankle height when the foot is flat
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # Roblox vector -> Blender
DUMMY_Y = 2.5  # the dummy stands this far in front of the stance origin
CONTACT = Vector((0.45, DUMMY_Y, 1.30))  # where the instep meets the dummy's post (its right side as seen by the kicker)

# ---------------------------------------------------------------- scene
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = LOOP + 1  # frame 31 is baked as a copy of frame 1; the loop range is set to 1..30 at the end

# ---------------------------------------------------------------- armature (same as build_kick_v3.py)
arm_data = bpy.data.armatures.new("R15")
arm = bpy.data.objects.new("R15", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
BONES = [
    ("LowerTorso", None, (0, 0, 2.006), (0, 0, 2.406)),
    ("UpperTorso", "LowerTorso", (0, 0, 2.406), (0, 0, 4.055)),
    ("Head", "UpperTorso", (0, 0, 4.055), (0, 0, 5.2)),
]
for side, sx in (("Left", -1), ("Right", 1)):
    BONES += [
        (side + "UpperArm", "UpperTorso", (sx * 0.972, 0, 3.804), (sx * 1.5, 0, 3.020)),
        (side + "LowerArm", side + "UpperArm", (sx * 1.5, 0, 3.020), (sx * 1.5, 0, 2.250)),
        (side + "Hand", side + "LowerArm", (sx * 1.5, 0, 2.250), (sx * 1.5, 0, 1.95)),
        (side + "UpperLeg", "LowerTorso", (sx * 0.498, 0, 2.006), (sx * 0.5, 0, 1.136)),
        (side + "LowerLeg", side + "UpperLeg", (sx * 0.5, 0, 1.136), (sx * 0.5, 0, A)),
        (side + "Foot", side + "LowerLeg", (sx * 0.5, 0, A), (sx * 0.5, 0.5, A)),
        ("IK_" + side, None, (sx * 0.5, 0, A), (sx * 0.5, 0.5, A)),  # IK target of the ankle
    ]
for name, parent, head, tail in BONES:
    eb = arm_data.edit_bones.new(name)
    eb.head, eb.tail = head, tail
    if parent:
        eb.parent = arm_data.edit_bones[parent]
    if "Leg" in name:
        eb.align_roll((0, 1, 0))
    elif "Foot" in name or name.startswith("IK_"):
        eb.align_roll((0, 0, 1))
bpy.ops.object.mode_set(mode="POSE")
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"

# ---------------------------------------------------------------- block body (for viewing only)
PARTS = [
    ("LowerTorso", (0, 0, 2.206), (1.99, 1.0, 0.40), 1),
    ("UpperTorso", (0, 0, 3.206), (1.94, 1.0, 1.70), 1),
    ("Head", (0, 0, 4.592), (1.16, 1.16, 1.18), 0),
]
for side, sx in (("Left", -1), ("Right", 1)):
    PARTS += [
        (side + "UpperArm", (sx * 1.5, 0, 3.375), (1.0, 1.0, 1.24), 0),
        (side + "LowerArm", (sx * 1.5, 0, 2.782), (1.0, 1.0, 1.12), 0),
        (side + "Hand", (sx * 1.5, 0, 2.156), (0.98, 1.03, 0.32), 0),
        (side + "UpperLeg", (sx * 0.5, 0, 1.585), (0.99, 0.97, 1.36), 2),
        (side + "LowerLeg", (sx * 0.5, 0, 0.805), (0.99, 0.97, 1.30), 2),
        (side + "Foot", (sx * 0.5, 0, 0.156), (1.01, 1.0, 0.31), 3),
    ]


def make_mat(name, col):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    try:
        m.use_nodes = True
    except Exception:
        pass
    if m.node_tree:
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1)
    return m


MATS = [make_mat("Skin", (0.83, 0.60, 0.42)), make_mat("Shirt", (0.9, 0.9, 0.9)), make_mat("Pants", (0.05, 0.05, 0.08)), make_mat("Shoes", (0.9, 0.35, 0.05))]
verts, faces, fmat, groups = [], [], [], {}
CUBE_F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
for name, c, s, mi in PARTS:
    base = len(verts)
    for dx in (-0.5, 0.5):
        for dy in (-0.5, 0.5):
            for dz in (-0.5, 0.5):
                verts.append((c[0] + dx * s[0], c[1] + dy * s[1], c[2] + dz * s[2]))
    for f in CUBE_F:
        faces.append(tuple(base + i for i in f))
        fmat.append(mi)
    groups[name] = list(range(base, base + 8))
mesh = bpy.data.meshes.new("Body")
mesh.from_pydata(verts, [], faces)
for m in MATS:
    mesh.materials.append(m)
for i, p in enumerate(mesh.polygons):
    p.material_index = fmat[i]
mesh.update()
import bmesh

_bm = bmesh.new()
_bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces)
_bm.to_mesh(mesh)
_bm.free()
body = bpy.data.objects.new("Body", mesh)
scene.collection.objects.link(body)
for name, idx in groups.items():
    body.vertex_groups.new(name=name).add(idx, 1.0, "REPLACE")
body.parent = arm
body.modifiers.new("Armature", "ARMATURE").object = arm

# ---------------------------------------------------------------- keying helpers
last_q = {}


def rest(name):
    return arm_data.bones[name].matrix_local.to_3x3()


def delta_to_quat(name, D):
    Rc = rest(name)
    q = (Rc.inverted() @ D @ Rc).to_quaternion()
    if name in last_q and last_q[name].dot(q) < 0:
        q.negate()
    last_q[name] = q.copy()
    return q


def key_rot(name, frame, e):
    """e = degrees x, y, z in the Roblox convention (CFrame.Angles) relative to the parent:
    x < 0 leans forward / x > 0 swings a hanging limb forward, y > 0 turns left, z > 0 tilts left."""
    Dr = Matrix.Rotation(radians(e[0]), 3, "X") @ Matrix.Rotation(radians(e[1]), 3, "Y") @ Matrix.Rotation(radians(e[2]), 3, "Z")
    pb = arm.pose.bones[name]
    pb.rotation_quaternion = delta_to_quat(name, B @ Dr @ B.transposed())
    pb.keyframe_insert("rotation_quaternion", frame=frame)


def key_loc(name, frame, pos):
    """pos = position of the bone head in armature space (root bones only)."""
    bone = arm_data.bones[name]
    pb = arm.pose.bones[name]
    pb.location = rest(name).inverted() @ (Vector(pos) - bone.head_local)
    pb.keyframe_insert("location", frame=frame)


def key_foot(side, frame, pos, toe_up=0.0, yaw=0.0):
    """IK target of the ankle: position, toe pitch (degrees, positive = toes up) and yaw (positive = toes turn left)."""
    name = "IK_" + side
    key_loc(name, frame, pos)
    D = Matrix.Rotation(radians(yaw), 3, "Z") @ Matrix.Rotation(radians(toe_up), 3, "X")
    pb = arm.pose.bones[name]
    pb.rotation_quaternion = delta_to_quat(name, D)
    pb.keyframe_insert("rotation_quaternion", frame=frame)


# ---------------------------------------------------------------- the drill
# Support (left) foot: planted for the whole loop at one spot; it only pivots on the ball of the foot while the hips turn.
L_SPOT = (-0.55, 0.45, A)
R_HOME = (0.62, -0.55, A)
# frame: (hips position, (lean x, yaw y, tilt z))
HIPS = {
    1: ((0.00, -0.05, 1.88), (-4, -22, 0)),
    4: ((-0.06, 0.02, 1.90), (-3, -14, 2)),
    8: ((-0.16, 0.22, 1.96), (2, 18, 6)),
    11: ((-0.21, 0.42, 1.98), (5, 46, 9)),
    12: ((-0.22, 0.48, 1.98), (6, 55, 10)),
    14: ((-0.21, 0.44, 1.98), (5, 48, 9)),
    17: ((-0.15, 0.24, 1.95), (1, 20, 5)),
    21: ((-0.05, 0.02, 1.90), (-3, -10, 1)),
    24: ((0.00, -0.05, 1.88), (-4, -22, 0)),
    31: ((0.00, -0.05, 1.88), (-4, -22, 0)),
}
# frame: (ankle position, toe pitch, yaw). The snap (10 -> 12) is keyed frame by frame so the foot speeds up into the contact.
ANKLE_HIT = Vector((0.80, DUMMY_Y - 0.36, 1.30))
FOOT_R = {
    1: (R_HOME, 0, -28),
    2: (R_HOME, 0, -28),
    4: ((0.70, -0.38, 0.62), -30, -20),
    7: ((0.98, 0.25, 1.22), -45, 10),
    9: ((1.12, 0.78, 1.36), -50, 35),
    10: ((1.10, 1.12, 1.36), -35, 36),
    11: ((1.00, 1.55, 1.33), -18, 40),
    12: (tuple(ANKLE_HIT), -3, 44),  # the toes point from the ankle straight at the contact point
    13: ((0.92, 1.92, 1.31), -10, 44),
    15: ((1.08, 1.20, 1.34), -45, 45),
    18: ((0.92, 0.30, 0.95), -35, 5),
    21: ((0.72, -0.35, 0.42), -12, -20),
    23: (R_HOME, 0, -28),
    24: (R_HOME, 0, -28),
    31: (R_HOME, 0, -28),
}
FOOT_L = {1: (L_SPOT, 0, 18), 4: (L_SPOT, 0, 18), 8: (L_SPOT, 0, 40), 12: (L_SPOT, 0, 62), 15: (L_SPOT, 0, 55), 20: (L_SPOT, 0, 24), 24: (L_SPOT, 0, 18), 31: (L_SPOT, 0, 18)}
# upper body, Roblox-convention angles relative to the parent
FK = {
    "UpperTorso": {1: (-6, 14, 0), 4: (-6, 10, 0), 8: (-2, -8, -4), 12: (4, -26, -8), 15: (2, -18, -6), 20: (-5, 6, -1), 24: (-6, 14, 0), 31: (-6, 14, 0)},
    "Head": {1: (4, 10, 0), 8: (2, -6, 2), 12: (-2, -22, 4), 16: (0, -10, 2), 24: (4, 10, 0), 31: (4, 10, 0)},
    # guard: both fists up in front of the chest; on the kick the right arm swings down and back, the left stays up as a counterweight
    "LeftUpperArm": {1: (48, 0, 14), 8: (56, 0, 20), 12: (66, 10, 30), 16: (56, 0, 20), 24: (48, 0, 14), 31: (48, 0, 14)},
    "LeftLowerArm": {1: (96, 0, 0), 8: (88, 0, 0), 12: (70, 0, 0), 16: (88, 0, 0), 24: (96, 0, 0), 31: (96, 0, 0)},
    "RightUpperArm": {1: (44, 0, -12), 5: (30, 0, -18), 9: (-8, 0, -30), 12: (-38, 0, -40), 15: (-20, 0, -32), 20: (26, 0, -16), 24: (44, 0, -12), 31: (44, 0, -12)},
    "RightLowerArm": {1: (100, 0, 0), 5: (80, 0, 0), 9: (40, 0, 0), 12: (22, 0, 0), 15: (34, 0, 0), 20: (84, 0, 0), 24: (100, 0, 0), 31: (100, 0, 0)},
    "LeftHand": {1: (0, 0, 0), 31: (0, 0, 0)},
    "RightHand": {1: (0, 0, 0), 31: (0, 0, 0)},
}
for f, (pos, rot) in sorted(HIPS.items()):
    key_loc("LowerTorso", f, pos)
    key_rot("LowerTorso", f, rot)
for f, (pos, pitch, yaw) in sorted(FOOT_R.items()):
    key_foot("Right", f, pos, pitch, yaw)
for f, (pos, pitch, yaw) in sorted(FOOT_L.items()):
    key_foot("Left", f, pos, pitch, yaw)
for name, keys in FK.items():
    for f, e in sorted(keys.items()):
        key_rot(name, f, e)


# ---------------------------------------------------------------- leg IK: solve and bake every frame
def bake_legs():
    bones = arm_data.bones
    for f in range(1, scene.frame_end + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        pose = arm.evaluated_get(dg).pose.bones
        hips_m = pose["LowerTorso"].matrix @ bones["LowerTorso"].matrix_local.inverted()
        Dp = hips_m.to_3x3()
        for side in ("Left", "Right"):
            up, lo, ft, ik = bones[side + "UpperLeg"], bones[side + "LowerLeg"], bones[side + "Foot"], bones["IK_" + side]
            l1 = (lo.head_local - up.head_local).length
            l2 = (ft.head_local - lo.head_local).length
            H = hips_m @ up.head_local
            T = pose["IK_" + side].head.copy()
            Df = (pose["IK_" + side].matrix @ ik.matrix_local.inverted()).to_3x3()
            v = T - H
            d = min(max(v.length, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
            n = v.normalized()
            hint = (Dp @ Vector((0, 1, 0))) + (Df @ Vector((0, 1, 0))) * 0.5  # the knee points forward
            perp = hint - n * hint.dot(n)
            perp = perp.normalized() if perp.length > 1e-4 else Vector((0, 1, 0))
            a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
            h = math.sqrt(max(l1 * l1 - a * a, 0))
            K = H + n * a + perp * h
            E = H + n * d

            def frame_of(direction):
                z = -direction.normalized()
                x = perp.cross(z).normalized()
                y = z.cross(x)
                return Matrix((x, y, z)).transposed()

            Dt, Ds = frame_of(K - H), frame_of(E - K)
            for name, D in ((side + "UpperLeg", Dp.inverted() @ Dt), (side + "LowerLeg", Dt.inverted() @ Ds), (side + "Foot", Ds.inverted() @ Df)):
                pb = arm.pose.bones[name]
                pb.rotation_quaternion = delta_to_quat(name, D)
                pb.keyframe_insert("rotation_quaternion", frame=f)


bake_legs()
action = arm.animation_data.action
action.name = "Train_KickDrill"
action.use_fake_user = True
scene.timeline_markers.new("Hit", frame=HIT)
try:
    action.pose_markers.new("Hit").frame = HIT
except Exception:
    pass
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------------------------------------------------------- reference: the station's training dummy (or an Empty at the contact point)
dummy_note = "Empty only"
if os.path.exists(MAP_BLEND):
    try:
        with bpy.data.libraries.load(MAP_BLEND, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n.startswith("KK2_MocNhan__")]
        got = [o for o in dst.objects if o]
        for o in got:
            scene.collection.objects.link(o)
            o.location = (0, DUMMY_Y, 0)
            o.rotation_euler = (0, 0, 0)
            o.hide_select = True
        if got:
            dummy_note = "station dummy mesh from map_v2 (%d parts)" % len(got)
    except Exception as err:
        dummy_note = "Empty only (could not load the dummy: %s)" % err
mark = bpy.data.objects.new("HitPoint", None)
mark.empty_display_type = "SPHERE"
mark.empty_display_size = 0.18
mark.location = CONTACT
scene.collection.objects.link(mark)

# ground, light, camera (front three-quarter view)
gm = bpy.data.meshes.new("Ground")
gm.from_pydata([(-8, -6, 0), (8, -6, 0), (8, 8, 0), (-8, 8, 0)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new("Ground", gm)
gm.materials.append(make_mat("Grass", (0.30, 0.55, 0.32)))
ground.hide_select = True
scene.collection.objects.link(ground)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.rotation_euler = (radians(50), 0, radians(35))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.location = (7.5, 7.0, 3.2)
look = Vector((0.2, 1.1, 1.9))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam

# ---------------------------------------------------------------- checks (numbers)
def world(bone_name, tail=False):
    pb = arm.pose.bones[bone_name]
    return (arm.matrix_world @ (pb.tail if tail else pb.head)).copy()


def sole_low(side):
    """lowest point of the foot block (8 corners of the foot part) in world space"""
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
snap = {}
ankle_l, low_l, low_r, speed = [], [], [], {}
prev = None
for f in range(1, LOOP + 2):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    if f in (1, LOOP + 1):
        snap[f] = {n: (arm.pose.bones[n].matrix.copy()) for n in names}
    ankle_l.append(world("LeftFoot"))
    low_l.append(sole_low("Left"))
    low_r.append(sole_low("Right"))
    p = world("RightFoot")
    if prev is not None:
        speed[f] = (p - prev).length * FPS
    prev = p
    if f == HIT:
        toe = world("RightFoot", tail=True)
        ankle = world("RightFoot")
        hit_info = {"toe_to_contact": round((toe - CONTACT).length, 3), "instep_to_contact": round((((toe + ankle) / 2) - CONTACT).length, 3), "ankle": [round(v, 3) for v in ankle], "toe": [round(v, 3) for v in toe]}
loop_pos = max((snap[1][n].translation - snap[LOOP + 1][n].translation).length for n in names)
loop_rot = max(math.degrees(snap[1][n].to_quaternion().rotation_difference(snap[LOOP + 1][n].to_quaternion()).angle) for n in names)
slide = max((p - ankle_l[0]).length for p in ankle_l)
report = {
    "action": action.name,
    "fps": FPS,
    "loop_frames": LOOP,
    "hit_frame": HIT,
    "loop_mismatch_position_studs": round(loop_pos, 5),
    "loop_mismatch_rotation_deg": round(loop_rot, 4),
    "support_ankle_max_slide_studs": round(slide, 5),
    "support_foot_lowest_z": round(min(low_l), 4),
    "kick_foot_lowest_z": round(min(low_r), 4),
    "hit": hit_info,
    "kick_ankle_speed_studs_per_s": {str(f): round(speed[f], 1) for f in range(9, 16)},
    "peak_speed_frame": max(speed, key=speed.get),
    "dummy": dummy_note,
}
with open(os.path.join(HERE, "train_v1_report.json"), "w") as fh:
    json.dump(report, fh, indent=1)
for k, v in report.items():
    print("TRAIN", k, v)

scene.frame_end = LOOP  # loop range 1..30 (frame 31 = frame 1 stays keyed for a seamless cycle)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("TRAIN saved", OUT_BLEND)
