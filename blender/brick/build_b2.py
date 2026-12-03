# build_b2.py -- batch B2 phase 1: the Brick pieces of the KICK LANE (repeatable, a lane of 20,000+ studs needs only these MeshIds).
# Run headless:  blender -b --factory-startup -P F:\KungfuKick\blender\brick\build_b2.py -- render
# Output: blender\brick\kk_brick_b2.blend (collection "Pieces": every piece in a row; collection "Scene": 440 studs of lane as the game
# would lay it out), blender\brick\b2_report.json (triangles per piece and of the scene), and with "render" the three check pictures
# concept\brick\b2_blender_lane.png / _gate.png / _stands.png. Nothing is exported or uploaded here (phase 2 does that).
# Frame of a piece: x across the lane, +y down the lane, z up; front of a piece = -y. Lane: x = -60 .. 60; banks from |x| = 60, 8 high.
import sys, bpy, math, random, json, os
sys.path.insert(0, r'F:\KungfuKick\blender\brick')
bpy.ops.wm.read_factory_settings(use_empty=True)
import brickkit as K
from kkb_common import soften
from mathutils import Vector

HERE = r'F:\KungfuKick\blender\brick'
SHOTS = r'F:\KungfuKick\concept\brick'
RENDER = 'render' in sys.argv
BANK = 8            # bank height (the Cartoon banks are 7: MapV2.BankHeight; 8 = the cliffs of the Brick start area and a whole stud row)
HALF = 60           # half width of the lane between the banks
LONG = 2000         # length of the long pieces (as the Cartoon LaneFloor / KK2_LaneBankLong)
SEG = 40            # conveyor segment of client\Stands.lua
WIDE = 108          # width of a bank: out to x = 168, the outer edge of the cliffs of the Brick start area
EXPORT = 'export' in sys.argv

K.P.update(standA='#2F5FD0', standB='#2A54BC', skinA='#F2C9A0', skinB='#C98F62', pants='#3A4056',
           shirt1='#EC4440', shirt2='#FFCB3D', shirt3='#F6F8FC', shirt4='#2FC4B8', shirt5='#9A6BE8')
soften(K.P)
assert K.P['grassA'] == '#68D94E', K.P['grassA']
P = K.P
W = '#FFFFFF'


def lane_floor():
    p = K.Piece('LaneFloor%d' % LONG); p.box(-HALF, 0, -2, HALF, LONG, 0, P['laneA'], P['laneB'], 4)
    for x in (-57, 56): p.box(x, 0, 0, x + 1, LONG, .06, P['white'], studs=False)                    # touch lines
    return p


def lane_bank():
    """Both banks, LONG studs: dirt wall, grass top. The jagged grass edge is the separate 40-stud piece BankEdge40."""
    p = K.Piece('LaneBank%d' % LONG); T = (P['topA'], P['topB'], 4)
    for xa, xb in ((-HALF - WIDE, -HALF), (HALF, HALF + WIDE)): p.box(xa, 0, 0, xb, LONG, BANK, P['dirtA'], P['dirtB'], 4, top=T)
    return p


def lane_apron():
    """Ground beside the lane between the kick line and the first bank step (d = 0 .. 32), both sides, out to the cliffs of the start area."""
    p = K.Piece('LaneApron')
    for xa, xb in ((-HALF - WIDE, -HALF), (HALF, HALF + WIDE)): p.box(xa, 0, -2, xb, 32, 0, P['grassA'], P['grassB'], 4)
    return p


