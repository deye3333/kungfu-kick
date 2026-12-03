import bpy, sys, os
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "FLAT"; sh.color_type = "VERTEX"; sh.show_backface_culling = True
cam = bpy.data.objects.new("PCam", bpy.data.cameras.new("PCam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.clip_end = 2000
sc.render.image_settings.file_format = "JPEG"
for i, (x0, x1) in enumerate(((-70, 75), (75, 330))):
    cx = (x0 + x1) / 2
    cam.data.ortho_scale = (x1 - x0)
    cam.location = (cx + 40, -300, 110)
    cam.rotation_euler = (Vector((cx, 0, 22)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1800, 760 if i == 0 else 520
    sc.render.filepath = os.path.join(out, "z3_%d.jpg" % i)
    bpy.ops.render.render(write_still=True)