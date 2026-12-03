# Kungfu Kick - KHAN GIA GAN VACH SUT (dot M): 3 dang nguoi xem low-poly x 5 mau ao + hang rao day thap.
#   blender -b --factory-startup -P build_crowd_v1.py   -> kk_crowd.blend ; KK_EXPORT=1 them KK_Crowd.fbx + KK_Crowd.json
# Quy uoc: don vi stud, Z len, mat TRUOC huong -Y, goc o giua hai ban chan (tam day). Nguoi cao ~5.3 stud. Khong mat that, khong so ao, khong logo.
# Mau that trong vertex color (MeshPart de mau trang). Moi nguoi toi da 150 tam giac.
#   NguoiXem_A_<mau>  dung, hai tay buong          NguoiXem_B_<mau>  dung, hai tay chap truoc nguc (vo tay)
#   NguoiXem_C_<mau>  gio hai tay chu V (reo)       RaoDay            mot doan rao day dai 12 stud: 2 coc + 2 day
import bpy, math, os, json, random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ GIAY")[0])

OUT_BLEND = os.path.join(HERE, "kk_crowd.blend")
OUT_FBX = r"F:\KungfuKick\roblox_assets\KK_Crowd.fbx"
OUT_JSON = r"F:\KungfuKick\roblox_assets\KK_Crowd.json"
SHIRTS = [("do", "E5383B"), ("xanh", "39B6FF"), ("vang", "FFC531"), ("la", "4BE36A"), ("tim", "8B6CFF")]
SKINS = ["FFD9A8", "E8B98A", "C99267", "FFD9A8", "E8B98A"]
HAIRS = ["3A2618", "20242F", "5C3A1E", "8A5A34", "20242F"]
PANTS = hexc("1B2440")

def limb(m, a, b, w, col):
    """hop dai tu diem a toi diem b, canh w"""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    m.box(tuple((a + b) / 2), (w, w, L), col, rot=[math.degrees(r) for r in rot])

def person(pose, shirt, skin, hair):
    m = Mesh()
    sh, sk, hr = hexc(shirt), hexc(skin), hexc(hair)
    for sx in (-1, 1):
        m.box((sx * 0.5, 0, 1.0), (0.9, 0.9, 2.0), PANTS)                      # chan
    m.box((0, 0, 3.0), (2.0, 1.0, 2.0), sh, top=hexc(shirt, 1.12))             # than
    m.box((0, 0, 4.65), (1.25, 1.2, 1.25), sk)                                 # dau (khong ve mat)
    m.box((0, 0.08, 5.2), (1.33, 1.3, 0.4), hr)                                # toc
    for sx in (-1, 1):
        sho = (sx * 1.4, 0, 3.75)
        if pose == "A":      # buong tay
            el, hand = (sx * 1.45, 0, 2.6), (sx * 1.45, -0.05, 1.9)
        elif pose == "B":    # chap tay truoc nguc
            el, hand = (sx * 1.35, -0.75, 3.05), (sx * 0.28, -1.05, 3.45)
        else:                # gio tay chu V
            el, hand = (sx * 1.9, 0, 4.7), (sx * 2.2, -0.05, 5.75)
        limb(m, sho, el, 0.8, sh)
        limb(m, el, hand, 0.72, sk)
    return m

for pose in ("A", "B", "C"):
    for i, (key, shirt) in enumerate(SHIRTS):
        make("NguoiXem_%s_%s" % (pose, key), person(pose, shirt, SKINS[i], HAIRS[i]), "nguoi xem dang %s ao %s, goc o giua hai ban chan, mat truoc -Y" % (pose, key))

m = Mesh()       # hang rao day thap: 2 coc go (o x = -6 va x = 0) + 2 day do chay suot 12 stud
for x in (-6, 0):
    m.box((x, 0, 1.25), (0.45, 0.45, 2.5), hexc("8A5A34")); m.box((x, 0, 2.6), (0.62, 0.62, 0.22), hexc("FFC531"))
for z in (1.25, 2.1):
    m.box((0, 0, z), (12, 0.14, 0.14), hexc("E5383B"))
make("RaoDay", m, "doan rao day thap dai 12 stud doc truc X, goc o tam day")

sc = bpy.context.scene
col = bpy.data.collections.new("KHAN_GIA"); sc.collection.children.link(col)
for i, (name, info) in enumerate(ITEMS.items()):
    col.objects.link(info["obj"])
    info["obj"].location = ((i % 5) * 6, (i // 5) * 6, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
if os.environ.get("KK_EXPORT", "0") == "1":
    bpy.ops.object.select_all(action='DESELECT')
    for i, (name, info) in enumerate(ITEMS.items()):
        ob = info["obj"]; ob.location = ((i % 5) * 20, (i // 5) * 20, 0); ob.select_set(True)
    bpy.context.view_layer.objects.active = next(iter(ITEMS.values()))["obj"]
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, global_scale=0.01, colors_type='SRGB', mesh_smooth_type='OFF')
report = {"items": {n: {k: v for k, v in i.items() if k != "obj"} for n, i in ITEMS.items()}, "tris_total": sum(i["tris"] for i in ITEMS.values())}
json.dump(report, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("KK_CROWD", len(ITEMS), "mesh", report["tris_total"], "tris; max", max(i["tris"] for i in ITEMS.values()))
