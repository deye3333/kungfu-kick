# Dựng rig R15 dạng khối + động tác sút trong Blender, lưu kick.blend và xuất dữ liệu cho game.
# Chạy:  blender.exe -b --factory-startup -P build_kick.py
# Trục: Blender X = phải, Y = hướng sút (trước mặt), Z = lên. Roblox: X = phải, Y = lên, -Z = trước mặt.
# Tỉ lệ khớp lấy từ StarterPlayer.StarterCharacter trong place. Đơn vị = stud.
import bpy, os, math
from math import radians
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_LUA = os.path.join(HERE, "..", "src", "client", "KickData.lua")
FPS = 30
DURATION = 7.967  # v3: 240 khung ở 30 FPS theo bảng 8 pha của anh Nhật
STRIKE = 1.55  # mốc chạm bóng theo thời gian gốc (trước khi chèn pha đứng)
OFF = 2.10  # mọi khoá từ lúc bắt đầu chạy đà (gốc 0.70) lùi lại OFF giây
XOFF = 2.4  # chạy đà chéo: đứng lệch trái bóng XOFF stud
YAW = -19.0  # hướng người khi chạy chéo vào bóng (âm = quay phải)
RENDER = os.environ.get("KKE_RENDER") == "1"
BALL = Vector((0.5, 9.0, 0.75))  # bóng: lệch phải 0.5, trước chỗ đứng 9.0, bán kính 0.75
EXPORT = os.environ.get("KKE_EXPORT") == "1"  # chỉ ghi KickData.lua cho game khi anh Nhật đã duyệt
A = 0.209  # độ cao khớp cổ chân khi bàn chân đặt phẳng
HIP_Z = 2.006
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # vector Roblox -> Blender


def F(t):
    return int(round(t * FPS)) + 1  # khung 1 là khung đầu


# Mốc (thời gian gốc 60 fps -> thời gian mới). Khung = giây * 30 + 1.
# đứng 1-55, thả tay 56-72, chạy đà 73-112, đặt chân trụ 113-120, chạm bóng 122, theo đà 125-155, hồi phục 156-190, giữ 191-240
ANCH = [(0, 0), (0.25, 0.30), (0.60, 1.80), (0.70, 2.40), (1.38, 3.733), (1.43, 3.90), (1.48, 3.967), (1.55, 4.033),
        (1.60, 4.10), (1.76, 4.47), (1.97, 4.90), (2.22, 5.60), (2.35, 6.30), (2.70, 7.967)]


def _lerp(pairs, x):
    if x <= pairs[0][0]:
        return pairs[0][1]
    for (a0, b0), (a1, b1) in zip(pairs, pairs[1:]):
        if x <= a1:
            return b0 + (x - a0) * (b1 - b0) / (a1 - a0)
    return pairs[-1][1]


def W(t):
    return _lerp(ANCH, t)


def Winv(n):
    return _lerp([(b, a) for a, b in ANCH], n)


STRIKE_NEW = W(STRIKE)


def side_x(y):
    return -XOFF * min(max(1 - y / 6.85, 0.0), 1.0)


def yaw_at(name, t):
    lo, hi = {"LowerTorso": (0.80, 1.30), "IK_Right": (0.78, 1.34), "IK_Left": (0.90, 1.30)}.get(name, (9, 9))
    return YAW if lo <= t <= hi else 0.0


# ---------------------------------------------------------------- scene
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = F(DURATION)

