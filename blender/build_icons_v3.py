# Kungfu Kick: the 20 + 4 UI icons re-rendered in STYLE v1 (batch AC12). Same meshes, camera, light and sheet layouts as build_icons_v1.py / v2.py
# (kk_icons.blend is opened and NOT overwritten), but: every mesh gets a 3-segment bevel and smooth shading (rounded chunky shapes), the render is
# pushed towards the style palette (more saturation, a vertical gradient: lighter top, darker bottom) and the outline uses the style ink #14112B.
#   blender -b --factory-startup -P build_icons_v3.py
# -> ui_assets\icons_v3_sheet.png (1024, 5 x 4, cell 200, step 204, margin 2, SAME ORDER as icons_v2) and ui_assets\icons_q3_sheet.png (512, 2 x 2, cell 252)
import bpy, os, json, colorsys
from mathutils import Vector
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UI = r"F:\KungfuKick\ui_assets"
INK = (0x14 / 255, 0x11 / 255, 0x2B / 255)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "kk_icons.blend"))
sc = bpy.context.scene
cam, tgt, sun, st = bpy.data.objects["Cam"], bpy.data.objects["CamTarget"], bpy.data.objects["Sun"], bpy.data.objects["SunTarget"]
sc.camera = cam
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
names_v2 = json.load(open(os.path.join(UI, "icons_v2.json"), encoding="utf-8"))["names"]
names_q = json.load(open(os.path.join(UI, "icons_q.json"), encoding="utf-8"))["names"]
BUST = {"pos_gk", "pos_df", "pos_mf", "pos_fw", "coach"}


def find(name):
    for cand in (name, "q_" + name):
        o = bpy.data.objects.get(cand)
        if o and o.type == "MESH":
            return o
    raise RuntimeError("icon mesh not found: " + name)


def soften(ob):
    size = max(ob.dimensions)
    m = ob.modifiers.new("KK3Bevel", "BEVEL")
    m.width = max(size * 0.035, 0.03)
    m.segments = 3
    m.limit_method = "ANGLE"
    m.angle_limit = 0.6
    for p in ob.data.polygons:
        p.use_smooth = True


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


def stylise(px):
    """more saturation + vertical gradient (row 0 is the BOTTOM of the image)"""
    h = px.shape[0]
    rgb = px[:, :, :3]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    grey = (mx + mn)[:, :, None] / 2
    rgb = np.clip(grey + (rgb - grey) * 1.25, 0, 1)  # saturation
    rgb = np.clip(rgb * 1.06 + 0.02, 0, 1)
    ramp = (0.80 + 0.26 * (np.arange(h) / (h - 1)))[:, None, None]  # bottom 0.80 -> top 1.06
    px[:, :, :3] = np.clip(rgb * ramp, 0, 1)
    return px


def render_set(names, cell, step, margin, cols, sheet_size, out_sheet, out_dir, ring):
    os.makedirs(out_dir, exist_ok=True)
    objs = [(n, find(n)) for n in names]
    for _, ob in objs:
        soften(ob)
    sc.render.resolution_x = sc.render.resolution_y = cell
    sheet = np.zeros((sheet_size, sheet_size, 4), dtype=np.float32)
    for i, (name, ob) in enumerate(objs):
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.hide_render = o is not ob
        lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
        for corner in ob.bound_box:
            w = Vector(corner) + Vector(ob.location)
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z))); hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
        cen = (lo + hi) / 2
        if name in BUST:
            d = Vector((0.35, -1.0, 0.22)).normalized()
            cen = Vector((cen.x, cen.y, lo.z + 2.15)); span = 4.3
        else:
            d = Vector((0.3, -1.0, 0.35)).normalized()
            span = max(hi.x - lo.x, hi.z - lo.z, 1.0) * 1.25
        tgt.location = cen; cam.location = cen + d * 40; st.location = cen
        sun.location = cen + Vector((-6, -8, 9))
        cam.data.ortho_scale = span
        path = os.path.join(out_dir, name + ".png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.array(img.pixels[:], dtype=np.float32).reshape(cell, cell, 4)
        bpy.data.images.remove(img)
        pad = ring + 2
        idx = np.clip(((np.arange(cell) - pad) * cell / (cell - 2 * pad)).astype(int), 0, cell - 1)
        inner = px[idx][:, idx]
        edge = (np.arange(cell) < pad) | (np.arange(cell) >= cell - pad)
        inner[edge, :, :] = 0; inner[:, edge, :] = 0
        px = outline(stylise(inner), ring)
        out = bpy.data.images.new("icon3_" + name, cell, cell, alpha=True)
        out.pixels = px.ravel().tolist(); out.filepath_raw = path; out.file_format = "PNG"; out.save()
        bpy.data.images.remove(out)
        c, r = i % cols, i // cols
        y0 = sheet_size - (margin + r * step) - cell
        sheet[y0:y0 + cell, margin + c * step:margin + c * step + cell] = px
    out = bpy.data.images.new("Sheet3", sheet_size, sheet_size, alpha=True)
    out.pixels = sheet.ravel().tolist(); out.filepath_raw = out_sheet; out.file_format = "PNG"; out.save()
    bpy.data.images.remove(out)
    print("ICONS3", out_sheet, len(objs))


render_set(names_v2, 200, 204, 2, 5, 1024, os.path.join(UI, "icons_v3_sheet.png"), os.path.join(UI, "icons_v3"), 6)
render_set(names_q, 252, 256, 2, 2, 512, os.path.join(UI, "icons_q3_sheet.png"), os.path.join(UI, "icons_q3"), 8)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "kk_icons_v3.blend"))
