# Kungfu Kick, STYLE v1 "Stylized & Cartoon" shape kit (batch AC8). Used by the build_style3_*.py scripts (Blender, headless).
# Rules of the style, all applied here:
#   * rounded, chunky shapes: every box and cylinder is bevelled (15-25% of its smallest side);
#   * ink outline as an INVERTED HULL inside the same mesh: every face is duplicated, pushed out along the vertex normals by `outline`
#     studs, flipped and painted ink #14112B. The MeshPart must NOT be DoubleSided in the game (back faces are culled, so only the
#     silhouette of the hull shows). Small far-away things (clouds, crowds) pass outline=0;
#   * colour is vertex colour only (MeshPart.Color stays white): a vertical gradient per shape (bottom 22% darker than the top) and
#     upward faces 5% brighter; no photo textures;
#   * one mesh per piece ("KK2_<piece>__all", SmoothPlastic). Glowing bits go to a second mesh "KK2_<piece>__paper" (Neon) without outline.
# 1 Blender unit = 1 stud, Z up, the front of a piece faces -Y, the origin is the centre of the base.
import bpy, bmesh, math
from mathutils import Vector, Matrix

INK = (0x14, 0x11, 0x2B)
PAL = dict(
    grass=(0x5F, 0xCB, 0x45), grass2=(0x52, 0xBC, 0x3B), pitch=(0x6A, 0xD9, 0x4F), pitch2=(0x5C, 0xCB, 0x43), chalk=(0xF7, 0xFF, 0xF2),
    sand=(0xF0, 0xC2, 0x7A), sand2=(0xE3, 0xAE, 0x62), wood=(0xC9, 0x7A, 0x3D), wood_d=(0x8E, 0x4E, 0x25), plaster=(0xFF, 0xF1, 0xD6), stone=(0xB9, 0xC3, 0xD1),
    roof_red=(0xE8, 0x47, 0x3D), roof_teal=(0x2B, 0xB3, 0xA8), gold=(0xFF, 0xC8, 0x3D), brick=(0xF2, 0x8A, 0x52), brick2=(0xE2, 0x73, 0x3F), mortar=(0xFF, 0xE9, 0xC9),
    leaf=(0x4F, 0xC2, 0x4A), leaf2=(0x3B, 0xAA, 0x3E), bark=(0x9A, 0x5A, 0x2E), lantern=(0xFF, 0x5A, 0x4E), cream=(0xFF, 0xF8, 0xEA), ink=INK,
    zone=(0xFF, 0x9F, 0x43), zone2=(0xF2, 0xC2, 0x7C), blossom=(0xFF, 0xA8, 0xC8), blossom2=(0xF2, 0x86, 0xB0), bamboo=(0x8F, 0xD1, 0x4F), bamboo2=(0x6F, 0xB8, 0x3C),
    navy=(0x2A, 0x3A, 0x7A), white=(0xFF, 0xFF, 0xFF), stone_d=(0x8C, 0x97, 0xAA), red=(0xE8, 0x47, 0x3D),
)