# ---------------------------------------------------------------- armature
arm_data = bpy.data.armatures.new("R15")
arm = bpy.data.objects.new("R15", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")

BONES = [  # tên phần R15, cha, đầu xương (khớp), đuôi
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
        ("IK_" + side, None, (sx * 0.5, 0, A), (sx * 0.5, 0.5, A)),  # đích IK của cổ chân
    ]
for name, parent, head, tail in BONES:
    eb = arm_data.edit_bones.new(name)
    eb.head, eb.tail = head, tail
    if parent:
        eb.parent = arm_data.edit_bones[parent]
    if "Leg" in name:
        eb.align_roll((0, 1, 0))  # trục X của xương = trục X nhân vật, gối gập quanh X
    elif "Foot" in name or name.startswith("IK_"):
        eb.align_roll((0, 0, 1))
bpy.ops.object.mode_set(mode="POSE")

for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"
# Chân dùng IK hai đốt giải bằng công thức (xem bake_legs bên dưới) rồi nướng thành khoá từng khung:
# cổ chân luôn nằm đúng đích IK_Left / IK_Right nên chân trụ không trượt, gối luôn gập ra trước.

# ---------------------------------------------------------------- thân khối để nhìn
PARTS = [  # tên, tâm, kích thước (x, y, z Blender), vật liệu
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


MATS = [
    make_mat("Skin", (0.83, 0.60, 0.42)),
    make_mat("Shirt", (0.9, 0.9, 0.9)),
    make_mat("Pants", (0.05, 0.05, 0.08)),
    make_mat("Shoes", (0.9, 0.35, 0.05)),
]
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
body =bpy.data.objects.new("Body", mesh)
scene.collection.objects.link(body)
for name, idx in groups.items():
    body.vertex_groups.new(name=name).add(idx, 1.0, "REPLACE")
body.parent = arm
body.modifiers.new("Armature", "ARMATURE").object = arm

# ---------------------------------------------------------------- khoá tư thế
last_q = {}


def rest(name):
    return arm_data.bones[name].matrix_local.to_3x3()


def key_rot(name, t, e):
    """e = góc (độ) x, y, z theo quy ước Roblox (CFrame.Angles), so với xương cha."""
    e = (e[0], e[1] + yaw_at(name, t), e[2])
    Dr = Matrix.Rotation(radians(e[0]), 3, "X") @ Matrix.Rotation(radians(e[1]), 3, "Y") @ Matrix.Rotation(radians(e[2]), 3, "Z")
    D = B @ Dr @ B.transposed()
    Rc = rest(name)
    q = (Rc.inverted() @ D @ Rc).to_quaternion()
    if name in last_q and last_q[name].dot(q) < 0:
        q.negate()
    last_q[name] = q.copy()
    pb = arm.pose.bones[name]
    pb.rotation_quaternion = q
    pb.keyframe_insert("rotation_quaternion", frame=F(W(t)))


def key_loc(name, t, pos):
    """pos = vị trí đầu xương trong không gian armature (chỉ cho xương không có cha)."""
    bone = arm_data.bones[name]
    pb = arm.pose.bones[name]
    pos = Vector(pos)
    pos.x += side_x(pos.y)
    pb.location = rest(name).inverted() @ (pos - bone.head_local)
    pb.keyframe_insert("location", frame=F(W(t)))


# Hông: (t, vị trí, (cúi tới = x âm, xoay trái = y dương, nghiêng trái = z dương))
HIPS = [
    (0.00, (0, 0, HIP_Z), (0, 0, 0)),
    (0.25, (0, 0, 1.876), (-3, 0, 0)),
    (Winv(1.80), (0, 0, 1.876), (-3, 0, 0)),
    (0.70, (0, 0.25, 1.86), (-7, 0, 0)),  # thả tay xong, dồn trọng tâm về trước
    (0.90, (0.08, 0.9, 1.92), (-14, 6, 0)),
    (1.07, (-0.08, 2.7, 1.92), (-22, -6, 0)),
    (1.22, (0.08, 4.9, 1.86), (-28, 8, 0)),
    (1.38, (-0.40, 6.60, 1.62), (-13, -10, 12)),  # chân trụ vừa đặt, người nghiêng trái ra xa bóng
    (1.43, (-0.45, 6.85, 1.66), (-10, -20, 16)),  # vung ra sau: hông mở sang phải, lưng ưỡn
    (1.48, (-0.45, 6.98, 1.74), (-9, -6, 17)),
    (1.55, (-0.45, 7.18, 1.88), (-8, 14, 16)),  # chạm bóng
    (1.60, (-0.38, 7.35, 1.90), (-11, 20, 10)),
    (1.68, (-0.2, 7.6, 1.95), (-13, 22, 3)),
    (1.78, (-0.05, 7.85, 1.98), (-10, 12, 0)),
    (1.90, (0.05, 8.1, 1.92), (-8, 5, 0)),
    (1.97, (0.05, 8.3, 1.78), (-10, 0, 0)),  # chân sút đáp xuống
    (2.35, (0, 9.15, HIP_Z), (0, 0, 0)),
    (2.70, (0, 9.15, HIP_Z), (0, 0, 0)),  # đứng nhìn theo bóng
]
for t, pos, e in HIPS:
    key_loc("LowerTorso", t, pos)
    key_rot("LowerTorso", t, e)

# Bàn chân (đích IK): (t, vị trí cổ chân, độ ngóc mũi chân). Hai khoá liền nhau cùng vị trí = chân bám sân.
FOOT_R = [
    (0.00, (0.5, 0, A), 0), (0.25, (1.15, 0, A), 0), (0.70, (1.15, 0, A), 0),
    (0.80, (0.6, 0.6, A + 0.45), -25), (0.90, (0.35, 1.3, A), 8), (0.94, (0.35, 1.3, A), 0),
    (0.98, (0.35, 1.3, A), -8), (1.11, (0.35, 3.4, A + 0.5), -30), (1.22, (0.35, 5.5, A), 8),
    (1.26, (0.35, 5.5, A), 0), (1.33, (0.35, 5.5, A), -15),
    # Quất roi (gần trước, xa sau): gối gập sâu ở cuối đà vung sau; đùi lao tới trước trong khi
    # cẳng chân còn trễ lại; rồi cẳng chân bung duỗi trong 4 khung, nhanh nhất đúng lúc chạm bóng.
    (1.43, (0.55, 5.95, 1.55), -55),  # vung ra sau hết cỡ, gót gần mông
    (1.48, (0.5, 6.25, 0.75), -65),  # gối đã vượt lên trước, gót vẫn kéo phía sau
    (1.55, (0.5, 8.15, 0.48), -50),  # chạm bóng bằng mu bàn chân, cổ chân khoá duỗi
    (1.60, (0.5, 8.75, 0.95), -30),
    (1.68, (0.45, 9.0, 1.6), -12),  # vung tới và lên
    (1.76, (0.42, 9.2, 1.8), -2),  # đỉnh theo đà
    (1.86, (0.45, 9.25, 1.1), 0),
    (1.97, (0.5, 9.1, A), 6), (2.01, (0.5, 9.1, A), 0), (2.70, (0.5, 9.1, A), 0),
]
FOOT_L = [
    (0.00, (-0.5, 0, A), 0), (0.25, (-1.15, 0, A), 0), (0.70, (-1.15, 0, A), 0), (0.74, (-1.15, 0, A), -8), (0.80, (-1.0, 0.25, A + 0.22), -20),
    (0.96, (-0.6, 1.7, A + 0.5), -30), (1.07, (-0.35, 3.3, A), 8), (1.11, (-0.35, 3.3, A), 0),
    (1.13, (-0.35, 3.3, A), -10), (1.27, (-0.45, 5.7, A + 0.45), -25), (1.38, (-0.55, 7.7, A), 10),
    (1.42, (-0.55, 7.7, A), 0), (1.90, (-0.55, 7.7, A), 0), (2.00, (-0.55, 7.7, A), -12),  # chân trụ giữ vững tới khi chân sút đáp
    (2.11, (-0.5, 8.5, A + 0.45), -20), (2.22, (-0.5, 9.2, A), 0), (2.70, (-0.5, 9.2, A), 0),  # bước hồi phục
]
for name, keys in (("IK_Right", FOOT_R), ("IK_Left", FOOT_L)):
    for t, pos, pitch in keys:
        key_loc(name, t, pos)
        key_rot(name, t, (pitch, 0, 0))

FK = {
    "UpperTorso": [  # vai xoay ngược hông
        (0.00, (0, 0, 0)), (0.25, (4, 0, 0)), (0.70, (4, 0, 0)), (0.90, (-4, -10, 0)), (1.07, (-4, 10, 0)),
        (1.22, (-5, -12, 0)), (1.38, (16, 14, 6)), (1.46, (27, 24, 6)), (1.55, (-3, -4, 4)),
        (1.68, (-26, -14, 0)), (1.78, (-22, -8, 0)), (1.90, (-8, -4, 0)), (2.30, (0, 0, 0)),
    ],
    "Head": [(0.00, (0, 0, 0)), (0.70, (0, 0, 0)), (1.22, (12, 0, 0)), (1.46, (-12, 0, 0)), (1.55, (0, 0, 0)), (1.68, (16, 0, 0)), (1.90, (6, 0, 0)), (2.30, (0, 0, 0))],
    "LeftUpperArm": [
        (0.00, (0, 0, 0)), (0.25, (0, 0, -14)), (0.70, (0, 0, -14)), (0.90, (35, 0, -12)), (1.07, (-30, 0, -15)),
        (1.22, (30, 0, -35)), (1.30, (10, 0, -74)), (1.38, (8, 0, -80)), (1.46, (20, 0, -82)), (1.55, (-12, 0, -55)),
        (1.68, (-28, 0, -25)), (1.90, (15, 0, -18)), (2.30, (0, 0, 0)),
    ],
    "RightUpperArm": [
        (0.00, (0, 0, 0)), (0.25, (0, 0, 14)), (0.70, (0, 0, 14)), (0.90, (-30, 0, 12)), (1.07, (38, 0, 14)),
        (1.22, (-32, 0, 22)), (1.38, (-50, 0, 26)), (1.46, (-62, 0, 30)), (1.55, (12, 0, 30)),
        (1.68, (32, 0, 22)), (1.90, (-15, 0, 14)), (2.30, (0, 0, 0)),
    ],
    "LeftLowerArm": [(0.00, (0, 0, 0)), (0.70, (5, 0, 0)), (0.90, (55, 0, 0)), (1.07, (60, 0, 0)), (1.22, (40, 0, 0)), (1.38, (15, 0, 0)), (1.46, (10, 0, 0)), (1.55, (15, 0, 0)), (1.68, (25, 0, 0)), (1.90, (30, 0, 0)), (2.30, (0, 0, 0))],
    "RightLowerArm": [(0.00, (0, 0, 0)), (0.70, (5, 0, 0)), (0.90, (55, 0, 0)), (1.07, (60, 0, 0)), (1.22, (55, 0, 0)), (1.38, (45, 0, 0)), (1.46, (40, 0, 0)), (1.55, (30, 0, 0)), (1.68, (25, 0, 0)), (1.90, (30, 0, 0)), (2.30, (0, 0, 0))],
}
# Đoạn bung của cú quất được khoá từng khung để tốc độ bàn chân tăng dần và đạt đỉnh đúng khung chạm bóng
# (khung 89 -> 93: mỗi khung đi xa hơn khung trước), sau đó hãm gấp trong 3 khung.
_P0, _PC, _P1 = (0.5, 6.25, 0.75), (0.5, 8.15, 0.48), (0.5, 8.75, 0.95)
# 30 FPS: đoạn bung chỉ có 2 khung (120 -> 122), khoá thêm khung 121 ở 35% quãng để bàn chân tăng tốc dần tới lúc chạm bóng
_k = 0.35
key_loc("IK_Right", Winv(4.0), tuple(_P0[i] + (_PC[i] - _P0[i]) * _k for i in range(3)))
key_rot("IK_Right", Winv(4.0), (-65 + 15 * _k, 0, 0))

# Pha 1 và 2: hai tay chống hông (giữ 2 giây, thở nhẹ), rồi thả tay. Góc tìm bằng dò số trong Blender.
def _find_hoh():
    """Dò góc tay trái để bàn tay đặt lên hông, khuỷu chĩa ra ngoài và hơi ra sau."""
    import random
    rnd = random.Random(7)
    S, E0, H0 = Vector((-0.972, 0, 3.804)), Vector((-1.5, 0, 3.020)), Vector((-1.5, 0, 2.10))
    target = Vector((-0.80, 0.10, 2.38))

    def rot(e):
        Dr = Matrix.Rotation(radians(e[0]), 3, "X") @ Matrix.Rotation(radians(e[1]), 3, "Y") @ Matrix.Rotation(radians(e[2]), 3, "Z")
        return B @ Dr @ B.transposed()

    best = None
    for _ in range(40000):
        up = (rnd.uniform(-70, 30), rnd.uniform(-130, 130), rnd.uniform(-85, 0))
        lo = (rnd.uniform(0, 135), 0, 0)
        Du = rot(up)
        elbow = S + Du @ (E0 - S)
        hand = elbow + Du @ rot(lo) @ (H0 - E0)
        cost = (hand - target).length_squared + 0.6 * max(0, elbow.x + 1.75) ** 2 + 0.6 * max(0, elbow.y + 0.15) ** 2 + 0.3 * max(0, -0.9 - elbow.y) ** 2
        if best is None or cost < best[0]:
            best = (cost, up, lo, tuple(elbow), tuple(hand))
    print("HOH", best)
    return best


_c, _up, _lo, _el, _hd = _find_hoh()
HOH_INFO = {"cost": _c, "up": _up, "lo": _lo, "elbow": _el, "hand": _hd}
HOH = {"LeftUpperArm": _up, "RightUpperArm": (_up[0], -_up[1], -_up[2]), "LeftLowerArm": _lo, "RightLowerArm": _lo}
for name, e in HOH.items():
    FK[name] = [k for k in FK[name] if k[0] != 0.25] + [(Winv(0.30), e), (Winv(1.80), e)]
FK["UpperTorso"] += [(Winv(n), (x, 0, 0)) for n, x in ((0.8, 6.5), (1.3, 4), (1.8, 6))]
FK["Head"] += [(Winv(0.30), (5, 0, 0)), (Winv(1.80), (5, 0, 0))]
for name in FK:
    FK[name].sort(key=lambda k: k[0])
    FK[name].append((2.70, FK[name][-1][1]))
FK["UpperTorso"] = FK["UpperTorso"][:-1] + [(Winv(6.9), (2.5, 0, 0)), (Winv(7.5), (0, 0, 0)), (2.70, (2, 0, 0))]  # thở nhẹ lúc giữ dáng cuối

RETIME = {1.46: 1.43, 1.68: 1.64}  # thân và tay theo nhịp mới của cú quất: vung sau sớm hơn, hãm sớm hơn
for name, keys in FK.items():
    for t, e in keys:
        key_rot(name, RETIME.get(t, t), e)

# ---------------------------------------------------------------- IK chân: giải và nướng từng khung
def bake_legs():
    bones = arm_data.bones
    for f in range(scene.frame_end + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        pose = arm.evaluated_get(dg).pose.bones
        hips_m = pose["LowerTorso"].matrix @ bones["LowerTorso"].matrix_local.inverted()  # delta 4x4 của hông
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
            hint = (Dp @ Vector((0, 1, 0))) + (Df @ Vector((0, 1, 0))) * 0.5  # gối hướng về phía trước
            perp = hint - n * hint.dot(n)
            perp = perp.normalized() if perp.length > 1e-4 else Vector((0, 1, 0))
            a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
            h = math.sqrt(max(l1 * l1 - a * a, 0))
            K = H + n * a + perp * h
            E = H + n * d  # cổ chân thực tế (bằng đích nếu với tới)

            def frame(direction):
                z = -direction.normalized()
                x = perp.cross(z).normalized()
                y = z.cross(x)
                return Matrix((x, y, z)).transposed()

            Dt, Ds = frame(K - H), frame(E - K)
            for name, D in ((side + "UpperLeg", Dp.inverted() @ Dt), (side + "LowerLeg", Dt.inverted() @ Ds), (side + "Foot", Ds.inverted() @ Df)):
                Rc = rest(name)
                q = (Rc.inverted() @ D @ Rc).to_quaternion()
                if name in last_q and last_q[name].dot(q) < 0:
                    q.negate()
                last_q[name] = q.copy()
                pb = arm.pose.bones[name]
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=f)


bake_legs()

# ---------------------------------------------------------------- bóng, sân, đèn
bm = bpy.data.meshes.new("Ball")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.75, location=BALL, segments=24, ring_count=12)
ball = bpy.context.active_object
ball.name = "Ball"
ball.data.materials.append(make_mat("BallMat", (1, 1, 1)))
for f in range(F(STRIKE_NEW), scene.frame_end + 1):  # bóng bay kiểu ít xoáy, chỉ để xem trong Blender
    tt = (f - F(STRIKE_NEW)) / FPS
    ball.location = (BALL.x + 0.25 * math.sin(9 * tt) * tt, BALL.y + 70 * tt, max(0.75, 0.75 + 13 * tt - 15 * tt * tt))
    ball.keyframe_insert("location", frame=f)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 60, 0))
