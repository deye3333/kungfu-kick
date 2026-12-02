# Xuat BO MESH CHUAN cua Kungfu Kick tu Blender de dua vao Roblox (1 file FBX, nhieu mesh):
#   - Cum vo tron (cung cach dung voi BreakCluster trong blender/build_kick_vfx_v4.py), chuan hoa: ban kinh loi = 1, vanh = 1.6,
#     be day = 0.5, tam o goc toa do, mat tuong = mat phang XZ, be day theo Y:
#       Loi_xx (manh nem cua loi), Vanh_xx (manh vanh), TiaNut (tia nut toa ra), Cat (khoi cat theo vien vanh), LoiToi (dia toi sau loi), Tam (moc tam)
#   - Mesh hieu ung: VongSong (xuyen mong ban kinh 1), VetGio (non 4 canh), NonGio (non 16 canh), ManhDat (non 3 canh); non cao 2, dinh huong +Z
# Chay headless, KHONG dung toi phien Blender dang mo:  blender -b --factory-startup -P export_game_meshes.py
import bpy, bmesh, math, os, random, json
OUT_DIR = r"F:\KungfuKick\roblox_assets"
os.makedirs(OUT_DIR, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
T = 0.5
R0, R1 = 1.0, 1.6
M = 24
rn = random.Random(4242)
made = []

def poly_obj(name, front, back, y0, y1, origin=(0.0, 0.0)):
    """khoi lang tru tu da giac (x, z); goc cua object dat tai origin (x, z) de vao Roblox moi manh co tam rieng"""
    k = len(front)
    ox, oz = origin
    verts = [(p[0] - ox, y0, p[1] - oz) for p in front] + [(p[0] - ox, y1, p[1] - oz) for p in back]
    faces = [list(range(k)), list(range(2 * k - 1, k - 1, -1))] + [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.split_edges(bm, edges=bm.edges)   # moi mat co dinh rieng -> phap tuyen phang, vao Roblox khong bi lam min sai
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = (ox, 0, oz)
    bpy.context.scene.collection.objects.link(ob)
    made.append(ob)
    return ob

ja = [rn.uniform(-0.3, 0.3) for _ in range(M)]
def ring(rad, lo, hi):
    out = []
    for j in range(M):
        ang = (j + ja[j]) * math.tau / M
        rr = rad * rn.uniform(lo, hi)
        out.append((rr * math.cos(ang), rr * math.sin(ang)))
    return out
B0, B1 = ring(R0, 0.86, 1.14), ring(R1, 0.92, 1.12)
def spans(choices):
    j, out = 0, []
    while j < M:
        n = min(rn.choice(choices), M - j)
        out.append((j, j + n)); j += n
    return out
def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
info = {"loi": [], "vanh": []}
for si, (a, b) in enumerate(spans((2, 2, 3))):
    poly = [(0.0, 0.0)] + [B0[j % M] for j in range(a, b + 1)]
    poly_obj("Loi_%02d" % si, poly, poly, -T / 2, T / 2, centroid(poly))
    info["loi"].append(centroid(poly))
for si, (a, b) in enumerate(spans((1, 2, 2))):
    poly = [B0[j % M] for j in range(a, b + 1)] + [B1[j % M] for j in range(b, a - 1, -1)]
    poly_obj("Vanh_%02d" % si, poly, poly, -T / 2, T / 2, centroid(poly))
    info["vanh"].append(centroid(poly))
poly_obj("Cat", B1, B1, -0.75, 0.75)
dark = [(p[0] * 1.08, p[1] * 1.08) for p in B1]
poly_obj("LoiToi", dark, dark, -0.15, 0.15)
poly_obj("Tam", [(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)], [(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)], -0.05, 0.05)

# tia nut: thanh mong thuon nhon, gay khuc, co nhanh phu (day 0.06, nam quanh mat phang y = 0)
verts, faces = [], []
def strip(p, q, h0, h1):
    dx, dz = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    b = len(verts)
    for y in (-0.03, 0.03):
        for (pt, h) in ((p, h0), (q, h1)):
            verts.append((pt[0] + nx * h, y, pt[1] + nz * h)); verts.append((pt[0] - nx * h, y, pt[1] - nz * h))
    faces.extend([[b, b + 2, b + 3, b + 1], [b + 4, b + 5, b + 7, b + 6], [b, b + 1, b + 5, b + 4], [b + 2, b + 6, b + 7, b + 3], [b, b + 4, b + 6, b + 2], [b + 1, b + 3, b + 7, b + 5]])
def ray(p, ang, length, h0, depth):
    nseg = rn.randint(3, 4)
    for s in range(nseg):
        ang += rn.uniform(-0.32, 0.32)
        q = (p[0] + math.cos(ang) * length / nseg, p[1] + math.sin(ang) * length / nseg)
        h1 = h0 * (1 - (s + 1) / nseg) + 0.012
        strip(p, q, h0, h1)
        if depth == 0 and rn.random() < 0.45:
            ray(q, ang + rn.choice((-1, 1)) * rn.uniform(0.5, 0.9), length * rn.uniform(0.25, 0.45), h1 * 0.8, 1)
        p, h0 = q, h1
nray = 9
for i in range(nray):
    ang = (i + rn.uniform(-0.3, 0.3)) * math.tau / nray
    j = int(round(ang / math.tau * M)) % M
    ray((B1[j][0] * 0.96, B1[j][1] * 0.96), ang, R0 * rn.uniform(1.5, 3.0), 0.07, 0)
me = bpy.data.meshes.new("TiaNut")
me.from_pydata(verts, [], faces)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.split_edges(bm, edges=bm.edges); bm.to_mesh(me); bm.free()
star = bpy.data.objects.new("TiaNut", me)
bpy.context.scene.collection.objects.link(star)
made.append(star)

# mesh hieu ung, dat lech ra xa de khong chong len cum vo
def prim(name, fn, x, **kw):
    fn(**kw)
    ob = bpy.context.object
    ob.name = name
    ob.location = (x, 0, 0)
    if name != "VongSong":                     # non: phap tuyen phang; xuyen thi de min
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.split_edges(bm, edges=bm.edges); bm.to_mesh(ob.data); bm.free()
    made.append(ob)
prim("VongSong", bpy.ops.mesh.primitive_torus_add, 10, major_radius=1, minor_radius=0.025, major_segments=40, minor_segments=8)
prim("VetGio", bpy.ops.mesh.primitive_cone_add, 14, vertices=4, radius1=1, radius2=0, depth=2)
prim("NonGio", bpy.ops.mesh.primitive_cone_add, 18, vertices=16, radius1=1, radius2=0, depth=2)
prim("ManhDat", bpy.ops.mesh.primitive_cone_add, 22, vertices=3, radius1=1, radius2=0, depth=2)

bpy.ops.object.select_all(action='DESELECT')
for ob in made:
    ob.select_set(True)
bpy.context.view_layer.objects.active = made[0]
path = os.path.join(OUT_DIR, "KKE_Meshes.fbx")
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, bake_space_transform=False)
tris = {ob.name: len(ob.data.polygons) for ob in made}
json.dump({"T": T, "R0": R0, "R1": R1, "so_manh_loi": len(info["loi"]), "so_manh_vanh": len(info["vanh"]), "tris": tris}, open(os.path.join(OUT_DIR, "KKE_Meshes.json"), "w"), indent=1)
print("EXPORTED", len(made), "meshes", os.path.getsize(path), "bytes", "loi", len(info["loi"]), "vanh", len(info["vanh"]), "max_tris", max(tris.values()))
