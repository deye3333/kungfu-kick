
# v2: ghép mocap Rokoko sang R15 + chống lún đất (khoá bàn chân, bớt khuỵu) + đoạn sau cú sút (đáp chân, bước hồi phục, đứng thẳng).
#   blender -b kick_v3.blend -P retarget_mocap.py
import bpy, os, math, json
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.join(HERE, "rokoko_chay_da_va_sut.fbx")
A = 0.209
CROUCH = 0.5      # giữ lại bao nhiêu phần độ khuỵu của mocap
LOCK_H, LOCK_V = 0.14, 5.0   # bàn chân coi là đang đặt: cao dưới A+LOCK_H và chạy ngang chậm hơn LOCK_V stud/giây
sc = bpy.context.scene
FPS = sc.render.fps
arm = bpy.data.objects["R15"]; ball = bpy.data.objects["Ball"]
bones = arm.data.bones
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=FBX)
new = [o for o in bpy.data.objects if o not in before]
mo = next(o for o in new if o.type == "ARMATURE")
f0, f1 = [int(round(x)) for x in mo.animation_data.action.frame_range]
NAMES = ["Hips", "Spine2", "Neck", "Head", "RightArm", "RightForeArm", "RightHand", "LeftArm", "LeftForeArm", "LeftHand",
         "RightThigh", "LeftThigh", "RightFoot", "RightToe", "LeftFoot", "LeftToe"]
raw = {}
for f in range(f0, f1 + 1):
    sc.frame_set(f)
    ev = mo.evaluated_get(bpy.context.evaluated_depsgraph_get())
    raw[f] = {n: (ev.matrix_world @ ev.pose.bones[n].head).copy() for n in NAMES}
for o in new:
    bpy.data.objects.remove(o, do_unlink=True)
P0 = raw[f0]["Hips"].copy()
S = 2.006 / P0.z
def mp(v):
    return Vector((-(v.x - P0.x), -(v.y - P0.y), v.z)) * S
pos = {f: {n: mp(v) for n, v in d.items()} for f, d in raw.items()}
sm = {}
for f in range(f0, f1 + 1):
    a, b = max(f0, f - 1), min(f1, f + 1)
    sm[f] = {n: pos[a][n] * 0.25 + pos[f][n] * 0.5 + pos[b][n] * 0.25 for n in NAMES}
pos = sm

def rest(name):
    return bones[name].matrix_local.to_3x3()
def frame(xv, zv):
    X = xv.normalized(); Z = (zv - X * zv.dot(X)).normalized(); Y = Z.cross(X)
    return Matrix((X, Y, Z)).transposed()
def limb(parentD, name, target_dir):
    b = bones[name]
    v0 = parentD @ (b.tail_local - b.head_local).normalized()
    return v0.rotation_difference(target_dir.normalized()).to_matrix() @ parentD
def yawM(a):
    return Matrix.Rotation(a, 3, "Z")
I3 = Matrix.Identity(3)
ARMS = ["LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm"]
LEG = {s: ((bones[s + "LowerLeg"].head_local - bones[s + "UpperLeg"].head_local).length, (bones[s + "Foot"].head_local - bones[s + "LowerLeg"].head_local).length) for s in ("Left", "Right")}

# ---- trạng thái từng khung từ mocap
st = {}
foot_rest = {}
for side in ("Left", "Right"):
    v = pos[f0][side + "Toe"] - pos[f0][side + "Foot"]
    foot_rest[side] = Vector((0, math.hypot(v.x, v.y), v.z)).normalized()
