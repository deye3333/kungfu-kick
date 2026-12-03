# The x2 tap button icon (batch AC13): a white pointing hand, rounded chunky shapes, style ink outline, transparent background.
# Modelled here from bevelled blocks, rendered with EEVEE (orthographic), outlined in image space like the other UI icons.
#   blender -b --factory-startup -P build_hand3.py   ->  ui_assets\hand3.png (256 x 256)
import bpy, os, math
import numpy as np

OUT = r"F:\KungfuKick\ui_assets\hand3.png"
INK = (0x14 / 255, 0x11 / 255, 0x2B / 255)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
mat = bpy.data.materials.new("White")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
bsdf.inputs["Roughness"].default_value = 0.9
shade = bpy.data.materials.new("Shade")
shade.use_nodes = True
shade.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.78, 0.8, 0.9, 1)


def block(loc, size, rot=(0, 0, 0), m=mat, bevel=0.22):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=[math.radians(a) for a in rot])
    ob = bpy.context.active_object
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    b = ob.modifiers.new("Bevel", "BEVEL")
    b.width = bevel
    b.segments = 4
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.materials.append(m)
    return ob


# seen from the front (camera looks along +Y): x right, z up
block((0, 0, -0.35), (1.7, 0.8, 1.35))  # palm
block((-0.5, 0, 1.15), (0.6, 0.72, 1.9), bevel=0.28)  # index finger pointing up
for i in range(3):  # three folded fingers
    block((0.1 + i * 0.44, -0.12, 0.42), (0.42, 0.86, 0.6), m=shade if i == 2 else mat, bevel=0.18)
block((-1.05, 0, -0.15), (0.55, 0.74, 1.0), rot=(0, -24, 0), bevel=0.24)  # thumb
block((0, 0, -1.4), (1.95, 0.9, 0.62), m=shade, bevel=0.2)  # cuff
cam_d = bpy.data.cameras.new("Cam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = 4.9
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (1.2, -12, 1.6)
cam.rotation_euler = (math.radians(84), 0, math.radians(5.7))
sc.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
sc.collection.objects.link(sun)
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
sc.world = world
sc.render.engine = "BLENDER_EEVEE"
try:
    sc.view_settings.view_transform = "Standard"
except Exception:
    pass
sc.render.film_transparent = True
N = 256
sc.render.resolution_x = sc.render.resolution_y = N
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(OUT)
px = np.array(img.pixels[:], dtype=np.float32).reshape(N, N, 4)
bpy.data.images.remove(img)
r = 9
a = px[:, :, 3]
pad = np.pad(a, r)
grown = np.zeros_like(a)
for dy in range(-r, r + 1):
    for dx in range(-r, r + 1):
        if dx * dx + dy * dy <= r * r:
            grown = np.maximum(grown, pad[r + dy:r + dy + N, r + dx:r + dx + N])
out = np.zeros_like(px)
out[:, :, 0], out[:, :, 1], out[:, :, 2] = INK
al = a[:, :, None]
out[:, :, :3] = np.clip(px[:, :, :3] * 1.08, 0, 1) * al + out[:, :, :3] * (1 - al)
out[:, :, 3] = np.maximum(grown, a)
res = bpy.data.images.new("hand3", N, N, alpha=True)
res.pixels = out.ravel().tolist()
res.filepath_raw = OUT
res.file_format = "PNG"
res.save()
print("HAND3 saved", OUT, "coverage", float((out[:, :, 3] > 0.5).mean()))
