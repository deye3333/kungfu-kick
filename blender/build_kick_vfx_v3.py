# Cú sút v3: TỤ LỰC NGAY TRONG LÚC CHẠY ĐÀ. Không còn đứng lại giữ tư thế: người chạy liền một mạch,
# mấy bước cuối vừa chạy vừa hạ trọng tâm, xoắn thân và kéo chân sút ra sau, rồi bung luôn vào bóng.
# (v2 chạy đà xong đứng giữ 0,33 giây rồi mới sút, làm mất lực lấy đà.)
# Chạy:  blender.exe -b --factory-startup -P build_kick_vfx_v2.py      (không render, chỉ dựng và lưu file)
# Đọc kick_mocap.blend (không ghi đè), lưu kick_vfx_v2.blend + kick_vfx_v2_report.json.
#
# Cách làm:
#  - Giữ cú sút mocap đã duyệt làm gốc cho pha vung chân, chạm, theo đà; đổi NHỊP bằng time-remap (NLA):
#    giữ tư thế vung chân ~0,33 s, bung tới chạm trong 4 khung, hit-stop 2 khung, theo đà rồi hồi phục.
#  - Lớp cộng thêm (action COMBINE) trên hông và thân trên: hạ trọng tâm ~10%, xoay hông ra sau, vai xoay ngược
#    (tạo xoắn), nén thêm và rung rất nhẹ lúc chờ, ngả người tới sau khi chạm.
#  - Hai chân dùng IK theo mục tiêu lấy từ chính mocap: bàn chân trụ bị KHOÁ cứng suốt lúc tụ lực - chạm - theo đà
#    (không trượt), chân sút được kéo cao ra sau lúc chờ và chỉnh để mũi chân chạm đúng mặt bóng ở khung chạm.
#  - VFX là khối 3D nhỏ, trắng / xanh nhạt, tắt hết trong 0,3 s sau khi chạm.
import bpy, math, random, json
from mathutils import Vector, Quaternion, Matrix

SRC = r"F:\KungfuKick\blender\kick_mocap.blend"
OUT_BLEND = r"F:\KungfuKick\blender\kick_vfx_v3.blend"
OUT_REPORT = r"F:\KungfuKick\blender\kick_vfx_v3_report.json"

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
arm = bpy.data.objects["R15"]
ball = bpy.data.objects["Ball"]
SRC_END = sc.frame_end
SRC_STRIKE = 40
R = 0.75
KICK = Vector((0, 1, 0))

# ---------------------------------------------------------------- lấy mẫu mocap gốc
def sample():
    data = {}
    for f in range(1, SRC_END + 1):
        sc.frame_set(f)
        row = {"ball": ball.matrix_world.translation.copy()}
        for side in ("Left", "Right"):
            pb = arm.pose.bones[side + "Foot"]
            row[side + "_ankle"] = (arm.matrix_world @ pb.head).copy()
            row[side + "_toe"] = (arm.matrix_world @ pb.tail).copy()
            row[side + "_rot"] = (arm.matrix_world @ pb.matrix).to_quaternion()
        data[f] = row
    return data
SRCD = sample()
BALL_REST = SRCD[SRC_STRIKE]["ball"].copy()

def at(key, s):
    s = max(1.0, min(float(SRC_END), s))
    a = int(math.floor(s)); b = min(a + 1, SRC_END); t = s - a
    va, vb = SRCD[a][key], SRCD[b][key]
    return va.slerp(vb, t) if isinstance(va, Quaternion) else va.lerp(vb, t)

def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)

# ---------------------------------------------------------------- dòng thời gian (30 fps, 78 khung = 2,6 s)
# P1_END = khung bắt đầu tụ lực (đang chạy); HOLD_IN = tụ lực đạt mức tối đa; WHIP = bắt đầu bung
P1_END, HOLD_IN, WHIP, IMPACT, STOP_END, FOLLOW_MID, P4_END, END = 20, 31, 33, 37, 39, 48, 62, 78
WHIP_SRC = {34: 37.7, 35: 38.4, 36: 39.3, 37: 40.0, 38: 40.07, 39: 40.15}   # bung kiểu quất roi rồi hit-stop 2 khung

