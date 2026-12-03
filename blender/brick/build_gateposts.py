# build_gateposts.py -- batch AF4 (gate boards off): the two posts of the zone gate of build_gs1.py WITHOUT anything across the lane
# (no beam, no gold slab, no sign board). Each post is its own piece, so no mesh has its centre above the lane:
# "GatePostL" (x -59..-51) and "GatePostR" (x 51..59): base, shaft, two club-colour bands (group "tint"), gold cap straight on the shaft.
# Run headless:  blender -b --factory-startup -P F:\KungfuKick\blender\brick\build_gateposts.py
# Output: roblox_assets\brick\KKB_GatePosts.fbx (2 posts + the 2 x 2 x 2 pedestal as origin reference), built into the place by
# tools\BuildGatePosts.lua. brickkit.py is not edited. Palette set-up = build_gs1.py.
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


def post(name, s):
    p = K.Piece(name); ST = (P['stoneA'],); GD = (P['gold'],)
    xa, xb = (52, 58) if s > 0 else (-58, -52)
    p.box(xa - 1, -4, 0, xb + 1, 4, 2, P['dark'])
    p.box(xa, -3, 2, xb, 3, 30, *ST)
    for z in (8, 20): p.box(xa - .25, -3.25, z, xb + .25, 3.25, z + 2, W, bottom=True, grp='tint')
    p.box(xa - .25, -3.25, 26, xb + .25, 3.25, 30, W, bottom=True, grp='tint')  # club colour at the head of the post (the beam colour)
    p.box(xa - 1, -4, 30, xb + 1, 4, 31, *GD, bottom=True); p.box(xa + 2, -1, 31, xb - 2, 1, 34, *GD)
    return p


names = K.export_fbx([post('GatePostL', -1), post('GatePostR', 1), K.pedestal()], r'F:\KungfuKick\roblox_assets\brick\KKB_GatePosts.fbx')
print('EXPORTED', names)
