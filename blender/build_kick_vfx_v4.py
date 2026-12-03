# Cú sút v4: HIỆU ỨNG TÁCH RIÊNG khỏi animation, định hướng theo vận tốc thật, có hai cấp THƯỜNG / PERFECT.
# Chạy:  blender.exe -b --factory-startup -P build_kick_vfx_v4.py     (không render; lưu kick_vfx_v4.blend)
#
# File gồm 2 phần độc lập:
#   PHẦN A  ANIMATION: dựng 3 "lượt" trên một timeline từ cùng cú sút mocap
#           1-78     THƯỜNG   (thân như v3: tụ lực trong lúc chạy, hit-stop 2 khung)
#           90-172   PERFECT  (hit-stop 7 khung, theo đà mạnh hơn)
#           185-255  MOCAP GỐC không chỉnh (tư thế / nhịp khác) để chứng minh thư viện hiệu ứng dùng lại được
#   PHẦN B  THƯ VIỆN HIỆU ỨNG KickVFX: KHÔNG biết gì về xương hay tư thế. Đầu vào duy nhất là một Source:
#           foot[o], foot_vel[o]   vị trí + vận tốc điểm gắn "FootSocket" theo khung
#           ball[o], ball_vel[o]   vị trí + vận tốc "Ball" theo khung
#           start, end, impact, release   các khung mốc
#           level                  "thuong" | "perfect"  -> lấy bộ tham số trong PARAMS
#           Đổi sang animation sút khác chỉ cần đổi 2 nguồn FootSocket và Ball. PARAMS chuyển 1-1 sang module Luau KickVFX.
# Mọi hiệu ứng là khối 3D, hướng lấy theo vector vận tốc tại từng khung (không theo trục cố định của thế giới).
import bpy, math, random, json
from mathutils import Vector, Quaternion

SRC = r"F:\KungfuKick\blender\kick_mocap.blend"
OUT_BLEND = r"F:\KungfuKick\blender\kick_vfx_v4.blend"
OUT_REPORT = r"F:\KungfuKick\blender\kick_vfx_v4_report.json"

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
arm = bpy.data.objects["R15"]
ball = bpy.data.objects["Ball"]
SRC_END = sc.frame_end
SRC_STRIKE = 40
R = 0.75
FPS = 30.0
UP = Vector((0, 0, 1))

# ---- BẢNG BẬT/TẮT: mỗi hiệu ứng là một hàm riêng; đặt False rồi dựng lại là hiệu ứng đó không được tạo.
#      (Muốn ẩn tạm khi xem thì dùng ô tích của Collection trong Outliner, không cần dựng lại.)
VFX_ON = {
    "tu_luc_hat_gio": True, "tu_luc_vong_khi": True, "vet_chan": True,          # -> Collection VFX_TuLuc_Chan
    "cham_chop": True, "cham_song_xung_kich": True, "cham_vong_xoan": True, "cham_manh_dat": True,   # -> VFX_Cham_Thuong / VFX_Cham_Perfect
    "khoi_dau_nong": True,                                                       # -> VFX_Khoi_Perfect
    "bay_xe_gio": True, "bay_vet_duoi": True, "bay_non_gio": True, "bay_vong_khi": True,   # -> VFX_Bay
    "tuong": True,                                                               # -> TUONG (tường mẫu + mảnh + bóng của lượt tường)
    "tuong_vet_nut": True, "tuong_song_xung_kich": True, "tuong_chop": True, "tuong_vun": True,   # -> VFX_Tuong_A..D
    "tuong_bui_khoi": True,                                                      # -> VFX_BuiKhoi_Tuong
}
FX_COLS = []
def fx_col(name):
    """mỗi hiệu ứng một Collection riêng ở gốc Scene"""
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        sc.collection.children.link(c)
        FX_COLS.append(name)
    return c
def put(obj, colname):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    fx_col(colname).objects.link(obj)
for _n in ("NHAN_VAT", "VFX_TuLuc_Chan", "VFX_Cham_Thuong", "VFX_Cham_Perfect", "VFX_Khoi_Perfect", "VFX_Bay", "TUONG",
           "VFX_Tuong_A_RungNut", "VFX_Tuong_B_Lom", "VFX_Tuong_C_Thung", "VFX_Tuong_D_PhaTung", "VFX_BuiKhoi_Tuong", "CAMERA"):
    fx_col(_n)

def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)

# =====================================================================================================
# PHẦN A. ANIMATION
# =====================================================================================================
SRCD = {}
for f in range(1, SRC_END + 1):
    sc.frame_set(f)
    row = {"ball": ball.matrix_world.translation.copy()}
    row["hip"] = (arm.matrix_world @ arm.pose.bones["LowerTorso"].head).copy()
    for side in ("Left", "Right"):
        pb = arm.pose.bones[side + "Foot"]
        row[side + "_ankle"] = (arm.matrix_world @ pb.head).copy()
        row[side + "_rot"] = (arm.matrix_world @ pb.matrix).to_quaternion()
    SRCD[f] = row
BALL_REST = SRCD[SRC_STRIKE]["ball"].copy()

def at(key, s):
    s = max(1.0, min(float(SRC_END), s))
    a = int(math.floor(s)); b = min(a + 1, SRC_END); t = s - a
    va, vb = SRCD[a][key], SRCD[b][key]
    return va.slerp(vb, t) if isinstance(va, Quaternion) else va.lerp(vb, t)

def hip_comp(s):
    """lam tron duong di cua hong ngay sau cu cham (mocap goc tang toc dot ngot o khung 43-45): do doi = trung binh truot 7 khung - gia tri goc"""
    w = smooth((s - 39.0) / 3.0) * (1 - smooth((s - 52.0) / 4.0))
    if w <= 0.0:
        return Vector((0, 0, 0))
    acc = Vector((0, 0, 0))
    for d in range(-3, 4):
        acc += at("hip", s + d)
    return (acc / 7.0 - at("hip", s)) * w

WHIP, IMPACT_T = 33, 37                                # khung cục bộ: bắt đầu bung, chạm
WHIP_SRC = {34: 37.7, 35: 38.4, 36: 39.3, 37: 40.0}
RUNUP_EASE = 0.14                                      # nhịp chạy đà: tốc độ phát từ 0,86 lên 1,14 lần
POST_X, POST_Y, POST_M = [0.0, 9.0, 19.0, 39.0], [40.15, 49.0, 64.0, 70.0], [1.0, 1.25, 0.85, 0.0]   # mốc sau chạm: khung, khung mocap, độ dốc
APPROACH = {"yeu": 43.0, "thuong": 43.0, "perfect": 43.0}   # góc chạy đà chéo so với hướng sút (độ), kiểu đá phạt chân phải
STRONG = {"yeu": 0.6, "thuong": 1.0, "perfect": 1.25}  # biên độ vặn người / vung tay theo cấp độ

class Take:
    def __init__(self, name, level, start, stop, raw=False):
        self.name, self.level, self.start, self.stop, self.raw = name, level, start, stop, raw
        if raw:                                        # mocap gốc phát thẳng 1:1, không chỉnh gì
            self.impact = start + (SRC_STRIKE - 5)
            self.release = self.impact
            self.end = start + 70
        else:
            self.impact = start + IMPACT_T - 1
            self.release = self.impact + stop          # hết hit-stop, bóng rời chân
            self.end = self.release + 55               # 1-2 bước chạy tiếp theo đà + 10 khung để người lắng lại (settle)
    def mt(self, o):
        """thời gian CHUYỂN ĐỘNG (khung cục bộ) cho các lớp dựng tay: trong hit-stop gần như đứng lại, sau đó chạy tiếp"""
        if o <= self.impact:
            return float(self.t(o))
        if o <= self.release:
            return IMPACT_T + 0.25 * (o - self.impact)
        return IMPACT_T + 0.25 * self.stop + (o - self.release)
    def t(self, o):
        return o - self.start + 1
    def S(self, o):
        """khung xuất -> khung mocap"""
        t = self.t(o)
        if self.raw:
            return 5 + (t - 1) * 1.0
        if t <= WHIP:                                  # chạy đà TĂNG TỐC DẦN (bước đầu chậm hơn, bước cuối nhanh hơn), không dừng
            u = (t - 1) / (WHIP - 1.0)
            return 5 + 32.0 * (u + RUNUP_EASE * u * (u - 1))
        if t <= IMPACT_T:
            return WHIP_SRC[t]
        r = IMPACT_T + self.stop
        if t <= r:                                     # hit-stop
            return 40.0 + 0.15 * (t - IMPACT_T) / self.stop
        # sau chạm: một đường cong trơn (Hermite) đi qua các mốc cũ, không còn đoạn tốc độ đều nối gãy góc; cuối chậm dần về 0
        x = min(t - r, 39.0)
        for i in range(3):
            if x <= POST_X[i + 1]:
                h = POST_X[i + 1] - POST_X[i]
                u = (x - POST_X[i]) / h
                return ((2 * u ** 3 - 3 * u ** 2 + 1) * POST_Y[i] + (u ** 3 - 2 * u ** 2 + u) * h * POST_M[i]
                        + (-2 * u ** 3 + 3 * u ** 2) * POST_Y[i + 1] + (u ** 3 - u ** 2) * h * POST_M[i + 1])
        return POST_Y[-1]
    def hold_w(self, o):
        """mức tụ lực của cơ thể 0..1: tăng dần trong mấy bước chạy cuối, nhả rất nhanh khi bung"""
        if self.raw:
            return 0.0
        t = self.t(o)
        if t <= 20:
            return 0.0
        if t <= 31:
            return smooth((t - 20) / 11.0)
        if t <= WHIP:
            return 1.0
        return max(0.0, 1 - (t - WHIP) / 2.0) ** 2

TAKES = [Take("THUONG", "thuong", 1, 2), Take("PERFECT", "perfect", 100, 7), Take("MOCAP_GOC", "thuong", 205, 0, raw=True),
         Take("YEU", "yeu", 285, 2)]                    # cú sút lực yếu: bóng văng một đoạn ngắn, nảy thấp, lăn rồi dừng
END = TAKES[-1].end

def take_of(o):
    cur = TAKES[0]
    for tk in TAKES:
        if o >= tk.start:
            cur = tk
    return cur, min(o, cur.end)                        # khung nghỉ giữa hai lượt: giữ tư thế cuối của lượt trước

# ---- mocap time-remap (NLA), action gốc không bị sửa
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
    tk, oo = take_of(o)
    strip.strip_time = tk.S(oo)
    strip.keyframe_insert("strip_time", frame=o)

# ---- IK hai chân theo mục tiêu lấy từ mocap + điểm gắn FootSocket (thứ duy nhất thư viện hiệu ứng nhìn vào)
ctrl = bpy.data.collections.new("Controls_v4")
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
socket = bpy.data.objects.new("FootSocket", None)      # gắn ở mũi bàn chân sút; animation khác chỉ cần có điểm này
socket.empty_display_size = 0.2
ctrl.objects.link(socket)
socket.parent = arm
socket.parent_type = 'BONE'
socket.parent_bone = "RightFoot"

LOCK_SRC0, LOCK_SRC1 = 36.9, 49.0
LOCK_POS = SRCD[40]["Left_ankle"].copy()
LOCK_ROT = SRCD[40]["Left_rot"].copy()
impact_fix = Vector((0, 0, 0))

SQUASH = {"yeu": 0.88, "thuong": 0.7, "perfect": 0.5}   # bóng nén còn bao nhiêu theo hướng sút
LEAN = {"yeu": 5, "thuong": 8, "perfect": 15}           # độ ngả người tới sau khi chạm
RUN = {"yeu": 1.6, "thuong": 2.4, "perfect": 2.9}                   # sau cú sút người chạy tiếp thêm bấy nhiêu stud theo đà (dựng tay)

def run_state(tk, o):
    """Chạy tiếp theo đà sau cú sút: (hông dời tới, chân trái dời tới, chân trái nhấc, chân phải dời tới, chân phải nhấc).
    Trình tự: bước chân trái sẵn có của mocap được sải dài thêm -> chân phải bước qua -> chân trái khép lại rồi đứng.
    Chân nào đang chạm đất thì độ dời của nó KHÔNG đổi, nên không trượt."""
    if tk.raw:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    tp = o - (tk.release + 9)
    if tp <= 0:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    A = RUN[tk.level]
    hip = A * smooth(tp / 36.0)
    l1 = 0.55 * A * smooth(tp / 11.0)                   # trong lúc chân trái còn trên không (bước của mocap)
    u_r = max(0.0, min(1.0, (tp - 15) / 9.0))           # chân phải bước qua (sau khi chân trái đã chạm đất)
    u_l = max(0.0, min(1.0, (tp - 24) / 8.0))           # chân trái khép lại
    return hip, l1 + 0.45 * A * smooth(u_l), 0.35 * math.sin(math.pi * u_l), A * smooth(u_r), 0.55 * math.sin(math.pi * u_r)
G_VIS = 42.0                                            # trọng lực nhìn thấy (stud/s^2)
# Cú sút theo lực: tốc độ đầu (trong game do server tính), hướng, kiểu bay.
#   kieu "vong_cung": cung lên xuống, lệch ngang ít.   kieu "xoay": cong ngang rõ, bóng quay quanh trục xoáy, vệt xoắn.
BALL_SHOT = {"yeu": {"speed": 20.0, "dir": Vector((0.03, 1, 0.30)), "curve": 0.0, "spin": 8.0, "kieu": "vong_cung"},
             "thuong": {"speed": 70.0, "dir": Vector((0.05, 1, 0.34)), "curve": -8.0, "spin": 26.0, "kieu": "vong_cung"},
             "perfect": {"speed": 125.0, "dir": Vector((0.16, 1, 0.15)), "curve": -60.0, "spin": 55.0, "kieu": "xoay"}}
BALL_DRAG = 0.45                                        # bóng chậm dần trên không (1/giây)
BALL_BOUNCE, BALL_KEEP, BALL_ROLL = 0.5, 0.8, 12.0      # nảy đứng, giữ tốc ngang khi chạm đất, hãm lăn (stud/s^2)
V_MIN, V_MAX = 15.0, 110.0                              # tốc độ bóng ứng với cường độ hiệu ứng k = 0 và k = 1

def speed_k(v):
    """cường độ hiệu ứng lúc bay theo tốc độ tức thời của bóng: 0 (chậm) .. 1 (rất nhanh)"""
    return max(0.0, min(1.0, (v - V_MIN) / (V_MAX - V_MIN)))

def left_target(tk, o):
    s = tk.S(o)
    pos, rot = at("Left_ankle", s), at("Left_rot", s)
    if tk.raw:
        return pos, rot
    if LOCK_SRC0 <= s <= LOCK_SRC1:                    # chân trụ khoá cứng
        return LOCK_POS.copy(), LOCK_ROT.copy()
    if 32.5 <= s < LOCK_SRC0:
        u = smooth((s - 32.5) / 3.0)
        return pos.lerp(LOCK_POS, u), rot.slerp(LOCK_ROT, u)
    _hip, ldy, llift, _rdy, _rlift = run_state(tk, o)
    step = Vector((0, ldy, llift))
    if LOCK_SRC1 < s <= 50.5:
        u = smooth((s - LOCK_SRC1) / 1.5)
        return LOCK_POS.lerp(pos, u) + step, LOCK_ROT.slerp(rot, u)
    return pos + step, rot