def S(o):
    """khung xuất -> khung mocap"""
    if o <= WHIP:                                     # pha 1 + 2: chạy đà ĐÚNG TỐC ĐỘ THẬT của mocap, không dừng
        return 5 + (o - 1) * 1.0                      # khung 33 = mocap 37 (đỉnh vung chân, chân trụ vừa đặt)
    if o <= STOP_END:
        return WHIP_SRC[o]
    if o <= FOLLOW_MID:                               # pha 4a: theo đà đúng tốc độ thật
        return 40.15 + (49 - 40.15) * (o - STOP_END) / (FOLLOW_MID - STOP_END)
    if o <= P4_END:                                   # pha 4b: chậm dần
        u = (o - FOLLOW_MID) / (P4_END - FOLLOW_MID)
        return 49 + 7 * (1 - (1 - u) ** 2)
    return 56 + 14 * smooth((o - P4_END) / (END - P4_END))   # pha 5: hồi phục về đứng cân bằng

def hold_w(o):
    """mức 'đang tụ lực' 0..1: tăng dần trong mấy bước chạy cuối, nhả rất nhanh khi bung"""
    if o <= P1_END:
        return 0.0
    if o <= HOLD_IN:
        return smooth((o - P1_END) / (HOLD_IN - P1_END))
    if o <= WHIP:
        return 1.0
    return max(0.0, 1 - (o - WHIP) / 2.0) ** 2

# ---------------------------------------------------------------- mocap: time-remap bằng NLA (action gốc không bị sửa)
action = arm.animation_data.action
arm.animation_data.action = None
track = arm.animation_data.nla_tracks.new()
track.name = "Mocap_TimeRemap"
strip = track.strips.new("Mocap_FreeKick", 1, action)
try:
    if getattr(strip, "action_slot", None) is None and len(action.slots) > 0:
        strip.action_slot = action.slots[0]
except Exception as e:
    print("slot:", e)
strip.frame_end = END + 5
strip.use_animated_time = True
for o in range(1, END + 1):
    strip.strip_time = S(o)
    strip.keyframe_insert("strip_time", frame=o)

# ---------------------------------------------------------------- IK hai chân theo mục tiêu lấy từ mocap
fx = bpy.data.collections.new("VFX_v2")
sc.collection.children.link(fx)
ctrl = bpy.data.collections.new("Controls_v2")
sc.collection.children.link(ctrl)
targets = {}
for side in ("Left", "Right"):
    e = bpy.data.objects.new("IKTarget_" + side, None)
    e.empty_display_size = 0.3
    e.rotation_mode = 'QUATERNION'
    ctrl.objects.link(e)
    targets[side] = e
    ik = arm.pose.bones[side + "LowerLeg"].constraints.new('IK')
    ik.target = e
    ik.chain_count = 2
    cr = arm.pose.bones[side + "Foot"].constraints.new('COPY_ROTATION')
    cr.target = e
    cr.target_space = 'WORLD'
    cr.owner_space = 'WORLD'

LOCK_SRC0, LOCK_SRC1 = 36.9, 49.0                     # chân trụ đứng yên trong đoạn mocap này
LOCK_POS = SRCD[40]["Left_ankle"].copy()
LOCK_ROT = SRCD[40]["Left_rot"].copy()
impact_fix = Vector((0, 0, 0))                        # chỉnh mắt cá chân sút để mũi chân chạm đúng mặt bóng

def left_target(o):
    s = S(o)
    if LOCK_SRC0 <= s <= LOCK_SRC1:
        return LOCK_POS.copy(), LOCK_ROT.copy()
    pos, rot = at("Left_ankle", s), at("Left_rot", s)
    if 36.0 <= s < LOCK_SRC0:                         # hoà vào vị trí khoá
        u = smooth((s - 36.0) / (LOCK_SRC0 - 36.0))
        return pos.lerp(LOCK_POS, u), rot.slerp(LOCK_ROT, u)
    if LOCK_SRC1 < s <= 50.5:                         # nhả khoá êm
        u = smooth((s - LOCK_SRC1) / 1.5)
        return LOCK_POS.lerp(pos, u), LOCK_ROT.slerp(rot, u)
    return pos, rot

