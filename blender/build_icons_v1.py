# Kungfu Kick - ICON UI BAN 2 chup tu mesh Blender (dot L3): 8 dai, Ngoc, Cash, Khi, 4 nang cap, 4 chan dung theo vi tri, HLV.
# Cung phong cach: khoi low-poly, mau phang, vien muc #0B1020 day ~6 px o o 200 px (vien sinh tu kenh alpha cua anh render), nen trong, sang tu tren trai.
#   blender -b --factory-startup -P build_icons_v1.py  -> kk_icons.blend + ui_assets\icons_v2\<ten>.png + ui_assets\icons_v2_sheet.png (1024 x 1024, o 200, buoc 204, le 2, 5 x 4)
import bpy, bmesh, math, os, json, random
from mathutils import Vector
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ GIAY")[0])     # Mesh, C, hexc, mix, make, ITEMS, MAT

OUT_BLEND = os.path.join(HERE, "kk_icons.blend")
OUT_DIR = r"F:\KungfuKick\ui_assets\icons_v2"
OUT_SHEET = r"F:\KungfuKick\ui_assets\icons_v2_sheet.png"
OUT_JSON = r"F:\KungfuKick\ui_assets\icons_v2.json"
os.makedirs(OUT_DIR, exist_ok=True)
INK = (11 / 255, 16 / 255, 32 / 255)
BELTS = [("trang", "F4F1E8"), ("vang", "FFC531"), ("cam", "FF9A3D"), ("xanhla", "4BE36A"), ("xanhduong", "39B6FF"), ("nau", "9A6B43"), ("do", "E5383B"), ("den", "20242F")]
SKIN, HAIR, SHIRT, SHORTS = hexc("FFD9A8"), hexc("5C3A1E"), hexc("F4F1E8"), hexc("1B2440")
ICONS = []          # (ten, obj, kieu camera)

def add(name, m, view="item"):
    ICONS.append((name, make(name, m), view))

# ---------------------------------------------------------------- dai vo that nut (mot mesh, doi mau)
def belt(col):
    c, d = hexc(col), hexc(col, 0.72)
    m = Mesh()
    m.box((0, 0, 0), (3.4, 0.5, 0.62), c)                                        # vong dai nhin thang
    m.box((-1.75, 0.1, 0), (0.3, 0.7, 0.62), d); m.box((1.75, 0.1, 0), (0.3, 0.7, 0.62), d)
    m.box((0, -0.34, 0), (0.7, 0.34, 0.8), d)                                    # nut
    m.box((-0.42, -0.36, -0.75), (0.5, 0.26, 1.1), c, rot=(0, 18, 0))            # hai dau dai ru xuong
    m.box((0.48, -0.36, -0.8), (0.5, 0.26, 1.25), c, rot=(0, -14, 0))
    m.box((-0.6, -0.36, -1.28), (0.5, 0.27, 0.12), d, rot=(0, 18, 0)); m.box((0.64, -0.36, -1.4), (0.5, 0.27, 0.12), d, rot=(0, -14, 0))
    return m
for key, col in BELTS:
    add("belt_" + key, belt(col))

# ---------------------------------------------------------------- Ngoc (pha le 8 mat), Cash (dong xu co chu $ noi), Khi (ngon lua khi xoay)
m = Mesh()
g = [hexc("2FE0CF"), hexc("8FF3E8"), hexc("1FB3A6"), hexc("57EADB")]
for k in range(4):
    a0, a1 = k * math.tau / 4 + 0.5, (k + 1) * math.tau / 4 + 0.5
    p0, p1 = (math.cos(a0) * 1.0, math.sin(a0) * 1.0, 0.15), (math.cos(a1) * 1.0, math.sin(a1) * 1.0, 0.15)
    m.quad([p0, p1, (0, 0, 1.45)], g[k]); m.quad([p1, p0, (0, 0, -1.3)], g[(k + 2) % 4])
add("gem", m)
m = Mesh()
m.cyl((0, 0.18, 0), 1.45, -0.36, hexc("FFC531"), n=18, axis=(0, 1, 0), top=hexc("FFE04A"))
m.cyl((0, -0.2, 0), 1.15, -0.06, hexc("E0A400"), n=18, axis=(0, 1, 0), top=hexc("FFC531"))
dk = hexc("8A5A00")
for (x, z, w, h) in ((0, 0.62, 0.9, 0.24), (-0.34, 0.34, 0.24, 0.4), (0, 0.04, 0.9, 0.24), (0.34, -0.28, 0.24, 0.4), (0, -0.56, 0.9, 0.24), (0, 0.03, 0.2, 1.7)):
    m.box((x, -0.3, z), (w, 0.12, h), dk)
