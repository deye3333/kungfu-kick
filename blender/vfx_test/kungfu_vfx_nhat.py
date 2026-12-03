import bpy
import math
import random
from mathutils import Vector, Euler


def clear_scene():
    # [Claude sửa 2] read_factory_settings bị chặn khi chạy trong cửa sổ Blender. Dòng gốc:
    # bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def setup_world_and_render(scene):
    # [Claude sửa 1] Blender 5.3 không còn 'BLENDER_EEVEE_NEXT' và use_gtao, dòng gốc rơi về Cycles (xem viewport chậm). Dòng gốc:
    # scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.types, 'SceneEEVEE') and hasattr(scene.eevee, 'use_gtao') else 'CYCLES'
    scene.render.engine = 'BLENDER_EEVEE'
    scene.frame_start = 1
    scene.frame_end = 100
    scene.render.fps = 30

    if scene.render.engine == 'CYCLES':
        scene.cycles.samples = 64
        scene.cycles.use_denoising = True
    else:
        scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = True
            scene.eevee.bloom_intensity = 0.08
            scene.eevee.bloom_threshold = 0.8

    world = bpy.data.worlds.new("KungFuVFX_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.015, 0.018, 0.03, 1.0)
    bg.inputs["Strength"].default_value = 0.4
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Camera góc thấp kịch tính nhìn lên cột khí & cầu thủ
    cam_data = bpy.data.cameras.new("VFX_Camera")
    cam_data.lens = 28.0
    cam_obj = bpy.data.objects.new("VFX_Camera", cam_data)
    cam_obj.location = (0.0, -11.5, 3.2)
    direction = Vector((0.0, 0.0, 2.6)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Đèn phụ tạo khối
    light_data = bpy.data.lights.new("Rim_Light", type='POINT')
    light_data.energy = 2500.0
    light_data.color = (1.0, 0.75, 0.4)
    light_obj = bpy.data.objects.new("Rim_Light", light_data)
    light_obj.location = (3.5, -3.5, 4.5)
    scene.collection.objects.link(light_obj)


def create_pitch_and_ball(col):
    # Mặt sân bóng tối tông trầm để hiệu ứng phát sáng nổi bật
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
    pitch = bpy.context.active_object
    pitch.name = "Soccer_Pitch"
    link_obj(pitch, col)

    mat_pitch = bpy.data.materials.new("Mat_Dark_Pitch")
    mat_pitch.use_nodes = True
    nt = mat_pitch.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.02, 0.06, 0.03, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.05, 0.13, 0.06, 1.0)

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.75
    pitch.data.materials.append(mat_pitch)

    # Quả bóng tại điểm chạm đất
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.45, location=(0.0, -0.8, 0.45))
    ball = bpy.context.active_object
    ball.name = "Impact_Football"
    bpy.ops.object.shade_smooth()
    link_obj(ball, col)

    mat_ball = bpy.data.materials.new("Mat_Football")
    mat_ball.use_nodes = True
    nt_b = mat_ball.node_tree
    bsdf_b = nt_b.nodes.get("Principled BSDF")
    tc_b = nt_b.nodes.new("ShaderNodeTexCoord")
    vor = nt_b.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 4.5
    ramp_b = nt_b.nodes.new("ShaderNodeValToRGB")
    ramp_b.color_ramp.elements[0].position = 0.35
    ramp_b.color_ramp.elements[0].color = (0.05, 0.05, 0.06, 1.0)
    ramp_b.color_ramp.elements[1].position = 0.36
    ramp_b.color_ramp.elements[1].color = (0.92, 0.92, 0.95, 1.0)
    nt_b.links.new(tc_b.outputs["Object"], vor.inputs["Vector"])
    nt_b.links.new(vor.outputs["Distance"], ramp_b.inputs["Fac"])
    nt_b.links.new(ramp_b.outputs["Color"], bsdf_b.inputs["Base Color"])
    bsdf_b.inputs["Roughness"].default_value = 0.35
    ball.data.materials.append(mat_ball)