def right_target(o):
    s = S(o)
    pos, rot = at("Right_ankle", s), at("Right_rot", s)
    # gót chân sút kéo cao ra sau, nhưng CHỈ khi chân sút đã rời đất để vung (mocap 33,5 trở đi), không nhấc chân đang chạm đất
    pull = smooth((s - 33.5) / 2.5) if o <= WHIP else max(0.0, 1 - (o - WHIP) / 2.0) ** 2
    pos = pos + Vector((0, -0.3, 0.45)) * pull
    w = 0.0                                           # quanh khung chạm: đưa mũi chân vào đúng mặt bóng
    if WHIP < o <= IMPACT:
        w = smooth((o - WHIP) / (IMPACT - WHIP))
    elif IMPACT < o <= IMPACT + 5:
        w = 1 - smooth((o - STOP_END) / 3.0) if o > STOP_END else 1.0
    return pos + impact_fix * w, rot

def key_targets():
    for o in range(1, END + 1):
        for side, fn in (("Left", left_target), ("Right", right_target)):
            pos, rot = fn(o)
            e = targets[side]
            e.location = pos
            e.rotation_quaternion = rot
            e.keyframe_insert("location", frame=o)
            e.keyframe_insert("rotation_quaternion", frame=o)
key_targets()

# ---------------------------------------------------------------- lớp cộng thêm trên hông và thân trên (COMBINE)
add_action = bpy.data.actions.new("Additive_Body_v2")
arm.animation_data.action = add_action
arm.animation_data.action_blend_type = 'COMBINE'
hips = arm.pose.bones["LowerTorso"]
chest = arm.pose.bones["UpperTorso"]
SIGN = {"yaw": 1.0, "pitch": 1.0}

def key_additive():
    # Ghi khoá khi lớp mocap đang tắt và action ở chế độ REPLACE, để Blender lưu đúng giá trị cộng thêm
    # (nếu không, nó tự "bù ngược" lớp NLA bên dưới và làm hỏng chuyển động mocap).
    track.mute = True
    arm.animation_data.action_blend_type = 'REPLACE'
    for o in range(1, END + 1):
        h = hold_w(o)
        squeeze = smooth((o - (WHIP - 5)) / 5.0) if o <= WHIP else 0.0          # nén thêm 2-3% ngay trước khi bung
        tremble = math.sin(o * 2.9) * 0.008 * h
        drop = -(0.14 + 0.04 * squeeze) * h + tremble                           # hạ trọng tâm ~8% rồi nén thêm ~2% chiều cao hông
        hips.location = Vector((0, drop, 0))                                    # trục Y của xương = hướng lên
        hip_yaw = math.radians(-28) * h * SIGN["yaw"]                           # hông phải xoay ra sau (mocap gốc để hông gần như vuông)
        chest_yaw = math.radians(34) * h * SIGN["yaw"]                          # vai xoay ngược lại -> thân xoắn
        lean = 0.0
        if o > IMPACT:                                                          # sau chạm: ngả người tới rồi thẳng lại
            lean = math.radians(8) * math.sin(min((o - IMPACT) / 22.0, 1.0) * math.pi) * SIGN["pitch"]
        hips.rotation_quaternion = Quaternion((0, 1, 0), hip_yaw)
        chest.rotation_quaternion = Quaternion((0, 1, 0), chest_yaw) @ Quaternion((1, 0, 0), -lean)
        hips.keyframe_insert("location", frame=o)
        hips.keyframe_insert("rotation_quaternion", frame=o)
        chest.keyframe_insert("rotation_quaternion", frame=o)
    track.mute = False
    arm.animation_data.action_blend_type = 'COMBINE'
key_additive()