add("cash", m)
# Khi (dot M): ngon lua khi 3 luoi, khoi dac, 3 mang mau (xanh dam ngoai, xanh nhat giua, loi trang) - doc duoc o 24 px
def flame(m, cx, cz, r, h, lean, y0, y1, col, n=9):
    pts = [(cx + lean, cz + h)] + [(cx + math.cos(math.radians(a)) * r, cz + math.sin(math.radians(a)) * r) for a in [20 - k * 220 / (n - 1) for k in range(n)]]
    m.quad([(x, y0, z) for (x, z) in pts], col)
    m.quad([(x, y1, z) for (x, z) in reversed(pts)], col)
    for i in range(len(pts)):
        (xa, za), (xb, zb) = pts[i], pts[(i + 1) % len(pts)]
        m.quad([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], col)
m = Mesh()
flame(m, -0.75, -0.55, 0.62, 1.55, -0.55, 0.2, 0.5, hexc("39B6FF"))
flame(m, 0.75, -0.55, 0.62, 1.55, 0.55, 0.2, 0.5, hexc("39B6FF"))
flame(m, 0, -0.45, 0.95, 2.25, 0.0, -0.1, 0.5, hexc("39B6FF"))
flame(m, 0, -0.5, 0.62, 1.45, 0.0, -0.3, 0.0, hexc("BFEFFF"))
flame(m, 0, -0.62, 0.34, 0.75, 0.0, -0.45, -0.2, hexc("FFFFFF"))
add("khi", m)

# ---------------------------------------------------------------- 4 icon nang cap
m = Mesh()       # Luc sut: chiec giay dang vung + vet gio
ink2, red = hexc("1B2440"), hexc("E5383B")
m.box((0.2, 0, -0.55), (2.3, 0.9, 0.3), hexc("F4F1E8"), rot=(0, -18, 0))
m.box((0.05, 0, -0.1), (1.6, 0.86, 0.7), red, rot=(0, -18, 0))
m.box((1.0, 0, -0.52), (0.8, 0.84, 0.46), red, rot=(0, -18, 0))
m.box((-0.5, 0, 0.55), (0.85, 0.88, 0.9), hexc("FFC531"), rot=(0, -18, 0))
for k, z in enumerate((0.75, 0.2, -0.4)):
    m.box((-1.75 - k * 0.12, 0, z), (1.0 - k * 0.2, 0.2, 0.16), hexc("BFEFFF"), rot=(0, -18, 0))
add("up_power", m)
m = Mesh()       # Xuyen pha: qua bong xuyen qua tam tuong nut
br = hexc("C8553D")
m.box((-0.95, 0.2, 0), (1.2, 0.5, 2.6), br); m.box((0.95, 0.2, 0.75), (1.1, 0.5, 1.1), br); m.box((0.95, 0.2, -0.85), (1.1, 0.5, 0.9), hexc("A8462F"))
for (x, z, w, h, r) in ((-0.5, 0.9, 0.9, 0.1, 30), (-0.6, -0.7, 0.8, 0.1, -25), (0.9, 0.1, 0.7, 0.1, 10)):
    m.box((x, -0.08, z), (w, 0.1, h), hexc("3A1F18"), rot=(0, r, 0))
m.ico((0.35, -0.55, -0.05), 0.72, lambda n, k: hexc("FFFFFF") if k % 3 else hexc("1B2440"), sub=1)
m.box((1.3, -0.55, -0.05), (0.7, 0.14, 0.12), hexc("FFE04A")); m.box((1.2, -0.55, 0.4), (0.5, 0.14, 0.1), hexc("FFE04A"), rot=(0, -25, 0)); m.box((1.2, -0.55, -0.5), (0.5, 0.14, 0.1), hexc("FFE04A"), rot=(0, 25, 0))
add("up_pierce", m)
m = Mesh()       # May man: co bon la
gr, gd = hexc("4BE36A"), hexc("2FB44E")
for k in range(4):
    a = k * math.tau / 4 + math.pi / 4
    cx, cz = math.cos(a) * 0.72, math.sin(a) * 0.72 + 0.25
    for s in (-1, 1):
        ox, oz = math.cos(a + s * 0.7) * 0.3, math.sin(a + s * 0.7) * 0.3
        m.cyl((cx + ox, 0.12, cz + oz), 0.5, -0.24, gr if (k + s) % 2 else gd, n=8, axis=(0, 1, 0), top=gr)