ground = bpy.context.active_object
ground.name = "Ground"
ground.data.materials.append(make_mat("Grass", (0.12, 0.35, 0.10)))
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4
sun.rotation_euler = (radians(50), 0, radians(60))
scene.collection.objects.link(sun)
try:
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.3, 0.38, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
except Exception as ex:
    print("world:", ex)

# ---------------------------------------------------------------- xuất dữ liệu 60 fps cho game
JOINTS = [  # tên khớp Roblox, phần cha, phần con
    ("Root", None, "LowerTorso"), ("Waist", "LowerTorso", "UpperTorso"), ("Neck", "UpperTorso", "Head"),
]
for side in ("Left", "Right"):
    JOINTS += [
        (side + "Shoulder", "UpperTorso", side + "UpperArm"), (side + "Elbow", side + "UpperArm", side + "LowerArm"),
        (side + "Hip", "LowerTorso", side + "UpperLeg"), (side + "Knee", side + "UpperLeg", side + "LowerLeg"),
        (side + "Ankle", side + "LowerLeg", side + "Foot"),
    ]
n = scene.frame_end + 1
rot = {j[0]: [] for j in JOINTS}
travel, root_pos, checks = [], [], []
for f in range(n):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    pose = arm.evaluated_get(dg).pose.bones
    delta = {b.name: (pose[b.name].matrix @ b.matrix_local.inverted()).to_3x3() for b in arm_data.bones}
    hips = pose["LowerTorso"].head - arm_data.bones["LowerTorso"].head_local
    travel.append(hips.y)
    root_pos += [hips.x, hips.z]  # Roblox: lệch ngang, lệch cao
    for joint, parent, child in JOINTS:
        D = delta[child] if parent is None else delta[parent].inverted() @ delta[child]
        q = (B.transposed() @ D @ B).to_quaternion()
        rot[joint] += [q.x, q.y, q.z, q.w]
    if f % 6 == 0:
        err = max((pose[s + "LowerLeg"].tail - pose["IK_" + s].head).length for s in ("Left", "Right"))
        kr = pose["RightLowerLeg"].head
        mid = (pose["RightUpperLeg"].head + pose["RightLowerLeg"].tail) / 2
        checks.append((round(f / 60, 2), round(err, 2), round(kr.y - mid.y, 2)))