for f in range(f0, f1 + 1):
    p = pos[f]
    Dh = frame(p["RightThigh"] - p["LeftThigh"], p["Spine2"] - p["Hips"])
    Du = frame(p["RightArm"] - p["LeftArm"], p["Neck"] - p["Spine2"])
    Dhead = frame(Du @ Vector((1, 0, 0)), p["Head"] - p["Neck"])
    s = {"hip": (p["RightThigh"] + p["LeftThigh"]) * 0.5, "Dh": Dh, "loc": {"UpperTorso": Dh.inverted() @ Du, "Head": Du.inverted() @ Dhead}, "T": {}, "yaw": {}, "pitch": {}}
    for side in ("Left", "Right"):
        Dua = limb(Du, side + "UpperArm", p[side + "ForeArm"] - p[side + "Arm"])
        Dla = limb(Dua, side + "LowerArm", p[side + "Hand"] - p[side + "ForeArm"])
        s["loc"][side + "UpperArm"] = Du.inverted() @ Dua
        s["loc"][side + "LowerArm"] = Dua.inverted() @ Dla
        fd = (p[side + "Toe"] - p[side + "Foot"]).normalized()
        s["T"][side] = p[side + "Foot"].copy()
        s["yaw"][side] = math.atan2(-fd.x, fd.y)
        r0 = foot_rest[side]
        s["pitch"][side] = math.atan2(fd.z, math.hypot(fd.x, fd.y)) - math.atan2(r0.z, r0.y)  # âm = mũi chân chúi xuống
    st[f] = s

# ---- chống lún đất 1: bớt khuỵu
z0 = st[f0]["hip"].z
for f in st:
    st[f]["hip"].z = z0 + (st[f]["hip"].z - z0) * CROUCH
# ---- chống lún đất 2: khoá bàn chân khi đang đặt trên sân (không trượt, không chìm, bàn chân nằm phẳng)
locked = {"Left": [], "Right": []}
for side in ("Left", "Right"):
    run = []
    for f in range(f0, f1 + 2):
        ok = False
        if f <= f1:
            T = st[f]["T"][side]
            g = st[max(f0, f - 1)]["T"][side]
            v = Vector((T.x - g.x, T.y - g.y)).length * FPS
            ok = T.z < A + LOCK_H and v < LOCK_V
        if ok:
            run.append(f)
        else:
            if len(run) >= 3:
                cx = sum(st[k]["T"][side].x for k in run) / len(run); cy = sum(st[k]["T"][side].y for k in run) / len(run)
                cyaw = sum(st[k]["yaw"][side] for k in run) / len(run)
                for k in run:
                    st[k]["T"][side] = Vector((cx, cy, A)); st[k]["yaw"][side] = cyaw; st[k]["pitch"][side] = 0.0
                locked[side].append((run[0], run[-1]))
            run = []
def foot_D(yaw, pitch):
    return yawM(yaw) @ Matrix.Rotation(pitch, 3, "X")
def fix_ground(s):
    for side in ("Left", "Right"):
        T = s["T"][side]
        T.z = max(T.z, A)
        toe = T + foot_D(s["yaw"][side], s["pitch"][side]) @ Vector((0, 0.55, -A + 0.03))
        if toe.z < 0.03:
            T.z += 0.03 - toe.z   # mũi chân không được chui xuống sân
def hip_joint(s, side):
    m = Matrix.Translation(s["hip"]) @ s["Dh"].to_4x4() @ Matrix.Translation(-bones["LowerTorso"].head_local)
    return m @ bones[side + "UpperLeg"].head_local
def fit_hips(s):
    # hạ hông vừa đủ để chân đang đặt với tới sân (không để bàn chân treo lơ lửng)
    for _ in range(4):   # tối đa 0,08 stud; phần còn thiếu để gót nhấc lên tự nhiên thay vì kéo cả người xuống
        bad = False
        for side in ("Left", "Right"):
            if s["T"][side].z <= A + 0.02 and (s["T"][side] - hip_joint(s, side)).length > sum(LEG[side]) - 0.03:
                bad = True
        if not bad:
            break
        s["hip"].z -= 0.02

