# Nuong khoi THE TICH cua kick_vfx_v4 (cung cong thuc vat lieu smoke_mat: dac o tam, loang ra mep, co nhieu) thanh anh flipbook
# 4 x 4 khung, 1024 x 1024, nen trong suot, de dung cho ParticleEmitter cua Roblox (FlipbookLayout Grid4x4, OneShot).
# Chay NEN, khong mo cua so, khong dung toi phien Blender dang mo:
#   blender -b --factory-startup -P render_smoke_flipbook.py -- <ten> <hex mau>
import bpy, math, os, sys, random
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = argv[0] if argv else "khoi_dau_nong"
HEX = argv[1] if len(argv) > 1 else "ECEEF2"
OUT_DIR = r"F:\KungfuKick\roblox_assets"
TMP = os.path.join(OUT_DIR, "_flipbook_tmp")
os.makedirs(TMP, exist_ok=True)
FRAMES, CELL = 16, 256
col = tuple(int(HEX[i:i + 2], 16) / 255 for i in (0, 2, 4))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = CELL
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
try:
    sc.view_settings.view_transform = "Standard"
    sc.eevee.volumetric_tile_size = '2'
    sc.eevee.volumetric_samples = 128
    sc.eevee.use_volumetric_shadows = True
    sc.eevee.volumetric_start = 0.1
    sc.eevee.volumetric_end = 40.0
except Exception as e:
    print("eevee:", e)
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.78, 0.85, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
sc.world = world

# vat lieu khoi the tich (giong smoke_mat trong build_kick_vfx_v4.py)
m = bpy.data.materials.new("Khoi")
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputMaterial")
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (*col, 1)
tc = nt.nodes.new("ShaderNodeTexCoord")
ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = 'LENGTH'
nt.links.new(tc.outputs["Object"], ln.inputs[0])
fall = nt.nodes.new("ShaderNodeMath"); fall.operation = 'SUBTRACT'; fall.use_clamp = True; fall.inputs[0].default_value = 1.0
nt.links.new(ln.outputs["Value"], fall.inputs[1])
soft = nt.nodes.new("ShaderNodeMath"); soft.operation = 'POWER'; soft.inputs[1].default_value = 1.3
nt.links.new(fall.outputs[0], soft.inputs[0])
noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 2.2; noise.inputs["Detail"].default_value = 3.0
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
nf = nt.nodes.new("ShaderNodeMath"); nf.operation = 'MULTIPLY_ADD'; nf.inputs[1].default_value = 1.5; nf.inputs[2].default_value = 0.1
nt.links.new(noise.outputs[0], nf.inputs[0])
m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'
nt.links.new(soft.outputs[0], m1.inputs[0]); nt.links.new(nf.outputs[0], m1.inputs[1])
info = nt.nodes.new("ShaderNodeObjectInfo")
m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'
nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(info.outputs["Alpha"], m2.inputs[1])
m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 5.0
nt.links.new(m2.outputs[0], m3.inputs[0])
nt.links.new(m3.outputs[0], vol.inputs["Density"])
nt.links.new(vol.outputs[0], out.inputs["Volume"])

# mot cum 7 khoi cau khoi: no dan, troi nhe ra ngoai, tan dan qua 16 khung
rn = random.Random(11)
puffs = []
for i in range(7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    ob = bpy.context.object
    ob.data.materials.append(m)
    ang, rad = rn.uniform(0, math.tau), (0 if i == 0 else rn.uniform(0.35, 0.8))
    puffs.append((ob, math.cos(ang) * rad, math.sin(ang) * rad, rn.uniform(-0.3, 0.3), rn.uniform(0.55, 0.95), rn.uniform(0, 6)))
for f in range(FRAMES):
    u = f / (FRAMES - 1)
    for (ob, x, z, y, size, spin) in puffs:
        grow = size * (0.45 + 0.75 * (1 - (1 - u) ** 2))
        drift = 0.55 + 0.6 * (1 - (1 - u) ** 2)
        ob.location = (x * drift, y, z * drift + 0.25 * u)
        ob.scale = (grow, grow, grow)
        ob.rotation_euler = (spin + u * 0.6, spin * 0.5, spin * 0.3 + u * 0.4)
        ob.color = (1, 1, 1, (1 - u) ** 1.15 * (0.55 + 0.45 * min(1, f / 1.5)))
        for path in ("location", "scale", "rotation_euler", "color"):
            ob.keyframe_insert(path, frame=f + 1)

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 2.9
cam = bpy.data.objects.new("Cam", cam_data)
cam.location = (0, -12, 0.15)
cam.rotation_euler = (math.radians(90), 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
sun_data = bpy.data.lights.new("Sun", 'SUN')
sun_data.energy = 4.5
sun = bpy.data.objects.new("Sun", sun_data)
sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(-35))
sc.collection.objects.link(sun)

sheet = np.zeros((CELL * 4, CELL * 4, 4), dtype=np.float32)
for f in range(FRAMES):
    sc.frame_set(f + 1)
    path = os.path.join(TMP, "%s_%02d.png" % (NAME, f))
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(CELL, CELL, 4)
    r, c = f // 4, f % 4
    sheet[(3 - r) * CELL:(4 - r) * CELL, c * CELL:(c + 1) * CELL, :] = px     # anh Blender goc o duoi-trai; flipbook doc tu tren xuong
    bpy.data.images.remove(img)
res = bpy.data.images.new(NAME, CELL * 4, CELL * 4, alpha=True)
res.pixels = sheet.ravel().tolist()
res.filepath_raw = os.path.join(OUT_DIR, NAME + "_flipbook.png")
res.file_format = 'PNG'
res.save()
a = sheet[:, :, 3]
print("FLIPBOOK", NAME, "alpha_max=%.2f alpha_mean=%.3f rgb_mean=%.2f" % (float(a.max()), float(a.mean()), float(sheet[:, :, :3][a > 0.05].mean()) if (a > 0.05).any() else 0))
