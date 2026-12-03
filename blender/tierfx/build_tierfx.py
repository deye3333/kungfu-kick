# build_tierfx.py -- batch G3: meshes of the TIER EFFECTS (ball tiers and Chi tiers) and the HUD icon "Kick Power" (ball + fist).
# Run headless:  blender -b --factory-startup -P F:\KungfuKick\blender\tierfx\build_tierfx.py
# Output:
#   roblox_assets\tierfx\KK_TierFX.fbx   TFX_Shard (blocky crystal), TFX_Spiral (stepped helix band), TFX_Bolt (zigzag lightning),
#                                        TFX_Halo (ring of blocks). 1 Blender unit = 1 stud, Blender Z = Roblox Y. White, coloured in game.
#   ui_assets\icon_kickpower.png         256 x 256, transparent, ink outline (style of build_icons_v3.py)
#   blender\tierfx\tierfx.blend, blender\tierfx\tierfx_preview.png
import bpy, bmesh, math, os
import numpy as np
from mathutils import Matrix, Vector

OUT_FBX = r"F:\KungfuKick\roblox_assets\tierfx\KK_TierFX.fbx"
OUT_ICON = r"F:\KungfuKick\ui_assets\icon_kickpower.png"
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.dirname(OUT_FBX), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.6
    if emit > 0:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def boxes(name, items, material=None):
    """items: (size xyz, 4x4 matrix[, material]) -> one mesh object made of boxes"""
    bm = bmesh.new()
    mats = []
    for it in items:
        size, mtx = it[0], it[1]
        m = it[2] if len(it) > 2 else material
        r = bmesh.ops.create_cube(bm, size=1.0)
        verts = r["verts"]
        bmesh.ops.scale(bm, vec=Vector(size), verts=verts)
        bmesh.ops.transform(bm, matrix=mtx, verts=verts)
        if m is not None:
            if m not in mats:
                mats.append(m)
            faces = {f for v in verts for f in v.link_faces}
            for f in faces:
                f.material_index = mats.index(m)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


T = Matrix.Translation
RZ = lambda a: Matrix.Rotation(a, 4, "Z")
RX = lambda a: Matrix.Rotation(a, 4, "X")
RY = lambda a: Matrix.Rotation(a, 4, "Y")
white = mat("TFX_White", (1, 1, 1))

# 1. SHARD: stepped crystal, long axis Z, 0.5 x 0.5 x 1.8
shard = boxes("TFX_Shard", [
    ((0.5, 0.5, 0.9), T((0, 0, 0)) @ RZ(math.radians(45))),
    ((0.34, 0.34, 0.3), T((0, 0, 0.6)) @ RZ(math.radians(45))),
    ((0.18, 0.18, 0.3), T((0, 0, 0.9)) @ RZ(math.radians(45))),
    ((0.34, 0.34, 0.2), T((0, 0, -0.55)) @ RZ(math.radians(45))),
    ((0.18, 0.18, 0.2), T((0, 0, -0.75)) @ RZ(math.radians(45))),
], white)

# 2. SPIRAL: 18 blocks on a helix of radius 1, 1.25 turns, rising 2 (centre at z = 0)
items = []
N = 18
for i in range(N):
    a = (i / N) * math.tau * 1.25
    z = -1 + 2 * i / (N - 1)
    w = 0.22 + 0.16 * math.sin(math.pi * i / (N - 1))  # thin ends, thick middle
    items.append(((0.2, 0.46, w), T((math.cos(a), math.sin(a), z)) @ RZ(a) @ RX(math.atan2(2 / N, math.tau * 1.25 / N))))
spiral = boxes("TFX_Spiral", items, white)