# ---- đoạn sau cú sút: đáp chân sút, bước chân trụ lên, đứng thẳng nhìn theo bóng
def ease(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def mix(Ma, Mb, u):
    return Ma.to_quaternion().slerp(Mb.to_quaternion(), u).to_matrix()
last = st[f1]
fw = last["Dh"] @ Vector((0, 1, 0)); fw.z = 0; fw.normalize()
yaw_end = math.atan2(-fw.x, fw.y)
rt = Vector((fw.y, -fw.x, 0))
NA, NC, NH = 5, 26, 60          # khung đáp chân, khung đứng thẳng, hết cảnh (tính từ f1)
R_land = last["T"]["Right"].copy(); R_land.z = A
R_land += fw * 0.30
L_from = last["T"]["Left"].copy()
L_to = R_land - rt * 1.0
hip_a = Vector((0, 0, 0)); hip_a.xy = (R_land.xy * 0.62 + L_from.xy * 0.38); hip_a.z = 1.78
hip_c = Vector((0, 0, 2.006)); hip_c.xy = (R_land.xy + L_to.xy) * 0.5
Dh_end = yawM(yaw_end)
for k in range(1, NH + 1):
    f = f1 + k
    s = {"loc": {}, "T": {}, "yaw": {}, "pitch": {}}
    if k <= NA:
        u = ease(k / NA)
        s["hip"] = last["hip"].lerp(hip_a, u); s["Dh"] = mix(last["Dh"], Dh_end, 0.35 * u)
        s["T"]["Right"] = last["T"]["Right"].lerp(R_land, u); s["pitch"]["Right"] = last["pitch"]["Right"] * (1 - u)
        s["T"]["Left"] = L_from.copy(); s["pitch"]["Left"] = -0.25 * u
        w = 0.25 * u
    else:
        u = ease((k - NA) / (NC - NA))
        s["hip"] = hip_a.lerp(hip_c, u); s["Dh"] = mix(mix(last["Dh"], Dh_end, 0.35), Dh_end, u)
        s["T"]["Right"] = R_land.copy(); s["pitch"]["Right"] = 0.0
        us = ease((k - NA) / (NC - NA - 6))      # chân trụ bước lên, đặt xuống trước khi người đứng thẳng hẳn
        s["T"]["Left"] = L_from.lerp(L_to, us) + Vector((0, 0, 0.42 * math.sin(math.pi * us)))
        s["pitch"]["Left"] = -0.35 * math.sin(math.pi * us)
        w = 0.25 + 0.75 * u
    s["yaw"]["Right"] = last["yaw"]["Right"] + (yaw_end - last["yaw"]["Right"]) * min(1.0, k / NA)
    s["yaw"]["Left"] = last["yaw"]["Left"] + (yaw_end - last["yaw"]["Left"]) * ease((k - NA) / (NC - NA - 6))
    for n in ["UpperTorso", "Head"] + ARMS:
        s["loc"][n] = mix(last["loc"][n], I3, w)
    if k > NC:   # thở nhẹ khi đứng nhìn theo bóng
        s["loc"]["UpperTorso"] = Matrix.Rotation(math.radians(1.5) * math.sin((k - NC) / FPS * 2.2), 3, "X")
    st[f] = s
END = f1 + NH

# ---- ghi khoá
last_q = {}
def setq(name, Dm, f):
    Rc = rest(name)
    q = (Rc.inverted() @ Dm @ Rc).to_quaternion()
    if name in last_q and last_q[name].dot(q) < 0:
        q.negate()
    last_q[name] = q.copy()
    pb = arm.pose.bones[name]; pb.rotation_quaternion = q
    pb.keyframe_insert("rotation_quaternion", frame=f)
def setloc(name, p, f):
    pb = arm.pose.bones[name]
    pb.location = rest(name).inverted() @ (Vector(p) - bones[name].head_local)
    pb.keyframe_insert("location", frame=f)
arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"
maxdev = 0.0; minz = 9.0; ankle = {}
for f in range(f0, END + 1):
    fix_ground(st[f]); fit_hips(st[f])
_hz = {f: st[f]["hip"].z for f in st}
for f in range(f0, END + 1):   # làm mượt độ cao hông theo thời gian để người không nhấp nhô
    ks = [k for k in range(f - 2, f + 3) if k in _hz]
    st[f]["hip"].z = sum(_hz[k] for k in ks) / len(ks)
for f in range(f0, END + 1):
    s = st[f]
    Dh = s["Dh"]
    setloc("LowerTorso", s["hip"], f); setq("LowerTorso", Dh, f)
    for n in ["UpperTorso", "Head"] + ARMS:
        setq(n, s["loc"][n], f)
    for side in ("Left", "Right"):
        l1, l2 = LEG[side]
        H = hip_joint(s, side); T = s["T"][side]
        over = (T - H).length - (l1 + l2 - 1e-3)
        if over > 0 and T.z <= A + 0.02:   # chân đặt mà với không tới: nhấc gót, mũi chân vẫn chạm sân
            s["pitch"][side] = min(s["pitch"][side], -math.asin(min(1.0, over / 0.55)))
        Df = foot_D(s["yaw"][side], s["pitch"][side])
        setloc("IK_" + side, T, f); setq("IK_" + side, Df, f)
        v = T - H
        d = min(max(v.length, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
        maxdev = max(maxdev, v.length - d)
        n = v.normalized()
        hint = (Dh @ Vector((0, 1, 0))) + (Df @ Vector((0, 1, 0))) * 0.5
        perp = hint - n * hint.dot(n)
        perp = perp.normalized() if perp.length > 1e-4 else Vector((0, 1, 0))
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        h = math.sqrt(max(l1 * l1 - a * a, 0))
        K = H + n * a + perp * h; E = H + n * d
        def fr(direction):
            z = -direction.normalized(); x = perp.cross(z).normalized(); y = z.cross(x)
            return Matrix((x, y, z)).transposed()
        Dt, Ds = fr(K - H), fr(E - K)
        setq(side + "UpperLeg", Dh.inverted() @ Dt, f)
        setq(side + "LowerLeg", Dt.inverted() @ Ds, f)
        setq(side + "Foot", Ds.inverted() @ Df, f)
        ankle[(f, side)] = E.copy()
        toe = E + Df @ Vector((0, 0.55, -A + 0.03))
        minz = min(minz, E.z - A, toe.z - 0.03)
arm.animation_data.action.name = "Mocap_FreeKick"
sp = {f: (ankle[(f, "Right")] - ankle[(f - 1, "Right")]).length * FPS for f in range(f0 + 1, f1 + 1)}
fc = max(range(max(f0 + 1, f1 - 14), f1 + 1), key=lambda f: sp[f])
toe = ankle[(fc, "Right")] + foot_D(st[fc]["yaw"]["Right"], st[fc]["pitch"]["Right"]) @ Vector((0, 0.55, 0))
bpos = Vector((toe.x, toe.y + 0.7, 0.75))
if ball.animation_data:
    ball.animation_data.action = None
for f in range(f0, END + 1):
    tt = max(0, f - fc) / FPS
    ball.location = (bpos.x + 0.25 * math.sin(9 * tt) * tt, bpos.y + 70 * tt, max(0.75, 0.75 + 13 * tt - 15 * tt * tt))
    ball.keyframe_insert("location", frame=f)
ball.animation_data.action.name = "Football_Flight_Mocap"
sc.frame_start, sc.frame_end = f0, END
cam = bpy.data.objects.get("Cam")
if cam:
    cam.location = (20, 4.5, 3.4)
    cam.rotation_euler = (Vector((-0.5, 4.5, 2.3)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
sc.frame_set(f0)
hz = [round(st[f]["hip"].z, 2) for f in range(f0, END + 1, 4)]
rep = {"frames": [f0, f1, END], "contact": fc, "locked": locked, "max_unreachable": round(maxdev, 3), "lowest_point_below_ground": round(min(0, minz), 3),
       "hips_z_every4": hz, "peak_foot_speed": round(sp[fc], 1)}
open(os.path.join(HERE, "retarget_report.json"), "w").write(json.dumps(rep))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "kick_mocap.blend"))
print("DONE")
