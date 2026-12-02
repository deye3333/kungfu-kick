# Xuat 2 mesh hieu ung chuan (ban kinh 1) de upload len Roblox sau: vong song (torus mong) va non gio.
# Chay headless, KHONG dung toi phien Blender dang mo:  blender -b --factory-startup -P export_vfx_meshes.py
import bpy, os
out = r"F:\KungfuKick\roblox_assets"
os.makedirs(out, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.03, major_segments=40, minor_segments=8)
bpy.context.object.name = "KKE_VongSong"
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1, radius2=0, depth=2, location=(3, 0, 0))
bpy.context.object.name = "KKE_NonGio"
done = []
for name in ("KKE_VongSong", "KKE_NonGio"):
    bpy.ops.object.select_all(action='DESELECT')
    ob = bpy.data.objects[name]
    ob.location = (0, 0, 0)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(out, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True)
    done.append([name, len(ob.data.polygons), os.path.getsize(path)])
print("EXPORTED", done)