def right_target(tk, o):
    s = tk.S(o)
    pos, rot = at("Right_ankle", s), at("Right_rot", s)
    if tk.raw:
        return pos, rot
    t = tk.t(o)
    pull = smooth((s - 33.5) / 2.5) if t <= WHIP else max(0.0, 1 - (t - WHIP) / 2.0) ** 2
    pos = pos + Vector((0, -0.3, 0.45)) * pull         # gót chân sút kéo cao ra sau khi đã rời đất
    w = 0.0
    if WHIP < t <= IMPACT_T:
        w = smooth((t - WHIP) / (IMPACT_T - WHIP))
    elif o <= tk.release:
        w = 1.0
    elif o <= tk.release + 3:
        w = 1 - smooth((o - tk.release) / 3.0)
    pos = pos + impact_fix * w                         # mũi chân vào đúng mặt bóng ở khung chạm
    # trong hit-stop bàn chân ÉP tiếp vào bóng đúng bằng độ lún của bóng (bóng nén dẹt, tâm bóng đứng yên)
    deep = SQUASH[tk.level]
    press = 0.0
    if tk.impact < o <= tk.release:
        press = (o - tk.impact) / max(tk.stop, 1)
    elif tk.release < o <= tk.release + 3:
        press = 1 - smooth((o - tk.release) / 3.0)
    pos = pos + BALL_SHOT[tk.level]["dir"].normalized() * (max(R * (1 - deep) - 0.085, 0.0) * press)   # trừ 0,085 để mũi chân không lún quá mặt bóng
    _hip, _ldy, _llift, rdy, rlift = run_state(tk, o)
    pos = pos + Vector((0, rdy, rlift))
    if tk.level == "perfect" and o > tk.release:       # PERFECT: chân sút vung cao hơn sau khi chạm
        pos = pos + Vector((0, 0.25, 0.55)) * math.sin(min((o - tk.release) / 12.0, 1.0) * math.pi)
    return pos, rot

PIVOT = Vector((LOCK_POS.x, LOCK_POS.y, 0))             # chạy đà chéo = xoay cả đường chạy quanh chỗ đặt chân trụ
APPROACH_WIN = {"body": (30.5, 40.0), "right": (31.0, 39.0), "left": (30.0, 35.5)}   # (khung mocap bắt đầu xoay về, xoay xong)
def approach_angle(tk, o, part):
    """Góc chạy đà chéo (độ) của thân / từng bàn chân. Bàn chân chỉ đổi góc lúc đang ở trên không nên không trượt:
    chân phải rời đất ở khung mocap 31, chân trái bay từ 24 đến 35,5 rồi đặt xuống cạnh bóng, mũi chân hướng về hướng sút."""
    if tk.raw:
        return 0.0
    a, b = APPROACH_WIN[part]
    return APPROACH[tk.level] * (1 - smooth((tk.S(o) - a) / (b - a)))
def warp(pos, rot, deg):
    q = Quaternion((0, 0, 1), -math.radians(deg))
    return q @ (pos - PIVOT) + PIVOT, q @ rot

def key_targets():
    for o in range(1, END + 1):
        tk, oo = take_of(o)
        for side, fn in (("Left", left_target), ("Right", right_target)):
            pos, rot = fn(tk, oo)
            pos, rot = warp(pos, rot, approach_angle(tk, oo, side.lower()))
            e = targets[side]
            e.location = pos; e.rotation_quaternion = rot
            e.keyframe_insert("location", frame=o); e.keyframe_insert("rotation_quaternion", frame=o)
key_targets()

# ---- lớp cộng thêm trên hông và thân trên (COMBINE)
add_action = bpy.data.actions.new("Additive_Body_v4")
arm.animation_data.action = add_action
hips = arm.pose.bones["LowerTorso"]
chest = arm.pose.bones["UpperTorso"]
# trục vung tay ra trước / ra sau (trục ngang X của thế giới) đổi sang hệ trục riêng của từng xương tay, lấy ở tư thế lúc bung
sc.frame_set(TAKES[0].start + 34)
_ae = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
# Trục thế giới (X = ngang, Y = hướng sút, Z = đứng) đổi sang hệ trục riêng của từng xương, lấy ở tư thế lúc bung.
ADD_BONES = ("LowerTorso", "UpperTorso", "Head", "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm")
AX = {}
for _n in ADD_BONES:
    _inv = (_ae.matrix_world @ _ae.pose.bones[_n].matrix).to_3x3().inverted()
    AX[_n] = {"x": (_inv @ Vector((1, 0, 0))).normalized(), "y": (_inv @ Vector((0, 1, 0))).normalized(), "z": (_inv @ Vector((0, 0, 1))).normalized()}
ARM_AXIS = {n: AX[n]["x"] for n in ("LeftUpperArm", "RightUpperArm")}
HIP_REST_INV = hips.bone.matrix_local.to_3x3().inverted()   # đổi độ dời theo thế giới sang hệ trục của xương hông
PB = {n: arm.pose.bones[n] for n in ADD_BONES}
arm.rotation_mode = 'XYZ'
arm_l, arm_r = PB["LeftUpperArm"], PB["RightUpperArm"]

def rot(bone, axis, deg):
    return Quaternion(AX[bone][axis], math.radians(deg))
def coil(m):
    """vặn người tụ lực 0..1 trong mấy bước cuối; khi bung thì nhả nhanh, ĐI QUÁ rồi mới trở về (không dừng khựng)"""
    if m <= 18:
        return 0.0
    if m <= WHIP:
        return smooth((m - 18) / 12.5)
    x = m - WHIP
    return math.exp(-x / 2.6) * math.cos(x * 0.62)
def bell(m, a, b, c, d):
    """0 -> 1 trong [a, b], giữ, rồi 1 -> 0 trong [c, d], đều ease mềm"""
    return smooth((m - a) / (b - a)) * (1 - smooth((m - c) / (d - c)))
def swing(m):
    """tay vung đối trọng: lên dần trước khi chạm, sau đó đung đưa tắt dần (có quán tính)"""
    if m <= IMPACT_T + 1:
        return smooth((m - 28) / 8.0)
    x = m - (IMPACT_T + 1)
    return math.exp(-x / 5.0) * math.cos(x * 0.38)
# Trễ pha của dây chuyền động lực (khung): hông -> thân -> vai/tay trên -> cẳng tay; đầu theo sau cùng.
LAG = {"hong": 0.0, "than": 1.5, "tay_tren": 3.0, "cang_tay": 5.5, "dau": 4.0}

track.mute = True                                       # ghi khoá khi lớp mocap tắt để Blender lưu đúng giá trị cộng thêm
arm.animation_data.action_blend_type = 'REPLACE'
for o in range(1, END + 1):
    tk, oo = take_of(o)
    raw = tk.raw
    m = tk.mt(oo)
    t = tk.t(oo)
    strong = STRONG[tk.level]
    # ---- cả người xoay quanh chân trụ: chạy đà CHÉO rồi xoay về hướng sút trong lúc vung chân
    th = -math.radians(approach_angle(tk, oo, "body"))
    qz = Quaternion((0, 0, 1), th)
    arm.location = PIVOT - qz @ PIVOT
    arm.rotation_euler = (0.0, 0.0, th)
    arm.keyframe_insert("location", frame=o)
    arm.keyframe_insert("rotation_euler", frame=o)
    if raw:
        c_h = c_c = sw_u = sw_f = arch = side = look = shift = 0.0
    else:
        c_h, c_c = coil(m - LAG["hong"]), coil(m - LAG["than"])
        sw_u, sw_f = swing(m - LAG["tay_tren"] + 3.0), swing(m - LAG["cang_tay"] + 3.0)
        arch = bell(m, 29.0, 33.0, 34.5, 37.5)          # ưỡn lưng lúc chân sút vung ra sau
        side = bell(m - LAG["than"], 30.5, 36.0, IMPACT_T + 3.0, IMPACT_T + 13.0)   # nghiêng thân ra xa bóng lúc vung chân
        shift = bell(m, 30.0, 35.0, IMPACT_T + 2.0, IMPACT_T + 11.0)                # dồn trọng lượng sang chân trụ
        look = smooth((m - 20) / 9.0)                   # đầu cúi nhìn bóng
    squeeze = smooth((t - (WHIP - 5)) / 5.0) if t <= WHIP else 0.0
    run_hip = run_state(tk, oo)[0]                      # chạy tiếp theo đà: hông dời tới theo trục Y của thế giới
    run_tp = oo - (tk.release + 9)
    run_dip = 0.16 * math.sin(math.pi * max(0.0, min(1.0, run_tp / 26.0))) if not raw else 0.0   # hạ hông nhẹ khi sải bước để chân với tới
    xs = run_tp - 31.0                                  # lắng lại sau khi dừng: nhún xuống rồi trở lên, tắt dần
    def settle(delay, freq=0.55):
        x = xs - delay
        return math.exp(-x / 6.0) * math.sin(x * freq) if (x > 0 and not raw) else 0.0
    breathe = math.sin(o * 0.21) * smooth((xs - 4) / 10.0) if not raw else 0.0
    sq = max(c_h, 0.0)
    hips.location = (Vector((0, -(0.08 + 0.03 * squeeze) * sq * strong + math.sin(o * 2.9) * 0.008 * sq - run_dip - 0.09 * settle(0.0), 0))
                     + HIP_REST_INV @ (Vector((-0.11 * shift * strong, run_hip, 0)) + (hip_comp(tk.S(oo)) if not raw else Vector((0, 0, 0)))))
    hips.rotation_quaternion = Quaternion((0, 1, 0), math.radians(-28) * c_h * strong) @ rot("LowerTorso", "y", 3.0 * side * strong)
    # ---- thân: vặn ngược hông (trễ 1,5 khung), ưỡn ra sau rồi gập tới, nghiêng ra xa bóng
    lean = 0.0
    if not raw and m > IMPACT_T + LAG["than"]:
        lean = LEAN[tk.level] * math.sin(min((m - IMPACT_T - LAG["than"]) / 22.0, 1.0) * math.pi)
    pitch = lean - 9.0 * arch * strong + 4.0 * settle(2.0) + 1.1 * breathe
    chest.rotation_quaternion = (Quaternion((0, 1, 0), math.radians(34) * c_c * strong) @ Quaternion((1, 0, 0), -math.radians(pitch))
                                 @ rot("UpperTorso", "y", -11.0 * side * strong))
    # ---- đầu: nhìn bóng tới lúc chạm, rồi ngẩng theo bóng bay (trễ 4 khung); khi chạy chéo thì mặt vẫn hướng về phía bóng
    if raw:
        head_q = Quaternion()
    else:
        mp = m - IMPACT_T - LAG["dau"]
        down = 0.0                                      # mocap da cui nhin bong san (dau gap ~70 do luc cham), khong cong them
        up = 24.0 * smooth(mp / 7.0) * (1 - smooth((mp - 26.0) / 12.0))
        yaw = 0.45 * approach_angle(tk, oo, "body") * (1 - smooth(mp / 5.0)) + 4.0 * settle(4.0, 0.4)
        head_q = rot("Head", "z", yaw) @ rot("Head", "x", up - down + 4.0 * arch)
    PB["Head"].rotation_quaternion = head_q
    # ---- tay: tay trái (bên chân trụ) vung ra trước và DANG NGANG giữ thăng bằng; tay phải ra sau; khuỷu dẫn, cẳng tay theo sau
    bal = bell(m - LAG["tay_tren"], 29.0, 35.5, IMPACT_T + 4.0, IMPACT_T + 15.0) if not raw else 0.0
    arm_l.rotation_quaternion = rot("LeftUpperArm", "x", 35.0 * sw_u * strong) @ rot("LeftUpperArm", "y", 38.0 * bal * strong)
    arm_r.rotation_quaternion = rot("RightUpperArm", "x", -24.0 * sw_u * strong) @ rot("RightUpperArm", "y", -9.0 * bal * strong)
    PB["LeftLowerArm"].rotation_quaternion = rot("LeftLowerArm", "x", 22.0 * sw_f * strong + 3.0 * settle(3.0))
    PB["RightLowerArm"].rotation_quaternion = rot("RightLowerArm", "x", -17.0 * sw_f * strong + 4.0 * settle(5.0, 0.45))
    for _n in ADD_BONES[2:]:
        PB[_n].keyframe_insert("rotation_quaternion", frame=o)
    hips.keyframe_insert("location", frame=o)
    hips.keyframe_insert("rotation_quaternion", frame=o)
    chest.keyframe_insert("rotation_quaternion", frame=o)
track.mute = False
arm.animation_data.action_blend_type = 'COMBINE'

def world(o, obj_name=None, bone=None, tail=False):
    sc.frame_set(o)
    dg = bpy.context.evaluated_depsgraph_get()
    if obj_name:
        return bpy.data.objects[obj_name].evaluated_get(dg).matrix_world.translation.copy()
    a = arm.evaluated_get(dg)
    pb = a.pose.bones[bone]
    return (a.matrix_world @ (pb.tail if tail else pb.head)).copy()

# ---- chỉnh mũi chân (FootSocket) vào đúng mặt bóng ở khung chạm của lượt THƯỜNG (PERFECT dùng chung tư thế)
fit_log = []
for it in range(3):
    toe = world(TAKES[0].impact, obj_name="FootSocket")
    gap = (toe - BALL_REST).length
    fit_log.append(round(gap, 3))
    want = BALL_REST + Vector(((toe.x - BALL_REST.x) * 0.3, -1.0, -0.42)).normalized() * R
    err = want - toe
    if abs(gap - R) < 0.01 and err.length < 0.03:
        break
    impact_fix += err
    key_targets()

# ---- bóng: mỗi lượt một quỹ đạo. THƯỜNG / PERFECT bay CONG có xoáy; MOCAP GỐC giữ đường bóng của mocap.
_ball_cache = {}
def simulate_ball(tk):
    """đường bóng của một lượt: bay (trọng lực + xoáy ngang + sức cản), nảy thấp dần, lăn chậm dần rồi dừng"""
    shot = BALL_SHOT[tk.level]
    p = BALL_REST.copy()
    v = shot["dir"].normalized() * shot["speed"]
    out = {tk.release: (p.copy(), v.copy())}
    sub = 4
    dt = 1.0 / FPS / sub
    rolling = False
    for o in range(tk.release + 1, tk.end + 3):
        for _ in range(sub):
            if not rolling:
                side = Vector((1, 0, 0)) * shot["curve"] * (v.length / shot["speed"])   # xoáy ngang yếu dần khi bóng chậm
                acc = Vector((0, 0, -G_VIS)) + side - v * BALL_DRAG
                v = v + acc * dt
                p = p + v * dt
                if p.z <= R and v.z < 0:
                    p.z = R
                    v = Vector((v.x * BALL_KEEP, v.y * BALL_KEEP, -v.z * BALL_BOUNCE))
                    if v.z < 3.0:
                        v.z = 0
                        rolling = True
            else:
                sp = v.length
                if sp > 0:
                    v = v * max(0.0, sp - BALL_ROLL * dt) / sp
                p = p + v * dt
                p.z = R
        out[o] = (p.copy(), v.copy())
    return out

def ball_state(tk, o):
    """(vị trí, vận tốc) của bóng ở khung o"""
    if tk.raw:
        s = SRC_STRIKE + max(o - tk.release, 0)
        p = at("ball", s)
        v = (at("ball", s + 1) - at("ball", s)) * FPS if o >= tk.release else Vector((0, 0, 0))
        return p, v
    if o <= tk.release:
        return BALL_REST.copy(), Vector((0, 0, 0))
    if tk.name not in _ball_cache:
        _ball_cache[tk.name] = simulate_ball(tk)
    return _ball_cache[tk.name][o]
ball.animation_data_clear()
ball.rotation_mode = 'QUATERNION'
spin_angle = 0.0
for o in range(1, END + 1):
    tk, oo = take_of(o)
    pos, vel = ball_state(tk, oo)
    scale = Vector((1, 1, 1))
    quat = Quaternion()
    if o == tk.start:
        spin_angle = 0.0
    if not tk.raw:
        shot = BALL_SHOT[tk.level]
        d = shot["dir"].normalized()
        deep = SQUASH[tk.level]                         # PERFECT nén sâu hơn
        if tk.impact <= oo <= tk.release:
            u = (oo - tk.impact) / max(tk.stop, 1)
            if tk.level == "perfect":
                spin_angle += shot["spin"] / FPS * (0.3 + 1.7 * u)     # xoáy tại chỗ, nhanh dần
                pos = pos + Vector((math.sin(o * 7.1), 0, math.cos(o * 5.3))) * 0.03
            sq = 1 - (1 - deep) * u                      # lún dần theo bàn chân đang ép vào
            scale = Vector((1 + (1 - sq) * 0.55, sq, 1 + (1 - sq) * 0.55))
            pos = pos + d * (R * (1 - sq) * 0.0)
        elif oo > tk.release:
            k = speed_k(vel.length)
            spin_angle += shot["spin"] / FPS * (vel.length / shot["speed"])          # tự quay chậm dần theo tốc độ
            st = 1 + 0.4 * k                                                         # giãn dài theo tốc độ tức thời
            scale = Vector((1 / math.sqrt(st), st, 1 / math.sqrt(st)))
        # trục dài của bóng (trục Y cục bộ) xoay theo hướng bay; bóng tự quay quanh trục xoáy (gần thẳng đứng)
        fly = vel.normalized() if vel.length > 1 else d
        quat = fly.to_track_quat('Y', 'Z') @ Quaternion((0, 0, 1), spin_angle)
    ball.location = pos; ball.scale = scale; ball.rotation_quaternion = quat
    for path in ("location", "scale", "rotation_quaternion"):
        ball.keyframe_insert(path, frame=o)