# 3. BOLT: zigzag along Z, length 4 (from z = -2 to 2), 6 blocks
pts = [(0, 0, -2), (0.45, 0.1, -1.3), (-0.3, -0.15, -0.6), (0.35, 0.2, 0.1), (-0.4, 0, 0.8), (0.2, -0.1, 1.4), (0, 0, 2)]
items = []
for i in range(len(pts) - 1):
    p, q = Vector(pts[i]), Vector(pts[i + 1])
    d = q - p
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    th = 0.26 - 0.03 * abs(i - 2.5)
    items.append(((th, th, d.length + 0.12), T((p + q) / 2) @ rot))
bolt = boxes("TFX_Bolt", items, white)

# 4. HALO: 16 blocks on a circle of radius 1 in the XY plane (flat on the ground in Roblox), every other block taller
items = []
for i in range(16):
    a = i / 16 * math.tau
    items.append(((0.2, 0.34, 0.12 if i % 2 else 0.2), T((math.cos(a), math.sin(a), 0)) @ RZ(a)))
halo = boxes("TFX_Halo", items, white)

fx = [shard, spiral, bolt, halo]
for i, o in enumerate(fx):
    o.location = (0, 0, 0)
for o in sc.objects:
    o.select_set(False)
for o in fx:
    o.select_set(True)
bpy.context.view_layer.objects.active = fx[0]
bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, global_scale=0.01, apply_unit_scale=True, colors_type="SRGB", mesh_smooth_type="FACE")
for o in fx:
    me = o.data
    me.calc_loop_triangles()
    xs, ys, zs = zip(*[v.co[:] for v in me.vertices])
    print("TFX_MESH %-12s tris %4d roblox size %.2f %.2f %.2f" % (o.name, len(me.loop_triangles), max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys)))

# ---------------------------------------------------------------- ICON: blocky football hit by a blocky fist, speed blocks behind
for i, o in enumerate(fx):
    o.location = (i * 4 - 6, 0, 0)  # laid out for the preview
ICON = Vector((0, 40, 0))
m_ball, m_dark = mat("I_Ball", (0.97, 0.97, 1.0)), mat("I_Dark", (0.03, 0.03, 0.08))
m_skin, m_band = mat("I_Skin", (1.0, 0.55, 0.25)), mat("I_Band", (0.95, 0.2, 0.2))
m_gold = mat("I_Gold", (1.0, 0.77, 0.19), 0.6)
# ball: 5 x 5 x 5 voxel sphere (corners cut), dark patches
vox = []
for x in range(-2, 3):
    for y in range(-2, 3):
        for z in range(-2, 3):
            if x * x + y * y + z * z <= 6:
                dark = (abs(x) == 2 and y == 0 and z == 0) or (abs(z) == 2 and x == 0 and y == 0) or (abs(y) == 2 and x == 0 and z == 0) or (abs(x) == 1 and abs(z) == 1 and y == -2) or (abs(x) == 1 and abs(z) == 2 and y == -1) or (abs(x) == 2 and abs(z) == 1 and y == -1)
                vox.append(((0.4, 0.4, 0.4), T(ICON + Vector((0.55 + x * 0.4, y * 0.4, 0.25 + z * 0.4))), m_dark if dark else m_ball))
ball = boxes("Icon_Ball", vox)
# fist coming from the lower left: palm, four finger blocks, thumb, wrist band
F = T(ICON + Vector((-1.15, -0.2, -0.55))) @ RY(math.radians(-28))
fist = boxes("Icon_Fist", [
    ((1.0, 0.9, 0.95), F @ T((0, 0, 0)), m_skin),
    ((0.36, 0.95, 0.24), F @ T((0.62, 0, 0.36)), m_skin),
    ((0.40, 0.95, 0.24), F @ T((0.64, 0, 0.12)), m_skin),
    ((0.40, 0.95, 0.24), F @ T((0.64, 0, -0.12)), m_skin),
    ((0.34, 0.95, 0.24), F @ T((0.60, 0, -0.36)), m_skin),
    ((0.55, 0.3, 0.32), F @ T((0.25, -0.55, 0.2)), m_skin),
    ((0.5, 1.0, 1.05), F @ T((-0.72, 0, 0)), m_band),
], None)
speed = boxes("Icon_Speed", [
    ((0.9, 0.2, 0.2), T(ICON + Vector((-1.5, 0, 1.25))), m_gold),
    ((0.6, 0.2, 0.2), T(ICON + Vector((-0.75, 0, 1.75))), m_gold),
    ((0.5, 0.2, 0.2), T(ICON + Vector((1.2, 0, -1.55))), m_gold),
], None)

