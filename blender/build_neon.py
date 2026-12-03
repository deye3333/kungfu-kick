# Kungfu Kick: neon markers for every "stand here" interaction spot (batch AC7 supplement).
# Run: blender.exe -b --factory-startup -P build_neon.py  -> neon.blend + neon_fbx/KK2_Neon.fbx (ONE file, three pieces, group "paper" = Neon)
#   NeonRing: a full ring of radius 2 (thin tube, 0.2 across, 0.16 tall): the steady base line of a round spot
#   NeonArc:  two opposite 50-degree arcs on the same radius, a little thicker: the bright part that runs around the ring
#             (two arcs so the mesh is centred on the ring centre and can simply be turned about it)
#   NeonBar:  a bar 1 x 0.2 x 0.16: stretched along its length for the edges and the runners of a rectangular zone
# In the game a ring of radius r is this mesh scaled by r / 2 in X and Z (the height stays), so the line width is 0.15 .. 0.25 for r = 1.5 .. 2.5.
import bpy, bmesh, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "neon_fbx")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
R = 2.0


def tube(b, a0, a1, n, half_w, h):
    """square-section tube along the circle of radius R from angle a0 to a1 (closed with caps when it is not a full turn)"""
    full = abs((a1 - a0) - 2 * math.pi) < 1e-6
    rings = []
    steps = n if full else n + 1
    for i in range(steps):
        a = a0 + (a1 - a0) * i / n
        ca, sa = math.cos(a), math.sin(a)
        rings.append([b.verts.new(((R + dr) * ca, (R + dr) * sa, z)) for dr, z in ((-half_w, 0), (half_w, 0), (half_w, h), (-half_w, h))])
    count = n if full else n
    for i in range(count):
        p, q = rings[i], rings[(i + 1) % len(rings)]
        for e in range(4):
            b.faces.new((p[e], p[(e + 1) % 4], q[(e + 1) % 4], q[e]))
    if not full:
        b.faces.new(rings[0])
        b.faces.new(list(reversed(rings[-1])))


def finish(name, b):
    lay = b.loops.layers.color.new("Col")
    for f in b.faces:
        for l in f.loops:
            l[lay] = (1, 1, 1, 1)
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    me = bpy.data.meshes.new("KK2_%s__paper" % name)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


b = bmesh.new()
tube(b, 0, 2 * math.pi, 40, 0.1, 0.16)
ring = finish("NeonRing", b)
b = bmesh.new()
half = math.radians(25)
for mid in (0.0, math.pi):
    tube(b, mid - half, mid + half, 8, 0.15, 0.24)
arc = finish("NeonArc", b)
b = bmesh.new()
v = [b.verts.new((x, y, z)) for z in (0, 0.16) for x, y in ((-0.5, -0.1), (0.5, -0.1), (0.5, 0.1), (-0.5, 0.1))]
for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
    b.faces.new([v[i] for i in q])
bar = finish("NeonBar", b)
objs = [ring, arc, bar]
tris = 0
for o in objs:
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
    o.select_set(True)
bpy.context.view_layer.objects.active = ring
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "KK2_Neon.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")
arc.location.x, bar.location.x = 6, 12
print("NEON tris", tris, [tuple(round(d, 2) for d in o.dimensions) for o in objs])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "neon.blend"))