# =====================================================================================================
# PHẦN B. THƯ VIỆN HIỆU ỨNG KickVFX (độc lập với tư thế). Chỉ dùng Source; không có tên xương nào ở đây.
# =====================================================================================================
PARAMS = {
    "thuong": {
        "mau_chinh": "FFFFFF", "mau_phu": "BFE8FF", "mau_nhan": None,
        "tu_luc_so_hat_gio": 6, "tu_luc_kich_thuoc_hat": 0.035, "tu_luc_vong_khi_ban_kinh": 1.1, "tu_luc_thoi_luong": 11,
        "vet_chan_so_luong": 3,
        "chop_kich_thuoc": 0.42, "chop_thoi_luong": 2,
        "song_so_vong": 1, "song_ban_kinh": 2.5, "song_thoi_luong": 7, "song_cach_nhau": 0,
        "duong_toc_do_so_luong": 5, "duong_toc_do_dai": 3.8, "duong_toc_do_thoi_luong": 7,
        "duoi_so_dot": 6, "duoi_xoan": 0.0, "duoi_be_rong": 0.10, "duoi_thoi_luong": 12,
        "non_gio_dai": 0.0,
        "khoi_so_cum": 0, "manh_van_so_luong": 0, "vong_xoan_quanh_bong": 0,
        "nen_toi": 1.0, "rung_camera": 0.05, "tat_sau_cham": 9,
    },
    "perfect": {
        "mau_chinh": "FFFFFF", "mau_phu": "8FD8FF", "mau_nhan": "FFC531",
        "tu_luc_so_hat_gio": 12, "tu_luc_kich_thuoc_hat": 0.05, "tu_luc_vong_khi_ban_kinh": 1.9, "tu_luc_thoi_luong": 13,
        "vet_chan_so_luong": 5,
        "chop_kich_thuoc": 0.95, "chop_thoi_luong": 3,
        "song_so_vong": 3, "song_ban_kinh": 4.2, "song_thoi_luong": 9, "song_cach_nhau": 2,
        "duong_toc_do_so_luong": 9, "duong_toc_do_dai": 6.5, "duong_toc_do_thoi_luong": 9,
        "duoi_so_dot": 14, "duoi_xoan": 0.55, "duoi_be_rong": 0.16, "duoi_thoi_luong": 30,
        "non_gio_dai": 5.0,
        "khoi_so_cum": 22, "manh_van_so_luong": 8, "vong_xoan_quanh_bong": 3,
        "nen_toi": 0.55, "rung_camera": 0.2, "tat_sau_cham": 30,
    },
}

PARAMS["yeu"] = dict(PARAMS["thuong"], tu_luc_so_hat_gio=2, vet_chan_so_luong=1, chop_kich_thuoc=0.18, chop_thoi_luong=1,
                     song_so_vong=0, rung_camera=0.0)
# Hiệu ứng LÚC BAY không phụ thuộc cấp độ mà phụ thuộc TỐC ĐỘ TỨC THỜI của bóng (k = speed_k(v)). Bóng chậm lại thì tự tắt dần.
FLIGHT = {
    "v_min": V_MIN, "v_max": V_MAX,
    "xe_gio_so_duong_toi_da": 10, "xe_gio_dai": 5.0,          # số đường xé gió = round(10 x k), chiều dài ~ 5 x k
    "duoi_so_dot_toi_da": 14, "duoi_be_rong": 0.16, "duoi_xoan": 0.55,   # số đốt vệt đuôi = round(14 x k); xoắn chỉ khi kieu = "xoay"
    "non_gio_nguong_k": 0.55, "non_gio_dai": 5.0,             # nón gió chỉ hiện khi k > 0,55
    "vong_khi_nguong_k": 0.7, "vong_khi_moi_n_khung": 5,      # vòng khí bung định kỳ dọc đường bay khi k > 0,7
    "bong_gian_toi_da": 0.4,                                  # bóng giãn dài 1 + 0,4 x k
}

class Source:
    """Mọi thứ thư viện cần biết về một cú sút. Lấy mẫu từ 2 điểm gắn: FootSocket và Ball."""
    def __init__(self, name, level, start, end, impact, release, kieu="vong_cung", foot_obj="FootSocket", ball_obj="Ball"):
        self.name, self.level, self.start, self.end, self.impact, self.release = name, level, start, end, impact, release
        self.kieu = kieu                                 # kiểu bay: "vong_cung" | "xoay"
        self.foot, self.ball = {}, {}
        for o in range(start - 1, end + 2):
            oo = max(1, min(END, o))
            self.foot[o] = world(oo, obj_name=foot_obj)
            self.ball[o] = world(oo, obj_name=ball_obj)
    def foot_vel(self, o):
        return (self.foot[o] - self.foot[o - 1]) * FPS
    def ball_vel(self, o):
        v = (self.ball[o + 1] - self.ball[o]) * FPS
        return v if v.length > 0.5 else (self.ball[self.release + 2] - self.ball[self.release + 1]) * FPS
    def ball_speed(self, o):
        """tốc độ tức thời thật của bóng (stud/giây); bóng dừng thì bằng 0"""
        return (self.ball[o + 1] - self.ball[o]).length * FPS if o >= self.release else 0.0
    def shot_dir(self):
        """hướng bóng rời chân (vận tốc ban đầu)"""
        return ((self.ball[self.release + 2] - self.ball[self.release + 1])).normalized()