# ---------------------------------------------------------------- đo trên tư thế đã tính xong (NLA + cộng thêm + IK)
def pose(o):
    sc.frame_set(o)
    dg = bpy.context.evaluated_depsgraph_get()
    a = arm.evaluated_get(dg)
    def W(bone, tail=False):
        pb = a.pose.bones[bone]
        return a.matrix_world @ (pb.tail if tail else pb.head)
    return W

def measure():
    W = pose(IMPACT)
    toe = W("RightFoot", True)
    gap = (toe - BALL_REST).length
    # chân trụ: trượt và độ cao trong lúc bị khoá
    ref = None; slide = 0.0; zmin, zmax = 9.0, -9.0
    lock_frames = [o for o in range(1, END + 1) if LOCK_SRC0 <= S(o) <= LOCK_SRC1]
    for o in lock_frames:
        W2 = pose(o)
        p = W2("LeftFoot")
        ref = ref or p.copy()
        slide = max(slide, (Vector((p.x, p.y, 0)) - Vector((ref.x, ref.y, 0))).length)
        zmin, zmax = min(zmin, p.z), max(zmax, p.z)
    # hông ở tư thế chờ so với mocap gốc cùng thời điểm
    Wh = pose(WHIP)
    return {"toe": toe, "gap": gap, "slide": slide, "plant_z": (zmin, zmax), "lock_frames": (lock_frames[0], lock_frames[-1]),
            "hip_z_hold": Wh("LowerTorso").z, "chest_y_follow": pose(IMPACT + 10)("UpperTorso", True).y}

# tự kiểm dấu trục: vai phải xoay ngược hông (ra trước) và thân phải ngả TỚI (+Y) sau khi chạm
m0 = measure()
sc.frame_set(WHIP)
dgc = bpy.context.evaluated_depsgraph_get()
ae = arm.evaluated_get(dgc)
rhip = (ae.matrix_world @ ae.pose.bones["RightUpperLeg"].head)
lhip = (ae.matrix_world @ ae.pose.bones["LeftUpperLeg"].head)
hip_dir = (rhip - lhip).normalized()
print("check hips R-L dir at hold:", [round(v, 2) for v in hip_dir])

# tự kiểm dấu trục ngả người: sau khi chạm thân trên phải ngả TỚI (+Y); nếu ngược thì đảo dấu
y_a = m0["chest_y_follow"]
SIGN["pitch"] = -1.0
key_additive()
y_b = measure()["chest_y_follow"]
if y_a >= y_b:
    SIGN["pitch"] = 1.0
    key_additive()
print("lean sign:", SIGN["pitch"], round(y_a, 3), round(y_b, 3))

# chỉnh chân sút: mũi chân phải nằm đúng trên mặt bóng (cách tâm đúng 1 bán kính), ở lưng chừng bóng phía sau
fit_log = []
for it in range(3):
    m = measure()
    want = BALL_REST + (Vector((m["toe"].x - BALL_REST.x, -1.0, -0.42)).normalized()) * R
    want.x = BALL_REST.x + (m["toe"].x - BALL_REST.x) * 0.3
    want = BALL_REST + (want - BALL_REST).normalized() * R
    err = want - m["toe"]
    fit_log.append(round(m["gap"], 3))
    if abs(m["gap"] - R) < 0.01 and err.length < 0.03:
        break
    impact_fix += err
    key_targets()
final = measure()
fit_log.append(round(final["gap"], 3))

# ---------------------------------------------------------------- bóng: nén 0,7 lúc chạm, bật ra giãn 1,2 rồi về tròn
ball.animation_data_clear()
ball.rotation_mode = 'QUATERNION'
def ball_at(o):
    if o <= STOP_END:
        return BALL_REST.copy()
    return at("ball", SRC_STRIKE + (o - STOP_END))
for o in range(1, END + 1):
    pos = ball_at(o)
    if o < IMPACT:
        s = Vector((1, 1, 1))
    elif o <= STOP_END:
        s = Vector((1.16, 0.7, 1.16))
        pos = pos + KICK * 0.1
    else:
        u = min((o - STOP_END) / 8.0, 1.0)
        st = 1 + 0.2 * (1 - u) ** 2
        s = Vector((1 / math.sqrt(st), st, 1 / math.sqrt(st)))
    ball.location = pos; ball.scale = s
    ball.rotation_quaternion = Quaternion((1, 0, 0), -(o - STOP_END) * 0.6 if o > STOP_END else 0)
    for path in ("location", "scale", "rotation_quaternion"):
        ball.keyframe_insert(path, frame=o)