class Kit3:
    def __init__(self, name, outline=0.08):
        self.name = name
        self.outline = outline
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.color.new("Col")
        self.extra = {}  # extra meshes by group name, flat colour, no outline: "paper" (Neon) and "sign" (the game writes text on it)
        self.shapes = []  # per shape: (faces, colour) painted at finish
        self.flats = []  # flat ground polygons (points, colour): added after the outline hull, so they get no outline and no gradient

    # ---------------------------------------------------------------- helpers
    def _absorb(self, tmp, col, M=None, glow=False):
        """moves the geometry of a temporary bmesh into the piece; remembers its faces and colour"""
        if M is not None:
            bmesh.ops.transform(tmp, matrix=M, verts=tmp.verts[:])
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        group = "paper" if glow is True else glow  # glow may also be a group name such as "sign"
        target = self.bm
        if group:
            if group not in self.extra:
                self.extra[group] = bmesh.new()
                self.extra[group].loops.layers.color.new("Col")
            target = self.extra[group]
        before = len(target.faces)
        target.from_mesh(me)
        bpy.data.meshes.remove(me)
        target.faces.ensure_lookup_table()
        faces = target.faces[before:]
        if group:
            lay = target.loops.layers.color["Col"]
            for f in faces:
                for l in f.loops:
                    l[lay] = (col[0] / 255, col[1] / 255, col[2] / 255, 1)
        else:
            self.shapes.append((faces, col))
        return faces

    @staticmethod
    def _frame(p0, p1):
        """matrix whose Z axis runs from p0 to p1 (origin at p0)"""
        p0, p1 = Vector(p0), Vector(p1)
        z = (p1 - p0).normalized()
        x = z.cross(Vector((0, 0, 1)))
        if x.length < 1e-4:
            x = Vector((1, 0, 0))
        x.normalize()
        y = z.cross(x)
        M = Matrix((x, y, z)).transposed().to_4x4()
        M.translation = p0
        return M, (p1 - p0).length

    # ---------------------------------------------------------------- primitives
    def box(self, col, c, s, bevel=0.2, seg=1, rz=0.0, top=1.0, glow=False):
        """rounded box, centre c, size s; top < 1 tapers the upper face; bevel = fraction of the smallest side"""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            k = top if v.co.z > 0 else 1.0
            v.co = Vector((v.co.x * s[0] * k, v.co.y * s[1] * k, v.co.z * s[2]))
        if bevel > 0:
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=min(s) * bevel, segments=seg, affect="EDGES", profile=0.5)
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, "Z")
        return self._absorb(tmp, col, M, glow)

    def cyl(self, col, c, r0, r1, h, n=10, bevel=0.2, glow=False):
        """upright rounded cylinder / cone frustum, base centre c"""
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=n, radius1=r0, radius2=max(r1, 0.001), depth=h)
        bmesh.ops.translate(tmp, vec=(0, 0, h / 2), verts=tmp.verts[:])
        if bevel > 0 and r1 > 0.05:
            rim = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5]
            bmesh.ops.bevel(tmp, geom=rim, offset=min(r0, r1, h) * bevel, segments=1, affect="EDGES", profile=0.5)
        return self._absorb(tmp, col, Matrix.Translation(Vector(c)), glow)

    def rod(self, col, p0, p1, r0, r1=None, n=8, bevel=0.2):
        """rounded cylinder between two points"""
        M, length = self._frame(p0, p1)
        tmp = bmesh.new()
        r1 = r0 if r1 is None else r1
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=n, radius1=r0, radius2=max(r1, 0.001), depth=length)
        bmesh.ops.translate(tmp, vec=(0, 0, length / 2), verts=tmp.verts[:])
        if bevel > 0 and r1 > 0.05:
            rim = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5]
            bmesh.ops.bevel(tmp, geom=rim, offset=min(r0, r1) * bevel, segments=1, affect="EDGES", profile=0.5)
        return self._absorb(tmp, col, M)

    def beam(self, col, p0, p1, w, h, bevel=0.2):
        """rounded box between two points (w across, h tall in its own frame)"""
        M, length = self._frame(p0, p1)
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * w, v.co.y * h, (v.co.z + 0.5) * length))
        if bevel > 0:
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=min(w, h, length) * bevel, segments=1, affect="EDGES", profile=0.5)
        return self._absorb(tmp, col, M)

    def ball(self, col, c, r, squash=(1, 1, 1), sub=2, glow=False):
        """round blob (leaf crowns, clouds, knobs)"""
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * r * squash[0], v.co.y * r * squash[1], v.co.z * r * squash[2]))
        return self._absorb(tmp, col, Matrix.Translation(Vector(c)), glow)

    def roof(self, col, c, w, d, rise, lift=1.0, thick=0.7, n=6, ridge=None):
        """chunky curved roof: ridge along X at height c.z + rise, eaves flaring out and lifting at the ends (cartoon upturned corners).
        w = length along X, d = total depth along Y; a rounded slab swept over a curve on both sides."""
        cx, cy, cz = c
        for side in (-1, 1):
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                # profile: from the ridge (t = 0) down to the eave (t = 1), concave like a pagoda roof
                def pt(t):
                    y = side * (d / 2) * t
                    z = cz + rise * (1 - t) ** 1.6 + lift * 0.25 * t * t
                    return y, z
                (y0, z0), (y1, z1) = pt(t0), pt(t1)
                grow = 1 + 0.06 * t1
                self.beam(col, (cx, cy + y0, z0), (cx, cy + y1, z1), w * grow, thick, bevel=0.25)
        if ridge is not None:
            self.box(ridge, (cx, cy, cz + rise + thick * 0.2), (w * 1.02, thick * 1.5, thick * 1.2), bevel=0.3)
        for sx in (-1, 1):  # upturned corner horns
            for sy in (-1, 1):
                p0 = (cx + sx * w * 0.5, cy + sy * d * 0.46, cz + lift * 0.2)
                p1 = (cx + sx * (w * 0.5 + lift * 0.9), cy + sy * (d * 0.5 + lift * 0.5), cz + lift * 1.1)
                self.rod(col, p0, p1, thick * 0.45, thick * 0.12, n=6, bevel=0)

    def flat(self, col, pts):
        """flat polygon lying on the ground (grass stripes, chalk lines): counter-clockwise seen from above; no outline, no gradient"""
        self.flats.append(([Vector(p) for p in pts], col))

    def line(self, col, p0, p1, w, z):
        """flat painted line of width w between two ground points"""
        a, b = Vector((p0[0], p0[1], z)), Vector((p1[0], p1[1], z))
        d = (b - a).normalized()
        n = Vector((-d.y, d.x, 0)) * (w / 2)
        self.flat(col, [a - n, b - n, b + n, a + n])

    # ---------------------------------------------------------------- finish
    def finish(self, location=(0, 0, 0)):
        bm = self.bm
        bm.normal_update()
        zs = [v.co.z for v in bm.verts] or [0, 1]
        zmin, zmax = min(zs), max(zs)
        # vertical gradient per shape: bottom 22% darker than the top; faces looking up are 5% brighter
        for faces, col in self.shapes:
            fz = [v.co.z for f in faces for v in f.verts]
            lo, hi = min(fz), max(fz)
            span = max(hi - lo, 1e-6)
            for f in faces:
                up = 1.05 if f.normal.z > 0.6 else 1.0
                for l in f.loops:
                    k = (0.78 + 0.22 * (l.vert.co.z - lo) / span) * up
                    l[self.col] = (min(1, col[0] / 255 * k), min(1, col[1] / 255 * k), min(1, col[2] / 255 * k), 1)
        if self.outline > 0:
            fill = bm.faces[:]
            dup = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + fill)
            bm.normal_update()
            new_faces = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
            new_verts = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)]
            for v in new_verts:
                v.co += v.normal * self.outline
            bmesh.ops.reverse_faces(bm, faces=new_faces)
            for f in new_faces:
                for l in f.loops:
                    l[self.col] = (INK[0] / 255, INK[1] / 255, INK[2] / 255, 1)
        for pts, col in self.flats:
            try:
                f = bm.faces.new([bm.verts.new(p) for p in pts])
            except ValueError:
                continue
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            for l in f.loops:
                l[self.col] = (col[0] / 255, col[1] / 255, col[2] / 255, 1)
        objs = []
        for group, b in [("all", bm)] + list(self.extra.items()):
            if b is None or not b.faces:
                continue
            me = bpy.data.meshes.new("KK2_%s__%s" % (self.name, group))
            b.to_mesh(me)
            b.free()
            ob = bpy.data.objects.new(me.name, me)
            ob.location = location
            ob["kk_piece"] = self.name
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


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=0.01, colors_type="SRGB", mesh_smooth_type="FACE")


def tris(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n
