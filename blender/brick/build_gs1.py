# build_gs1.py -- batch GS1 (gate smash): the zone gate of build_b2.py again, same shape, but the parts the ball can break are their own
# meshes so the game can hide them: group "board" (sign board, its two gold trims, its two hangers) and the beam in three segments
# "beamL" / "beamM" / "beamR" (white, coloured with the club colour in game like "tint"). Everything else as before ("stud", "tint").
# Run headless:  blender -b --factory-startup -P F:\KungfuKick\blender\brick\build_gs1.py
# Output: roblox_assets\brick\KKB_GS1.fbx (the gate + the 2 x 2 x 2 pedestal as origin reference), built into the place by tools\BuildGateSmash.lua.
# brickkit.py is not edited. Palette set-up = build_b2.py (soften after the same K.P.update).
import sys, bpy
sys.path.insert(0, r'F:\KungfuKick\blender\brick')
bpy.ops.wm.read_factory_settings(use_empty=True)
import brickkit as K
from kkb_common import soften

K.P.update(standA='#2F5FD0', standB='#2A54BC', skinA='#F2C9A0', skinB='#C98F62', pants='#3A4056',
           shirt1='#EC4440', shirt2='#FFCB3D', shirt3='#F6F8FC', shirt4='#2FC4B8', shirt5='#9A6BE8')
soften(K.P)
assert K.P['grassA'] == '#68D94E', K.P['grassA']
P = K.P
W = '#FFFFFF'


def zone_gate():
    p = K.Piece('ZoneGate'); ST = (P['stoneA'],); GD = (P['gold'],)
    for s in (-1, 1):
        xa, xb = (52, 58) if s > 0 else (-58, -52)
        p.box(xa - 1, -4, 0, xb + 1, 4, 2, P['dark'])
        p.box(xa, -3, 2, xb, 3, 30, *ST)
        for z in (8, 20): p.box(xa - .25, -3.25, z, xb + .25, 3.25, z + 2, W, bottom=True, grp='tint')
        p.box(xa - 1, -4, 34, xb + 1, 4, 35, *GD, bottom=True); p.box(xa + 2, -1, 35, xb - 2, 1, 38, *GD)
    for name, xa, xb in (('beamL', -59, -20), ('beamM', -20, 20), ('beamR', 20, 59)):                # beam in the club colour, 3 segments
        p.box(xa, -3, 30, xb, 3, 34, W, bottom=True, grp=name)
    p.box(-52, -3.25, 29, 52, 3.25, 30, *GD, bottom=True)
    p.box(-20, -3.5, 22, 20, -3, 28, P['dark'], studs=False, bottom=True, grp='board')               # sign board
    for z in (21.5, 28): p.box(-20.5, -3.6, z, 20.5, -2.9, z + .5, P['gold'], studs=False, bottom=True, grp='board')
    for x in (-14, 13): p.box(x, -3.4, 28.5, x + 1, -3.1, 29, P['dark'], studs=False, grp='board')
    return p


names = K.export_fbx([zone_gate(), K.pedestal()], r'F:\KungfuKick\roblox_assets\brick\KKB_GS1.fbx')
for nm in sorted(names):
    me = bpy.data.objects[nm].data
    xs, ys, zs = zip(*[v.co[:] for v in me.vertices])
    print('GS1_MESH %-28s tris %5d  centre (%.2f, %.2f, %.2f)  size (%.2f, %.2f, %.2f)' % (
        nm, len(me.polygons) * 2, -(min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, (min(ys) + max(ys)) / 2,
        max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys)))
print('GS1_EXPORT_DONE', len(names))
