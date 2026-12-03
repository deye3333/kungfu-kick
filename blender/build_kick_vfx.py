# Dựng thử hiệu ứng cú sút (tụ lực -> chạm -> nhả lực) trên nền cú sút mocap có sẵn.
# Chạy:  blender.exe -b --factory-startup -P build_kick_vfx.py
# Đọc kick_mocap.blend (không ghi đè), lưu kick_vfx_v1.blend, render kick_vfx_v1.mp4 + ảnh contact sheet.
# Mọi hiệu ứng là KHỐI 3D (mesh + vật liệu phát sáng đơn giản), không có ảnh 2D phẳng,
# để sau chuyển sang Roblox bằng mesh / neon / particle được. Hiệu ứng tự thiết kế, bảng màu của game.
import bpy, math, random, json
from mathutils import Vector, Quaternion

SRC = r"F:\KungfuKick\blender\kick_mocap.blend"
OUT_BLEND = r"F:\KungfuKick\blender\kick_vfx_v1.blend"
OUT_MP4 = r"F:\KungfuKick\blender\kick_vfx_v1.mp4"
OUT_SHEET = r"F:\KungfuKick\blender\kick_vfx_v1_contact.png"
OUT_REPORT = r"F:\KungfuKick\blender\kick_vfx_v1_report.json"

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
arm = bpy.data.objects["R15"]
ball = bpy.data.objects["Ball"]
SRC_END = sc.frame_end          # 103
SRC_STRIKE = 40                 # khung mocap lúc chân chạm bóng (1,3 s ở 30 fps)
R = 0.75                        # bán kính bóng (stud)

# ---------------------------------------------------------------- lấy mẫu mocap gốc (chưa đụng gì)
src_ball, src_foot = {}, {}
foot_bone = arm.pose.bones["RightFoot"]
for f in range(1, SRC_END + 1):
    sc.frame_set(f)
    src_ball[f] = ball.matrix_world.translation.copy()
    src_foot[f] = (arm.matrix_world @ foot_bone.tail).copy()
BALL_REST = src_ball[SRC_STRIKE].copy()
KICK_DIR = Vector((0, 1, 0))
CONTACT = BALL_REST - KICK_DIR * R

def lerp_table(table, x):
    """nội suy tuyến tính trên bảng {khung: Vector} theo khung lẻ x"""
    x = max(1.0, min(float(SRC_END), x))
    a = int(math.floor(x)); b = min(a + 1, SRC_END); t = x - a
    return table[a].lerp(table[b], t)

# ---------------------------------------------------------------- dòng thời gian
# m = "thời gian chính" (khung, 30 fps). S(m) = khung mocap tương ứng (time-remap, mocap gốc không bị sửa):
#   1..34   chạy đà đúng nhịp gốc
#   34..40  vung chân tối đa được kéo dài thêm 2 khung (cảm giác dồn lực)
#   42      CHẠM (A)
#   42..47  hit-stop 5 khung (mocap gần như đứng yên)
#   47..    nhả lực (REL), chạy tiếp đúng nhịp gốc
A, REL = 42, 47
REMAP = [(1, 1), (34, 34), (40, 38), (A, SRC_STRIKE), (REL, SRC_STRIKE + 0.4), (REL + (SRC_END - SRC_STRIKE - 0.4), SRC_END)]
MAIN_END = int(math.ceil(REMAP[-1][0]))           # 110: dài hơn bản gốc 7 khung = 0,23 s
CHARGE0 = A - 10                                  # tụ lực bắt đầu 0,33 s trước khi chạm
# cuối clip: chiếu lại quanh lúc chạm ở tốc độ 0,5x
REPLAY_FROM, REPLAY_TO = 30, 62
REPLAY_START = MAIN_END + 6
OUT_END = REPLAY_START + 2 * (REPLAY_TO - REPLAY_FROM)

def S(m):
    for (m0, s0), (m1, s1) in zip(REMAP, REMAP[1:]):
        if m <= m1:
            return s0 + (s1 - s0) * (max(m, m0) - m0) / (m1 - m0)
    return REMAP[-1][1]

