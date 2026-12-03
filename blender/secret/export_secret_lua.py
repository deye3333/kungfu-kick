# export_secret_lua.py -- batch AF3b: exports the approved SKY BICYCLE cutscene (secret_bicycle_v1.blend) for the game. READ ONLY: the
# .blend is never saved.   blender -b F:\KungfuKick\blender\secret\secret_bicycle_v1.blend -P F:\KungfuKick\blender\secret\export_secret_lua.py
# Writes  src\client\SecretCutData.lua  (frames 1 .. 125 at 30 fps: R15 joint rotations in the KickData format, hip position, lowest point of
#         the body, right foot, ball position and scale, camera position / rotation / vertical field of view, frame marks)
#   and   roblox_assets\brick\KKB_SecretDome.fbx  (the aura dome of the cutscene as 3 meshes: inward shell with floor, tile rows 0-2-4, tile rows 1-3).
# Axes: Blender (x, y = down the lane, z = up) -> Roblox (x, z, -y), relative to the player's start point on the ground.
import bpy, os, math, bmesh
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "src", "client", "SecretCutData.lua")
FBX = os.path.join(HERE, "..", "..", "roblox_assets", "brick", "KKB_SecretDome.fbx")
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
BT = B.transposed()
F0, F1 = 1, 125
CONTACT, RELEASE, LAND, BOW, IN0, IN1 = 78, 85, 103, 120, 2, 5
sc = bpy.context.scene
FPS = sc.render.fps
arm = bpy.data.objects["R15"]; body = bpy.data.objects["Body"]; ball = bpy.data.objects["Ball"]; cam = bpy.data.objects["Cam_Cutscene"]
bones = arm.data.bones
JOINTS = [("Root", None, "LowerTorso"), ("Waist", "LowerTorso", "UpperTorso"), ("Neck", "UpperTorso", "Head")]
for side in ("Left", "Right"):
    JOINTS += [(side + "Shoulder", "UpperTorso", side + "UpperArm"), (side + "Elbow", side + "UpperArm", side + "LowerArm"),
               (side + "Hip", "LowerTorso", side + "UpperLeg"), (side + "Knee", side + "UpperLeg", side + "LowerLeg"),
               (side + "Ankle", side + "LowerLeg", side + "Foot")]
rot = {j[0]: [] for j in JOINTS}
hip, low, foot, bpos, bscale, cpos, crot, cfov = [], [], [], [], [], [], [], []
start = None
lastq = {}
aspect = sc.render.resolution_x / sc.render.resolution_y


def rb(v): return (v.x, v.z, -v.y)


for f in range(F0, F1 + 1):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    a = arm.evaluated_get(dg)
    pose = a.pose.bones
    world = a.matrix_world
    delta = {b.name: ((world @ pose[b.name].matrix) @ b.matrix_local.inverted()).to_3x3() for b in bones}
    hips = (world @ pose["LowerTorso"].head) - bones["LowerTorso"].head_local
    if start is None:
        start = Vector((hips.x, hips.y, 0.0))
    hip += [hips.x - start.x, hips.z, -(hips.y - start.y)]
    for joint, parent, child in JOINTS:
        Dm = delta[child] if parent is None else delta[parent].inverted() @ delta[child]
        q = (BT @ Dm @ B).to_quaternion()
        if joint in lastq and lastq[joint].dot(q) < 0: q.negate()          # same hemisphere as the frame before: Lerp between samples stays short
        lastq[joint] = q.copy()
        rot[joint] += [q.x, q.y, q.z, q.w]
    be = body.evaluated_get(dg); me = be.to_mesh()
    low.append(min((be.matrix_world @ v.co).z for v in me.vertices)); be.to_mesh_clear()
    pf = pose["RightFoot"]; fm = world @ ((pf.head + pf.tail) * 0.5) - start
    foot += list(rb(fm))
    bl = ball.evaluated_get(dg)
    bpos += list(rb(bl.matrix_world.translation - start)); s = bl.scale; bscale += [s.x, s.z, s.y]
    ce = cam.evaluated_get(dg)
    cpos += list(rb(ce.matrix_world.translation - start))
    q = (BT @ ce.matrix_world.to_3x3().normalized()).to_quaternion()
    if "cam" in lastq and lastq["cam"].dot(q) < 0: q.negate()
    lastq["cam"] = q.copy()
    crot += [q.x, q.y, q.z, q.w]
    lens = ce.data.lens; half_w = ce.data.sensor_width / 2
    cfov.append(math.degrees(2 * math.atan(half_w / lens / aspect)))      # sensor fit AUTO on a wide frame = horizontal; Roblox wants the vertical angle

# ---------------------------------------------------------------- dome meshes (built in memory from the tiles of the scene, never saved)
sc.frame_set(40)
dg = bpy.context.evaluated_depsgraph_get()
GREY = {"FX_O_XanhDam": 0.32, "FX_O_Xanh": 0.62, "FX_O_Lo": 1.0}
coll = bpy.data.collections.new("EXPORT_DOME"); sc.collection.children.link(coll)


def finish(name, verts, faces, cols):
    me = bpy.data.meshes.new("KKB_%s__fx" % name); me.from_pydata(verts, [], faces); me.update()
    me.uv_layers.new(name="UVMap")
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    data = []
    for p in me.polygons:
        g = cols[p.index]
        for _ in p.loop_indices: data += [g, g, g, 1.0]
    ca.data.foreach_set("color", data)
    ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob)
    xs, ys, zs = zip(*verts)
    c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    size = (max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys))
    return ob, (c[0], c[2], -c[1]), size, len(faces)