def create_energy_pillar_shader():
    mat = bpy.data.materials.new("Mat_KungFu_Chi_Pillar")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 6.5

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")

    # Cuộn vân năng lượng theo trục Z (thời gian qua frame)
    time_node = nt.nodes.new("ShaderNodeValue")
    time_node.label = "Anim_Time"
    time_node.outputs[0].default_value = 0.0

    # Tạo keyframe cho biến thời gian
    time_node.outputs[0].keyframe_insert("default_value", frame=1)
    time_node.outputs[0].default_value = 4.5
    time_node.outputs[0].keyframe_insert("default_value", frame=100)

    comb_map = nt.nodes.new("ShaderNodeCombineXYZ")
    math_z = nt.nodes.new("ShaderNodeMath")
    math_z.operation = 'SUBTRACT'
    nt.links.new(tc.outputs["Generated"], sep_xyz.inputs["Vector"])
    nt.links.new(sep_xyz.outputs["Z"], math_z.inputs[0])
    nt.links.new(time_node.outputs[0], math_z.inputs[1])

    nt.links.new(sep_xyz.outputs["X"], comb_map.inputs["X"])
    nt.links.new(sep_xyz.outputs["Y"], comb_map.inputs["Y"])
    nt.links.new(math_z.outputs["Value"], comb_map.inputs["Z"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Distortion"].default_value = 1.6

    # Gradient chuyển màu Cam lửa -> Xanh ngọc -> Tím linh khí quanh cột
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    e0 = ramp_col.color_ramp.elements[0]
    e0.position = 0.15
    e0.color = (1.0, 0.35, 0.03, 1.0)  # Cam lửa

    e1 = ramp_col.color_ramp.elements[1]
    e1.position = 0.85
    e1.color = (0.65, 0.12, 1.0, 1.0)   # Tím linh khí

    e_mid = ramp_col.color_ramp.elements.new(0.5)
    e_mid.color = (0.08, 0.95, 0.45, 1.0)  # Xanh ngọc khí công

    # Mờ dần ở đỉnh cột (Z cao)
    ramp_fade = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fade.color_ramp.elements[0].position = 0.0
    ramp_fade.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_fade.color_ramp.elements[1].position = 0.95
    ramp_fade.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    math_alpha = nt.nodes.new("ShaderNodeMath")
    math_alpha.operation = 'MULTIPLY'

    nt.links.new(comb_map.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp_col.inputs["Fac"])
    nt.links.new(sep_xyz.outputs["Z"], ramp_fade.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], math_alpha.inputs[0])
    nt.links.new(ramp_fade.outputs["Color"], math_alpha.inputs[1])

    nt.links.new(ramp_col.outputs["Color"], emit.inputs["Color"])
    nt.links.new(math_alpha.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND'
    return mat


def create_energy_pillar(col):
    mat_pillar = create_energy_pillar_shader()

    # Cột trụ ngoài lớn
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.1, depth=12.0, location=(0.0, 0.0, 6.0))
    outer_pillar = bpy.context.active_object
    outer_pillar.name = "Chi_Pillar_Outer"
    bpy.ops.object.shade_smooth()
    outer_pillar.data.materials.append(mat_pillar)
    link_obj(outer_pillar, col)

    # Lõi năng lượng bên trong sáng hơn
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.25, depth=12.0, location=(0.0, 0.0, 6.0))
    inner_pillar = bpy.context.active_object
    inner_pillar.name = "Chi_Pillar_Inner"
    bpy.ops.object.shade_smooth()
    inner_pillar.data.materials.append(mat_pillar)
    link_obj(inner_pillar, col)

    # Vòng khí xoáy quanh chân cột
    for idx, r in enumerate([1.6, 2.5]):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r,
            minor_radius=0.06,
            major_segments=48,
            minor_segments=12,
            location=(0.0, 0.0, 0.35 + idx * 0.25)
        )
        ring = bpy.context.active_object
        ring.name = f"Chi_Shockwave_Ring_{idx+1}"
        ring.data.materials.append(mat_pillar)
        link_obj(ring, col)


def create_ground_cracks(col):
    # Các tia nứt / tia năng lượng tỏa ra dưới mặt sân như ảnh tham chiếu
    mat_crack = bpy.data.materials.new("Mat_Ground_Crack_Glow")
    mat_crack.use_nodes = True
    nt = mat_crack.node_tree
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 0.45, 0.08, 1.0)
    emit.inputs["Strength"].default_value = 8.0
    out = nt.nodes.get("Material Output")
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    rng = random.Random(47)
    num_rays = 18
    for i in range(num_rays):
        angle = (2.0 * math.pi * i) / num_rays + rng.uniform(-0.12, 0.12)
        length = rng.uniform(3.2, 6.8)
        curve_data = bpy.data.curves.new(f"Crack_Curve_{i+1}", type='CURVE')
        curve_data.dimensions = '3D'
        curve_data.bevel_depth = 0.035
        curve_data.bevel_resolution = 4

        spline = curve_data.splines.new('POLY')
        pts = 6
        spline.points.add(pts - 1)
        for p_idx in range(pts):
            t = p_idx / (pts - 1)
            dist = 1.1 + t * length
            jitter = rng.uniform(-0.22, 0.22) * t
            px = math.cos(angle) * dist - math.sin(angle) * jitter
            py = math.sin(angle) * dist + math.cos(angle) * jitter
            pz = 0.03
            spline.points[p_idx].co = (px, py, pz, 1.0)

        crack_obj = bpy.data.objects.new(f"Ground_Crack_{i+1}", curve_data)
        crack_obj.data.materials.append(mat_crack)
        link_obj(crack_obj, col)


