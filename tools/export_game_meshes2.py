# Bo mesh thu hai cua Kungfu Kick xuat tu Blender (1 file FBX):
#   ChopSao     chop sang hinh sao nhon 3D (loi + 6 gai theo truc + 8 gai cheo), ban kinh ~1
#   KhoiPhong_A, KhoiPhong_B   cum khoi phong (cau lom nhom, min), ban kinh ~1
#   KhoiVanh    vanh khoi (xuyen map, lom nhom), ban kinh 1, truc Z cua Blender
#   DotDuoi     mot dot cua vet duoi bong (lang tru 6 canh det, dai 2 theo Z cua Blender, thuon ve mot dau)
# Chay headless, KHONG dung toi phien Blender dang mo:  blender -b --factory-startup -P export_game_meshes2.py
import bpy, bmesh, math, os, random
from mathutils import Vector, noise
OUT_DIR = r"F:\KungfuKick\roblox_assets"
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
rn = random.Random(77)
made = []

def finish(bm, name, x, flat):
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if flat:
        bmesh.ops.split_edges(bm, edges=bm.edges)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if not flat:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location = (x, 0, 0)
    bpy.context.scene.collection.objects.link(ob)
    made.append(ob)

# ---- chop sao: loi da dien + gai nhon
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.38)
dirs = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
dirs += [Vector((sx, sy, sz)).normalized() for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
for i, d in enumerate(dirs):
    length = 1.0 if i < 6 else 0.62
    width = 0.16 if i < 6 else 0.11
    a = d.cross(Vector((0.3, 0.5, 0.8))).normalized()
    b = d.cross(a).normalized()
    base = [bm.verts.new(d * 0.2 + (a * math.cos(k * math.tau / 4) + b * math.sin(k * math.tau / 4)) * width) for k in range(4)]
    tip = bm.verts.new(d * length)
    for k in range(4):
        bm.faces.new((base[k], base[(k + 1) % 4], tip))
finish(bm, "ChopSao", 0, True)

# ---- khoi phong: cau lom nhom
def blob(name, x, seed, amount):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    for v in bm.verts:
        n = noise.noise(v.co * 1.4 + off)
        v.co = v.co.normalized() * (0.82 + amount * n)
    finish(bm, name, x, False)
blob("KhoiPhong_A", 4, 1.0, 0.32)
blob("KhoiPhong_B", 8, 2.0, 0.4)

# ---- vanh khoi: xuyen map lom nhom
bm = bmesh.new()
R, r, SEG, RING = 1.0, 0.3, 20, 8
grid = []
for i in range(SEG):
    u = i * math.tau / SEG
    row = []
    for j in range(RING):
        w = j * math.tau / RING
        rr = r * (0.8 + 0.35 * noise.noise(Vector((math.cos(u) * 2.0, math.sin(u) * 2.0, w * 0.5))))
        row.append(bm.verts.new(((R + rr * math.cos(w)) * math.cos(u), (R + rr * math.cos(w)) * math.sin(u), rr * math.sin(w))))
    grid.append(row)
for i in range(SEG):
    for j in range(RING):
        bm.faces.new((grid[i][j], grid[(i + 1) % SEG][j], grid[(i + 1) % SEG][(j + 1) % RING], grid[i][(j + 1) % RING]))
finish(bm, "KhoiVanh", 12, False)

# ---- dot vet duoi: lang tru 6 canh det, thuon ve mot dau
bm = bmesh.new()
front, back = [], []
for k in range(6):
    ang = k * math.tau / 6
    front.append(bm.verts.new((math.cos(ang) * 1.0, math.sin(ang) * 0.35, 1.0)))
    back.append(bm.verts.new((math.cos(ang) * 0.45, math.sin(ang) * 0.16, -1.0)))
bm.faces.new(front); bm.faces.new(list(reversed(back)))
for k in range(6):
    bm.faces.new((front[k], back[k], back[(k + 1) % 6], front[(k + 1) % 6]))
finish(bm, "DotDuoi", 16, True)

bpy.ops.object.select_all(action='DESELECT')
for ob in made:
    ob.select_set(True)
bpy.context.view_layer.objects.active = made[0]
path = os.path.join(OUT_DIR, "KKE_Meshes2.fbx")
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True)
print("EXPORTED", [(o.name, len(o.data.polygons)) for o in made], os.path.getsize(path))