# ---------------------------------------------------------------- VFX tiết chế (khối 3D, trắng / xanh nhạt)
def mat(name, hexcol, strength, alpha=1.0):
    col = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*col, 1)
    em.inputs[1].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            try:
                m.blend_method = 'BLEND'
            except Exception:
                pass
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = (*col, alpha)
    return m

M_WHITE = mat("V2_White", "FFFFFF", 2.6)
M_PALE = mat("V2_PaleBlue", "BFE8FF", 1.6)
M_AIR = mat("V2_Air", "DDF3FF", 1.2, alpha=0.35)       # vòng "méo không khí" mờ
try:
    sc.view_settings.view_transform = "Standard"
except Exception:
    pass

def adopt(obj, name, m):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(m)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    fx.objects.link(obj)
    obj.rotation_mode = 'QUATERNION'
    return obj

def cone(name, m, verts=4):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=1, radius2=0, depth=2)
    return adopt(bpy.context.object, name, m)

def sphere(name, m):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    return adopt(bpy.context.object, name, m)

def torus(name, m, minor):
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=minor, major_segments=40, minor_segments=8)
    return adopt(bpy.context.object, name, m)

ZERO = Vector((0, 0, 0))
def key(obj, o, loc, scale, quat=None):
    obj.location = loc; obj.scale = scale
    obj.keyframe_insert("location", frame=o); obj.keyframe_insert("scale", frame=o)
    if quat is not None:
        obj.rotation_quaternion = quat
        obj.keyframe_insert("rotation_quaternion", frame=o)

def aim(d):
    return d.normalized().to_track_quat('Z', 'Y')

rnd = random.Random(5)
wind = [(cone("TuLuc_HatGio%d" % i, M_PALE, 3), rnd.uniform(0, math.tau), rnd.uniform(0.7, 1.3), rnd.uniform(-0.3, 0.5)) for i in range(7)]
air_ring = torus("TuLuc_VongKhongKhi", M_AIR, 0.03)
shin = [(cone("TuLuc_VetChan%d" % i, M_WHITE, 4), i) for i in range(3)]
flash = sphere("Cham_Chop", M_WHITE)
shock = torus("Cham_SongXungKich", M_WHITE, 0.025)
lines = [(cone("Cham_DuongTocDo%d" % i, M_PALE if i % 2 else M_WHITE, 4), Vector((rnd.uniform(-0.55, 0.55), 0, rnd.uniform(-0.35, 0.6)))) for i in range(5)]

CONTACT = BALL_REST - KICK * R
FX_OFF = IMPACT + 9                                    # mọi hiệu ứng tắt trong 0,3 s sau khi chạm
foot_pos = {}
for o in range(1, END + 1):
    W = pose(o)
    foot_pos[o] = (W("RightFoot").copy(), W("RightLowerLeg").copy())