def main_time(o):
    """khung xuất o -> thời gian chính m"""
    if o <= MAIN_END:
        return float(o)
    if o < REPLAY_START:
        return float(MAIN_END)
    return REPLAY_FROM + (o - REPLAY_START) / 2.0

def foot_at(m):
    return lerp_table(src_foot, S(m))

def ball_at(m):
    if m < REL:
        return BALL_REST.copy()
    return lerp_table(src_ball, SRC_STRIKE + (m - REL))

# ---------------------------------------------------------------- mocap: time-remap bằng NLA (không sửa action gốc)
action = arm.animation_data.action
arm.animation_data.action = None
track = arm.animation_data.nla_tracks.new()
strip = track.strips.new("Mocap_FreeKick", 1, action)
try:
    if getattr(strip, "action_slot", None) is None and len(action.slots) > 0:
        strip.action_slot = action.slots[0]
except Exception as e:
    print("slot:", e)
strip.frame_end = OUT_END + 5
strip.use_animated_time = True
for o in range(1, OUT_END + 1):
    strip.strip_time = S(main_time(o))
    strip.keyframe_insert("strip_time", frame=o)

# ---------------------------------------------------------------- vật liệu (bảng màu của game)
def emit(name, hexcol, strength):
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
    nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = (*col, 1)
    return m

def matte(name, hexcol):
    col = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4))
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs[0].default_value = (*col, 1)
    return m

# cường độ vừa phải + view transform Standard để xanh / vàng giữ đúng màu, không cháy thành trắng
M_WHITE = emit("VFX_White", "FFFFFF", 3.0)
M_BLUE = emit("VFX_Blue", "39B6FF", 1.6)
M_GOLD = emit("VFX_Gold", "FFC531", 1.8)
try:
    sc.view_settings.view_transform = "Standard"
except Exception as e:
    print("view transform:", e)
M_DUST = matte("VFX_Dust", "7A8F5A")

fx = bpy.data.collections.new("VFX")
sc.collection.children.link(fx)

def adopt(obj, name, mat):
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    fx.objects.link(obj)
    obj.rotation_mode = 'QUATERNION'
    return obj

def new_sphere(name, mat, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    return adopt(bpy.context.object, name, mat)

def new_cone(name, mat, verts=3, r2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=1, radius2=r2, depth=2)
    return adopt(bpy.context.object, name, mat)

def new_torus(name, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.035, major_segments=40, minor_segments=8)
    return adopt(bpy.context.object, name, mat)

ZERO = Vector((0, 0, 0))
def key(obj, o, loc, scale, quat=None):
    obj.location = loc
    obj.scale = scale
    obj.keyframe_insert("location", frame=o)
    obj.keyframe_insert("scale", frame=o)
    if quat is not None:
        obj.rotation_quaternion = quat
        obj.keyframe_insert("rotation_quaternion", frame=o)

def hide(obj, o):
    key(obj, o, obj.location.copy(), ZERO)

def aim(direction):
    return direction.normalized().to_track_quat('Z', 'Y')

rnd = random.Random(11)

# ---------------------------------------------------------------- các khối hiệu ứng
# 1. tụ lực: 8 vệt năng lượng mảnh hút về bàn chân sút + quầng sáng lớn dần quanh chân
streaks = []
for i in range(8):
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 0.4), rnd.uniform(0.05, 1))).normalized()
    streaks.append((new_cone("Tuluc_Vet%d" % i, M_BLUE if i % 3 else M_GOLD, verts=4), d, rnd.uniform(0, 1)))