print("CHECK max lech co chan:", max(c[1] for c in checks))

# số đo cú quất: tốc độ cổ chân sút (stud/giây) và độ gập gối (độ, 0 = thẳng) từng khung quanh lúc chạm bóng
whip, prev = [], None
for f in range(F(STRIKE_NEW) - 9, F(STRIKE_NEW) + 7):
    scene.frame_set(f)
    pose = arm.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
    hip, knee, ankle = pose["RightUpperLeg"].head.copy(), pose["RightLowerLeg"].head.copy(), pose["RightLowerLeg"].tail.copy()
    flex = 180 - math.degrees((hip - knee).angle(ankle - knee))
    if prev is not None:
        whip.append("%d:%.0f/%.0f" % (f, (ankle - prev).length * FPS, flex))
    prev = ankle
print("WHIP khung:toc do/gap goi (cham bong o khung %d):" % F(STRIKE_NEW), " ".join(whip))


def nums(a, d):
    return ",".join(("%." + str(d) + "f") % v for v in a)


with open(OUT_LUA if EXPORT else os.devnull, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("-- TỰ SINH từ blender/build_kick.py (kick.blend). Đừng sửa tay: sửa trong Blender rồi xuất lại.\n")
    fh.write("-- Mỗi khớp: dãy quaternion (x, y, z, w) theo trục Roblox, %d mẫu ở %d fps.\n" % (n, FPS))
    fh.write("return {\n\tfps = %d,\n\tcount = %d,\n\tstrikeTime = %.2f,\n\tduration = %.2f,\n" % (FPS, n, STRIKE_NEW, DURATION))
    fh.write("\tballAhead = %.2f,\n\tballSide = %.2f,\n" % (BALL.y, BALL.x))
    fh.write("\ttravel = {%s},\n" % nums(travel, 3))
    fh.write("\trootPos = {%s},\n" % nums(root_pos, 3))
    fh.write("\trot = {\n")
    for joint, _, _ in JOINTS:
        fh.write("\t\t%s = {%s},\n" % (joint, nums(rot[joint], 4)))
    fh.write("\t},\n}\n")
print("LUA:", "da ghi" if EXPORT else "KHONG ghi (dat KKE_EXPORT=1 de xuat cho game)")

# ---------------------------------------------------------------- ảnh kiểm tra: chụp chồng nhiều thời điểm
body = bpy.data.objects["Body"]
if RENDER:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.device = "CPU"
    try:
        scene.cycles.use_denoising = False
    except Exception:
        pass
    ghosts = []
    SHOTS = (0.5, 0.90, 1.07, 1.22, 1.38, 1.46, 1.55, 1.68, 1.95)
    for i, t in enumerate(SHOTS):  # xếp các tư thế thành một hàng, cách nhau 4 stud, bỏ quãng chạy đà
        scene.frame_set(F(t))
        dg = bpy.context.evaluated_depsgraph_get()
        g = bpy.data.objects.new("Ghost%.2f" % t, bpy.data.meshes.new_from_object(body.evaluated_get(dg)))
        hips_y = arm.evaluated_get(dg).pose.bones["LowerTorso"].head.y
        g.location = (0, i * 4 - hips_y, 0)
        scene.collection.objects.link(g)
        ghosts.append(g)
    body.hide_render = True
    ball.hide_render = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam


    def shot(path, loc, target, ortho, res):
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho
        scene.render.resolution_x, scene.render.resolution_y = res
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)


    shot(os.path.join(HERE, "check_side.png"), (40, 16, 2.6), (0, 16, 2.6), 38, (1520, 250))  # nhìn từ bên phải
    shot(os.path.join(HERE, "check_front.png"), (26, 40, 9), (0, 17, 2), None, (1200, 420))  # chéo từ trước bên phải
    for g in ghosts:
        bpy.data.objects.remove(g, do_unlink=True)
    body.hide_render = False
    ball.hide_render = False
cam = bpy.data.objects.get("Cam")
if cam is None:
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
scene.camera = cam  # camera cố định: thấy toàn thân, hai chân và bóng
cam.data.type = "PERSP"
cam.data.lens = 32
cam.location = (19, 5.2, 3.4)
cam.rotation_euler = (Vector((-1.2, 5.2, 2.3)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.frame_set(0)
import json
arm.animation_data.action.name = "Ronaldo_FreeKick"
if ball.animation_data and ball.animation_data.action:
    ball.animation_data.action.name = "Football_Flight"
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "kick_v3.blend"))
open(os.path.join(HERE, "build_v2_report.json"), "w").write(json.dumps(HOH_INFO))
print("DONE")
