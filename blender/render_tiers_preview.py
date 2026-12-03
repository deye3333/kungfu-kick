# Quick review renders of train_tiers.blend (Workbench, vertex colours): blender -b train_tiers.blend -P render_tiers_preview.py -- <out dir>
import bpy, sys, os, math
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "VERTEX"
sc.display.shading.show_shadows = True
sc.display.shading.show_cavity = True
cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 85


def shot(name, cx, cz, width, res):
    cam.data.ortho_scale = width
    cam.location = (cx + width * 0.12, -40, cz + 9)
    look = (cx, 0, cz)
    d = [look[i] - cam.location[i] for i in range(3)]
    from mathutils import Vector
    cam.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(out, name)
    bpy.ops.render.render(write_still=True)


shot("walls_4_8.jpg", 36 + 19, 3.4, 49, (1900, 520))
shot("walls_9_13.jpg", 36 + 9.5 * 5 + 19, 3.4, 49, (1900, 520))
shot("balls_4_13.jpg", 36 + 95 + 13.5, 0.75, 31, (1900, 260))
print("PREVIEW done")
