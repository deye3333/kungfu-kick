# Chay nen: blender.exe -b --python export_u1.py -- <thu muc ra>
# Dung tat ca cac mon cua map ban 2 (phan U1), luu kk_map_v2.blend va xuat moi mon 1 file FBX.
# Trong moi FBX, moi nhom vat lieu la 1 mesh rieng ten KK2_<mon>__<nhom>.
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kk2_pieces as P

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "out")
os.makedirs(os.path.join(OUT, "fbx"), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
report = {}
x = 0.0
for name, fn, kw in P.PIECES:
    objs = fn(name=name, **kw)
    info = {}
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for o in objs:
        o.data.calc_loop_triangles()
        info[o["kk_mat"]] = len(o.data.loop_triangles)
        for v in o.data.vertices:
            for i in range(3):
                lo[i] = min(lo[i], v.co[i]); hi[i] = max(hi[i], v.co[i])
    report[name] = dict(tris=info, total=sum(info.values()),
                        size_xyz=[round(hi[i] - lo[i], 2) for i in range(3)],
                        min_xyz=[round(v, 2) for v in lo], max_xyz=[round(v, 2) for v in hi])
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "fbx", "KK2_%s.fbx" % name), use_selection=True,
                             object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01,
                             colors_type="SRGB", mesh_smooth_type="FACE")
    for o in objs:          # xep hang ngang trong file .blend de de xem
        o.location.x = x + (hi[0] - lo[0]) / 2
    x += (hi[0] - lo[0]) + 8
with open(os.path.join(OUT, "kk_map_v2_report.json"), "w") as f:
    json.dump(report, f, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "kk_map_v2.blend"))
for k, v in report.items():
    print("KK2", k, v["total"], v["size_xyz"])
print("KK2 TOTAL", sum(v["total"] for v in report.values()))