def bank_edge():
    p = K.Piece('BankEdge%d' % SEG); rng = random.Random(21); T = (P['topA'], P['topB'])
    for fixed, sign in ((HALF, -1), (-HALF, 1)):
        a, depth, n = -SEG // 2, 4, 0
        while a < SEG // 2:
            w = min(rng.choice((2, 2, 4)), SEG // 2 - a); depth = max(2, min(6, depth + rng.choice((-2, 0, 2, 2, -2)))); n += 1
            t0, t1 = (fixed, fixed + .3) if sign > 0 else (fixed - .3, fixed)
            p.box(t0, a, BANK - depth, t1, a + w, BANK, T[n % 2]); a += w
    return p


def bank_end():
    """Start of the banks: four steps of 2 x 2 up to the bank height, both sides; y = 0 .. 8 (d = 32 .. 40)."""
    p = K.Piece('BankEnd'); T = (P['topA'], P['topB'], 4)
    for xa, xb in ((-HALF - WIDE, -HALF), (HALF, HALF + WIDE)):
        for k in range(BANK // 2): p.box(xa, 2 * k, 2 * k, xb, 8, 2 * k + 2, P['dirtA'], P['dirtB'], 4, top=T)
    return p


def stand():
    """Tiered stand, 40 wide, six steps of 2 x 2 (white / blue), back wall. Origin: front bottom centre; front = -y."""
    p = K.Piece('Stand%d' % SEG)
    for j in range(6):
        p.box(-20, 2 * j, 2 * j, 20, 12, 2 * j + 2, P['white'] if j % 2 == 0 else P['standA'])   # plain stud bricks: the checker is for the ground only
    p.box(-20, 12, 0, 20, 14, 15, P['standA'])
    p.box(-20, 11.75, 15, 20, 14.25, 15.5, P['gold'], studs=False, bottom=True)
    return p


def crowd(pose):
    """A row of ten block people, 4 studs apart, one mesh. Our own shape: flat boxes, no studs, no faces, no logos.
    pose A = standing, B = both arms up, C = hands together in front (clapping)."""
    p = K.Piece('Crowd_' + pose); rng = random.Random(5)
    for i in range(10):
        x = -18 + 4 * i; shirt = P['shirt%d' % (1 + (i * 3 + rng.randrange(2)) % 5)]; skin = P['skinA' if i % 3 else 'skinB']
        B = dict(studs=False)
        p.box(x - .7, -.35, 0, x + .7, .35, 1, P['pants'], **B)
        p.box(x - .95, -.4, 1, x + .95, .4, 2.5, shirt, **B)
        p.box(x - .55, -.55, 2.5, x + .55, .55, 3.6, skin, **B)
        if pose == 'B':
            for s in (-1, 1): p.box(x + s * 1.15 - .2, -.2, 2.2, x + s * 1.15 + .2, .2, 3.9, shirt, bottom=True, **B)
        elif pose == 'C':
            p.box(x - .5, -1.1, 1.7, x + .5, -.4, 2.1, shirt, bottom=True, **B)
    return p


def zone_gate():
    """One arch for every zone gate. Group "tint" (white) is coloured with the club colour in game; the sign text is placed by code
    on the dark board (40 x 6, front at y = -3.5, centre z = 25)."""
    p = K.Piece('ZoneGate'); ST = (P['stoneA'],); GD = (P['gold'],)
    for s in (-1, 1):
        xa, xb = (52, 58) if s > 0 else (-58, -52)
        p.box(xa - 1, -4, 0, xb + 1, 4, 2, P['dark'])
        p.box(xa, -3, 2, xb, 3, 30, *ST)
        for z in (8, 20): p.box(xa - .25, -3.25, z, xb + .25, 3.25, z + 2, W, bottom=True, grp='tint')
        p.box(xa - 1, -4, 34, xb + 1, 4, 35, *GD, bottom=True); p.box(xa + 2, -1, 35, xb - 2, 1, 38, *GD)
    p.box(-59, -3, 30, 59, 3, 34, W, bottom=True, grp='tint')                                      # beam in the club colour
    p.box(-52, -3.25, 29, 52, 3.25, 30, *GD, bottom=True)
    p.box(-20, -3.5, 22, 20, -3, 28, P['dark'], studs=False, bottom=True)                           # sign board
    for z in (21.5, 28): p.box(-20.5, -3.6, z, 20.5, -2.9, z + .5, P['gold'], studs=False, bottom=True)
    for x in (-14, 13): p.box(x, -3.4, 28.5, x + 1, -3.1, 29, P['dark'], studs=False)
    return p


def mark_pillar():
    """Distance mark (replaces the yellow / black WallPillar, 10 x 35.6 x 5). Group "tint" = club accent / gold in game.
    Number board: dark, 8 x 6, front at y = -2.6, centre z = 23, with a white Neon frame."""
    p = K.Piece('MarkPillar'); DK = (P['dark'],)
    p.box(-3, -3, 0, 3, 3, 2, *DK)
    for k in range(7):
        z = 2 + 4 * k
        if k % 2 == 0: p.box(-2, -2, z, 2, 2, z + 4, W, grp='tint')
        else: p.box(-2, -2, z, 2, 2, z + 4, *DK)
    p.box(-3, -3, 30, 3, 3, 31, P['gold'], bottom=True); p.box(-1, -1, 31, 1, 1, 34, W, grp='tint')
    p.box(-2, -2, 34, 2, 2, 35, P['gold'], bottom=True)
    p.box(-4, -2.6, 20, 4, -2, 26, P['dark'], studs=False, bottom=True)
    for xa, xb, za, zb in ((-4.3, 4.3, 26, 26.3), (-4.3, 4.3, 19.7, 20), (-4.3, -4, 20, 26), (4, 4.3, 20, 26)):
        p.nbox(xa, -2.7, za, xb, -1.9, zb, '#FFFFFF')
    return p


def zone_flag():
    p = K.Piece('ZoneFlag'); p.box(-.5, -.5, 0, .5, .5, 12, P['dark'])
    p.box(.5, -.15, 8, 5.5, .15, 12, W, studs=False, bottom=True, grp='tint'); p.box(-1, -1, 12, 1, 1, 13, P['gold'], bottom=True)
    return p


def cloud(w):
    """Plain white stud bricks (K.cloud uses the grey checker, which reads as a missing texture in the sky)."""
    p = K.Piece('CloudB%d' % w); c = P['white']
    p.box(-w, -8, 8, w, 8, 16, c, bottom=True); p.box(-w // 2, -8, 16, w // 2 + 8, 8, 24, c, bottom=True)
    p.box(-w - 10, -8, 0, w // 3, 8, 8, c, bottom=True); return p


MAKERS = (lane_floor, lane_bank, lane_apron, bank_edge, bank_end, stand, lambda: crowd('A'), lambda: crowd('B'), lambda: crowd('C'), zone_gate,
          mark_pillar, zone_flag, lambda: cloud(16), lambda: cloud(30), K.lantern, K.kick_pad, lambda: K.start_area(128, -96, 40, 8))
REUSED = ('Lantern6', 'KickPad', 'StartArea')         # already in the B1 asset: built here only for the pictures

# ------------------------------------------------------------------ build every piece once
sc = bpy.context.scene
c_pieces = bpy.data.collections.new('Pieces'); c_scene = bpy.data.collections.new('Scene')
sc.collection.children.link(c_pieces); sc.collection.children.link(c_scene)
lib, report, row_x = {}, {'pieces': {}}, 0.0
for mk in MAKERS:
    piece = mk(); obs = piece.build(c_pieces); lib[piece.name] = obs; tris = {}
    for ob in obs:
        ob.data.calc_loop_triangles(); tris[ob.name.split('__')[1]] = len(ob.data.loop_triangles)
    xs = [v.co.x for ob in obs for v in ob.data.vertices]
    for ob in obs: ob.location = (row_x - min(xs), -3000, 0)
    row_x += max(xs) - min(xs) + 10
    report['pieces'][piece.name] = dict(tris=sum(tris.values()), meshes=tris, new=piece.name not in REUSED)

# ------------------------------------------------------------------ materials (render only): vertex colour x stud overlay, as in Studio
TEX = HERE + r'\tex'
K.make_textures(TEX)
mats = {}


def material(group, tint=None):
    key = (group, tint)
    if key in mats: return mats[key]
    m = bpy.data.materials.new('KKB_%s%s' % (group, '_' + tint if tint else '')); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    if group.startswith('neon_'):
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = K.lin(group[5:]); em.inputs['Strength'].default_value = 1.6
        nt.links.new(em.outputs[0], out.inputs['Surface']); mats[key] = m; return m
    if tint:
        base = nt.nodes.new('ShaderNodeRGB'); base.outputs[0].default_value = K.lin(tint); col = base.outputs[0]
    else:
        base = nt.nodes.new('ShaderNodeVertexColor'); base.layer_name = 'Col'; col = base.outputs['Color']
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(TEX + (r'\kkb_chk4_color.png' if group == 'chk4' else r'\kkb_stud_color.png'), check_existing=True)
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.inputs['Color2'].default_value = (0, 0, 0, 1)
    nt.links.new(img.outputs['Alpha'], mix.inputs['Fac']); nt.links.new(col, mix.inputs['Color1'])
    nt.links.new(mix.outputs[0], bsdf.inputs['Base Color'])
    nimg = nt.nodes.new('ShaderNodeTexImage'); nimg.image = bpy.data.images.load(TEX + r'\kkb_stud_normal.png', check_existing=True)
    nimg.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nimg.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.75
    for nme in ('Specular IOR Level', 'Specular'):
        if nme in bsdf.inputs: bsdf.inputs[nme].default_value = 0.0
    mats[key] = m; return m


scene_tris, scene_objs, batches = 0, 0, set()
tinted = {}


def put(name, x, y, z=0.0, turn=0.0, tint=None):
    """An instance of a piece in the Scene collection (shared mesh data; a tinted group gets its own copy per colour)."""
    global scene_tris, scene_objs
    for src in lib[name]:
        group = src.name.split('__')[1]; me = src.data
        if group == 'tint':
            k = (src.name, tint or 'FFFFFF')
            if k not in tinted:
                tinted[k] = me.copy(); tinted[k].materials.clear(); tinted[k].materials.append(material('stud', tint or '#FFFFFF'))
            me = tinted[k]
        elif not me.materials: me.materials.append(material(group))
        ob = bpy.data.objects.new('S_' + src.name, me); ob.location = (x, y, z); ob.rotation_euler = (0, 0, math.radians(turn))
        c_scene.objects.link(ob); me.calc_loop_triangles(); scene_tris += len(me.loop_triangles); scene_objs += 1
        batches.add((src.name, tint if group == 'tint' else None))


CLUB = ('#EC5F5C', '#3F9BE0', '#FFCB3D')          # example club colours for the pictures
put('StartArea', 0, 0); put('KickPad', 0, -3); put('LaneFloor%d' % LONG, 0, 0); put('BankEnd', 0, 32); put('LaneApron', 0, 0); put('LaneBank%d' % LONG, 0, 40)
rng = random.Random(8)
for k in range(11):
    y = 60 + SEG * k; zone = CLUB[0] if y < 300 else CLUB[1]
    put('BankEdge%d' % SEG, 0, y)
    for s in (1, -1):
        put('Stand%d' % SEG, s * 64, y, BANK, -90 * s)
        if k % 2 == 0:
            for j, pose in ((0, 'ABC'[(k // 2) % 3]), (3, 'ABC'[(k // 2 + 1) % 3])):
                put('Crowd_' + pose, s * (64 + 2 * j + 1), y, BANK + 2 * j + 2, -90 * s)
        put('ZoneFlag', s * 62.5, y + 20, BANK, 0 if s > 0 else 180, zone); put('Lantern6', s * 62.5, y - 20, BANK)
for n, y in enumerate((120, 240, 400, 600, 840, 1120), 1):
    for s in (1, -1): put('MarkPillar', s * 55, y, 0, 0, '#FFCB3D' if n % 5 == 0 else (CLUB[0] if y < 300 else CLUB[1]))
put('ZoneGate', 0, 300, 0, 0, CLUB[1]); put('ZoneGate', 0, 1300, 0, 0, CLUB[2])
for i in range(12):                                # sparse clouds, 60 .. 160 up, one every 150 studs or so, left and right in turn
    s = 1 if i % 2 == 0 else -1
    put('CloudB16' if i % 3 else 'CloudB30', s * rng.randrange(50, 150), 180 + 150 * i + rng.randrange(-40, 40), rng.randrange(60, 160), rng.choice((0, 90)))
report['scene'] = dict(tris=scene_tris, objects=scene_objs, batches=len(batches),
                       note='440 studs of dressed lane + start area + 2 gates + 12 clouds; batches = distinct (mesh, tint) pairs')

# ------------------------------------------------------------------ light, sky, cameras
sky = (84 / 255, 190 / 255, 255 / 255)
world = bpy.data.worlds.new('KKB_World'); sc.world = world; world.use_nodes = True
nt = world.node_tree; bg = nt.nodes['Background']; wout = nt.nodes['World Output']
bg2 = nt.nodes.new('ShaderNodeBackground'); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
AMB = float(os.environ.get('KKB_AMB', '0.93')); SUN = float(os.environ.get('KKB_SUN', '0.62'))
bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = AMB            # what lights the scene
bg2.inputs['Color'].default_value = K.lin('#%02X%02X%02X' % (62, 191, 230))   # the sky as it shows in game (B1b); bg2.inputs['Strength'].default_value = 1  # what the camera sees
nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], wout.inputs['Surface'])
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sun.data.energy = SUN; sun.data.angle = math.radians(3)
sun.rotation_euler = Vector((-0.35, -0.45, 0.82)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(sun)
cams = {}
for name, pos, look in (('lane', (0, -12, 7), (0, 160, 6)), ('gate', (26, 236, 11), (-4, 300, 19)), ('stands', (14, 118, 11), (70, 172, 14))):
    cd = bpy.data.cameras.new('Cam_' + name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(80); cd.clip_end = 6000
    cam = bpy.data.objects.new('Cam_' + name, cd); cam.location = pos
    cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(cam); cams[name] = cam
sc.camera = cams['lane']
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'
engine = None
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = eng; engine = eng; break
    except Exception: pass
report['engine'] = engine; report['light'] = dict(ambient=AMB, sun=SUN)
bpy.ops.wm.save_as_mainfile(filepath=HERE + r'\kk_brick_b2.blend')
json.dump(report, open(HERE + r'\b2_report.json', 'w'), indent=1)
for k, v in report['pieces'].items(): print('B2_PIECE %-16s tris %5d %s %s' % (k, v['tris'], 'new' if v['new'] else 'B1 ', v['meshes']))
print('B2_SCENE', report['scene'], 'ENGINE', engine)
if RENDER:
    for name, cam in cams.items():
        sc.camera = cam; sc.render.filepath = SHOTS + r'\b2_blender_%s.png' % name; bpy.ops.render.render(write_still=True)
    print('B2_RENDER_DONE')
if EXPORT:
    # phase 2: the new pieces in ONE FBX, every piece at its own origin, plus the 2 x 2 x 2 pedestal as the origin reference of the
    # template builder (tools\BuildBrick.lua). Meta: bounding box centre / size (Roblox axes) and triangles per mesh.
    OUT = r'F:\KungfuKick\roblox_assets\brick'
    for ob in list(bpy.data.objects):
        if ob.name.startswith('KKB_'): ob.name = 'L_' + ob.name          # the export builds its own objects under the plain names
    for me in list(bpy.data.meshes):
        if me.name.startswith('KKB_'): me.name = 'L_' + me.name
    pieces = [mk() for mk in MAKERS]; pieces = [p for p in pieces if p.name not in REUSED] + [K.pedestal()]
    names = K.export_fbx(pieces, OUT + r'\KKB_B2.fbx'); total = 0
    with open(OUT + r'\KKB_B2_meta.lua', 'w') as f:
        f.write('-- generated by blender\\brick\\build_b2.py: bounding box centre and size (Roblox axes, piece origin = 0) and triangles of every mesh\nreturn {\n')
        for nm in sorted(names):
            me = bpy.data.objects[nm].data; xs, ys, zs = zip(*[v.co[:] for v in me.vertices]); t = len(me.polygons) * 2; total += t
            f.write('\t["%s"] = { c = Vector3.new(%.4f, %.4f, %.4f), s = Vector3.new(%.4f, %.4f, %.4f), t = %d },\n' % (
                nm, -(min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys), t))
        f.write('}\n')
    print('B2_EXPORT', len(names), 'meshes', total, 'tris', sorted(names))