cam_d = bpy.data.cameras.new("Cam")
cam_d.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
sun_d = bpy.data.lights.new("Sun", "SUN")
sun_d.energy = 2.6
sun = bpy.data.objects.new("Sun", sun_d)
sc.collection.objects.link(sun)
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.28
sc.world = world
sc.camera = cam
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
try:
    sc.view_settings.view_transform = "Standard"
except TypeError:
    pass


def look(ob, frm, at):
    ob.location = frm
    ob.rotation_euler = (Vector(at) - Vector(frm)).to_track_quat("-Z", "Y").to_euler()


def outline(px, r, ink=(0x14 / 255, 0x11 / 255, 0x2B / 255)):
    a = px[:, :, 3]
    pad = np.pad(a, r)
    grown = np.zeros_like(a)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                grown = np.maximum(grown, pad[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]])
    out = np.zeros_like(px)
    al = a[:, :, None]
    out[:, :, :3] = px[:, :, :3] * al + np.array(ink)[None, None, :] * (1 - al)
    out[:, :, 3] = np.maximum(grown, a)
    return out


# icon render
cen = ICON + Vector((0, 0, 0.05))
d = Vector((0.3, -1.0, 0.35)).normalized()
look(cam, cen + d * 40, cen)
look(sun, cen + Vector((-6, -8, 9)), cen)
cam_d.ortho_scale = 4.7
CELL, RING = 256, 7
sc.render.resolution_x = sc.render.resolution_y = CELL
for o in fx:
    o.hide_render = True
sc.render.filepath = OUT_ICON
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(OUT_ICON)
px = np.array(img.pixels[:], dtype=np.float32).reshape(CELL, CELL, 4)
bpy.data.images.remove(img)
pad = RING + 2
idx = np.clip(((np.arange(CELL) - pad) * CELL / (CELL - 2 * pad)).astype(int), 0, CELL - 1)
inner = px[idx][:, idx]
edge = (np.arange(CELL) < pad) | (np.arange(CELL) >= CELL - pad)
inner[edge, :, :] = 0
inner[:, edge, :] = 0
rgb = inner[:, :, :3]
grey = (rgb.max(axis=2) + rgb.min(axis=2))[:, :, None] / 2
rgb = np.clip((grey + (rgb - grey) * 1.25) * 1.06 + 0.02, 0, 1)
inner[:, :, :3] = np.clip(rgb * (0.80 + 0.26 * (np.arange(CELL) / (CELL - 1)))[:, None, None], 0, 1)
px = outline(inner, RING)
out = bpy.data.images.new("icon_kickpower", CELL, CELL, alpha=True)
out.pixels = px.ravel().tolist()
out.filepath_raw = OUT_ICON
out.file_format = "PNG"
out.save()
print("TFX_ICON", OUT_ICON, "alpha cover %.3f" % float((px[:, :, 3] > 0.5).mean()))

# preview of the four meshes
for o in fx:
    o.hide_render = False
for o in (ball, fist, speed):
    o.hide_render = True
sc.render.film_transparent = False
world.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.13, 0.2, 1)
look(cam, Vector((2, -40, 14)), Vector((0, 0, 0)))
look(sun, Vector((-6, -8, 9)), Vector((0, 0, 0)))
cam_d.ortho_scale = 17
sc.render.resolution_x, sc.render.resolution_y = 960, 400
sc.render.filepath = os.path.join(HERE, "tierfx_preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "tierfx.blend"))
print("TFX_DONE")
