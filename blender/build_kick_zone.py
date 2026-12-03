# Kungfu Kick: KICK ZONE (batch AB): one thin tiled slab across the start of the kick lane, replacing the round Kick Spot disc.
# Run:  blender.exe -b --factory-startup -P build_kick_zone.py   -> kick_zone.blend + kick_zone_fbx/KK2_KickZone.fbx
# 100 studs wide (the lane width, Balance.Wall.Width) x 10 deep x 0.2 thick; square tiles of 2.5 studs in two warm tones;
# a white line along the front edge (+Y in Blender = towards the lane). Origin = centre of the base. One mesh, vertex colours.
import bpy, bmesh, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "kick_zone_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
W, D, T, TILE, LINE = 34.0, 6.0, 0.2, 1.0, 0.4  # batch AD1: a small pad with five kick spots (was 100 x 10)
SPOTS, SPOT_R = (-14.0, -7.0, 0.0, 7.0, 14.0), 2.0
import math
ORANGE, TAN, WHITE, EDGE = (0xFF, 0x9F, 0x43), (0xF2, 0xC2, 0x7C), (0xF7, 0xFF, 0xF2), (0x14, 0x11, 0x2B)  # style v1 colours, ink sides

b = bmesh.new()
lay = b.loops.layers.color.new("Col")


def quad(pts, col, s=1.0):
    f = b.faces.new([b.verts.new(p) for p in pts])
    for l in f.loops:
        l[lay] = (col[0] / 255 * s, col[1] / 255 * s, col[2] / 255 * s, 1.0)


nx, ny = int(W / TILE), int(D / TILE)
for i in range(nx):
    for j in range(ny):
        x0, y0 = -W / 2 + i * TILE, -D / 2 + j * TILE
        x1, y1 = x0 + TILE, y0 + TILE
        if j == ny - 1:
            y1 -= LINE  # the last row stops at the white line
        col = ORANGE if (i + j) % 2 == 0 else TAN
        quad([(x0, y0, T), (x1, y0, T), (x1, y1, T), (x0, y1, T)], col, 0.97 + 0.06 * ((i * 3 + j * 5) % 3) / 2)
# white line along the front edge, a hair above the tiles so it reads as paint with a little body
yl0, yl1, zt = D / 2 - LINE, D / 2, T + 0.03
quad([(-W / 2, yl0, zt), (W / 2, yl0, zt), (W / 2, yl1, zt), (-W / 2, yl1, zt)], WHITE)
quad([(-W / 2, yl0, T), (W / 2, yl0, T), (W / 2, yl0, zt), (-W / 2, yl0, zt)], WHITE, 0.85)
# batch AD1: chalk border on the other three edges and a chalk ring at every kick spot (the activation radius)
quad([(-W / 2, -D / 2, zt), (W / 2, -D / 2, zt), (W / 2, -D / 2 + 0.3, zt), (-W / 2, -D / 2 + 0.3, zt)], WHITE)
for sx in (-1, 1):
    xa, xb = sorted((sx * W / 2, sx * (W / 2 - 0.3)))
    quad([(xa, -D / 2, zt), (xb, -D / 2, zt), (xb, D / 2, zt), (xa, D / 2, zt)], WHITE)
for cx in SPOTS:
    n = 20
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r0, r1 = SPOT_R - 0.22, SPOT_R
        quad([(cx + r0 * math.cos(a0), r0 * math.sin(a0), zt), (cx + r1 * math.cos(a0), r1 * math.sin(a0), zt), (cx + r1 * math.cos(a1), r1 * math.sin(a1), zt), (cx + r0 * math.cos(a1), r0 * math.sin(a1), zt)], WHITE)
# sides and bottom
quad([(-W / 2, -D / 2, 0), (W / 2, -D / 2, 0), (W / 2, -D / 2, T), (-W / 2, -D / 2, T)], EDGE)
quad([(W / 2, D / 2, 0), (-W / 2, D / 2, 0), (-W / 2, D / 2, zt), (W / 2, D / 2, zt)], WHITE, 0.8)
quad([(-W / 2, D / 2, 0), (-W / 2, -D / 2, 0), (-W / 2, -D / 2, T), (-W / 2, D / 2, T)], EDGE)
quad([(W / 2, -D / 2, 0), (W / 2, D / 2, 0), (W / 2, D / 2, T), (W / 2, -D / 2, T)], EDGE)
quad([(-W / 2, D / 2, 0), (W / 2, D / 2, 0), (W / 2, -D / 2, 0), (-W / 2, -D / 2, 0)], EDGE, 0.7)
bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
me = bpy.data.meshes.new("KK2_KickZone__plaster")
b.to_mesh(me)
b.free()
ob = bpy.data.objects.new(me.name, me)
bpy.context.scene.collection.objects.link(ob)
m = bpy.data.materials.new("M_KickZone")
m.use_nodes = True
try:
    attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    m.node_tree.links.new(attr.outputs["Color"], m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
except Exception:
    pass
me.materials.append(m)
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
me.calc_loop_triangles()
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK3_KickZone.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "kick_zone.blend"))
print("KICKZONE tris", len(me.loop_triangles), "size", W, D, T)