m.cyl((0, 0.1, 0.25), 0.3, -0.2, gd, n=8, axis=(0, 1, 0))
m.tube([(0.05, 0, -0.1), (0.2, 0, -0.8), (0.5, 0, -1.45)], [0.13, 0.11, 0.08], 5, gd)
add("up_luck", m)
m = Mesh()       # Huan luyen: chiec coi co day
yl, yd = hexc("FFC531"), hexc("E0A400")
m.cyl((-0.3, 0.35, -0.2), 0.85, -0.7, yl, n=14, axis=(0, 1, 0), top=hexc("FFE04A"))
m.box((0.85, 0, 0.32), (1.5, 0.66, 0.5), yl); m.box((1.5, 0, 0.32), (0.3, 0.7, 0.56), yd)
m.box((-0.3, -0.37, -0.2), (0.5, 0.06, 0.5), hexc("1B2440"))
m.torus((-0.3, 0, 0.82), 0.26, 0.07, hexc("9AA3B5"), seg=10, sides=4, normal=(0, 1, 0))
m.tube([(-0.3, 0, 1.05), (-0.9, 0, 1.45), (-1.5, 0, 1.2), (-1.7, 0, 0.5)], 0.09, 4, hexc("E5383B"))
add("up_train", m)

# ---------------------------------------------------------------- chan dung ban than (mat nhin ve -Y): dau, toc, ao trang trung tinh (nen se la mau do hiem)
def bust(m, hair=HAIR, shirt=SHIRT, cap=None):
    m.box((0, 0, 1.1), (1.9, 1.0, 1.7), shirt)                                   # than
    m.box((0, 0, 2.02), (0.6, 0.7, 0.2), SKIN)                                   # co
    m.box((0, 0, 2.7), (1.25, 1.2, 1.2), SKIN)                                   # dau
    m.box((0, 0.06, 3.25), (1.31, 1.28, 0.34), cap or hair); m.box((0, 0.5, 2.85), (1.31, 0.34, 0.7), cap or hair)
    for sx in (-1, 1):
        m.box((sx * 0.3, -0.61, 2.72), (0.16, 0.04, 0.2), hexc("0B1020"))        # mat (hai cham, khong phai mat nguoi that)
def arm(m, sx, pts, col, hand=SKIN, glove=None):
    m.tube(pts[:-1] + [pts[-1]], 0.36, 4, col, spin=math.pi / 4)
    m.box(tuple(pts[-1]), (0.56, 0.56, 0.56), glove or hand)
m = Mesh(); bust(m)                                                              # thu mon: deo gang, hai tay gio
for sx in (-1, 1):
    arm(m, sx, [(sx * 1.05, 0, 1.75), (sx * 1.6, -0.1, 2.5), (sx * 1.55, -0.2, 3.35)], SHIRT, glove=hexc("4BE36A"))
add("pos_gk", m, "bust")
m = Mesh(); bust(m)                                                              # hau ve: khoanh tay
for sx in (-1, 1):
    arm(m, sx, [(sx * 1.05, 0, 1.75), (sx * 1.15, -0.5, 1.1), (sx * -0.35, -0.75, 1.15 + sx * 0.12)], SHIRT)
add("pos_df", m, "bust")
m = Mesh(); bust(m)                                                              # tien ve: kep bong ben hong
arm(m, 1, [(1.05, 0, 1.75), (1.45, -0.2, 1.15), (1.2, -0.6, 0.75)], SHIRT)
arm(m, -1, [(-1.05, 0, 1.75), (-1.3, 0, 1.1), (-1.25, 0, 0.5)], SHIRT)
m.ico((1.25, -0.55, 0.95), 0.62, lambda n, k: hexc("FFFFFF") if k % 3 else hexc("1B2440"), sub=1)
add("pos_mf", m, "bust")
m = Mesh(); bust(m, hair=hexc("20242F"))                                         # tien dao (dot M): toc dung 3 chom, bang do tran, vai nghieng, mot nam tay gio cao
for (x, rz) in ((-0.42, 16), (0, 0), (0.42, -16)):
    m.box((x, 0.05, 3.72), (0.44, 1.0, 0.75), hexc("20242F"), rot=(0, rz, 0))
m.box((0, -0.02, 3.0), (1.36, 1.3, 0.4), hexc("E5383B"))
m.box((0.95, 0, 2.05), (0.75, 1.02, 0.5), SHIRT, rot=(0, -22, 0))
arm(m, 1, [(1.1, 0, 1.95), (1.75, -0.1, 2.75), (1.7, -0.2, 3.7)], SHIRT)
arm(m, -1, [(-1.05, 0, 1.6), (-1.6, -0.2, 1.15), (-1.05, -0.5, 0.75)], SHIRT)
add("pos_fw", m, "bust")
m = Mesh(); bust(m, cap=hexc("E5383B"))                                          # HLV: mu do, khoanh tay, coi vang
m.box((0, -0.72, 3.12), (1.1, 0.5, 0.14), hexc("E5383B"))
for sx in (-1, 1):
    arm(m, sx, [(sx * 1.05, 0, 1.75), (sx * 1.15, -0.5, 1.1), (sx * -0.35, -0.75, 1.15 + sx * 0.12)], SHIRT)