_mats = {}
def mat(hexcol, strength, alpha=1.0, matte=False, fade=False):
    """fade=True: độ trong của vật liệu nhân thêm với alpha của Object Color, nên từng khối tự mờ dần bằng keyframe"""
    key_ = (hexcol, strength, alpha, matte, fade)
    if key_ in _mats:
        return _mats[key_]
    col = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4))
    m = bpy.data.materials.new("KickVFX_%s_%s" % (hexcol, "khoi" if matte else "sang"))
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if matte:
        sh = nt.nodes.new("ShaderNodeBsdfDiffuse")
        sh.inputs[0].default_value = (*col, 1)
    else:
        sh = nt.nodes.new("ShaderNodeEmission")
        sh.inputs[0].default_value = (*col, 1)
        sh.inputs[1].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        if fade:
            info = nt.nodes.new("ShaderNodeObjectInfo")
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = alpha
            nt.links.new(info.outputs["Alpha"], mul.inputs[0])
            nt.links.new(mul.outputs[0], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(sh.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    else:
        nt.links.new(sh.outputs[0], out.inputs[0])
    m.diffuse_color = (*col, alpha)
    _mats[key_] = m
    return m

SMOKE_DENSITY = {"dau_nong": 3.0, "bui_tuong": 5.0}
def smoke_mat(hexcol, density):
    """Khói THỂ TÍCH cho một khối cầu: đặc ở tâm, loãng dần ra mép, có nhiễu để không tròn đều;
    mật độ nhân với alpha của Object Color nên từng cụm tự tan bằng keyframe. Roblox: ParticleEmitter (xem report)."""
    key_ = ("khoi", hexcol, density)
    if key_ in _mats:
        return _mats[key_]
    col = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4))
    m = bpy.data.materials.new("KhoiTheTich_%s" % hexcol)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*col, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = 'LENGTH'
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    fall = nt.nodes.new("ShaderNodeMath"); fall.operation = 'SUBTRACT'; fall.use_clamp = True
    fall.inputs[0].default_value = 1.0
    nt.links.new(ln.outputs["Value"], fall.inputs[1])
    soft = nt.nodes.new("ShaderNodeMath"); soft.operation = 'POWER'; soft.inputs[1].default_value = 1.3
    nt.links.new(fall.outputs[0], soft.inputs[0])
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 1.7
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nf = nt.nodes.new("ShaderNodeMath"); nf.operation = 'MULTIPLY_ADD'; nf.inputs[1].default_value = 1.2; nf.inputs[2].default_value = 0.25
    nt.links.new(noise.outputs[0], nf.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'
    nt.links.new(soft.outputs[0], m1.inputs[0]); nt.links.new(nf.outputs[0], m1.inputs[1])
    info = nt.nodes.new("ShaderNodeObjectInfo")
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'
    nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(info.outputs["Alpha"], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = density
    nt.links.new(m2.outputs[0], m3.inputs[0])
    nt.links.new(m3.outputs[0], vol.inputs["Density"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1)
    glow = nt.nodes.new("ShaderNodeMath"); glow.operation = 'MULTIPLY'; glow.inputs[1].default_value = 0.3
    nt.links.new(m3.outputs[0], glow.inputs[0]); nt.links.new(glow.outputs[0], em.inputs[1])
    addsh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(vol.outputs[0], addsh.inputs[0]); nt.links.new(em.outputs[0], addsh.inputs[1])
    nt.links.new(addsh.outputs[0], out.inputs["Volume"])
    m.diffuse_color = (*col, 0.35)
    _mats[key_] = m
    return m
try:
    sc.eevee.volumetric_end = 160.0
    sc.eevee.volumetric_tile_size = '4'
except Exception:
    pass

ZERO = Vector((0, 0, 0))
def aim(d):
    return d.normalized().to_track_quat('Z', 'Y') if d.length > 1e-6 else Quaternion()

def perp(d):
    """hai vector vuông góc với d (để rải hiệu ứng quanh trục bay)"""
    d = d.normalized()
    a = d.cross(UP)
    a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))
    return a, d.cross(a).normalized()

class KickVFX:
    def __init__(self, src):
        self.src = src
        self.p = PARAMS[src.level]
        self.objs = []
        self.rnd = random.Random(7)
        self.axis_log = []                               # (tên, khung, góc lệch giữa trục hiệu ứng và vận tốc)
        c = self.p
        self.M_MAIN = mat(c["mau_chinh"], 2.6)
        self.M_SUB = mat(c["mau_phu"], 1.6)
        self.M_ACC = mat(c["mau_nhan"], 2.0) if c["mau_nhan"] else self.M_SUB
        self.M_AIR = mat("DDF3FF", 1.2, alpha=0.35)
        self.M_SMOKE = smoke_mat("ECEEF2", SMOKE_DENSITY["dau_nong"])   # khói THỂ TÍCH: mép mềm, trong dần theo Object Color
        self.M_DIRT = mat("6E7F4E", 0, matte=True)

    # ---- dựng khối
    def _adopt(self, name, m):
        obj = bpy.context.object
        obj.name = "%s_%s" % (self.src.name, name)
        obj.data.materials.clear()
        obj.data.materials.append(m)
        if name.startswith(("TuLuc_", "Bung_")):
            g = "VFX_TuLuc_Chan"
        elif name.startswith("Bay_"):
            g = "VFX_Bay"
        elif name.startswith("No_Khoi"):
            g = "VFX_Khoi_Perfect"
        else:
            g = "VFX_Cham_Perfect" if self.src.level == "perfect" else "VFX_Cham_Thuong"
        put(obj, g)
        self.objs.append(obj)
        obj.rotation_mode = 'QUATERNION'
        return obj
    def cone(self, name, m, verts=4):
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=1, radius2=0, depth=2)
        return self._adopt(name, m)
    def sphere(self, name, m, sub=2):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
        return self._adopt(name, m)
    def torus(self, name, m, minor):
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=minor, major_segments=40, minor_segments=8)
        return self._adopt(name, m)
    def box(self, name, m):
        bpy.ops.mesh.primitive_cube_add(size=2)
        return self._adopt(name, m)
    def key(self, obj, o, loc, scale, quat=None):
        obj.location = loc; obj.scale = scale
        obj.keyframe_insert("location", frame=o); obj.keyframe_insert("scale", frame=o)
        if quat is not None:
            obj.rotation_quaternion = quat
            obj.keyframe_insert("rotation_quaternion", frame=o)
    def frames(self):
        return range(self.src.start, self.src.end + 1)
    def off_outside(self, obj):
        """ẩn khối ở ngoài lượt của nó"""
        for o in (self.src.start - 1, self.src.end + 1):
            if 1 <= o <= END:
                self.key(obj, o, self.src.foot[self.src.start], ZERO)

    # ---- 1. tụ lực trong lúc chạy: hạt gió kéo theo bàn chân theo TIẾP TUYẾN quỹ đạo chân
    def charge_wind(self):
        s, c = self.src, self.p
        t0 = s.impact - 4 - c["tu_luc_thoi_luong"]       # kết thúc khi bắt đầu bung
        t1 = s.impact - 4
        for i in range(c["tu_luc_so_hat_gio"]):
            obj = self.cone("TuLuc_HatGio%02d" % i, self.M_ACC if i % 4 == 0 else self.M_SUB, 3)
            ang, rad, lag = self.rnd.uniform(0, math.tau), self.rnd.uniform(0.35, 0.9), self.rnd.randint(1, 4)
            for o in self.frames():
                if t0 <= o <= t1:
                    u = (o - t0) / max(t1 - t0, 1)
                    v = s.foot_vel(o)
                    a, b = perp(v if v.length > 0.5 else Vector((0, 1, 0)))
                    base = s.foot[max(o - lag, s.start - 1)]
                    swirl = (a * math.cos(ang + o * 0.5) + b * math.sin(ang + o * 0.5)) * rad * (1.2 - 0.8 * u)
                    k = c["tu_luc_kich_thuoc_hat"]
                    self.key(obj, o, base + swirl, Vector((k, k, k * 5)) * (0.5 + u), aim(v if v.length > 0.5 else Vector((0, 1, 0))))
                else:
                    self.key(obj, o, s.foot[o], ZERO)
            self.off_outside(obj)

    # ---- 2. vòng không khí mỏng mờ ở bàn chân, VUÔNG GÓC với hướng chân đang đi, lớn dần ở bước cuối
    def charge_ring(self):
        s, c = self.src, self.p
        obj = self.torus("TuLuc_VongKhi", self.M_AIR, 0.03)
        t0, t1 = s.impact - 4 - c["tu_luc_thoi_luong"], s.impact - 2
        for o in self.frames():
            if t0 <= o <= t1:
                u = (o - t0) / max(t1 - t0, 1)
                v = s.foot_vel(o)
                r = c["tu_luc_vong_khi_ban_kinh"] * (0.35 + 0.65 * u)
                self.key(obj, o, s.foot[o], Vector((r, r, 1.0)), aim(v if v.length > 0.5 else Vector((0, 1, 0))))
            else:
                self.key(obj, o, s.foot[o], ZERO)
        self.off_outside(obj)

    # ---- 3. vệt ngắn theo bàn chân lúc bung (theo cung vung)
    def foot_streaks(self):
        s, c = self.src, self.p
        for i in range(c["vet_chan_so_luong"]):
            obj = self.cone("Bung_VetChan%d" % i, self.M_MAIN if i % 2 == 0 else self.M_ACC, 4)
            off = Vector((self.rnd.uniform(-0.18, 0.18), 0, self.rnd.uniform(-0.12, 0.25)))
            for o in self.frames():
                v = s.foot_vel(o)
                if s.impact - 4 < o <= s.impact + 1 and v.length > 6:
                    self.key(obj, o, s.foot[o] + off - v / FPS * (0.6 + 0.4 * i), Vector((0.04, 0.04, min(v.length / FPS * 0.9, 1.6))), aim(v))
                else:
                    self.key(obj, o, s.foot[o], ZERO)
            self.off_outside(obj)

    # ---- 4. chớp trắng tại điểm chạm
    def impact_flash(self):
        s, c = self.src, self.p
        d = s.shot_dir()
        contact = s.ball[s.impact] - d * R
        obj = self.sphere("Cham_Chop", self.M_MAIN)
        star = [self.cone("Cham_Tia%d" % i, self.M_ACC if i % 2 else self.M_MAIN, 4) for i in range(4 if s.level == "perfect" else 0)]
        a, b = perp(d)
        for o in self.frames():
            dt = o - s.release if s.level == "perfect" else o - s.impact      # PERFECT: chớp mạnh lúc NỔ BUNG
            on = 0 <= dt < c["chop_thoi_luong"]
            k = (1 - dt / c["chop_thoi_luong"]) if on else 0
            self.key(obj, o, contact, Vector((1, 1, 1)) * c["chop_kich_thuoc"] * k)
            for i, t_obj in enumerate(star):
                ax = (a * math.cos(i * math.pi / 4) + b * math.sin(i * math.pi / 4))
                self.key(t_obj, o, contact + ax * 1.6 * k, Vector((0.12, 0.12, 2.2 * k)) if on else ZERO, aim(ax))
        self.off_outside(obj)
        for t_obj in star:
            self.off_outside(t_obj)

    # ---- 5. vòng sóng xung kích: pháp tuyến = hướng bóng rời chân; PERFECT có 2-3 vòng nối tiếp DỌC đường bay
    def shock_rings(self):
        s, c = self.src, self.p
        for j in range(c["song_so_vong"]):
            obj = self.torus("Cham_SongXungKich%d" % j, self.M_MAIN if j == 0 else self.M_SUB, 0.014)
            born = s.release + j * c["song_cach_nhau"]
            for o in self.frames():
                t = o - born
                if 0 <= t < c["song_thoi_luong"]:
                    u = t / c["song_thoi_luong"]
                    v = s.ball_vel(born)                 # hướng bay tại lúc vòng sinh ra
                    centre = s.ball[born] - v.normalized() * R if j == 0 else s.ball[born]
                    r = 0.9 + (c["song_ban_kinh"] - 0.9) * (1 - (1 - u) ** 2)
                    self.key(obj, o, centre, Vector((r, r, 2.4 * (1 - u) ** 1.5)), aim(v))
                    if t == 1:
                        self.axis_log.append(("vong_song_%d" % j, o, self._angle(obj, v)))
                else:
                    self.key(obj, o, s.ball[max(born, s.start)], ZERO)
            self.off_outside(obj)

    # ---- 6. đường xé gió quanh bóng: SỐ LƯỢNG và CHIỀU DÀI theo tốc độ tức thời; song song với vận tốc tức thời
    def speed_lines(self):
        s = self.src
        n_max = FLIGHT["xe_gio_so_duong_toi_da"]
        for i in range(n_max):
            obj = self.cone("Bay_XeGio%02d" % i, self.M_SUB if i % 2 else self.M_MAIN, 4)
            ang0, rad = self.rnd.uniform(0, math.tau), self.rnd.uniform(0.45, 0.95)
            for o in self.frames():
                k = speed_k(s.ball_speed(o)) if o > s.release else 0.0
                if i < round(n_max * k):
                    v = s.ball_vel(o)
                    a, b = perp(v)
                    ang = ang0 + o * 0.7
                    length = max(FLIGHT["xe_gio_dai"] * k * (0.6 + 0.4 * math.sin(o * 1.3 + i)), 0.3)
                    centre = s.ball[o] + (a * math.cos(ang) + b * math.sin(ang)) * rad - v.normalized() * (length * 0.5 + 0.6)
                    self.key(obj, o, centre, Vector((0.03, 0.03, length * 0.5)), aim(v))
                    if i == 0 and (o - s.release) in (3, 8, 14):
                        self.axis_log.append(("xe_gio", o, self._angle(obj, v)))
                else:
                    self.key(obj, o, s.ball[o], ZERO)
            self.off_outside(obj)

    # ---- 7. vệt đuôi: dải khối nối các VỊ TRÍ CŨ của bóng nên tự uốn theo đường bay. Số đốt và bề rộng theo tốc độ;
    #         kiểu bay "xoay" thì vệt xoắn quanh trục bay.
    def ball_trail(self):
        s = self.src
        n = FLIGHT["duoi_so_dot_toi_da"]
        twist = FLIGHT["duoi_xoan"] if s.kieu == "xoay" else 0.0
        for i in range(n):
            obj = self.box("Bay_Duoi%02d" % i, self.M_MAIN if i < 2 else (self.M_ACC if i % 3 == 0 else self.M_SUB))
            for o in self.frames():
                t = o - s.release
                k = speed_k(s.ball_speed(o)) if t > 0 else 0.0
                seg = (s.ball[o - i] - s.ball[o - i - 1]) if t > i + 1 else ZERO
                if t > i + 1 and i < round(n * k) and seg.length > 0.02:
                    p1, p0 = s.ball[o - i], s.ball[o - i - 1]
                    a, b = perp(seg)
                    ph = o * 0.9 - i * 0.8
                    centre = (p0 + p1) * 0.5 + (a * math.cos(ph) + b * math.sin(ph)) * twist * k * (1 - i / n)
                    w = FLIGHT["duoi_be_rong"] * (0.4 + 0.6 * k) * (1 - i / n)
                    self.key(obj, o, centre, Vector((w, w * 0.35, seg.length * 0.52)), aim(seg) @ Quaternion((0, 0, 1), ph))
                    if i == 0 and t in (3, 8, 14):
                        self.axis_log.append(("duoi_dot_dau", o, self._angle(obj, s.ball_vel(o - 1))))
                else:
                    self.key(obj, o, s.ball[o], ZERO)
            self.off_outside(obj)

    # ---- 8. nón gió sau bóng: chỉ hiện khi bóng đủ nhanh (k > ngưỡng), to dần theo k, xoay theo vận tốc tức thời
    def wind_cone(self):
        s = self.src
        obj = self.cone("Bay_NonGio", self.M_SUB, 12)
        th = FLIGHT["non_gio_nguong_k"]
        for o in self.frames():
            k = speed_k(s.ball_speed(o)) if o > s.release else 0.0
            if k > th:
                kk = (k - th) / (1 - th)
                v = s.ball_vel(o)
                length = 1.5 + FLIGHT["non_gio_dai"] * kk
                self.key(obj, o, s.ball[o] - v.normalized() * (length * 0.5 + 0.3), Vector((0.2 + 0.6 * kk, 0.2 + 0.6 * kk, length * 0.5)), aim(-v))
                if (o - s.release) in (2, 6, 10):
                    self.axis_log.append(("non_gio", o, self._angle(obj, -v)))
            else:
                self.key(obj, o, s.ball[o], ZERO)
        self.off_outside(obj)

    # ---- 8b. vòng khí bung định kỳ dọc đường bay khi bóng rất nhanh (kiểu vượt ngưỡng tốc độ)
    def flight_rings(self):
        s = self.src
        every, th, pool = FLIGHT["vong_khi_moi_n_khung"], FLIGHT["vong_khi_nguong_k"], 4
        for j in range(pool):
            obj = self.torus("Bay_VongKhi%d" % j, self.M_SUB, 0.02)
            for o in self.frames():
                q = (o - s.release - 3) // every             # vòng thứ q sinh ở khung release + 3 + q x every
                born = s.release + 3 + q * every
                if q >= 0 and q % pool == j and o - born < every + 1 and speed_k(s.ball_speed(born)) > th:
                    u = (o - born) / (every + 1.0)
                    v = s.ball_vel(born)
                    r = 0.8 + 2.0 * (1 - (1 - u) ** 2)
                    self.key(obj, o, s.ball[born], Vector((r, r, 2.0 * (1 - u) ** 1.5)), aim(v))
                else:
                    self.key(obj, o, s.ball[o], ZERO)
            self.off_outside(obj)
    # ---- 9. PERFECT: vòng khí xoắn quanh bóng trong lúc nén (hit-stop)
    def swirl_rings(self):
        s, c = self.src, self.p
        d = s.shot_dir()
        for i in range(c["vong_xoan_quanh_bong"]):
            obj = self.torus("Nen_VongXoan%d" % i, self.M_ACC if i == 1 else self.M_SUB, 0.02)
            for o in self.frames():
                if s.impact <= o <= s.release:
                    u = (o - s.impact) / max(s.release - s.impact, 1)
                    r = 1.9 - 0.8 * u
                    tilt = Quaternion(d, o * (0.9 + 0.5 * u) + i * 2.1) @ aim(d) @ Quaternion((1, 0, 0), math.radians(55 + 20 * i))
                    self.key(obj, o, s.ball[o], Vector((r, r, 1.0)), tilt)
                else:
                    self.key(obj, o, s.ball[o], ZERO)
            self.off_outside(obj)

    # ---- 10. PERFECT: KHÓI NÒNG SÚNG tại điểm chạm. Một luồng phụt thẳng theo trục bắn (ngược hướng bóng)
    #          + một vành khói toả ngang quanh trục; nở nhanh rồi tan chậm trong ~0,8-1 giây. Khối 3D, không ảnh phẳng.
    def muzzle_smoke(self):
        s, c = self.src, self.p
        n = c["khoi_so_cum"]
        if n <= 0:
            return
        d = s.shot_dir()
        a, b = perp(d)
        contact = s.ball[s.impact] - d * R
        # Ba phần, như khói đầu nòng: (1) luồng phụt ra TRƯỚC theo trục bắn, càng xa càng to -> hình nón;
        # (2) vành khói toả ngang quanh trục -> hình vòng; (3) một ít khói dội ngược ra sau.
        n_fwd, n_ring = int(n * 0.42), int(n * 0.40)
        for i in range(n):
            obj = self.sphere("No_Khoi%02d" % i, self.M_SMOKE, sub=3)
            for poly in obj.data.polygons:               # bề mặt mịn để ra dáng khói, không lộ cạnh
                poly.use_smooth = True
            life = self.rnd.randint(24, 30)
            if i < n_fwd:
                f = i / max(n_fwd - 1, 1)
                direction = (d + (a * self.rnd.uniform(-1, 1) + b * self.rnd.uniform(-1, 1)) * 0.22 * f).normalized()
                reach, size = 1.4 + 5.6 * f, 0.5 + 1.1 * f
            elif i < n_fwd + n_ring:
                ang = (i - n_fwd) / n_ring * math.tau
                direction = (a * math.cos(ang) + b * math.sin(ang) + d * 0.1).normalized()
                reach, size = 3.4, 0.8
            else:
                direction = (-d + (a * self.rnd.uniform(-1, 1) + b * self.rnd.uniform(0, 1)) * 0.5).normalized()
                reach, size = 1.6, 0.6
            for o in self.frames():
                t = o - s.release
                if 0 <= t < life:
                    u = t / life
                    travel = reach * (1 - (1 - u) ** 3)              # phụt nhanh rồi chậm dần
                    grow = size * (0.3 + 0.7 * (1 - (1 - u) ** 2))   # nở ra, không co lại
                    pos = contact + direction * travel + UP * (0.5 * u * u)
                    pos.z = max(pos.z, grow * 0.55)
                    self.key(obj, o, pos, Vector((grow, grow, grow * 0.85)))
                    obj.color = (1, 1, 1, (1 - u) ** 1.3)             # trong dần rồi tan (alpha của Object Color)
                else:
                    self.key(obj, o, contact, ZERO)
                    obj.color = (1, 1, 1, 0)
                obj.keyframe_insert("color", frame=o)
            self.off_outside(obj)
    # ---- 11. PERFECT: vài mảnh cỏ / đất văng (có trọng lực)
    def debris(self):
        s, c = self.src, self.p
        d = s.shot_dir()
        a, _b = perp(d)
        foot = Vector((s.ball[s.impact].x, s.ball[s.impact].y, 0.1))
        for i in range(c["manh_van_so_luong"]):
            obj = self.cone("No_ManhDat%d" % i, self.M_DIRT, 3)
            v = (-d * self.rnd.uniform(0.2, 0.9) + a * self.rnd.uniform(-1, 1)) * self.rnd.uniform(6, 13) + UP * self.rnd.uniform(9, 17)
            size, life = self.rnd.uniform(0.1, 0.2), self.rnd.randint(14, 20)
            for o in self.frames():
                t = o - s.release
                if 0 <= t < life:
                    sec = t / FPS
                    pos = foot + v * sec + Vector((0, 0, -0.5 * 60 * sec * sec))
                    pos.z = max(pos.z, 0.06)
                    self.key(obj, o, pos, Vector((1, 1, 1)) * size * (1 - t / life) ** 0.6, Quaternion((1, 0.3, 0.2), t * 0.5))
                else:
                    self.key(obj, o, foot, ZERO)
            self.off_outside(obj)

    def _angle(self, obj, v):
        """góc (độ) giữa trục Z của khối và vector v, đọc lại từ chính khoá vừa ghi"""
        z = obj.rotation_quaternion @ Vector((0, 0, 1))
        return round(math.degrees(z.angle(v.normalized())), 2) if v.length > 1e-6 else 0.0

    def build(self):
        for flag, fn in (("tu_luc_hat_gio", self.charge_wind), ("tu_luc_vong_khi", self.charge_ring), ("vet_chan", self.foot_streaks),
                         ("cham_chop", self.impact_flash), ("cham_song_xung_kich", self.shock_rings), ("bay_xe_gio", self.speed_lines),
                         ("bay_vet_duoi", self.ball_trail), ("bay_non_gio", self.wind_cone), ("bay_vong_khi", self.flight_rings),
                         ("cham_vong_xoan", self.swirl_rings), ("khoi_dau_nong", self.muzzle_smoke), ("cham_manh_dat", self.debris)):
            if VFX_ON[flag]:
                fn()
        return self

# =====================================================================================================
# PHẦN C. GHÉP: mỗi lượt animation tạo một Source rồi gọi CÙNG thư viện, không sửa code hiệu ứng.
# =====================================================================================================
try:
    sc.view_settings.view_transform = "Standard"
except Exception:
    pass
sources, libs = [], []
for tk in TAKES:
    src = Source(tk.name, tk.level, tk.start, tk.end, tk.impact, tk.release, kieu=("vong_cung" if tk.raw else BALL_SHOT[tk.level]["kieu"]))
    sources.append(src)
    libs.append(KickVFX(src).build())

# ---- camera: 3/4 gần và thấp lúc sút, rồi camera phía sau nhìn dọc đường bay để thấy đường cong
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
cam_main = camera("Cam_v4_3phan4", BALL_REST + Vector((8.2, 5.6, 1.1)), BALL_REST + Vector((-0.4, -2.2, 1.35)), 30)
cam_back = camera("Cam_v4_TheoDuongBay", BALL_REST + Vector((3.0, -13.0, 4.2)), BALL_REST + Vector((-1.0, 24.0, 2.5)), 26)
cam_side = camera("Cam_v4_CanhBen", BALL_REST + Vector((12.0, -1.6, 1.3)), BALL_REST + Vector((0, -1.6, 1.5)), 32)
home = cam_main.location.copy()
world_node = sc.world.node_tree.nodes.get("Background") if sc.world and sc.world.node_tree else None
BG = world_node.inputs[1].default_value if world_node else 1.0
for o in range(1, END + 1):
    tk, oo = take_of(o)
    c = PARAMS[tk.level]
    k = c["rung_camera"] * max(0.0, 1 - (oo - tk.release) / 4.0) if tk.release <= oo < tk.release + 4 else 0.0
    cam_main.location = home + Vector((math.sin(o * 37.0), 0, math.cos(o * 29.0))) * k
    cam_main.keyframe_insert("location", frame=o)
    if world_node:                                       # PERFECT: nền tối nhẹ trong lúc nén
        world_node.inputs[1].default_value = BG * (c["nen_toi"] if tk.impact <= oo < tk.release else 1.0)
        world_node.inputs[1].keyframe_insert("default_value", frame=o)

for mk in list(sc.timeline_markers):
    sc.timeline_markers.remove(mk)
def marker(name, frame, cam=None):
    m = sc.timeline_markers.new(name, frame=frame)
    if cam:
        m.camera = cam                                   # Blender tự đổi camera tại marker này khi phát
    return m
for tk in TAKES:
    marker(tk.name, tk.start, cam_main)
    marker("CHAM_" + tk.name, tk.impact)
    marker("BAY_" + tk.name, tk.release + 5, cam_back)