def create_kungfu_player_and_shards(col):
    # Nhân vật cầu thủ Kungfu phong cách khối Roblox ở trung tâm cột sáng
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0.0, 0.0, 2.6))
    rig_root = bpy.context.active_object
    rig_root.name = "KungFu_Player_Rig"
    link_obj(rig_root, col)

    mat_suit = bpy.data.materials.new("Mat_KungFu_Gi")
    mat_suit.use_nodes = True
    mat_suit.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.92, 0.92, 0.96, 1.0)

    mat_belt = bpy.data.materials.new("Mat_KungFu_Belt")
    mat_belt.use_nodes = True
    bsdf_belt = mat_belt.node_tree.nodes["Principled BSDF"]
    bsdf_belt.inputs["Base Color"].default_value = (0.85, 0.12, 0.12, 1.0)
    bsdf_belt.inputs["Emission Color"].default_value = (1.0, 0.25, 0.05, 1.0)
    bsdf_belt.inputs["Emission Strength"].default_value = 2.0

    parts = [
        ("Head", (0.0, 0.0, 1.35), (0.42, 0.42, 0.42), mat_suit),
        ("Torso", (0.0, 0.0, 0.65), (0.65, 0.38, 0.72), mat_suit),
        ("Belt", (0.0, 0.0, 0.30), (0.68, 0.41, 0.14), mat_belt),
        ("Arm_L", (-0.52, 0.15, 0.72), (0.28, 0.28, 0.65), mat_suit),
        ("Arm_R", (0.52, 0.20, 0.75), (0.28, 0.28, 0.65), mat_suit),
        ("Leg_L", (-0.22, -0.10, -0.25), (0.30, 0.30, 0.72), mat_suit),
        ("Leg_R", (0.24, 0.25, -0.18), (0.30, 0.30, 0.72), mat_suit),
    ]

    for p_name, loc, scale, mat in parts:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=rig_root.location + Vector(loc))
        part = bpy.context.active_object
        part.name = f"Player_{p_name}"
        part.scale = scale
        part.parent = rig_root
        part.data.materials.append(mat)
        link_obj(part, col)

    # Mảnh vỡ phát sáng tụ lại quanh cầu thủ để lắp ráp thành hình
    mat_shard = bpy.data.materials.new("Mat_Energy_Shard")
    mat_shard.use_nodes = True
    nt_s = mat_shard.node_tree
    bsdf_s = nt_s.nodes.get("Principled BSDF")
    bsdf_s.inputs["Base Color"].default_value = (1.0, 0.65, 0.15, 1.0)
    bsdf_s.inputs["Emission Color"].default_value = (1.0, 0.5, 0.08, 1.0)
    bsdf_s.inputs["Emission Strength"].default_value = 5.5

    rng = random.Random(2026)
    num_shards = 28
    for i in range(num_shards):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.14, 0.32))
        shard = bpy.context.active_object
        shard.name = f"Assembly_Shard_{i+1:02d}"
        shard.scale = (
            rng.uniform(0.6, 1.8),
            rng.uniform(0.4, 1.2),
            rng.uniform(0.8, 2.0),
        )
        shard.data.materials.append(mat_shard)
        link_obj(shard, col)

        # Vị trí đích: ôm sát quanh thân cầu thủ ở trung tâm
        target_pos = Vector((
            0.0 + rng.uniform(-0.65, 0.65),
            0.0 + rng.uniform(-0.55, 0.55),
            2.6 + rng.uniform(-0.9, 1.4),
        ))

        # Vị trí đầu (frame 1): văng rộng xung quanh cột khí
        angle = rng.uniform(0.0, 2.0 * math.pi)
        radius = rng.uniform(2.8, 5.2)
        start_pos = Vector((
            math.cos(angle) * radius,
            math.sin(angle) * radius,
            rng.uniform(0.6, 5.2),
        ))

        shard.location = start_pos
        shard.rotation_euler = Euler((
            rng.uniform(0, 6.28),
            rng.uniform(0, 6.28),
            rng.uniform(0, 6.28),
        ))

        # Keyframe: frame 1 văng ra -> frame 65 hút vào khớp hình -> frame 100 giữ nguyên tư thế
        shard.keyframe_insert("location", frame=1)
        shard.keyframe_insert("rotation_euler", frame=1)

        mid_pos = start_pos.lerp(target_pos, 0.45) + Vector((0.0, 0.0, 0.6))
        shard.location = mid_pos
        shard.rotation_euler = Euler((2.5, 1.8, 3.1))
        shard.keyframe_insert("location", frame=35)
        shard.keyframe_insert("rotation_euler", frame=35)

        shard.location = target_pos
        shard.rotation_euler = Euler((0.0, 0.0, 0.0))
        shard.keyframe_insert("location", frame=65)
        shard.keyframe_insert("rotation_euler", frame=65)

        shard.keyframe_insert("location", frame=100)


def main():
    clear_scene()
    scene = bpy.context.scene
    setup_world_and_render(scene)

    col_env = get_or_create_collection("01_Pitch_And_Ball")
    col_vfx = get_or_create_collection("02_KungFu_Chi_VFX")
    col_char = get_or_create_collection("03_Player_And_Shards")

    create_pitch_and_ball(col_env)
    create_energy_pillar(col_vfx)
    create_ground_cracks(col_vfx)
    create_kungfu_player_and_shards(col_char)

    scene.frame_set(45)
    print("Da tao xong canh VFX Kung Fu Kick Evolution!")


if __name__ == "__main__":
    main()
