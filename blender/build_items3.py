# Shop items, pedestal, shelf, price tag and guide arrows in STYLE v1 (batch AC13): the meshes of build_items_v1.py (boots, balls, props) are
# built again in memory and passed through kk3_post.stylize (outward shells, vivid colours, optional bevel, ink outline). Nothing of the old
# pipeline is overwritten. Output: style3_fbx\KK3_Items.fbx, meshes "KK2_<item>__all". Prints the new size / centre for ItemData.Style3Items.
#   blender -b --factory-startup -P build_items3.py
import bpy, bmesh, os, sys, math, random, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ HLV tach 3 phan")[0])  # Mesh, make, ITEMS: boots, balls, auras, props
from kk3_post import stylize  # noqa: E402

# the item colour attribute is LINEAR (the FBX export converts it to sRGB): #FFC83D, #FFE27A and #E89E1C written as linear values
GOLD, GOLD_L, GOLD_D = (1.0, 0.577, 0.047), (1.0, 0.761, 0.195), (0.807, 0.342, 0.012)
picks = []
for name, info in ITEMS.items():
    if name.startswith("Aura_"):
        continue  # Chi effects stay as they are (thin glowing sheets)
    ob = info["obj"]
    bpy.context.scene.collection.objects.link(ob)
    me = ob.data
    if name.startswith("Arrow_"):  # style v1 guide arrows: gold #FFC83D, rounded, ink outline
        col = me.color_attributes["Col"]
        for d in col.data:
            c = d.color
            lum = (c[0] + c[1] + c[2]) / 3
            g = GOLD_D if lum < 0.35 else GOLD_L if lum > 0.8 else GOLD
            d.color = (g[0], g[1], g[2], 1.0)
    small = name.startswith("Shoe_") or name.startswith("Ball_") or name == "Shop_Tag"
    outline = 0.045 if small else 0.06 if name.startswith("Arrow_") or name == "Shop_Pedestal" else 0.08
    bevel = 0.05 if name.startswith("Shoe_") and info["tris"] <= 320 else 0.07 if name.startswith("Arrow_") else 0.05 if name in ("Shop_Pedestal", "Shop_Shelf") else 0.0
    tri = stylize([ob], outline=outline, bevel=bevel, recolour=not name.startswith("Arrow_"))
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    print("ITEM3\t%s = { size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f), tris = %d, group = \"%s\" }," % (name, s[0], s[2], s[1], -c[0], c[2], c[1], tri, info["group"]))
    ob.name = me.name = "KK2_%s__all" % name
    picks.append(ob)
bpy.ops.object.select_all(action="DESELECT")
for i, ob in enumerate(picks):
    ob.location = ((i % 8) * 12, (i // 8) * 12, 0)
    ob.select_set(True)
bpy.context.view_layer.objects.active = picks[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "style3_fbx", "KK3_Items.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "items3.blend"))
print("ITEMS3 done", len(picks))