
# Xuất Action Mocap_FreeKick của kick_mocap.blend thành src/client/KickData.lua (cùng định dạng bản cũ).
#   blender -b kick_mocap.blend -P export_mocap_lua.py
import bpy, os, json
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "src", "client", "KickData.lua")
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
sc = bpy.context.scene
FPS = sc.render.fps
arm = bpy.data.objects["R15"]; ball = bpy.data.objects["Ball"]; bones = arm.data.bones
rep = json.load(open(os.path.join(HERE, "retarget_report.json")))
f0, fc, END = sc.frame_start, rep["contact"], sc.frame_end
JOINTS = [("Root", None, "LowerTorso"), ("Waist", "LowerTorso", "UpperTorso"), ("Neck", "UpperTorso", "Head")]
for side in ("Left", "Right"):
    JOINTS += [(side + "Shoulder", "UpperTorso", side + "UpperArm"), (side + "Elbow", side + "UpperArm", side + "LowerArm"),
               (side + "Hip", "LowerTorso", side + "UpperLeg"), (side + "Knee", side + "UpperLeg", side + "LowerLeg"),
               (side + "Ankle", side + "LowerLeg", side + "Foot")]
rot = {j[0]: [] for j in JOINTS}
travel, root_pos = [], []
n = 0
for f in range(f0, END + 1):
    sc.frame_set(f)
    pose = arm.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
    delta = {b.name: (pose[b.name].matrix @ b.matrix_local.inverted()).to_3x3() for b in bones}
    hips = pose["LowerTorso"].head - bones["LowerTorso"].head_local
    travel.append(hips.y); root_pos += [hips.x, hips.z]
    for joint, parent, child in JOINTS:
        Dm = delta[child] if parent is None else delta[parent].inverted() @ delta[child]
        q = (B.transposed() @ Dm @ B).to_quaternion()
        rot[joint] += [q.x, q.y, q.z, q.w]
    n += 1
sc.frame_set(f0)
bl = ball.matrix_world.translation.copy()
def nums(a, d):
    return ",".join(("%." + str(d) + "f") % v for v in a)
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("-- TỰ SINH từ blender/export_mocap_lua.py (kick_mocap.blend, chuyển động thu từ video). Đừng sửa tay.\n")
    fh.write("-- Mỗi khớp: dãy quaternion (x, y, z, w) theo trục Roblox, %d mẫu ở %d fps.\n" % (n, FPS))
    fh.write("return {\n\tfps = %d,\n\tcount = %d,\n\tstrikeTime = %.3f,\n\tduration = %.3f,\n" % (FPS, n, (fc - f0) / FPS, (n - 1) / FPS))
    fh.write("\tballAhead = %.2f,\n\tballSide = %.2f,\n" % (bl.y, bl.x))
    fh.write("\ttravel = {%s},\n" % nums(travel, 3))
    fh.write("\trootPos = {%s},\n" % nums(root_pos, 3))
    fh.write("\trot = {\n")
    for joint, _, _ in JOINTS:
        fh.write("\t\t%s = {%s},\n" % (joint, nums(rot[joint], 4)))
    fh.write("\t},\n}\n")
print("EXPORTED", n, FPS, fc, round(bl.y, 2), round(bl.x, 2), round(travel[-1], 2))
