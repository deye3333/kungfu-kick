# STYLE v1 post-process for pieces built with the older kits (map_v2\kk2_kit.py and hand-made bmesh): brings them to the kk3 look without
# redesigning every prop: optional bevel, brighter and more saturated colours with a vertical gradient, and the ink outline as an inverted hull.
# The pieces keep their mesh groups (main / accent are tinted by the game, sign carries text, paper glows), so the game code is unchanged.
import bpy, bmesh, colorsys

INK = (0x14 / 255, 0x11 / 255, 0x2B / 255, 1.0)
PLAIN = ("sign", "paper")  # groups left exactly as they are: no bevel, no outline, no recolour


def vivid(c):
    h, s, v = colorsys.rgb_to_hsv(c[0], c[1], c[2])
    if s < 0.12:  # greys and whites: only a little brighter
        return colorsys.hsv_to_rgb(h, s, min(1.0, v * 1.1 + 0.05))
    return colorsys.hsv_to_rgb(h, min(1.0, s * 1.3 + 0.08), min(1.0, v * 1.22 + 0.1))


def stylize(objs, outline=0.15, bevel=0.0, recolour=True):
    """objs = the mesh objects of ONE piece. Returns the triangle count after the pass."""
    zs = [v.co.z for o in objs for v in o.data.vertices] or [0, 1]
    z0, z1 = min(zs), max(zs)
    span = max(z1 - z0, 1e-6)
    total = 0
    for o in objs:
        group = o.name.rsplit("__", 1)[-1]
        me = o.data
        if group not in PLAIN:
            bm = bmesh.new()
            bm.from_mesh(me)
            lay = bm.loops.layers.float_color.get("Col") or bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")  # the item meshes use a float colour attribute
            # the old kits were shown double-sided, so some shapes (tapered beams) have inward-facing windings: make every shell face outwards
            # first, otherwise a single-sided MeshPart hides the real surface and shows only the ink hull
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005)  # the item meshes come unwelded (every face on its own vertices)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            # OPEN surfaces (palm fronds, sails, flat plates: edges with a single face) cannot carry an inverted hull: seen from behind the hull
            # would cover them in ink. They get their own back faces instead (same colours), so a single-sided MeshPart shows both sides.
            is_open = any(len(e.link_faces) == 1 for e in bm.edges)
            if is_open:
                print("POST open surface, double faces instead of outline:", o.name)
                if recolour:
                    for f in bm.faces:
                        for l in f.loops:
                            r, g, b = vivid(l[lay])
                            k = 0.86 + 0.14 * (l.vert.co.z - z0) / span
                            l[lay] = (min(1, r * k), min(1, g * k), min(1, b * k), 1.0)
                dup = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
                bmesh.ops.reverse_faces(bm, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
                bm.to_mesh(me)
                bm.free()
                me.calc_loop_triangles()
                total += len(me.loop_triangles)
                continue
            if bevel > 0:
                try:
                    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
                except Exception as e:  # keep the piece unbevelled rather than lose it
                    print("POST bevel failed", o.name, e)
            bm.normal_update()
            if recolour:
                for f in bm.faces:
                    for l in f.loops:
                        c = l[lay]
                        r, g, b = vivid(c)
                        k = 0.86 + 0.14 * (l.vert.co.z - z0) / span
                        l[lay] = (min(1, r * k), min(1, g * k), min(1, b * k), 1.0)
            if outline > 0:
                fill = bm.faces[:]
                dup = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + fill)
                bm.normal_update()
                new_faces = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
                for g in dup["geom"]:
                    if isinstance(g, bmesh.types.BMVert):
                        g.co += g.normal * outline
                bmesh.ops.reverse_faces(bm, faces=new_faces)
                for f in new_faces:
                    for l in f.loops:
                        l[lay] = INK
            bm.to_mesh(me)
            bm.free()
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
    return total