glow = new_sphere("Tuluc_QuangChan", M_BLUE)
glow_core = new_sphere("Tuluc_LoiChan", M_WHITE)
# 2. chạm: chớp sáng hình sao nhọn 3D (3 khối thoi vuông góc nhau + lõi cầu)
star = []
for i, axis in enumerate([Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0.7, 0, 0.7)), Vector((-0.7, 0, 0.7))]):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, radius2=0, depth=2)
    half = bpy.context.object
    bpy.ops.object.duplicate()
    other = bpy.context.object
    other.rotation_euler = (math.pi, 0, 0)
    other.location = (0, 0, -1)
    half.location = (0, 0, 1)
    bpy.ops.object.select_all(action='DESELECT')
    half.select_set(True); other.select_set(True)
    bpy.context.view_layer.objects.active = half
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    star.append((adopt(bpy.context.object, "Cham_Sao%d" % i, M_WHITE if i < 2 else M_GOLD), axis))
flash = new_sphere("Cham_LoiSang", M_WHITE)
# 3. nhả lực: 2 vòng sóng xung kích, nón gió sau bóng, mảnh văng, bụi cỏ
ring_hit = new_torus("Nha_SongXungKich_Dung", M_WHITE)
ring_ground = new_torus("Nha_SongXungKich_Dat", M_BLUE)
wind = new_cone("Nha_NonGio", M_BLUE, verts=12)
shards = []
for i in range(26):
    spark = i % 3 == 0
    obj = new_cone("Nha_Manh%02d" % i, (M_GOLD if i % 4 == 0 else M_WHITE) if spark else M_BLUE, verts=3)
    # hình nón ngược hướng sút, toả ngang
    v = (-KICK_DIR * rnd.uniform(0.25, 1.0) + Vector((rnd.uniform(-1, 1), 0, rnd.uniform(-0.2, 1.0))) * 0.9).normalized() * rnd.uniform(14, 34)
    v.z = abs(v.z) * 0.8 + rnd.uniform(2, 10)
    shards.append({"obj": obj, "v": v, "life": rnd.uniform(12, 18), "spark": spark, "size": rnd.uniform(0.2, 0.38),
                   "spin": Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(), "rate": rnd.uniform(0.3, 0.9)})
dust = []
for i in range(5):
    dust.append((new_sphere("Nha_BuiCo%d" % i, M_DUST), Vector((rnd.uniform(-1.3, 1.3), rnd.uniform(-1.6, 0.6), 0)), rnd.uniform(0.8, 1.5)))

# camera 3/4 phía trước, thấp: thấy chân, bóng và hướng bay
cam_target = bpy.data.objects.new("Cam_Target", None)
fx.objects.link(cam_target)
cam_target.location = BALL_REST + Vector((0.3, -1.6, 1.7))
cam_data = bpy.data.cameras.new("Cam_VFX")
cam_data.lens = 28
cam = bpy.data.objects.new("Cam_VFX", cam_data)
fx.objects.link(cam)
con = cam.constraints.new('TRACK_TO')
con.target = cam_target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'
sc.camera = cam
CAM_HOME = BALL_REST + Vector((13.5, 11.5, 3.0))   # lùi ra đủ thấy cả người, bóng và hướng bay

# nền tối lại trong lúc hit-stop
world = sc.world or bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
BG_BASE = bg.inputs[1].default_value if bg else 1.0
sun = bpy.data.objects.get("Sun")
SUN_BASE = sun.data.energy if sun else 1.0

G = Vector((0, 0, -60))           # trọng lực cho mảnh văng (stud/s^2, nhẹ hơn thật để nhìn rõ)
FPS = 30.0

