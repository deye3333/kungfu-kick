# Mở kick_vfx_v1.blend để xem ngay trong Blender: chuyển khung nhìn 3D sang camera, kiểu hiển thị Rendered (Eevee)
# đặt vùng phát lặp 25-70; bấm Space để xem. Chạy: blender.exe kick_vfx_v1.blend -P open_kick_vfx_view.py
import bpy


def setup():
    wm = bpy.context.window_manager
    for window in wm.windows:
        for area in window.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            space.region_3d.view_perspective = 'CAMERA'
            space.shading.type = 'RENDERED'
            space.overlay.show_overlays = False
            return None  # không tự Play: anh bấm Space để xem
    return None


# phát lặp đoạn quanh lúc chạm (khung 25-70), con trỏ ở khung 30
sc = bpy.context.scene
sc.use_preview_range = True
sc.frame_preview_start, sc.frame_preview_end = 25, 70
sc.frame_set(30)
bpy.app.timers.register(setup, first_interval=1.5)