m.box((0, -0.56, 1.7), (0.36, 0.14, 0.36), hexc("FFC531")); m.box((0, 0, 0.42), (1.96, 1.06, 0.3), hexc("0B1020"))
add("coach", m, "bust")

# ---------------------------------------------------------------- canh: xep hang de xem trong .blend, render tung icon (camera truc giao, sang tu tren trai)
sc = bpy.context.scene
col = bpy.data.collections.new("ICON"); sc.collection.children.link(col)
for i, (name, ob, view) in enumerate(ICONS):
    col.objects.link(ob); ob.location = ((i % 5) * 6, 0, -(i // 5) * 6)
world = bpy.data.worlds.new("Troi"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
sc.world = world
sun_d = bpy.data.lights.new("Sun", 'SUN'); sun_d.energy = 3.0
sun = bpy.data.objects.new("Sun", sun_d); sc.collection.objects.link(sun)
st = bpy.data.objects.new("SunTarget", None); sc.collection.objects.link(st)
sun.location = (-6, -8, 9)                                                       # tu tren trai, phia truoc
c1 = sun.constraints.new('TRACK_TO'); c1.target = st; c1.track_axis = 'TRACK_NEGATIVE_Z'; c1.up_axis = 'UP_Y'
cam_d = bpy.data.cameras.new("Cam"); cam_d.type = 'ORTHO'; cam_d.clip_end = 500
cam = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(cam)
tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
c2 = cam.constraints.new('TRACK_TO'); c2.target = tgt; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.view_settings.view_transform = "Standard"
except Exception:
    pass
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 200
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

def outline(px, r=6):
    """vien muc quanh hinh: no kenh alpha ra r px, to mau muc o phan no them"""
    a = px[:, :, 3]
    pad = np.pad(a, r)
    grown = np.zeros_like(a)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                grown = np.maximum(grown, pad[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]])
    out = np.zeros_like(px)
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = INK
    out[:, :, 3] = grown
    al = a[:, :, None]
    out[:, :, :3] = px[:, :, :3] * al + out[:, :, :3] * (1 - al)
    out[:, :, 3] = np.maximum(grown, a)
    return out

sheet = np.zeros((1024, 1024, 4), dtype=np.float32)
names = []
for i, (name, ob, view) in enumerate(ICONS):
    for (_, o2, _) in ICONS:
        o2.hide_render = o2 is not ob
    lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
    for corner in ob.bound_box:
        w = Vector(corner) + Vector(ob.location)
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z))); hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    cen = (lo + hi) / 2
    if view == "bust":
        d = Vector((0.35, -1.0, 0.22)).normalized()
        cen = Vector((cen.x, cen.y, lo.z + 2.15)); span = 4.3
    else:
        d = Vector((0.3, -1.0, 0.35)).normalized()
        span = max(hi.x - lo.x, hi.z - lo.z, 1.0) * 1.25
    tgt.location = cen; cam.location = cen + d * 40; st.location = cen
    sun.location = cen + Vector((-6, -8, 9))
    cam_d.ortho_scale = span
    path = os.path.join(OUT_DIR, name + ".png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(200, 200, 4)
    bpy.data.images.remove(img)
    # thu nho 6% de chua cho cho vien roi ve vien
    pad = 8
    idx = np.clip(((np.arange(200) - pad) * 200 / (200 - 2 * pad)).astype(int), 0, 199)
    inner = px[idx][:, idx]
    edge = (np.arange(200) < pad) | (np.arange(200) >= 200 - pad)
    inner[edge, :, :] = 0; inner[:, edge, :] = 0
    px = outline(inner, 6)
    out = bpy.data.images.new("icon_" + name, 200, 200, alpha=True)
    out.pixels = px.ravel().tolist(); out.filepath_raw = path; out.file_format = 'PNG'; out.save()
    bpy.data.images.remove(out)
    c, r = i % 5, i // 5
    y0 = 1024 - (2 + r * 204) - 200
    sheet[y0:y0 + 200, 2 + c * 204:2 + c * 204 + 200] = px
    names.append(name)
for (_, o2, _) in ICONS:
    o2.hide_render = False
out = bpy.data.images.new("IconsV2Sheet", 1024, 1024, alpha=True)
out.pixels = sheet.ravel().tolist(); out.filepath_raw = OUT_SHEET; out.file_format = 'PNG'; out.save()
json.dump({"cell": 200, "step": 204, "margin": 2, "cols": 5, "names": names}, open(OUT_JSON, "w", encoding="utf-8"), indent=1)
print("KK_ICONS", len(names), "icon:", ", ".join(names))
