# Mở một file cú sút để xem ngay trong Blender: khung nhìn 3D sang camera, hiển thị Rendered (Eevee),
# lặp cả đoạn, con trỏ ở khung 1. Không tự Play: bấm Space để xem.
# Chạy: blender.exe kick_vfx_v2.blend -P open_kick_view_full.py
import bpy


def setup():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_perspective = 'CAMERA'
                space.shading.type = 'RENDERED'
                space.overlay.show_overlays = False
                return None
    return None


sc = bpy.context.scene
sc.use_preview_range = False
sc.frame_set(sc.frame_start)
bpy.app.timers.register(setup, first_interval=1.5)
