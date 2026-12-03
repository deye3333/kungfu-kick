# Kungfu Kick - 4 ICON MOI (dot Q): banh rang (Cai dat), ban tay chi (huong dan), cai loa (am luong, de danh), dau tick trong vong tron (buoc da xong).
# Chup tu mesh Blender nhu bo 20 icon (build_icons_v1.py): cung camera truc giao, cung nang tu tren trai, cung vien muc, nen trong suot.
#   blender -b --factory-startup -P build_icons_v2.py
# Mo kk_icons.blend, THEM collection "ICON_Q" (khong xoa gi cu), luu lai; xuat ui_assets\icons_q\<ten>.png + ui_assets\icons_q_sheet.png
# (512 x 512, 2 x 2, o 252, buoc 256, le 2) + ui_assets\icons_q.json. KHONG dung toi anh ghep 20 icon dang dung.
import bpy, bmesh, math, os, json
from mathutils import Vector
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_items_v1.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ GIAY")[0])     # Mesh, hexc, make, ITEMS (phan nay xoa canh trong -> mo file SAU do)

BLEND = os.path.join(HERE, "kk_icons.blend")
OUT_DIR = r"F:\KungfuKick\ui_assets\icons_q"
OUT_SHEET = r"F:\KungfuKick\ui_assets\icons_q_sheet.png"
OUT_JSON = r"F:\KungfuKick\ui_assets\icons_q.json"
os.makedirs(OUT_DIR, exist_ok=True)
INK = (11 / 255, 16 / 255, 32 / 255)
CELL, STEP, MARGIN, SHEET = 252, 256, 2, 512

bpy.ops.wm.open_mainfile(filepath=BLEND)
MAT = bpy.data.materials.get("MauDinh")          # vat lieu doc mau tu vertex color, co san trong file
ITEMS.clear()
old = bpy.data.collections.get("ICON_Q")         # chay lai script: thay collection cua chinh no, khong dung toi collection khac
if old:
    for o in list(old.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(old)
ICONS = []
def add(name, m):
    ICONS.append((name, make("q_" + name, m)))

# ---------------------------------------------------------------- banh rang: dia xam xanh 8 rang, lo giua mau muc (2 mang mau, khoi dac)
m = Mesh()
steel, steel2, hole = hexc("C9D2EE"), hexc("8E9AC4"), hexc("1B2440")
for k in range(8):
    a = k * math.tau / 8
    m.box((math.cos(a) * 1.32, 0, math.sin(a) * 1.32), (0.62, 0.5, 0.62), steel2, rot=(0, -math.degrees(a), 0))
m.cyl((0, 0.25, 0), 1.12, -0.5, steel2, n=16, axis=(0, 1, 0), top=steel)
m.cyl((0, -0.27, 0), 0.5, -0.06, hole, n=12, axis=(0, 1, 0))
add("gear", m)

# ---------------------------------------------------------------- ban tay chi: nam tay da + ngon tro chi len, co tay ao xanh
m = Mesh()
skin, skin2, cuff = hexc("FFD9A8"), hexc("F1C9A0"), hexc("39B6FF")
m.box((0, 0, -0.35), (1.7, 0.75, 1.25), skin)                      # ban tay
m.box((-0.55, 0, 1.0), (0.56, 0.7, 1.7), skin)                     # ngon tro
for k in range(3):                                                 # 3 ngon gap
    m.box((0.02 + k * 0.42, -0.1, 0.42), (0.4, 0.8, 0.5), skin2)
m.box((-1.02, 0, -0.2), (0.5, 0.7, 0.85), skin2, rot=(0, -22, 0))  # ngon cai
m.box((0, 0, -1.35), (1.9, 0.85, 0.7), cuff)                       # co tay ao
add("hand", m)

# ---------------------------------------------------------------- cai loa: than hop + non loa + 2 vach song am
m = Mesh()
body, cone, wave = hexc("8E9AC4"), hexc("F4F1E8"), hexc("39B6FF")
m.box((-1.05, 0, 0), (0.75, 0.7, 1.0), body)
m.hexa([(-0.7, -0.35, -0.5), (0.25, -0.35, -1.25), (0.25, 0.35, -1.25), (-0.7, 0.35, -0.5),
        (-0.7, -0.35, 0.5), (0.25, -0.35, 1.25), (0.25, 0.35, 1.25), (-0.7, 0.35, 0.5)], cone)
for (r, half) in ((0.75, 0.6), (1.35, 0.95)):
    pts = [(0.35 + math.cos(t) * r, 0, math.sin(t) * r) for t in [(-half + 2 * half * i / 6) for i in range(7)]]
    m.tube(pts, 0.17, 4, wave)
add("speaker", m)

# ---------------------------------------------------------------- dau tick trong vong tron: dia xanh la, dau tick trang day
m = Mesh()
green, green2, white = hexc("4BE36A"), hexc("2FB44E"), hexc("FFFFFF")
m.cyl((0, 0.25, 0), 1.5, -0.5, green2, n=20, axis=(0, 1, 0), top=green)
m.box((-0.52, -0.35, -0.3), (0.44, 0.2, 1.0), white, rot=(0, -45, 0))
m.box((0.3, -0.35, 0.05), (0.44, 0.2, 1.85), white, rot=(0, 38, 0))
add("check", m)

# ---------------------------------------------------------------- them vao canh co san, chup bang camera va nang cua bo 20 icon
sc = bpy.context.scene
col = bpy.data.collections.new("ICON_Q"); sc.collection.children.link(col)
for i, (name, ob) in enumerate(ICONS):
    col.objects.link(ob); ob.location = (i * 6, 0, -30)
cam, tgt, sun, st = bpy.data.objects["Cam"], bpy.data.objects["CamTarget"], bpy.data.objects["Sun"], bpy.data.objects["SunTarget"]
sc.camera = cam
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = CELL
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
hidden = {}
for o in bpy.data.objects:
    if o.type == 'MESH':
        hidden[o.name] = o.hide_render
        o.hide_render = True

def outline(px, r):
    a = px[:, :, 3]
    pad = np.pad(a, r)
    grown = np.zeros_like(a)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                grown = np.maximum(grown, pad[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]])
    out = np.zeros_like(px)
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = INK
    al = a[:, :, None]
    out[:, :, :3] = px[:, :, :3] * al + out[:, :, :3] * (1 - al)
    out[:, :, 3] = np.maximum(grown, a)
    return out

