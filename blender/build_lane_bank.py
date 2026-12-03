# Kungfu Kick: raised earth banks on both sides of the kick lane (batch AC4). Run: blender.exe -b --factory-startup -P build_lane_bank.py
#   -> lane_bank.blend + lane_bank_fbx/KK2_LaneBank.fbx (ONE file: KK2_LaneBank__<group>, KK2_LaneBankEnd__<group>)
# The lane itself keeps its height. LaneBank is ONE repeatable 40-stud segment holding BOTH banks (x = lane x, y = along the lane, centred on 0):
#   foot of the slope at |x| = 52 (lane edge at 50, wall frame posts reach 51.8), gentle earth slope up to the crest at |x| = 60, 7 studs high,
#   flat grass top from 60 to 126 (stands, flags and the club zone props stand on it), earth slope down behind to |x| = 134.
# LaneBankEnd: the ramp that starts the banks (10 studs long, from height 0 up to 7), also both sides in one mesh.
import bpy, bmesh, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "lane_bank_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
H, FOOT, CREST, TOP, BACK, SEG, RAMP = 7.0, 52.0, 60.0, 126.0, 134.0, 40.0, 10.0
# STYLE v1 (batch AC10): grass #5FCB45 / #52BC3B in 10-stud stripes, warm cartoon earth, an ink line along the crest and the foot
GRASS, GRASS2, EARTH, EARTH_D = (0x5F, 0xCB, 0x45), (0x52, 0xBC, 0x3B), (0xD9, 0x95, 0x5A), (0xB8, 0x74, 0x3F)
INK = (0x14, 0x11, 0x2B)


def build(name, y0, y1, h0, h1):
    """both banks between y0 and y1; height h0 at y0 and h1 at y1"""
    meshes = {}
    for group in ("leaf", "stone"):
        b = bmesh.new()
        b.loops.layers.color.new("Col")
        meshes[group] = b

    def quad(group, pts, col, s=1.0):
        b = meshes[group]
        lay = b.loops.layers.color["Col"]
        f = b.faces.new([b.verts.new(p) for p in pts])
        for l in f.loops:
            l[lay] = (col[0] / 255 * s, col[1] / 255 * s, col[2] / 255 * s, 1.0)

    n = 4  # strips along the lane, for a little colour variation
    for sx in (-1, 1):
        for i in range(n):
            ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            ha, hb = h0 + (h1 - h0) * i / n, h0 + (h1 - h0) * (i + 1) / n
            mid_a, mid_b = ha * 0.45, hb * 0.45
            # lane-side slope in two bands (darker earth at the foot), then the grass top, then the slope behind
            quad("stone", [(sx * FOOT, ya, 0), (sx * FOOT, yb, 0), (sx * (FOOT + 3.2), yb, mid_b), (sx * (FOOT + 3.2), ya, mid_a)], EARTH_D, 0.95 + 0.1 * (i % 2))
            quad("stone", [(sx * (FOOT + 3.2), ya, mid_a), (sx * (FOOT + 3.2), yb, mid_b), (sx * CREST, yb, hb), (sx * CREST, ya, ha)], EARTH, 0.95 + 0.1 * ((i + 1) % 2))
            quad("leaf", [(sx * CREST, ya, ha), (sx * CREST, yb, hb), (sx * (CREST + 1.2), yb, hb), (sx * (CREST + 1.2), ya, ha)], GRASS2)  # grass lip
            quad("stone", [(sx * (CREST - 0.35), ya, ha - 0.24 * (ha > 0.4)), (sx * (CREST - 0.35), yb, hb - 0.24 * (hb > 0.4)), (sx * (CREST + 0.02), yb, hb + 0.02), (sx * (CREST + 0.02), ya, ha + 0.02)], INK)  # ink line under the grass lip
            quad("leaf", [(sx * (CREST + 1.2), ya, ha), (sx * (CREST + 1.2), yb, hb), (sx * TOP, yb, hb), (sx * TOP, ya, ha)], GRASS if i % 2 == 0 else GRASS2)
            quad("stone", [(sx * TOP, ya, ha), (sx * TOP, yb, hb), (sx * BACK, yb, 0), (sx * BACK, ya, 0)], EARTH)
        for y, h in ((y0, h0), (y1, h1)):  # end faces (seen only where the banks start and stop)
            if h > 0.01:
                quad("stone", [(sx * FOOT, y, 0), (sx * CREST, y, h), (sx * TOP, y, h), (sx * BACK, y, 0)], EARTH_D)
    objs = []
    for group, b in meshes.items():
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        me = bpy.data.meshes.new("KK2_%s__%s" % (name, group))
        b.to_mesh(me)
        b.free()
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        m = bpy.data.materials.new("M_" + me.name)
        m.use_nodes = True
        try:
            attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            m.node_tree.links.new(attr.outputs["Color"], m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
        except Exception:
            pass
        me.materials.append(m)
        objs.append(ob)
    return objs


seg = build("LaneBank", -SEG / 2, SEG / 2, H, H)
end = build("LaneBankEnd", -RAMP / 2, RAMP / 2, 0.0, H)
far = build("LaneBankLong", -1000.0, 1000.0, H, H)  # batch AD1: one long piece per 2,000 studs, always present far ahead
allobjs = seg + end + far
tris = 0
for o in allobjs:
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
bpy.ops.object.select_all(action="DESELECT")
for o in allobjs:
    o.select_set(True)
bpy.context.view_layer.objects.active = allobjs[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK3_LaneBank.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
for o in end:
    o.location.y = -40
print("BANK tris", tris)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "lane_bank.blend"))