# ---------------------------------------------------------------- ghi khoá từng khung xuất
ball.animation_data_clear()
ball.rotation_mode = 'QUATERNION'
for o in range(1, OUT_END + 1):
    m = main_time(o)
    foot = foot_at(m)
    # ---- bóng: nén dẹt lúc chạm (rung nhẹ), bật ra giãn dài rồi về tròn sau ~0,25 s
    bpos = ball_at(m)
    if m < A:
        bscale = Vector((1, 1, 1))
    elif m < REL:
        u = (m - A) / (REL - A)
        sq = 0.55 + 0.1 * abs(math.sin(u * math.pi * 4)) * (1 - u)      # nén + rung
        bscale = Vector((1.25, sq, 1.25))
        bpos = bpos + KICK_DIR * (R * (1 - sq) * -0.2) + Vector((math.sin(m * 9.1), 0, math.cos(m * 7.3))) * 0.03
    else:
        u = min((m - REL) / 8.0, 1.0)
        st = 1 + 0.35 * (1 - u) ** 2
        bscale = Vector((1 / math.sqrt(st), st, 1 / math.sqrt(st)))
    key(ball, o, bpos, bscale, Quaternion((1, 0, 0), -(m - REL) * 0.6 if m > REL else 0))

    # ---- 1. tụ lực (CHARGE0 .. A)
    charging = CHARGE0 <= m < A
    u = (m - CHARGE0) / (A - CHARGE0) if charging else 0
    for obj, d, phase in streaks:
        if charging:
            w = (u * 1.6 + phase) % 1.0                  # mỗi vệt lao vào 1-2 lượt
            r = 4.2 * (1 - w) ** 1.3 + 0.35
            key(obj, o, foot + d * r, Vector((0.07, 0.07, 0.5 + 0.9 * (1 - w))) * (0.4 + u), aim(-d))
        else:
            hide(obj, o)
    if charging:
        key(glow, o, foot, Vector((1, 1, 1)) * (0.25 + 0.75 * u ** 1.5))
        key(glow_core, o, foot, Vector((1, 1, 1)) * (0.12 + 0.3 * u))
    elif A <= m < REL:
        key(glow, o, foot, Vector((1, 1, 1)) * (1.0 - 0.5 * (m - A) / (REL - A)))
        key(glow_core, o, foot, Vector((1, 1, 1)) * 0.45)
    else:
        hide(glow, o); hide(glow_core, o)

    # ---- 2. chạm: sao nhọn + lõi sáng trong 2-3 khung, nền tối lại trong hit-stop
    if A <= m < A + 3:
        k = 1 - (m - A) / 3.0
        for obj, axis in star:
            key(obj, o, CONTACT, Vector((0.16, 0.16, 3.4 * k + 0.4)), aim(axis))
        key(flash, o, CONTACT, Vector((1, 1, 1)) * (0.75 * k + 0.15))
    else:
        for obj, _ in star:
            hide(obj, o)
        hide(flash, o)
    dark = 0.3 if A <= m < REL else 1.0
    if bg:
        bg.inputs[1].default_value = BG_BASE * dark
        bg.inputs[1].keyframe_insert("default_value", frame=o)
    if sun:
        sun.data.energy = SUN_BASE * (0.45 if dark < 1 else 1.0)
        sun.data.keyframe_insert("energy", frame=o)

    # ---- 3. nhả lực
    t = m - REL                                         # số khung kể từ lúc nhả
    if 0 <= t < 10:                                      # sóng xung kích: nở nhanh, mỏng dần rồi mất
        u = t / 10.0
        s = 0.6 + 4.2 * (1 - (1 - u) ** 2)
        thin = (1 - u) ** 1.5
        key(ring_hit, o, CONTACT + KICK_DIR * (0.4 + u * 1.5), Vector((s, s, 3.0 * thin)), aim(KICK_DIR))
        key(ring_ground, o, Vector((BALL_REST.x, BALL_REST.y, 0.12)), Vector((s * 1.15, s * 1.15, 2.4 * thin)), Quaternion())
    else:
        hide(ring_hit, o); hide(ring_ground, o)
    if 0 <= t < 14:                                      # nón gió sau bóng: đáy ở bóng, mũi nhọn kéo dài về sau
        u = t / 14.0
        length = 2.0 + 7.0 * math.sin(u * math.pi)
        key(wind, o, bpos - KICK_DIR * (length * 0.5 + 0.2), Vector((0.75 * (1 - u), 0.75 * (1 - u), length * 0.5)), aim(-KICK_DIR))
    else:
        hide(wind, o)
    for p in shards:                                     # mảnh văng: hình nón ngược hướng sút, có trọng lực, nhỏ dần
        if 0 <= t < p["life"]:
            sec = t / FPS
            pos = CONTACT + p["v"] * sec + 0.5 * G * sec * sec
            pos.z = max(pos.z, 0.08)
            k = (1 - t / p["life"]) ** 0.8
            if p["spark"]:
                vel = p["v"] + G * sec
                key(p["obj"], o, pos, Vector((0.07, 0.07, 0.9)) * k, aim(vel))
            else:
                key(p["obj"], o, pos, Vector((1, 1, 1)) * p["size"] * k, Quaternion(p["spin"], t * p["rate"]))
        else:
            hide(p["obj"], o)
    for obj, off, size in dust:                          # bụi cỏ: khối cầu thấp phồng ra ở mặt đất rồi xẹp
        if 0 <= t < 16:
            u = t / 16.0
            s = size * math.sin(u * math.pi) ** 0.6
            key(obj, o, Vector((BALL_REST.x, BALL_REST.y - 0.6, 0.15)) + off * (0.6 + u * 1.2), Vector((s, s, s * 0.45)))
        else:
            hide(obj, o)

    # ---- camera: đẩy nhẹ vào lúc tụ lực, rung 4 khung sau khi nhả
    push = 0.0
    if charging:
        push = 0.14 * ((m - CHARGE0) / (A - CHARGE0)) ** 2
    elif A <= m < REL + 12:
        push = 0.14 * max(0.0, 1 - (m - REL) / 12.0) if m >= REL else 0.14
    cpos = CAM_HOME.lerp(cam_target.location, push)
    if 0 <= t < 4:
        cpos = cpos + Vector((math.sin(m * 37.0), math.cos(m * 29.0), math.sin(m * 23.0))) * 0.18 * (1 - t / 4.0)
    cam.location = cpos
    cam.keyframe_insert("location", frame=o)