sc.camera = cam_main
sc.frame_start, sc.frame_end = 1, END
sc.render.fps = 30

# ---- số đo
def plant_slide(tk):
    ref, worst = None, 0.0
    for o in range(tk.start, tk.end + 1):
        if LOCK_SRC0 <= tk.S(o) <= LOCK_SRC1:
            p = world(o, bone="LeftFoot")
            ref = ref if ref is not None else p.copy()
            worst = max(worst, (Vector((p.x, p.y, 0)) - Vector((ref.x, ref.y, 0))).length)
    return round(worst, 4)
def run_check(tk):
    """chạy tiếp theo đà: trượt của chân đang chạm đất, độ cao chân lúc đứng cuối, quãng người đi thêm sau khi bóng rời chân"""
    f0 = tk.release + 9
    def slide(bone, o0, o1):
        ref, worst = None, 0.0
        for o in range(o0, o1 + 1):
            p = world(o, bone=bone)
            ref = ref if ref is not None else p.copy()
            worst = max(worst, (Vector((p.x, p.y, 0)) - Vector((ref.x, ref.y, 0))).length)
        return round(worst, 3)
    hip0, hip1 = world(tk.release, bone="LowerTorso"), world(tk.end, bone="LowerTorso")
    end_l, end_r = world(tk.end, bone="LeftFoot"), world(tk.end, bone="RightFoot")
    speeds = [(world(o, bone="LowerTorso") - world(o - 1, bone="LowerTorso")).length * FPS for o in range(tk.release + 1, tk.end + 1)]
    return {"right_planted_slide": slide("RightFoot", f0 + 4, f0 + 15), "left_planted_slide": slide("LeftFoot", f0 + 17, f0 + 24),
            "ankle_z_at_end": [round(end_l.z, 3), round(end_r.z, 3)], "feet_gap_at_end": round((end_l - end_r).length, 2),
            "hip_forward_after_release": round(hip1.y - hip0.y, 2), "hip_speed_max_after_release": round(max(speeds), 1),
            "hip_speed_last_frames": round(sum(speeds[-4:]) / 4, 2)}
measures = {}
for tk, src, lib in zip(TAKES, sources, libs):
    toe = world(tk.impact, obj_name="FootSocket")
    angles = [a for (_n, _o, a) in lib.axis_log]
    v_rel = src.ball_vel(tk.release + 1)
    side_dev = max(abs(src.ball[o].x - (src.ball[tk.release].x + (src.ball[tk.end].x - src.ball[tk.release].x) * (o - tk.release) / max(tk.end - tk.release, 1))) for o in range(tk.release, tk.end + 1))
    measures[tk.name] = {
        "frames": [tk.start, tk.end], "impact": tk.impact, "release": tk.release, "hit_stop_frames": tk.stop,
        "toe_to_ball_center": round((toe - src.ball[tk.impact]).length, 3),
        "toe_past_squashed_surface_end_of_hitstop": (round(R * SQUASH[tk.level] - abs((world(tk.release, obj_name="FootSocket") - src.ball[tk.release]).dot(src.shot_dir())), 3) if not tk.raw else None),
        "plant_slide_max": plant_slide(tk) if not tk.raw else None,
        "run_through": (run_check(tk) if not tk.raw else None),
        "ball_speed_at_release": round(v_rel.length, 1),
        "kieu_bay": src.kieu,
        "speed_and_k_along_flight": [[o - tk.release, round(src.ball_speed(o), 1), round(speed_k(src.ball_speed(o)), 2)] for o in range(tk.release + 1, tk.end, 8)],
        "ball_distance_at_end": round((src.ball[tk.end] - src.ball[tk.release]).length, 1),
        "ball_speed_at_end": round(src.ball_speed(tk.end - 1), 1),
        "ball_path_side_bow_studs": round(side_dev, 2),
        "axis_vs_velocity_deg_max": max(angles) if angles else None,
        "axis_samples": lib.axis_log[:10],
        "vfx_objects": len(lib.objs),
    }
# =====================================================================================================
# PHẦN D. VA TƯỜNG. Tách khỏi animation: mỗi hàm hiệu ứng chỉ nhận điểm chạm, vận tốc bóng lúc chạm,
#         pháp tuyến tường, tỉ lệ r = năng lượng lúc chạm / máu tường còn lại, và mức nứt sẵn có (0..1).
#         Module Roblox dự kiến: WallVFX. Mọi thứ là khối 3D, hướng theo vận tốc bóng.
# =====================================================================================================
def motion_quality(tk):
    """Kiểm 'robot': tốc độ các khớp chính có gãy góc (nhảy tốc giữa hai khung) hay đoạn tốc độ đều dài không; chân chạm đất có trượt không."""
    names = {"hong": "LowerTorso", "nguc": "UpperTorso", "dau": "Head", "ban_chan_sut": "RightFoot", "ban_tay_trai": "LeftHand"}
    frames = list(range(tk.start, tk.end + 1))
    pos = {k: [] for k in list(names) + ["LeftFoot", "RightFoot"]}
    for o in frames:
        sc.frame_set(o)
        a = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for k in pos:
            pos[k].append((a.matrix_world @ a.pose.bones[names.get(k, k)].head).copy())
    out = {}
    for k in names:
        v = [(pos[k][i + 1] - pos[k][i]).length * FPS for i in range(len(frames) - 1)]
        jumps = [(round(abs(v[i + 1] - v[i]), 2), frames[i + 1]) for i in range(len(v) - 1) if not (tk.impact - 5 <= frames[i + 1] <= tk.release + 3)]
        flat = best = 0
        for i in range(len(v) - 1):
            flat = flat + 1 if (v[i] > 1.0 and abs(v[i + 1] - v[i]) < 0.03) else 0
            best = max(best, flat)
        out[k] = {"toc_do_max": round(max(v), 1), "nhay_toc_lon_nhat_ngoai_cu_cham": list(max(jumps)), "doan_toc_deu_dai_nhat_khung": best}
    slide = 0.0
    for b in ("LeftFoot", "RightFoot"):
        for i in range(len(frames) - 1):
            p0, p1 = pos[b][i], pos[b][i + 1]
            if frames[i + 1] < tk.impact - 4 and p0.z < 0.225 and p1.z < 0.225:
                slide = max(slide, math.hypot(p1.x - p0.x, p1.y - p0.y))
    out["truot_chan_luc_chay_da_max_moi_khung"] = round(slide, 3)
    h = pos["hong"]
    out["goc_chay_da_do"] = round(math.degrees(math.atan2(h[12].x - h[2].x, h[12].y - h[2].y)), 1)
    out["hong_toc_do_theo_buoc"] = [round((h[i + 5] - h[i]).length * FPS / 5, 1) for i in range(0, 30, 5)]
    return out
for tk in TAKES:
    if not tk.raw:
        measures[tk.name]["chuyen_dong"] = motion_quality(tk)

import bmesh
WALL = {
    "kich_thuoc": (40.0, 20.0, 2.0), "mau_go": "C98F52", "mau_vet_nut": "3A2412", "mau_bui": "DCC8A6",
    "nguong_r": {"A_RUNG_NUT": 0.0, "B_LOM": 0.5, "C_THUNG": 1.0, "D_PHA_TUNG": 2.0},
    "nut_san_he_so": 0.25,                                # tường đã nứt dễ vỡ hơn: r_hieu_dung = r x (1 + 0,25 x muc_nut)
    "vong_manh_ban_kinh": [1.0, 2.1, 3.8, 6.5],           # 4 vòng mảnh quanh điểm chạm (stud)
    "vong_manh_so_manh": [1, 6, 9, 12], "mang_ngoai_so_manh": 12,   # 28 mảnh trong + 12 mảng ngoài = 40 mesh rời
    "trong_luc": G_VIS,
    "muc": {
        "A": dict(hit_stop=1, bong_nen=0.85, rung_tuong=0.06, rung_camera=0.03, so_vong_nut=2, bui_truoc=5, bui_sau=0, bui_co=0.9, bui_xa=2.0,
                  bui_tan=22, vun=3, nay_lai=0.28, giu_ngang=0.6, song=0.0, chop=0.0, nen_toi=1.0),
        "B": dict(hit_stop=2, bong_nen=0.75, rung_tuong=0.10, rung_camera=0.08, so_vong_nut=3, bui_truoc=9, bui_sau=0, bui_co=1.3, bui_xa=3.6,
                  bui_tan=28, vun=8, nay_lai=0.12, giu_ngang=0.5, lom_sau=[0.6, 0.4, 0.12], song=0.0, chop=0.0, nen_toi=1.0),
        "C": dict(hit_stop=3, bong_nen=0.6, rung_tuong=0.12, rung_camera=0.2, so_vong_nut=4, bui_truoc=8, bui_sau=12, bui_co=1.6, bui_xa=6.0,
                  bui_tan=32, vun=10, song=3.5, chop=0.6, nen_toi=1.0),
        "D": dict(hit_stop=6, bong_nen=0.5, rung_tuong=0.2, rung_camera=0.45, so_vong_nut=5, bui_truoc=12, bui_sau=22, bui_co=2.4, bui_xa=10.0,
                  bui_tan=55, vun=18, song=9.0, chop=1.6, nen_toi=0.6),
    },
}
WALL_COL = {"A": "VFX_Tuong_A_RungNut", "B": "VFX_Tuong_B_Lom", "C": "VFX_Tuong_C_Thung", "D": "VFX_Tuong_D_PhaTung"}
WALL_N = Vector((0, -1, 0))                               # pháp tuyến mặt trước của tường mẫu (bóng bay theo +Y)

def wall_level(r, crack=0.0):
    """mức phản ứng theo r và mức nứt sẵn có"""
    r_eff = r * (1 + WALL["nut_san_he_so"] * crack)
    return ("A" if r_eff < 0.5 else "B" if r_eff < 1.0 else "C" if r_eff < 2.0 else "D"), r_eff
def wall_hole_radius(r):
    """bán kính lỗ (stud): C ~ 2-3 lần đường kính bóng; D to hẳn"""
    return R * ((1.2 + 0.9 * r) if r < 2.0 else (0.5 + 1.6 * min(r, 4.0)))
def wall_piece_speed(r):
    return min(18.0 + 14.0 * r, 75.0)                     # tốc độ mảnh văng (stud/s)
def wall_ball_keep(r):
    return math.sqrt(max(0.0, 1.0 - 1.0 / r))             # phần tốc độ bóng còn lại sau khi xuyên (theo năng lượng)

M_WOOD = mat(WALL["mau_go"], 0, matte=True)
M_CRACK = mat(WALL["mau_vet_nut"], 0, matte=True)
M_DUST = smoke_mat(WALL["mau_bui"], SMOKE_DENSITY["bui_tuong"])
M_WFLASH = mat("FFF6D8", 3.0)
M_WRING = mat("FFFFFF", 2.2)

def wprim(kind, name, m, colname, **kw):
    if kind == "sphere":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kw.get("sub", 2), radius=1)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=kw.get("minor", 0.02), major_segments=40, minor_segments=8)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(m)
    put(obj, colname)
    obj.rotation_mode = 'QUATERNION'
    return obj
def wkey(obj, f, loc, scale, quat=None, alpha=None):
    obj.location = loc; obj.scale = scale
    obj.keyframe_insert("location", frame=f); obj.keyframe_insert("scale", frame=f)
    if quat is not None:
        obj.rotation_quaternion = quat
        obj.keyframe_insert("rotation_quaternion", frame=f)
    if alpha is not None:
        obj.color = (1, 1, 1, alpha)
        obj.keyframe_insert("color", frame=f)

for _k in ("vong_manh_ban_kinh", "vong_manh_so_manh", "mang_ngoai_so_manh"):
    WALL.pop(_k, None)
# ---- TƯỜNG LƯỚI Ô + CỤM VỠ TRÒN. Tường là lưới ô phủ kín; tại MỖI điểm trúng đặt một cụm vỡ tròn đúng tâm điểm chạm:
#      lõi tròn chia hình nêm (văng đi khi thủng) + vành mảnh quanh lõi (mép lỗ lởm chởm) + tia nứt toả ra.
#      Các ô lưới quanh đó được CẮT khớp theo đường viền răng cưa của cụm nên không lộ cạnh thẳng của ô ở mép lỗ.
WALL_GRID = {
    "cot": 12, "hang": 6, "o_lech_nua_o": True,          # 6 hàng ô 3,33 x 3,33; hàng lẻ lệch nửa ô -> 75 ô
    "so_bac": 20, "mau_moi_bac": 0.05,                    # bậc = floor((1 - máu%) / 5%)
    "cum_vo": {
        "so_diem_vien": 24,                               # đường viền răng cưa: 24 điểm, bán kính lệch ngẫu nhiên +-12%
        "ban_kinh_loi_toi_thieu": 1.25,                   # điểm trúng chưa thủng: lõi ~1,3 lần bán kính bóng (vết lõm hình chén)
        "vanh_ngoai": [1.45, 0.35],                       # bán kính vành = 1,45 x lõi + 0,35
        "loe_mat_sau": 1.12,                              # lỗ ở mặt sau rộng hơn mặt trước 1,35 lần (lỗ vào gọn, lỗ ra toác)
        "elip_theo_huong": 0.9, "lech_theo_huong": 0.6,   # bóng tới chéo: lỗ dài ra và lệch theo hướng bóng trượt
        "khe_ho_loi": [0.06, 0.20], "khe_ho_vanh": [0.03, 0.10],
        "lom_chen_toi_da": 0.75, "nguong_lom": 0.25, "nguong_rung_1": 0.75, "nguong_rung_2": 0.90,
        "tia_nut_so": [7, 10], "tia_nut_dai": [1.5, 3.0], "tia_nut_ti_le": [0.3, 0.7],   # tia dài 1,5-3 lần lõi; hiện 30% + 70% x d
        "vanh_venh_khi_thung_do": [5.0, 13.0], "vanh_bay_ti_le": 0.5,
    },
}
M_INNER = mat("8A5A2E", 0, matte=True)                    # lõi gỗ bên trong tường (mép lỗ, cạnh mảnh): đậm hơn mặt tường