for o in range(1, END + 1):
    ankle, knee = foot_pos[o]
    h = hold_w(o)
    CH0 = P1_END + 2                                   # hiệu ứng tụ lực chạy theo bàn chân sút trong lúc đang chạy
    charging = CH0 <= o <= WHIP
    # vài hạt gió nhỏ xoáy chậm về phía bàn chân sút
    for obj, ang, rad, up in wind:
        if charging:
            u = (o - CH0) / (WHIP - CH0)
            a = ang + o * 0.35
            r = rad * (1.5 - 1.1 * u)
            p = ankle + Vector((math.cos(a) * r, math.sin(a) * r * 0.6, up * (1 - u) + 0.1))
            key(obj, o, p, Vector((0.035, 0.035, 0.16)) * (0.5 + u), aim(Vector((-math.sin(a), math.cos(a), -0.2))))
        else:
            key(obj, o, ankle, ZERO)
    # một vòng không khí mỏng mờ quanh bàn chân, co dần
    if charging:
        u = (o - CH0) / (WHIP - CH0)
        s = 1.25 - 0.75 * u
        key(air_ring, o, ankle, Vector((s, s, 1.0)), aim(Vector((0.3, -1, 0.35))))
    else:
        key(air_ring, o, ankle, ZERO)
    # vài vệt ngắn theo cẳng chân lúc bung
    for obj, i in shin:
        if WHIP < o <= IMPACT + 1:
            prev_ankle = foot_pos[o - 1][0]
            v = ankle - prev_ankle
            if v.length > 0.05:
                mid = knee.lerp(ankle, 0.45 + 0.25 * i)
                key(obj, o, mid - v * 0.6, Vector((0.04, 0.04, min(v.length * 0.55, 1.2))), aim(v))
            else:
                key(obj, o, ankle, ZERO)
        else:
            key(obj, o, ankle, ZERO)
    # chạm: chớp trắng 2 khung, một vòng sóng mỏng nhỏ quanh bóng, vài đường tốc độ theo hướng sút
    if IMPACT <= o < IMPACT + 2:
        key(flash, o, CONTACT, Vector((1, 1, 1)) * (0.42 if o == IMPACT else 0.2))
    else:
        key(flash, o, CONTACT, ZERO)
    t = o - IMPACT
    if 0 <= t < 7:
        u = t / 7.0
        s = 0.9 + 1.6 * (1 - (1 - u) ** 2)
        key(shock, o, CONTACT + KICK * (0.2 + u * 0.6), Vector((s, s, 2.2 * (1 - u) ** 1.5)), aim(KICK))
    else:
        key(shock, o, CONTACT, ZERO)
    bp = ball_at(o)
    for obj, off in lines:
        t2 = o - STOP_END
        if 0 <= t2 < 7:
            u = t2 / 7.0
            length = 1.2 + 2.6 * math.sin(u * math.pi)
            key(obj, o, bp + off - KICK * (length * 0.5 + 0.9), Vector((0.03, 0.03, length * 0.5)) * (1 - 0.5 * u), aim(KICK))
        else:
            key(obj, o, bp, ZERO)

