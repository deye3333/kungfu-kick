import bpy, sys, os
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "VERTEX"
sc.display.shading.show_backface_culling = True
sc.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
cam.data.clip_end = 2000
sc.render.image_settings.file_format = "JPEG"
sc.render.film_transparent = False
if sc.world is None:
    sc.world = bpy.data.worlds.new("W")
sc.world.color = (0.55, 0.8, 0.95)
xs = [o.location.x for o in bpy.data.objects if o.type == "MESH"]
x0, x1 = min(xs) - 16, max(xs) + 16
n = 3
w = (x1 - x0) / n
for i in range(n):
    cx = x0 + w * (i + 0.5)
    cam.data.ortho_scale = w
    cam.location = (cx + 40, -220, 90)
    cam.rotation_euler = (Vector((cx, 0, 8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1900, 420
    sc.render.filepath = os.path.join(out, "style3_%d.jpg" % (i + 1))
    bpy.ops.render.render(write_still=True)
print("PREVIEW done")