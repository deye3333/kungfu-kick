# Kungfu Kick: start area pieces (batch AC3). Run: blender.exe -b --factory-startup -P build_start_area.py
#   -> start_area.blend + start_area_fbx/KK2_StartArea.fbx (ONE file: KK2_StartPlaza__plaster, KK2_SellKiosk__<group>)
# StartPlaza: the paved walkways of the new start area as ONE thin mesh, in LANE coordinates (Blender x = lane x, Blender y = lane d):
#   the wide strip behind the kick zone, the flanks of the kick zone (Coach, Shrine, Shop), the aisles between the five mini pitches
#   (one row) and the path behind them. 0.12 thick, two-tone paving tiles of 4 studs.
# SellKiosk: the small sell counter that stands in a corner of every mini pitch (origin at the centre of the base, front towards -Y).
import bpy, bmesh, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "map_v2"))
from kk2_kit import Kit, C  # noqa: E402

OUT = os.path.join(HERE, "start_area_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------- StartPlaza (numbers match src/shared/TeamConfig.lua and MapV2.Layout)
T, TILE = 0.12, 4.0
A, B, EDGE = (0xF0, 0xC2, 0x7A), (0xE3, 0xAE, 0x62), (0xB8, 0x86, 0x48)  # style v1: sand path, two tones
RECTS = [  # (x0, x1, d0, d1)   batch AC7: five pitches in ONE row (scaled 0.8: 44.8 wide x 39 deep, gates at d = -40),
    # each with its training spot and sell kiosk in front of the front fence (13.4 deep), then a 16-stud open strip to the kick zone
    (-126, 126, -40, -10),  # the clusters in front of the gates + the open strip
    (-112, -50, -10, 22), (50, 112, -10, 22),  # flanks of the kick zone: Coach and Shrine on the left, Shop on the right
    (-28.4, -22.4, -80, -40), (22.4, 28.4, -80, -40), (-79.2, -73.2, -80, -40), (73.2, 79.2, -80, -40),  # aisles between the pitches
    (-126, 126, -86, -80),  # path behind the row
]
b = bmesh.new()
lay = b.loops.layers.color.new("Col")


def quad(pts, col, s=1.0):
    f = b.faces.new([b.verts.new(p) for p in pts])
    for l in f.loops:
        l[lay] = (col[0] / 255 * s, col[1] / 255 * s, col[2] / 255 * s, 1.0)


for x0, x1, d0, d1 in RECTS:
    nx, nd = max(1, round((x1 - x0) / TILE)), max(1, round((d1 - d0) / TILE))
    for i in range(nx):
        for j in range(nd):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            da, db = d0 + (d1 - d0) * j / nd, d0 + (d1 - d0) * (j + 1) / nd
            gi, gj = int(math.floor(xa / TILE + 0.5)), int(math.floor(da / TILE + 0.5))
            quad([(xa, da, T), (xb, da, T), (xb, db, T), (xa, db, T)], A if (gi + gj) % 2 == 0 else B, 0.97 + 0.06 * ((gi * 3 + gj * 5) % 3) / 2)
    quad([(x0, d0, 0), (x1, d0, 0), (x1, d0, T), (x0, d0, T)], EDGE)
    quad([(x1, d1, 0), (x0, d1, 0), (x0, d1, T), (x1, d1, T)], EDGE)
    quad([(x0, d1, 0), (x0, d0, 0), (x0, d0, T), (x0, d1, T)], EDGE)
    quad([(x1, d0, 0), (x1, d1, 0), (x1, d1, T), (x1, d0, T)], EDGE)
bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
me = bpy.data.meshes.new("KK2_StartPlaza__plaster")
b.to_mesh(me)
b.free()
plaza = bpy.data.objects.new(me.name, me)
bpy.context.scene.collection.objects.link(plaza)
lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
print("START plaza bbox", [round(v, 2) for v in lo], [round(v, 2) for v in hi], "centre d", (lo[1] + hi[1]) / 2)


# ---------------------------------------------------------------- SellKiosk
def kiosk():
    k = Kit("SellKiosk", seed=301)
    k.box("wood", C["wood_d"], (0, 0, 0.15), (4.2, 2.6, 0.3))
    k.box("wood", C["wood"], (0, -0.5, 1.3), (4.0, 1.2, 2.0))  # counter
    k.box("wood", C["wood_l"], (0, -0.6, 2.4), (4.4, 1.7, 0.25))
    for sx in (-1, 1):
        k.box("wood", C["wood_d"], (sx * 1.9, 0.9, 2.6), (0.3, 0.3, 5.0))
        k.box("wood", C["wood_d"], (sx * 1.9, -1.0, 3.6), (0.24, 0.24, 2.4))
    k.box("wood", C["wood"], (0, 0.9, 2.2), (3.8, 0.2, 4.2))  # back board
    for i in range(5):  # striped awning sloping to the front
        col = C["red_cloth"] if i % 2 == 0 else C["cream"]
        k.seg("fabric", col, (-1.76 + i * 0.88, 1.1, 5.3), (-1.76 + i * 0.88, -1.6, 4.5), 0.88, 0.14)
    k.box("gold", C["gold"], (0, -1.16, 1.5), (1.5, 0.12, 0.9))  # coin plate on the counter front
    k.cyl("gold", C["gold"], (-1.2, -0.6, 2.52), 0.36, 0.36, 0.5, n=8)  # stack of coins
    k.box("wood", C["wood_l"], (1.1, -0.5, 2.9), (1.1, 0.9, 0.8))  # cash box
    k.box("gold", C["gold"], (1.1, -0.96, 2.9), (0.3, 0.06, 0.3))
    return k.finish()


def pitch_sign():
    """small capacity sign fixed to the front fence beside the gate (the game writes "n/11" on the dark board)"""
    k = Kit("PitchSign", seed=302)
    k.box("wood", C["wood_d"], (0, 0.15, 1.6), (0.3, 0.3, 3.2))
    k.box("wood", C["wood"], (0, 0, 3.3), (3.4, 0.3, 1.9))
    k.box("sign", (26, 30, 48), (0, -0.12, 3.3), (3.0, 0.14, 1.5))
    k.box("gold", C["gold"], (0, -0.05, 4.3), (3.6, 0.36, 0.16))
    k.box("gold", C["gold"], (0, -0.05, 2.3), (3.6, 0.36, 0.16))
    return k.finish()


def zone_edge():
    """glowing white bar along the front edge of the kick zone (100 studs, lane coordinates: centred on the origin)"""
    k = Kit("KickZoneEdge", seed=303)
    k.box("paper", (255, 255, 255), (0, 0, 0.14), (100.0, 0.5, 0.28))
    return k.finish()


kobjs = []  # batch AC8: the kiosk and the pitch sign are now style v1 pieces (build_style3.py); this file only builds the paving
tris = 0
for o in [plaza] + kobjs:
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
    m = bpy.data.materials.new("M_" + o.name)
    m.use_nodes = True
    try:
        attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        m.node_tree.links.new(attr.outputs["Color"], m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    except Exception:
        pass
    o.data.materials.append(m)
bpy.ops.object.select_all(action="DESELECT")
for o in [plaza] + kobjs:
    o.select_set(True)
bpy.context.view_layer.objects.active = plaza
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK2_StartArea.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
for o in kobjs:
    o.location.x = 120
print("START tris", tris, "plaza tris", len(plaza.data.loop_triangles))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "start_area.blend"))