def poly_mesh(name, front, back, y0, y1, m_face=None, m_side=None):
    """khối từ đa giác mặt trước (ở y0) và mặt sau (ở y1), cùng số điểm; cạnh bên dùng màu lõi gỗ"""
    k = len(front)
    verts = [(p[0], y0, p[1]) for p in front] + [(p[0], y1, p[1]) for p in back]
    faces = [list(range(k)), list(range(2 * k - 1, k - 1, -1))] + [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.materials.append(m_face or M_WOOD)
    me.materials.append(m_side or M_INNER)
    for i, poly in enumerate(me.polygons):
        poly.material_index = 0 if i < 2 else 1
    return me

def new_mover(name, me, rest, colname="TUONG"):
    obj = bpy.data.objects.new(name, me)
    fx_col(colname).objects.link(obj)
    obj.rotation_mode = 'QUATERNION'
    obj.location = rest
    return dict(obj=obj, rest=rest, off=ZERO.copy(), q=Quaternion(), shr=1.0, t_off=ZERO.copy(), t_q=Quaternion(), t_shr=1.0, fly=None, fly_at=None)

class GridWall:
    def __init__(self, tag, origin):
        self.tag, self.W = tag, origin
        Wd, Ht, T = WALL["kich_thuoc"]
        self.T = T
        cw, ch = Wd / WALL_GRID["cot"], Ht / WALL_GRID["hang"]
        self.cells = []
        whole = {}
        for r in range(WALL_GRID["hang"]):
            xs = [-Wd / 2 + i * cw for i in range(WALL_GRID["cot"] + 1)]
            if r % 2 == 1:
                xs = [-Wd / 2] + [-Wd / 2 + cw / 2 + i * cw for i in range(WALL_GRID["cot"])] + [Wd / 2]
            for i in range(len(xs) - 1):
                u0, u1, w0, w1 = xs[i], xs[i + 1], r * ch, (r + 1) * ch
                sw = round(u1 - u0, 3)
                if sw not in whole:
                    rect = [(-sw / 2, -ch / 2), (sw / 2, -ch / 2), (sw / 2, ch / 2), (-sw / 2, ch / 2)]
                    whole[sw] = poly_mesh("ManhTuong_O_%s" % sw, rect, rect, -T / 2, T / 2, M_WOOD, M_WOOD)
                c = ((u0 + u1) / 2, (w0 + w1) / 2)
                mv = new_mover("Tuong_%s_O%02d" % (tag, len(self.cells)), whole[sw], origin + Vector((c[0], 0, c[1])))
                mv.update(kind="cell", c=c, half=(sw / 2, ch / 2))
                self.cells.append(mv)

    def cut(self, clusters):
        """cắt các ô lưới khớp quanh từng cụm vỡ (boolean với khối cắt hình viền răng cưa, loe ra ở mặt sau)"""
        dg = bpy.context.evaluated_depsgraph_get()
        cutters = []
        for cl in clusters:
            ob = bpy.data.objects.new("_cat", cl.cutter_mesh)
            ob.location = self.W
            sc.collection.objects.link(ob)
            cutters.append((cl, ob))
        keep = []
        for cell in self.cells:
            used = False
            for cl, ob in cutters:
                dx = max(abs(cell["c"][0] - cl.cu) - cell["half"][0], 0.0)
                dz = max(abs(cell["c"][1] - cl.cw) - cell["half"][1], 0.0)
                if math.hypot(dx, dz) < cl.reach:
                    md = cell["obj"].modifiers.new("cat", 'BOOLEAN')
                    md.operation = 'DIFFERENCE'
                    md.object = ob
                    try:
                        md.solver = 'EXACT'
                        md.material_mode = 'TRANSFER'
                    except Exception:
                        pass
                    used = True
            if used:
                me0 = cell["obj"].data.copy()
                if len(me0.materials) < 2 or me0.materials[1] != M_INNER:
                    me0.materials.clear(); me0.materials.append(M_WOOD); me0.materials.append(M_INNER)
                cell["obj"].data = me0
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                me = bpy.data.meshes.new_from_object(cell["obj"].evaluated_get(dg))
                cell["obj"].modifiers.clear()
                cell["obj"].data = me
                me.name = "Tuong_%s_OCat%02d" % (self.tag, len(keep))
                cell["cut"] = True
                if len(me.vertices) == 0:
                    bpy.data.objects.remove(cell["obj"])
                    continue
            keep.append(cell)
        for cl, ob in cutters:
            bpy.data.objects.remove(ob)
        self.n_cut = sum(1 for c_ in keep if c_.get("cut"))
        self.cells = keep

class BreakCluster:
    """Cụm vỡ tròn đặt đúng tâm điểm chạm (u, w). r0 = bán kính lõi (= bán kính lỗ nếu cú đó làm thủng)."""
    def __init__(self, wall, tag, u, w, dt, r0, seed):
        G = WALL_GRID["cum_vo"]
        rn = random.Random(seed)
        self.rn, self.tag, self.wall, self.r0 = rn, tag, wall, r0
        T = wall.T
        tl = math.hypot(dt.x, dt.z)
        ux, uz = ((dt.x / tl, dt.z / tl) if tl > 0.05 else (0.0, 0.0))
        self.k = 1 + G["elip_theo_huong"] * tl            # bóng tới chéo: lỗ elip dài theo hướng trượt
        self.cu, self.cw = u + ux * G["lech_theo_huong"] * r0 * min(1.0, tl * 2), w + uz * G["lech_theo_huong"] * r0 * min(1.0, tl * 2)
        self.r1 = r0 * G["vanh_ngoai"][0] + G["vanh_ngoai"][1]
        self.reach = self.r1 * self.k * 1.2 * G["loe_mat_sau"]
        self.noise = rn.random()
        self.d, self.broken = 0.0, False
        M = G["so_diem_vien"]
        ja = [rn.uniform(-0.3, 0.3) for _ in range(M)]
        def ring(rad, lo, hi):
            out = []
            for j in range(M):
                ang = (j + ja[j]) * math.tau / M
                rr = rad * rn.uniform(lo, hi)
                x, z = rr * math.cos(ang), rr * math.sin(ang)
                al = x * ux + z * uz
                out.append((x + ux * al * (self.k - 1), z + uz * al * (self.k - 1)))      # toạ độ quanh tâm cụm
            return out
        B0, B1 = ring(r0, 0.86, 1.14), ring(self.r1, 0.9, 1.16)
        rings = [ring(r0 * 0.5, 0.8, 1.2), B0] if r0 > 3.0 else [B0]                       # lõi to thì chia thêm một vòng trong
        centre = origin = wall.W + Vector((self.cu, 0, self.cw))
        self.centre = centre
        self.pieces = []
        def add(kind, poly, name):
            cx = sum(p[0] for p in poly) / len(poly); cz = sum(p[1] for p in poly) / len(poly)
            rel = [(p[0] - cx, p[1] - cz) for p in poly]
            mv = new_mover("Tuong_%s_%s" % (tag, name), poly_mesh("ManhTuong_%s_%s" % (tag, name), rel, rel, -T / 2, T / 2), centre + Vector((cx, 0, cz)))
            rad = Vector((cx, 0, cz))
            tang = Vector((-cz, 0, cx)).normalized() if rad.length > 1e-4 else Vector((1, 0, 0))
            sgn = 1.0 if tang.cross(-rad).y > 0 else -1.0                                  # chiều xoay để đầu phía tâm lún VÀO tường
            mv.update(kind=kind, c=(self.cu + cx, self.cw + cz), rad=rad, rho=rad.length, tang=tang, sgn=sgn, jit=rn.uniform(0.7, 1.2), cl=self)
            self.pieces.append(mv)
        def spans(choices):
            j, out = 0, []
            while j < M:
                n = min(rn.choice(choices), M - j)
                out.append((j, j + n)); j += n
            return out
        inner = [(0.0, 0.0)]
        for ri, B in enumerate(rings):
            for si, (a, b) in enumerate(spans((2, 2, 3) if ri == len(rings) - 1 else (3, 4))):
                outer_arc = [B[j % M] for j in range(a, b + 1)]
                if ri == 0:
                    add("core", [(0.0, 0.0)] + outer_arc, "Loi%d_%02d" % (ri, si))
                else:
                    add("core", [rings[ri - 1][j % M] for j in range(a, b + 1)] + outer_arc[::-1], "Loi%d_%02d" % (ri, si))
        for si, (a, b) in enumerate(spans((1, 2, 2))):
            add("rim", [B0[j % M] for j in range(a, b + 1)] + [B1[j % M] for j in range(b, a - 1, -1)], "Vanh_%02d" % si)
        for kind in ("core", "rim"):
            grp = [p for p in self.pieces if p["kind"] == kind]
            order = list(range(len(grp)))
            rn.shuffle(order)
            for p, o in zip(grp, order):
                p["rank"] = o
        self.n_rim = sum(1 for p in self.pieces if p["kind"] == "rim")
        # lõi tối phía sau lõi tròn: mảnh nêm rụng ra trước khi thủng thì thấy hốc tròn màu tối (chưa đủ cho bóng qua)
        self.backing = bpy.data.objects.new("Tuong_%s_LoiToi" % tag, poly_mesh("ManhTuong_%s_LoiToi" % tag, [(p[0] * 1.15, p[1] * 1.15) for p in B1],
                                                                         [(p[0] * 1.15, p[1] * 1.15) for p in B1], 0.2, 0.85, M_CRACK, M_CRACK))
        fx_col("TUONG").objects.link(self.backing)
        self.backing_off = None
        # khối cắt: viền B1, loe dần về mặt sau
        loe = G["loe_mat_sau"]
        e = 0.25 * (loe - 1) / T
        cut_f = [((self.cu + p[0] * (1 - e)), (self.cw + p[1] * (1 - e))) for p in B1]
        cut_b = [((self.cu + p[0] * (loe + e)), (self.cw + p[1] * (loe + e))) for p in B1]
        self.cutter_mesh = poly_mesh("_cat_%s" % tag, cut_f, cut_b, -T / 2 - 0.25, T / 2 + 0.25, M_INNER, M_INNER)
        # tia nứt toả ra từ mép cụm: thanh mesh mỏng thuôn nhọn, có gãy khúc và nhánh phụ
        Wd, Ht, _T = WALL["kich_thuoc"]
        verts, faces = [], []
        def strip(p, q, h0, h1):
            dx, dz = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / L, dx / L
            b = len(verts)
            for y in (-0.06, 0.03):
                for (pt, h) in ((p, h0), (q, h1)):
                    verts.append((pt[0] + nx * h, y, pt[1] + nz * h)); verts.append((pt[0] - nx * h, y, pt[1] - nz * h))
            faces.extend([[b, b + 2, b + 3, b + 1], [b + 4, b + 5, b + 7, b + 6], [b, b + 1, b + 5, b + 4], [b + 2, b + 6, b + 7, b + 3], [b, b + 4, b + 6, b + 2], [b + 1, b + 3, b + 7, b + 5]])
        def ray(p, ang, length, h0, depth):
            nseg = rn.randint(3, 4)
            for s in range(nseg):
                ang += rn.uniform(-0.32, 0.32)
                q = (p[0] + math.cos(ang) * length / nseg, p[1] + math.sin(ang) * length / nseg)
                if not (-Wd / 2 + 0.2 < self.cu + q[0] < Wd / 2 - 0.2 and 0.2 < self.cw + q[1] < Ht - 0.2):
                    break
                h1 = h0 * (1 - (s + 1) / nseg) + 0.012
                strip(p, q, h0, h1)
                if depth == 0 and rn.random() < 0.45:
                    ray(q, ang + rn.choice((-1, 1)) * rn.uniform(0.5, 0.9), length * rn.uniform(0.25, 0.45), h1 * 0.8, 1)
                p, h0 = q, h1
        nray = rn.randint(*G["tia_nut_so"])
        for i in range(nray):
            ang = (i + rn.uniform(-0.3, 0.3)) * math.tau / nray
            j = int(round(ang / math.tau * M)) % M
            ray((B1[j][0] * 0.96, B1[j][1] * 0.96), ang, r0 * rn.uniform(*G["tia_nut_dai"]), 0.05 + 0.02 * min(r0, 4.0), 0)
        me = bpy.data.meshes.new("ManhTuong_%s_TiaNut" % tag)
        me.from_pydata(verts, [], faces)
        me.materials.append(M_CRACK)
        self.star = bpy.data.objects.new("Tuong_%s_TiaNut" % tag, me)
        fx_col("VFX_Tuong_A_RungNut").objects.link(self.star)
        self.star_home = wall.W + Vector((self.cu, -T / 2, self.cw))
        self.star_s, self.star_t = 0.0, 0.0

    def set_damage(self, d):
        """đặt hình dáng cụm theo mức hỏng d (0..1): khe nứt rộng dần, lõm hình chén sâu dần, tia nứt dài dần, mảnh rụng ở mức cao"""
        if d <= self.d or self.broken:
            return []
        self.d = d
        G = WALL_GRID["cum_vo"]
        self.star_t = G["tia_nut_ti_le"][0] + G["tia_nut_ti_le"][1] * d
        dent = min(G["lom_chen_toi_da"], 0.6 * self.r0) * max(0.0, d - G["nguong_lom"]) / (1 - G["nguong_lom"])
        tilt = math.atan2(dent, self.r0) * 1.2
        fall = []
        for p in self.pieces:
            if p["kind"] == "core":
                p["t_shr"] = 1 - (G["khe_ho_loi"][0] + G["khe_ho_loi"][1] * d)
                p["t_off"] = Vector((0, dent * (1 - 0.8 * min(p["rho"] / self.r0, 1.0) ** 2) * p["jit"], 0))
                p["t_q"] = Quaternion(p["tang"], tilt * p["sgn"] * p["jit"])
            else:
                p["t_shr"] = 1 - (G["khe_ho_vanh"][0] + G["khe_ho_vanh"][1] * d)
                p["t_off"] = Vector((0, dent * 0.12, 0)) + p["rad"] * (1 - p["t_shr"])
                p["t_q"] = Quaternion(p["tang"], tilt * 0.35 * p["sgn"] * p["jit"])
            lim = 0 if d > G["nguong_rung_1"] else -1
            if d > G["nguong_rung_2"]:
                lim = 1 if p["kind"] == "core" else 2
            if p["rank"] <= lim and p["fly"] is None and p["fly_at"] is None:
                fall.append(p)
        return fall

def wfx_shock_ring(tag, colname, P3, n, radius, f0, dur=8):
    """vòng sóng xung kích nằm trên mặt tường, nở ra từ điểm chạm"""
    obj = wprim("torus", "Tuong_%s_SongXungKich" % tag, M_WRING, colname, minor=0.012)
    q = aim(n)
    wkey(obj, f0 - 1, P3, ZERO, q)
    for t in range(dur + 1):
        u = t / dur
        s = radius * (0.12 + 0.88 * u ** 0.6)
        wkey(obj, f0 + t, P3 + n * 0.15, Vector((s, s, s * (1 - 0.6 * u))), q)
    wkey(obj, f0 + dur + 1, P3, ZERO, q)
def wfx_flash(tag, colname, P3, n, size, f0):
    obj = wprim("sphere", "Tuong_%s_Chop" % tag, M_WFLASH, colname)
    wkey(obj, f0 - 1, P3, ZERO)
    for t, s in enumerate((0.5, 1.0, 0.6)):
        wkey(obj, f0 + t, P3 + n * 0.2, Vector((size * s, size * s * 0.5, size * s)))
    wkey(obj, f0 + 3, P3, ZERO)
def wfx_chips(tag, colname, P3, d, n, T, count, back_frac, speed, f0, f_end, rnd):
    """vụn nhỏ bong ra: phía trước bật ngược theo pháp tuyến, phía sau văng theo hướng bóng; có trọng lực và xoay"""
    a, b = perp(n)
    for i in range(count):
        obj = wprim("box", "Tuong_%s_Vun%02d" % (tag, i), M_WOOD, colname)
        back = i < round(count * back_frac)
        base = d if back else (n + (d - n * d.dot(n)) * 0.4)
        vel = (base + (a * rnd.uniform(-1, 1) + b * rnd.uniform(-0.4, 1)) * 0.6).normalized() * speed * rnd.uniform(0.3, 1.0)
        pos = P3 + ((-n) * (T + 0.1) if back else n * 0.1) + (a * rnd.uniform(-1, 1) + b * rnd.uniform(-1, 1)) * 0.6
        size = Vector((rnd.uniform(0.06, 0.2), rnd.uniform(0.04, 0.1), rnd.uniform(0.06, 0.24)))
        axis = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        rate, ang = rnd.uniform(5, 14), 0.0
        wkey(obj, f0 - 1, pos, ZERO)
        for f in range(f0, f_end + 1):
            wkey(obj, f, pos, size, Quaternion(axis, ang))
            vel.z -= WALL["trong_luc"] / FPS
            pos = pos + vel / FPS
            ang += rate / FPS
            if pos.z < 0.12:
                pos.z = 0.12
                vel = Vector((vel.x * 0.5, vel.y * 0.5, -vel.z * 0.25 if vel.z < -3 else 0.0))
                rate *= 0.4
        wkey(obj, f_end + 1, pos, ZERO)
def wfx_dust(tag, colname, origin, axis, count, reach, size, life, f0, rnd, spread=0.55, rise=0.8):
    """bụi/khói thể tích: phụt nhanh theo trục rồi chậm lại, nở dần, trong dần rồi tan"""
    a, b = perp(axis)
    for i in range(count):
        obj = wprim("sphere", "Tuong_%s_Bui%02d" % (tag, i), M_DUST, colname)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        dirn = (axis.normalized() + (a * rnd.uniform(-1, 1) + b * rnd.uniform(-1, 1)) * spread).normalized()
        rc, sz, lf, dl = reach * rnd.uniform(0.35, 1.0), size * rnd.uniform(0.7, 1.25), int(life * rnd.uniform(0.75, 1.1)), rnd.randint(0, 2)
        wkey(obj, f0 + dl - 1, origin, ZERO, alpha=0.0)
        for t in range(lf):
            u = t / lf
            grow = sz * (0.35 + 0.65 * (1 - (1 - u) ** 2))
            pos = origin + dirn * (rc * (1 - (1 - u) ** 3)) + UP * (rise * u)
            pos.z = max(pos.z, grow * 0.5)
            wkey(obj, f0 + dl + t, pos, Vector((grow, grow, grow * 0.9)), alpha=(1 - u) ** 1.2)
        wkey(obj, f0 + dl + lf, origin, ZERO, alpha=0.0)

def wall_ball_path(lv, r_eff, P3, d, v, f_from, hit, f_end):
    """đường đi của bóng quanh cú chạm: tới thẳng, nén khi chạm (hit-stop), rồi DỘI LẠI (A, B) hoặc XUYÊN QUA chậm hơn (C, D)"""
    c = WALL["muc"][lv]
    n = WALL_N
    release = hit + c["hit_stop"]
    path = {}
    c0 = P3 + n * R
    for f in range(f_from, hit):
        path[f] = (c0 - d * v * (hit - f) / FPS, Vector((1, 1, 1)))
    for f in range(hit, release):
        sq = c["bong_nen"] if (f > hit or c["hit_stop"] == 1) else (1 + c["bong_nen"]) / 2
        path[f] = (P3 + n * R * sq, Vector((1 + (1 - sq) * 0.5, sq, 1 + (1 - sq) * 0.5)))
    if lv in ("A", "B"):
        vn = d.dot(n) * v
        vel = (d * v - n * vn) * c["giu_ngang"] - n * vn * c["nay_lai"]
    else:
        vel = d * v * wall_ball_keep(r_eff)
    pos = P3 + n * R
    for f in range(release, f_end + 1):
        path[f] = (pos.copy(), Vector((1, 1, 1)))
        vel.z -= WALL["trong_luc"] / FPS
        pos = pos + vel / FPS
        if pos.z < R:
            pos.z = R
            vel.z = -vel.z * BALL_BOUNCE if vel.z < -3 else 0.0
            vel.x *= BALL_KEEP; vel.y *= BALL_KEEP
        if pos.z <= R + 1e-3 and vel.z == 0.0:
            hs = math.hypot(vel.x, vel.y)
            k = max(0.0, hs - BALL_ROLL / FPS) / hs if hs > 1e-6 else 0.0
            vel.x *= k; vel.y *= k
    return path, release, vel.length

wall_log = []
def wall_ball_object(tag, path, f_from, f_end):
    src_ball = bpy.data.objects["Ball"]
    rad = max(vv.co.length for vv in src_ball.data.vertices) or 1.0
    obj = bpy.data.objects.new("Tuong_%s_Bong" % tag, src_ball.data)
    fx_col("TUONG").objects.link(obj)
    wkey(obj, f_from - 1, path[f_from][0], ZERO)
    for f in range(f_from, f_end + 1):
        wkey(obj, f, path[f][0], path[f][1] * (R / rad))
    wkey(obj, f_end + 1, path[f_end][0], ZERO)
    # hiệu ứng lúc bay dùng lại ĐÚNG thư viện bay (theo tốc độ tức thời k), không viết riêng cho tường
    s = object.__new__(Source)
    s.name, s.level, s.start, s.end, s.impact, s.release, s.kieu = "Tuong_" + tag, "thuong", f_from, f_end, f_from, f_from, "vong_cung"
    s.ball = {o: path[max(f_from, min(f_end, o))][0].copy() for o in range(f_from - 20, f_end + 3)}
    s.foot = dict(s.ball)
    lib = KickVFX(s)
    for flag, fn in (("bay_xe_gio", "speed_lines"), ("bay_vet_duoi", "ball_trail"), ("bay_non_gio", "wind_cone")):
        if VFX_ON[flag]:
            try:
                getattr(lib, fn)()
            except Exception as ex:
                wall_log.append("%s %s: %r" % (tag, fn, ex))
    return obj

def build_grid_take(tag, start, length, events, origin, seed):
    """Một lượt va tường. events: [{"at": khung từ đầu lượt, "u","w": điểm trúng BẤT KỲ trên mặt tường, "dir": hướng bóng,
    "speed": stud/s, "E": năng lượng / máu tường ban đầu, "bong": có hiện quả bóng không}]"""
    end = start + length - 1
    rnd = random.Random(seed)
    Wd, Ht, T = WALL["kich_thuoc"]
    n = WALL_N
    G = WALL_GRID["cum_vo"]
    # ---- 1. diễn biến máu -> bậc -> mức phản ứng của từng cú (thanh máu CHUNG cho cả tường)
    hp, info, stage, spots = 1.0, [], 0, {}
    for i, ev in enumerate(events):
        d = ev["dir"].normalized()
        dt = d - n * d.dot(n)
        ev["d"], ev["dt"] = d, dt
        crack = 1 - hp
        r = ev["E"] / max(hp, 1e-6)
        lv, r_eff = wall_level(r, crack)
        c = WALL["muc"][lv]
        ev.update(lv=lv, r=r, r_eff=r_eff, c=c, hit=start + ev["at"], bong=ev.get("bong", True))
        ev["release"] = ev["hit"] + (c["hit_stop"] if ev["bong"] else 0)
        ev["P3"] = origin + Vector((ev["u"], -T / 2, ev["w"]))
        if lv in ("A", "B"):
            hp = max(0.0, hp - ev["E"])
            ev["hole"] = 0.0
            stage = min(20, int((1 - hp) / WALL_GRID["mau_moi_bac"] + 1e-6))
        else:
            ev["hole"] = wall_hole_radius(r_eff)
            hp = 0.0
        ev["dstage"] = stage                               # cú làm thủng: hình hư hại ở các điểm cũ giữ ở bậc hiện có
        if ev["hole"]:
            stage = 20
        key = (ev["u"], ev["w"])
        sp = spots.setdefault(key, dict(u=ev["u"], w=ev["w"], dt=dt, r0=G["ban_kinh_loi_toi_thieu"], first=i))
        if ev["hole"]:
            sp["r0"], sp["dt"] = max(sp["r0"], ev["hole"]), dt
        ev["spot"] = key
        info.append({"cu": i + 1, "diem_trung_u_w": [ev["u"], ev["w"]], "muc": lv, "r": round(r, 2), "r_hieu_dung": round(r_eff, 2),
                     "muc_nut_truoc": round(crack, 2), "mau_sau": round(hp, 2), "bac_sau": stage, "khung_cham": ev["hit"], "khung_roi": ev["release"],
                     "toc_do_toi": ev["speed"], "huong": [round(x, 2) for x in d],
                     "toc_do_bong_sau": round(ev["speed"] * (wall_ball_keep(r_eff) if lv in ("C", "D") else math.hypot(c["nay_lai"], c["giu_ngang"] * dt.length)), 1),
                     "ban_kinh_lo": round(ev["hole"], 2), "toc_do_manh": round(wall_piece_speed(r_eff), 1) if ev["hole"] else 0})
    # ---- 2. dựng tường lưới ô + một cụm vỡ tròn tại mỗi điểm trúng, rồi cắt ô lưới khớp quanh các cụm
    wall = GridWall(tag, origin)
    for si, (key, sp) in enumerate(spots.items()):
        sp["cl"] = BreakCluster(wall, "%s_Diem%d" % (tag, si + 1), sp["u"], sp["w"], sp["dt"], sp["r0"], seed * 131 + si)
    clusters = [sp["cl"] for sp in spots.values()]
    wall.cut(clusters)
    movers = list(wall.cells)
    for cl in clusters:
        movers += cl.pieces
    # ---- 3. hiệu ứng quanh từng cú (mỗi hàm chỉ nhận điểm chạm / hướng / r)
    for i, ev in enumerate(events):
        lv, c, P3, d, dt = ev["lv"], ev["c"], ev["P3"], ev["d"], ev["dt"]
        btag = tag if len(events) == 1 else "%s_Cu%02d" % (tag, i + 1)
        col = WALL_COL[lv]
        if ev["bong"]:
            path, _rel, _v = wall_ball_path(lv, ev["r_eff"], P3, d, ev["speed"], max(start, ev["hit"] - 16), ev["hit"], end)
            wall_ball_object(btag, path, max(start, ev["hit"] - 16), end)
            if VFX_ON["tuong_song_xung_kich"] and c["song"] > 0:
                wfx_shock_ring(btag, col, P3, n, c["song"], ev["hit"], 8 if lv == "C" else 12)
            if VFX_ON["tuong_chop"] and c["chop"] > 0:
                wfx_flash(btag, col, P3, n, c["chop"], ev["hit"])
        k = 1.0 if ev["bong"] else 0.35                    # bước "tua bậc" không có bóng: chỉ vài vụn và chút bụi
        if VFX_ON["tuong_vun"]:
            wfx_chips(btag, col, P3, d, n, T, max(2, round(c["vun"] * k)), 0.5 if ev["hole"] else 0.0, 10 + 8 * min(ev["r_eff"], 4), ev["release"], min(end, ev["release"] + 45), rnd)
        if VFX_ON["tuong_bui_khoi"]:
            wfx_dust(btag + "_Truoc", "VFX_BuiKhoi_Tuong", P3 + n * 0.3, n + dt * 0.6, max(2, round(c["bui_truoc"] * k)), c["bui_xa"] * 0.7, c["bui_co"], c["bui_tan"], ev["hit"] + 1, rnd)
            if ev["hole"] and lv != "D":
                wfx_dust(btag + "_Sau", "VFX_BuiKhoi_Tuong", P3 - n * (T + 0.3), d, max(c["bui_sau"], 10), c["bui_xa"], c["bui_co"] * 1.15, c["bui_tan"], ev["release"], rnd)
            if lv == "D":                                  # bụi mức D: phụt ra XA phía sau và sát đất, tan nhanh, không che lỗ
                wfx_dust(btag + "_Sau", "VFX_BuiKhoi_Tuong", P3 - n * (T + 3.0), d, 12, 14.0, c["bui_co"] * 0.9, 30, ev["release"], rnd, spread=0.5, rise=0.5)
                wfx_dust(btag + "_Cot", "VFX_BuiKhoi_Tuong", origin + Vector((ev["u"], T + 7.0, 1.5)), UP * 0.5 + d, 8, 9.0, c["bui_co"] * 1.5, 42, ev["release"] + 2, rnd, spread=0.8, rise=1.5)
    # ---- 4. phản ứng theo khung
    def drop(p, f, vel):
        if p["fly"] is None and p["fly_at"] is None:
            p["fly_at"], p["drop_vel"] = f, vel
    flown = 0
    for mv in movers:
        wkey(mv["obj"], start - 1, mv["rest"], ZERO, Quaternion())
    for cl in clusters:
        wkey(cl.backing, start - 1, cl.centre, ZERO)
        wkey(cl.star, start - 1, cl.star_home, ZERO)
    active = []                                            # các cụm đã bị trúng ít nhất một lần
    for f in range(start, end + 1):
        for ev in events:
            cl = spots[ev["spot"]]["cl"]
            if f == ev["hit"]:
                if cl not in active:
                    active.append(cl)
                s = ev["dstage"] / 20.0
                for a in active:                           # mọi điểm đã trúng cùng hỏng thêm theo BẬC chung của tường
                    dd = max(0.0, min(1.0, s ** 0.9 * (0.85 + 0.3 * a.noise)))
                    if a is cl:
                        dd = max(dd, {"A": 0.14, "B": 0.6, "C": 0.6, "D": 0.6}[ev["lv"]] if ev["bong"] else 0.0)   # cú có bóng: lõm hình chén ngay
                    for p in a.set_damage(dd):             # bậc cao: mảnh rụng ra phía trước, lộ hốc tròn màu tối
                        drop(p, f + 1 + rnd.randint(0, 3), Vector((rnd.uniform(-1, 1), -rnd.uniform(0.8, 2.2), 0.6)))
            if f == ev["release"] and ev["hole"]:
                hole, sp_v = ev["hole"], wall_piece_speed(ev["r_eff"])
                cl.broken = True
                cl.backing_off = f
                cl.star_t = 1.0
                for p in cl.pieces:
                    if p["fly"]:
                        continue
                    out = p["rad"].normalized() if p["rho"] > 1e-3 else ZERO.copy()
                    if p["kind"] == "core":                # lõi tròn văng ra sau theo hướng bóng, toả hình nón
                        vel = (ev["d"] + out * 0.38 * min(p["rho"] / max(hole, 0.1), 1.2)).normalized() * sp_v * rnd.uniform(0.55, 1.1)
                        p["fly"] = dict(pos=p["rest"] + p["off"], vel=vel, axis=Vector((rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(-1, 1))).normalized(),
                                        rate=rnd.uniform(4, 10), ang=0.0)
                        p["fly_at"] = None
                        flown += 1
                    elif p["rank"] < cl.n_rim * G["vanh_bay_ti_le"]:     # một phần vành bong ra sau, chậm hơn
                        p["fly"] = dict(pos=p["rest"] + p["off"], vel=(ev["d"] * 0.4 + out * 0.25).normalized() * sp_v * rnd.uniform(0.2, 0.45),
                                        axis=p["tang"].copy(), rate=rnd.uniform(3, 7) * p["sgn"], ang=0.0)
                        p["fly_at"] = None
                        flown += 1
                    else:                                  # phần vành còn lại bung về phía sau: mép lỗ lởm chởm, lỗ ra toác rộng
                        phi = math.radians(rnd.uniform(*G["vanh_venh_khi_thung_do"]))
                        p["t_q"] = Quaternion(p["tang"], phi * p["sgn"])
                        p["t_off"] = Vector((0, (cl.r1 - cl.r0) * 0.5 * math.sin(phi), 0))
                        p["t_shr"] = 1.0
                for a in active:                           # các điểm đã nứt nặng ở gần sụp theo
                    if a is not cl and a.d > 0.6 and (a.centre - cl.centre).length < hole + 8.0:
                        t0 = f + rnd.randint(2, 9)
                        a.broken, a.backing_off = True, t0
                        for p in a.pieces:
                            drop(p, t0 + rnd.randint(0, 4), ev["d"] * rnd.uniform(1, 4) + Vector((rnd.uniform(-1, 1), 0, 0)))
                if ev["lv"] == "D":                        # cả mảng tường phía trên lỗ sụp xuống
                    for mv in wall.cells:
                        if abs(mv["c"][0] - cl.cu) < 7.0 and mv["c"][1] > cl.cw + 1.0:
                            drop(mv, f + 5 + rnd.randint(0, 9), Vector((rnd.uniform(-1.5, 1.5), rnd.uniform(1, 5), 0)))
        for mv in movers:
            if mv["fly_at"] == f and not mv["fly"]:
                mv["fly"] = dict(pos=mv["rest"] + mv["off"], vel=mv["drop_vel"].copy(), axis=Vector((1, 0, rnd.uniform(-0.4, 0.4))).normalized(),
                                 rate=rnd.uniform(0.8, 3.0), ang=0.0)
                mv["fly_at"] = None
                flown += 1
            fl = mv["fly"]
            if fl:
                wkey(mv["obj"], f, fl["pos"], Vector((mv["shr"], 1, mv["shr"])), Quaternion(fl["axis"], fl["ang"]) @ mv["q"])
                fl["vel"].z -= WALL["trong_luc"] / FPS
                fl["pos"] = fl["pos"] + fl["vel"] / FPS
                fl["ang"] += fl["rate"] / FPS
                if fl["pos"].z < 0.5:
                    fl["pos"].z = 0.5
                    fl["vel"] = Vector((fl["vel"].x * 0.6, fl["vel"].y * 0.6, -fl["vel"].z * 0.28 if fl["vel"].z < -4 else 0.0))
                    fl["rate"] *= 0.45
            else:
                shake = 0.0
                for ev in events:
                    th = f - ev["hit"]
                    if 0 <= th < 6:
                        near = max(0.0, 1 - math.hypot(mv["c"][0] - ev["u"], mv["c"][1] - ev["w"]) / 12.0)
                        shake += ev["c"]["rung_tuong"] * (1.0 if ev["bong"] else 0.5) * near * math.sin(th * 2.4 + 1.2) * (1 - th / 5.0)
                mv["off"] = mv["off"].lerp(mv["t_off"], 0.5)
                mv["q"] = mv["q"].slerp(mv["t_q"], 0.5)
                mv["shr"] += (mv["t_shr"] - mv["shr"]) * 0.5
                wkey(mv["obj"], f, mv["rest"] + mv["off"] + Vector((0, shake, 0)), Vector((mv["shr"], 1, mv["shr"])), mv["q"])
        for cl in clusters:
            on = cl in active and (cl.backing_off is None or f < cl.backing_off)
            wkey(cl.backing, f, cl.centre, Vector((1, 1, 1)) if on else ZERO)
            cl.star_s += (cl.star_t - cl.star_s) * 0.45
            wkey(cl.star, f, cl.star_home, Vector((cl.star_s, 1, cl.star_s)) if cl.star_s > 0.01 else ZERO)
    for mv in movers:
        wkey(mv["obj"], end + 1, mv["rest"], ZERO)
    for cl in clusters:
        wkey(cl.backing, end + 1, cl.centre, ZERO)
        wkey(cl.star, end + 1, cl.star_home, ZERO)
    return dict(tag=tag, start=start, end=end, events=events, info=info, flown=flown,
                pieces={"o_luoi": len(wall.cells), "o_bi_cat_quanh_cum": wall.n_cut, "so_cum_vo": len(clusters),
                        "manh_moi_cum": [len(cl.pieces) for cl in clusters], "tong_object": len(movers) + 2 * len(clusters)})

WALL_ORIGIN = Vector((55.0, 110.0, 0.0))                  # đặt xa chỗ sút để hai phần không lẫn vào nhau
_SPOTS = [(-12.0, 14.0), (1.0, 9.0), (11.0, 4.0), (-6.0, 4.5), (13.0, 15.0)]    # 5 chỗ trúng rải khắp tường cho lượt tua 20 bậc
WALL_TAKES = [
    ("TUONG_20_BAC", 8 + 7 * 20 + 40, [dict(at=8 + 7 * k, u=_SPOTS[k % 5][0], w=_SPOTS[k % 5][1], dir=Vector((0, 1, 0)), speed=60.0, E=0.05, bong=False)
                                       for k in range(20)]),
    ("TUONG_TRUNG_BAT_KY", 190, [dict(at=16, u=-11.0, w=14.0, dir=Vector((0.0, 1, 0.05)), speed=55.0, E=0.35),
                                 dict(at=72, u=9.0, w=4.5, dir=Vector((0.42, 1, -0.05)), speed=60.0, E=0.40),      # cú chéo, làm lõm
                                 dict(at=128, u=-2.0, w=9.0, dir=Vector((0.35, 1, 0.0)), speed=60.0, E=0.40)]),    # cú ba (hơi chéo) làm thủng đúng chỗ nó trúng
    ("TUONG_D_PHA_TUNG", 105, [dict(at=16, u=8.0, w=12.0, dir=Vector((-0.12, 1, 0.03)), speed=125.0, E=3.5)]),     # điểm trúng lệch tâm
]
KICK_END = END
wall_results = []
if VFX_ON["tuong"]:
    _f = KICK_END + 12
    END = _f + sum(t[1] + 6 for t in WALL_TAKES)          # các hàm ẩn-ngoài-lượt cần biết khung cuối mới
    cam_wall = camera("Cam_Tuong_Truoc", WALL_ORIGIN + Vector((9.0, -33.0, 8.5)), WALL_ORIGIN + Vector((0, 0, 9.0)), 27)
    cam_wall_back = camera("Cam_Tuong_Sau", WALL_ORIGIN + Vector((16.0, 26.0, 10.0)), WALL_ORIGIN + Vector((0.0, 1.0, 9.0)), 26)
    for i, (tag, length, events) in enumerate(WALL_TAKES):
        res = build_grid_take(tag.replace("TUONG_", ""), _f, length, events, WALL_ORIGIN, 100 + i)
        res["marker"] = tag
        wall_results.append(res)
        marker(tag, _f, cam_wall)
        for j, ev in enumerate(res["events"]):
            if not ev["bong"]:
                if (j + 1) % 5 == 0:
                    marker("BAC_%02d" % (j + 1), ev["hit"])
            else:
                marker("CHAM_" + tag + ("" if len(events) == 1 else "_%d" % (j + 1)), ev["hit"])
            if ev["hole"]:
                marker("SAU_" + tag, ev["release"] + 14, cam_wall_back)
        _f += length + 6
    END = _f - 6
    wall_home = cam_wall.location.copy()
    for o in range(KICK_END + 1, END + 1):
        amp, dim = 0.0, 1.0
        for res in wall_results:
            if res["start"] <= o <= res["end"]:
                for ev in res["events"]:
                    if o >= ev["hit"]:
                        amp += ev["c"]["rung_camera"] * (1.0 if ev["bong"] else 0.3) * max(0.0, 1 - (o - ev["hit"]) / 7.0)
                    if ev["bong"] and ev["hit"] <= o < ev["release"]:
                        dim = ev["c"]["nen_toi"]
        cam_wall.location = wall_home + Vector((math.sin(o * 37.0), 0, math.cos(o * 29.0))) * amp
        cam_wall.keyframe_insert("location", frame=o)
        if world_node:
            world_node.inputs[1].default_value = BG * dim
            world_node.inputs[1].keyframe_insert("default_value", frame=o)
    sc.frame_end = END

# ---- sắp xếp Outliner: mỗi hiệu ứng một Collection; không parent chéo giữa các collection hiệu ứng
for o in list(sc.objects):
    if o.type == 'CAMERA' or (o.name.startswith("Cam_") and o.name.endswith("_Target")):
        put(o, "CAMERA")
    elif not any(c.name in FX_COLS or c == ctrl for c in o.users_collection):
        put(o, "NHAN_VAT")
if sc.collection.children.get(ctrl.name):
    sc.collection.children.unlink(ctrl)
    fx_col("NHAN_VAT").children.link(ctrl)
for c in list(bpy.data.collections):
    if c.name not in FX_COLS and c != ctrl and len(c.all_objects) == 0:
        bpy.data.collections.remove(c)
cross_parent = [o.name for o in sc.objects if o.parent and o.users_collection and o.parent.users_collection
                and o.users_collection[0].name.startswith("VFX_") and o.parent.users_collection[0] != o.users_collection[0]]
COLLECTION_TABLE = [
    {"collection": "NHAN_VAT", "ham": "Phần A (animation) + Controls_v4", "module_roblox": "KickAnim (animation có sẵn)", "asset": "không xuất; rig R15 và bóng đã có trong game"},
    {"collection": "VFX_TuLuc_Chan", "ham": "charge_wind, charge_ring, foot_streaks", "module_roblox": "KickVFX", "asset": "nón 3 cạnh, vòng xuyến mỏng (hoặc Part Wedge/Cylinder + Trail)"},
    {"collection": "VFX_Cham_Thuong", "ham": "impact_flash, shock_rings", "module_roblox": "KickVFX", "asset": "cầu, vòng xuyến"},
    {"collection": "VFX_Cham_Perfect", "ham": "impact_flash, shock_rings, swirl_rings, debris", "module_roblox": "KickVFX", "asset": "cầu, nón 4 cạnh, vòng xuyến, mảnh đất nhỏ"},
    {"collection": "VFX_Khoi_Perfect", "ham": "muzzle_smoke", "module_roblox": "KickVFX", "asset": "không cần mesh: ParticleEmitter khói (nón phụt + vành)"},
    {"collection": "VFX_Bay", "ham": "speed_lines, ball_trail, wind_cone, flight_rings", "module_roblox": "BallFlightVFX", "asset": "nón dài, hộp dẹt (hoặc Trail/Beam), vòng xuyến"},
    {"collection": "TUONG", "ham": "WallModel, build_wall_take, wall_ball_path", "module_roblox": "WallVFX (phần mảnh vỡ) + Lane (tường)", "asset": "40 mesh mảnh tường (1 tâm + 6 + 9 + 12 + 12 mảng ngoài)"},
    {"collection": "VFX_Tuong_A_RungNut", "ham": "wfx_cracks, wfx_chips", "module_roblox": "WallVFX", "asset": "mesh vết nứt vòng 0-1 (hoặc Decal), vụn hộp nhỏ"},
    {"collection": "VFX_Tuong_B_Lom", "ham": "wfx_cracks, wfx_chips", "module_roblox": "WallVFX", "asset": "mesh vết nứt vòng 0-2, vụn hộp nhỏ"},
    {"collection": "VFX_Tuong_C_Thung", "ham": "wfx_cracks, wfx_shock_ring, wfx_flash, wfx_chips", "module_roblox": "WallVFX", "asset": "mesh vết nứt vòng 0-3, vòng xuyến, cầu chớp"},
    {"collection": "VFX_Tuong_D_PhaTung", "ham": "wfx_cracks, wfx_shock_ring, wfx_flash, wfx_chips", "module_roblox": "WallVFX", "asset": "mesh vết nứt vòng 0-4, vòng xuyến, cầu chớp"},
    {"collection": "VFX_BuiKhoi_Tuong", "ham": "wfx_dust", "module_roblox": "WallVFX", "asset": "không cần mesh: ParticleEmitter bụi (trước, sau, cột bụi)"},
    {"collection": "CAMERA", "ham": "camera, marker", "module_roblox": "không chuyển (rung camera làm trong client)", "asset": "không"},
]
for _row in COLLECTION_TABLE:
    if _row["collection"] == "TUONG":
        _row.update(ham="GridWall (+cut), BreakCluster, build_grid_take, wall_ball_path",
                    asset="Part ô nguyên 3,33 x 3,33 x 2 + bộ mesh 'cụm vỡ tròn' (lõi nêm, vành, tấm che có lỗ răng cưa, lõi tối tròn)")
    if _row["collection"] == "VFX_Tuong_A_RungNut":
        _row.update(ham="BreakCluster (tia nứt), wfx_chips", asset="mesh tia nứt toả tia (1-3 biến thể, scale theo mức hỏng) hoặc Decal tự vẽ; vụn hộp nhỏ")
    elif _row["collection"].startswith("VFX_Tuong_"):
        _row.update(ham="wfx_shock_ring, wfx_flash, wfx_chips", asset="vòng xuyến, cầu chớp, vụn hộp nhỏ")
WALL_GRID_REPORT = {
    "wall_grid": WALL_GRID,
    "wall_grid_cong_thuc": {
        "mau": "MOT thanh mau chung cho ca tuong; hinh hu hai cuc bo: moi diem trung co mot cum vo tron dat dung tam diem cham",
        "bac": "bac = floor((1 - mau%) / 5%), 0..20",
        "nut_de_vo": "r_hieu_dung = r * (1 + 0.25 * muc_nut), muc_nut = 1 - mau%",
        "muc_hong_cua_cum": "s = bac/20; d = clamp(s^0.9 * (0.85 + 0.3*ngau_nhien_cua_cum), 0, 1); cu co bong muc B tro len: d >= 0.6 ngay (lom hinh chen)",
        "hinh_theo_d": "tia nut dai = 30% + 70%*d; khe giua cac manh nem = 3% + 10%*d; d > 0.25: lom hinh chen sau dan toi 0.75 stud (tam sau nhat); d > 0.75: rung 1 manh loi + 1 manh vanh (hoc tron mau toi); d > 0.90: rung them",
        "thung": "khi r_hieu_dung >= 1: loi tron (ban kinh = ban kinh lo theo cong thuc, toi thieu 1.25) vang ra sau theo huong bong; 35% manh vanh bong theo, phan con lai venh 22-45 do ve phia sau; lo o mat sau rong hon mat truoc 1.35 lan; bong toi cheo: lo elip (dai them 0.9 x do cheo) va lech 0.6 x ban kinh theo huong truot; cum da nut nang (d > 0.6) trong vung lo + 8 stud sup theo; muc D them ca mang phia tren sup",
    },
    "roblox_uoc_luong": {
        "bo_mesh_cum_vo_tron": "1 bo chuan ban kinh 1: 10 manh nem loi + 14 manh vanh + 1 tam che vuong co lo rang cua (loe ve mat sau) + 1 dia loi toi + 1-3 mesh tia nut = khoang 27-29 mesh upload MOT lan. Dat tai diem cham, scale theo ban kinh lo, xoay ngau nhien quanh phap tuyen, keo dai theo huong bong khi cu cheo.",
        "cat_o_luoi": "Trong Blender cac o luoi quanh cum duoc cat boolean. Vao Roblox co 2 cach: (a) an cac o luoi nam duoi tam che roi dat tam che (tam che phai phu tron cac o do, nen kich thuoc tam che lam tron len theo boi so nua o); (b) dung GeometryService:SubtractAsync cat cac Part o luoi bang khoi tru rang cua ngay luc thung (can thu hieu nang tren may yeu).",
        "so_instance": "tuong nguyen: 75 Part. Moi diem trung them 1 cum: ~24 manh + tam che + loi toi + tia nut ~ 27 instance; thung xong co the xoa loi va gop vanh.",
        "lam_nhe": "tat ca Anchored, tat CanCollide/CanQuery/CanTouch va CastShadow cho manh; client cua tung nguoi tu ve tuong cua minh, server chi gui: mau, danh sach diem trung (u, w, huong), seed; manh vang lay tu pool, xoa sau 2-3 giay; gioi han so cum con hien (vi du 6 cum gan nhat), cum cu doi thanh Decal vet nut.",
    },
}
WALL_SUMMARY = {"khung": {r["marker"]: [r["start"], r["end"]] for r in wall_results}, "cu": {r["marker"]: r["info"] for r in wall_results},
                "manh_moi_tuong": wall_results[0]["pieces"] if wall_results else 0, "manh_vang": {r["marker"]: r["flown"] for r in wall_results},
                "loi": wall_log, "parent_cheo": cross_parent,
                "so_object": {n: len(bpy.data.collections[n].all_objects) for n in FX_COLS if bpy.data.collections.get(n)}}
WALL_REPORT = {"wall": WALL_SUMMARY, "wall_params": WALL, "collections": COLLECTION_TABLE, "vfx_on": VFX_ON,
               "wall_cong_thuc": {"muc": "r_hd = r*(1+0.25*muc_nut); A: r_hd<0.5, B: <1, C: <2, D: >=2",
                                  "ban_kinh_lo": "R_bong*(1.2+0.9*r) khi r<2; R_bong*(0.5+1.6*min(r,4)) khi r>=2",
                                  "toc_do_manh": "min(18+14*r, 75) stud/s", "toc_do_bong_sau_khi_xuyen": "v*sqrt(1-1/r)",
                                  "khoi_roblox": "ParticleEmitter: Size tăng dần (NumberSequence 0.35->1), Transparency 0.2->1, Drag 3-5, Speed theo bui_xa, Lifetime = bui_tan/30 giây, SpreadAngle ~30 độ, hướng theo vận tốc bóng"}}
sc.frame_set(KICK_END + 12 if wall_results else 1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
k_table = [{"toc_do": v, "k": round(speed_k(v), 2), "so_duong_xe_gio": round(FLIGHT["xe_gio_so_duong_toi_da"] * speed_k(v)),
            "so_dot_vet_duoi": round(FLIGHT["duoi_so_dot_toi_da"] * speed_k(v)), "non_gio": speed_k(v) > FLIGHT["non_gio_nguong_k"],
            "vong_khi_dinh_ky": speed_k(v) > FLIGHT["vong_khi_nguong_k"], "bong_gian": round(1 + FLIGHT["bong_gian_toi_da"] * speed_k(v), 2)}
           for v in (10, 20, 35, 50, 70, 90, 110, 125)]
report = {"fps": 30, "frames": END, "takes": measures, "fit_iterations": fit_log, "params": PARAMS, "flight": FLIGHT, "k_table": k_table,
          "ball_shot": {k: {kk: (list(vv) if isinstance(vv, Vector) else vv) for kk, vv in d.items()} for k, d in BALL_SHOT.items()}}
report.update(WALL_REPORT)
report.update(WALL_GRID_REPORT)
json.dump(report, open(OUT_REPORT, "w"), indent=1, ensure_ascii=False)
print("V4_REPORT " + json.dumps({"frames": END, "takes": measures, "fit": fit_log, "k_table": k_table, "wall": WALL_SUMMARY}))