sheet = np.zeros((SHEET, SHEET, 4), dtype=np.float32)
names = []
for i, (name, ob) in enumerate(ICONS):
    for (_, o2) in ICONS:
        o2.hide_render = o2 is not ob
    lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
    for corner in ob.bound_box:
        w = Vector(corner) + Vector(ob.location)
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z))); hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    cen = (lo + hi) / 2
    d = Vector((0.3, -1.0, 0.35)).normalized()
    tgt.location = cen; cam.location = cen + d * 40; st.location = cen
    sun.location = cen + Vector((-6, -8, 9))
    cam.data.ortho_scale = max(hi.x - lo.x, hi.z - lo.z, 1.0) * 1.25
    path = os.path.join(OUT_DIR, name + ".png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(CELL, CELL, 4)
    bpy.data.images.remove(img)
    pad = 10                                                        # thu nho de chua cho cho vien roi ve vien muc day 8 px (icon doc duoc o 20 px)
    idx = np.clip(((np.arange(CELL) - pad) * CELL / (CELL - 2 * pad)).astype(int), 0, CELL - 1)
    inner = px[idx][:, idx]
    edge = (np.arange(CELL) < pad) | (np.arange(CELL) >= CELL - pad)
    inner[edge, :, :] = 0; inner[:, edge, :] = 0
    px = outline(inner, 8)
    out = bpy.data.images.new("iconq_" + name, CELL, CELL, alpha=True)
    out.pixels = px.ravel().tolist(); out.filepath_raw = path; out.file_format = 'PNG'; out.save()
    bpy.data.images.remove(out)
    c, r = i % 2, i // 2
    y0 = SHEET - (MARGIN + r * STEP) - CELL
    sheet[y0:y0 + CELL, MARGIN + c * STEP:MARGIN + c * STEP + CELL] = px
    names.append(name)
for o in bpy.data.objects:
    if o.name in hidden:
        o.hide_render = hidden[o.name]
for (_, o2) in ICONS:
    o2.hide_render = False
out = bpy.data.images.new("IconsQSheet", SHEET, SHEET, alpha=True)
out.pixels = sheet.ravel().tolist(); out.filepath_raw = OUT_SHEET; out.file_format = 'PNG'; out.save()
bpy.data.images.remove(out)
json.dump({"cell": CELL, "step": STEP, "margin": MARGIN, "cols": 2, "names": names}, open(OUT_JSON, "w", encoding="utf-8"), indent=1)
sc.render.resolution_x = sc.render.resolution_y = 200           # tra cai dat render ve nhu bo 20 icon
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("KK_ICONS_Q", len(names), "icon:", ", ".join(names), "| collection:", [c.name for c in bpy.data.collections])