def tiles(name, rows):
    verts, faces, cols = [], [], []
    for o in bpy.data.objects:
        if o.name.startswith("Vom_O_") and int(o.name.split("_")[2]) in rows:
            oe = o.evaluated_get(dg); ml = oe.matrix_local                 # relative to the row empty (at the origin, only turning): the unturned place
            base = len(verts)
            verts += [tuple(ml @ v.co) for v in o.data.vertices]
            for p in o.data.polygons:
                faces.append(tuple(base + i for i in p.vertices)); cols.append(GREY[o.data.materials[0].name])
    return finish(name, verts, faces, cols)


def shell(name, R=38.0, seg=32, rings=8, floor_r=37.5, floor_z=0.03):
    verts, faces, cols = [], [], []
    for j in range(rings + 1):
        e = math.pi / 2 * j / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg; verts.append((R * math.cos(e) * math.cos(a), R * math.cos(e) * math.sin(a), R * math.sin(e)))
    for j in range(rings):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg; c, d = a + seg, b + seg
            if j == rings - 1: faces.append((a, c, b))                      # seen from INSIDE: the order is turned
            else: faces.append((a, c, d, b))
            cols.append(1.0)
    base = len(verts)
    verts += [(floor_r * math.cos(2 * math.pi * i / seg), floor_r * math.sin(2 * math.pi * i / seg), floor_z) for i in range(seg)]
    faces.append(tuple(base + i for i in range(seg))); cols.append(1.0)     # floor, seen from above
    return finish(name, verts, faces, cols)


made = [shell("SecretDome"), tiles("SecretTilesA", (0, 2, 4)), tiles("SecretTilesB", (1, 3))]
for ob, c, size, n in made:                                               # check the facing: shell normals point to the axis, the floor up
    ob.data.update()
for o in bpy.context.view_layer.objects: o.select_set(False)
for ob, _, _, _ in made: ob.select_set(True)
bpy.context.view_layer.objects.active = made[0][0]
bpy.ops.export_scene.fbx(filepath=FBX, use_selection=True, global_scale=0.01, apply_unit_scale=True, colors_type='SRGB', mesh_smooth_type='FACE')
sh = made[0][0].data
inward = sum(1 for p in sh.polygons[:-1] if p.normal.dot(p.center) < 0); up = sh.polygons[-1].normal.z


def nums(a, d):
    return ",".join(("%." + str(d) + "f") % v for v in a)


n = F1 - F0 + 1
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("-- GENERATED by blender/secret/export_secret_lua.py from secret_bicycle_v1.blend (SKY BICYCLE cutscene, approved by the owner). Do not edit by hand.\n")
    fh.write("-- %d samples at %d fps (frame 1 = index 0). Roblox axes relative to the player's start point on the ground, facing down the lane (-Z):\n" % (n, FPS))
    fh.write("-- rot = joint quaternions (x, y, z, w) as KickData; hip = (side, up, z) of the LowerTorso joint (up = offset from the standing height);\n")
    fh.write("-- low = lowest point of the Blender body (negative = under the ground); foot = middle of the right foot; ball / ballScale; cam = position,\n")
    fh.write("-- camRot = quaternion, camFov = vertical degrees on a 16:9 screen; dome = centre of each dome mesh (the MeshPart pivot) and its size.\n")
    fh.write("return {\n\tfps = %d,\n\tcount = %d,\n\tduration = %.3f,\n" % (FPS, n, n / FPS))
    fh.write("\tmarks = { domeIn = %d, domeFull = %d, contact = %d, release = %d, land = %d, bow = %d },\n" % (IN0, IN1, CONTACT, RELEASE, LAND, BOW))
    fh.write("\tballRest = {%s},\n" % nums(bpos[0:3], 3))
    fh.write("\tdome = {\n")
    for (ob, c, size, cnt), key in zip(made, ("shell", "tilesA", "tilesB")):
        fh.write("\t\t%s = { name = \"%s\", centre = {%s}, size = {%s} },\n" % (key, ob.name[4:].split("__")[0], nums(c, 3), nums(size, 3)))
    fh.write("\t},\n")
    for key, arr, d in (("hip", hip, 3), ("low", low, 3), ("foot", foot, 3), ("ball", bpos, 3), ("ballScale", bscale, 3), ("cam", cpos, 3), ("camRot", crot, 4), ("camFov", cfov, 2)):
        fh.write("\t%s = {%s},\n" % (key, nums(arr, d)))
    fh.write("\trot = {\n")
    for joint, _, _ in JOINTS:
        fh.write("\t\t%s = {%s},\n" % (joint, nums(rot[joint], 4)))
    fh.write("\t},\n}\n")
i78 = (CONTACT - 1) * 3
print("SECRET_EXPORT frames", n, "fps", FPS, "ball78", [round(v, 3) for v in bpos[i78:i78 + 3]], "foot78", [round(v, 3) for v in foot[i78:i78 + 3]],
      "hip1", [round(v, 3) for v in hip[0:3]], "hip125", [round(v, 3) for v in hip[-3:]], "low min", round(min(low), 3), "fov", round(min(cfov), 1), round(max(cfov), 1),
      "cam1", [round(v, 2) for v in cpos[0:3]])
for (ob, c, size, cnt), key in zip(made, ("shell", "tilesA", "tilesB")):
    print("SECRET_MESH", ob.name, "faces", cnt, "centre", [round(v, 3) for v in c], "size", [round(v, 2) for v in size])
print("SECRET_SHELL inward", inward, "of", len(sh.polygons) - 1, "floor up", round(up, 2))
