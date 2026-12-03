# chạy kungfu_vfx_nhat.py rồi lưu .blend (dùng khi chạy nền -b)
import bpy, os, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
runpy.run_path(os.path.join(HERE, 'kungfu_vfx_nhat.py'), run_name='__main__')
sc = bpy.context.scene; sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'kungfu_vfx_nhat.blend'))
print('SAVED', sc.render.engine, len(bpy.data.objects), sc.camera.name)
