import sys, bpy
sys.path.insert(0, r'F:\KungfuKick\blender\brick')
bpy.ops.wm.read_factory_settings(use_empty=True)
import brickkit as K
K.selftest()
print('TEXSUM', K.make_textures(r'F:\KungfuKick\ui_assets\brick'))
spots = ((K.test_ground(), (0, 0, 0)), (K.tree(), (-10, 4, 0)), (K.rock(), (-12, -7, 0)), (K.train_wall(), (0, 9.5, 0)),
         (K.upgrade_pad(), (0, 2, 0)), (K.sell_stall(), (9, 4, 0)), (K.lantern(), (11.5, -8.5, 0)), (K.kick_pad(18, 6), (0, -13, 0)))
obs = []
for piece, loc in spots:
    for ob in piece.build(): ob.location = loc; obs.append(ob)
for ob in obs: ob.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.export_scene.fbx(filepath=r'F:\KungfuKick\roblox_assets\brick\KKB_Test.fbx', use_selection=True, global_scale=0.01,
                         apply_unit_scale=True, colors_type='SRGB', mesh_smooth_type='FACE')
print('EXPORTED', [o.name for o in obs])
