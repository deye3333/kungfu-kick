# build_gs2.py -- batch GS2 (gate smash, brick lattice): one more stud piece for the effect kit, the 2 x 4 brick.
# Run headless:  blender -b --factory-startup -P F:\KungfuKick\blender\brick\build_gs2.py
# Output: roblox_assets\brick\KKB_GS2.fbx with FXBrick4 = 4 x 2 x 1 (Roblox size 4, 1, 2; studs on +Y), white, coloured in game with
# MeshPart.Color, NEVER scaled. Added to ReplicatedStorage.KK_ImpactFX by tools\BuildGateBricks.lua. brickkit.py is not edited.
import sys, bpy
sys.path.insert(0, r'F:\KungfuKick\blender\brick')
bpy.ops.wm.read_factory_settings(use_empty=True)
import brickkit as K

p = K.Piece('FXBrick4')
p.box(-2, -1, 0, 2, 1, 1, '#FFFFFF', studs=True, bottom=True)
names = K.export_fbx([p], r'F:\KungfuKick\roblox_assets\brick\KKB_GS2.fbx')
for nm in names:
    me = bpy.data.objects[nm].data; me.calc_loop_triangles()
    xs, ys, zs = zip(*[v.co[:] for v in me.vertices])
    print('GS2_MESH %-22s tris %4d size %.2f %.2f %.2f' % (nm, len(me.loop_triangles), max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys)))
print('GS2_EXPORT_DONE', len(names))