# ---------------------------------------------------------------- render
sc.frame_start, sc.frame_end = 1, OUT_END
sc.render.fps = 30
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.resolution_percentage = 100
for m in sc.timeline_markers:
    sc.timeline_markers.remove(m)
for name, f in (("TuLuc", CHARGE0), ("Cham", A), ("NhaLuc", REL), ("ChieuCham_0.5x", REPLAY_START)):
    sc.timeline_markers.new(name, frame=f)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

report = {"fps": 30, "frames": OUT_END, "charge_start": CHARGE0, "impact": A, "release": REL, "main_end": MAIN_END,
          "replay_start": REPLAY_START, "extra_frames_vs_mocap": MAIN_END - SRC_END, "engine": sc.render.engine, "video": None, "sheet": None}

# ảnh contact sheet 6 khung quanh lúc chạm (nửa độ phân giải)
import numpy as np
sheet_frames = [CHARGE0 + 4, A - 1, A, A + 2, REL + 1, REL + 5]
tiles = []
sc.render.resolution_percentage = 50
sc.render.image_settings.file_format = 'PNG'
for f in sheet_frames:
    sc.frame_set(f)
    path = r"F:\KungfuKick\blender\_vfx_tile_%03d.png" % f
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    tiles.append(arr)
    bpy.data.images.remove(img)
row1 = np.concatenate(tiles[0:3], axis=1)
row2 = np.concatenate(tiles[3:6], axis=1)
sheet = np.concatenate([row2, row1], axis=0)           # ảnh Blender tính từ dưới lên: hàng 1 nằm trên
out = bpy.data.images.new("contact", width=sheet.shape[1], height=sheet.shape[0], alpha=True)
out.pixels = sheet.ravel().tolist()
out.filepath_raw = OUT_SHEET
out.file_format = 'PNG'
out.save()
report["sheet"] = OUT_SHEET
report["sheet_frames"] = sheet_frames
import os
for f in sheet_frames:
    try:
        os.remove(r"F:\KungfuKick\blender\_vfx_tile_%03d.png" % f)
    except OSError:
        pass

# clip mp4
sc.render.resolution_percentage = 100
try:
    try:
        sc.render.image_settings.media_type = 'VIDEO'   # Blender 5.x
    except Exception:
        pass
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'
    sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'
    sc.render.filepath = OUT_MP4
    bpy.ops.render.render(animation=True)
    report["video"] = OUT_MP4
except Exception as e:
    report["video_error"] = str(e)

json.dump(report, open(OUT_REPORT, "w"), indent=1)
print("VFX_REPORT " + json.dumps(report))