# ---------------------------------------------------------------- camera: gần và thấp hơn v1; thêm camera cạnh bên
def camera(name, loc, look, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    cam = bpy.data.objects.new(name, data)
    ctrl.objects.link(cam)
    tgt = bpy.data.objects.new(name + "_Target", None)
    ctrl.objects.link(tgt)
    tgt.location = look
    con = cam.constraints.new('TRACK_TO')
    con.target = tgt
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    cam.location = loc
    return cam

cam_main = camera("Cam_v2_3phan4", BALL_REST + Vector((8.2, 5.6, 1.1)), BALL_REST + Vector((-0.4, -2.2, 1.35)), 30)
cam_side = camera("Cam_v2_CanhBen", BALL_REST + Vector((12.0, -1.6, 1.3)), BALL_REST + Vector((0, -1.6, 1.5)), 32)
home = cam_main.location.copy()
for o in range(1, END + 1):                            # rung camera rất nhẹ 2 khung sau khi chạm
    k = 0.05 * (1 - (o - IMPACT) / 3.0) if IMPACT <= o < IMPACT + 3 else 0.0
    cam_main.location = home + Vector((math.sin(o * 37.0), 0, math.cos(o * 29.0))) * k
    cam_main.keyframe_insert("location", frame=o)
sc.camera = cam_main

# tốc độ hông (stud/giây) qua từng đoạn: phải giữ đà cho tới lúc bung, không tụt về 0 trước khi sút
def hip_y(o):
    return pose(o)("LowerTorso").y
hip_speed = {"khung_10_20": round((hip_y(20) - hip_y(10)) / (10 / 30.0), 1), "khung_20_30": round((hip_y(30) - hip_y(20)) / (10 / 30.0), 1),
             "khung_30_33": round((hip_y(WHIP) - hip_y(30)) / (3 / 30.0), 1), "khung_33_37": round((hip_y(IMPACT) - hip_y(WHIP)) / (4 / 30.0), 1)}

# ---------------------------------------------------------------- kiểm khớp gối: gối phải gập về phía TRƯỚC của hông (không gập ngược)
knee_min = {"Left": 9.0, "Right": 9.0}
knee_bad = {"Left": [], "Right": []}
for o in range(1, END + 1):
    W = pose(o)
    fwd = (W("RightUpperLeg") - W("LeftUpperLeg")).cross(Vector((0, 0, 1)))   # hướng trước mặt của hông
    fwd = -fwd.normalized() if fwd.length > 1e-6 else Vector((0, 1, 0))
    if fwd.dot(KICK) < 0:
        fwd = -fwd
    for side in ("Left", "Right"):
        hip_p, knee_p, ankle_p = W(side + "UpperLeg"), W(side + "LowerLeg"), W(side + "Foot")
        bend = (knee_p - (hip_p + ankle_p) * 0.5).dot(fwd)
        knee_min[side] = min(knee_min[side], bend)
        if bend < -0.12:
            knee_bad[side].append(o)

# ---------------------------------------------------------------- lưu + báo cáo
sc.frame_start, sc.frame_end = 1, END
sc.render.fps = 30
for mk in list(sc.timeline_markers):
    sc.timeline_markers.remove(mk)
for name, f in (("P1_ChayDa", 1), ("P2_TuLucTrongLucChay", P1_END), ("P3_Bung", WHIP), ("CHAM", IMPACT), ("P4_TheoDa", IMPACT + 4), ("P5_HoiPhuc", P4_END)):
    sc.timeline_markers.new(name, frame=f)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

mocap_hip = None
bpy.ops.wm.open_mainfile(filepath=SRC)                 # hông của mocap gốc ở cùng thời điểm, để so độ hạ trọng tâm
sc2 = bpy.context.scene
a2 = bpy.data.objects["R15"]
sc2.frame_set(37)
mocap_hip = (a2.matrix_world @ a2.pose.bones["LowerTorso"].head).z

report = {
    "fps": 30, "frames": END, "seconds": round(END / 30, 2),
    "phases": {"P1_chay_da": [1, P1_END], "P2_tu_luc_trong_luc_chay": [P1_END, WHIP], "dung_giu_tu_the": 0, "P3_bung_va_cham": [WHIP, IMPACT + 4],
               "cham": IMPACT, "hit_stop": [IMPACT, STOP_END], "P4_theo_da": [IMPACT + 4, P4_END], "P5_hoi_phuc": [P4_END, END]},
    "whip_frames_peak_to_impact": IMPACT - WHIP,
    "toe_to_ball_center": round(final["gap"], 3), "ball_radius": R, "fit_iterations": fit_log,
    "plant_foot_slide_max": round(final["slide"], 4), "plant_foot_ankle_z_min_max": [round(final["plant_z"][0], 3), round(final["plant_z"][1], 3)],
    "plant_lock_frames": list(final["lock_frames"]),
    "hip_height_hold": round(final["hip_z_hold"], 3), "hip_height_mocap_same_pose": round(mocap_hip, 3),
    "hip_drop_percent": round((mocap_hip - final["hip_z_hold"]) / mocap_hip * 100, 1),
    "hips_right_minus_left_dir_at_hold": [round(v, 2) for v in hip_dir],
    "fx_off_frame": FX_OFF,
    "run_speed_studs_per_s": round((SRCD[30]["ball"] - SRCD[30]["ball"]).length + (at("Left_ankle", 36) - at("Left_ankle", 12)).length / (24 / 30.0), 1),
    "hip_speed_before_whip": hip_speed,
    "knee_forward_min": {k: round(v, 3) for k, v in knee_min.items()},
    "knee_backward_frames": {k: (v[:3] + ["..."] + v[-2:] if len(v) > 6 else v) for k, v in knee_bad.items()},
    "knee_backward_count": {k: len(v) for k, v in knee_bad.items()},
}
json.dump(report, open(OUT_REPORT, "w"), indent=1)
print("V2_REPORT " + json.dumps(report))
