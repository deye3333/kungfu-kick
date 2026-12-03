import bpy, math, json
from mathutils import Vector, Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FPS = 60; sc.render.fps = FPS
M, R, G = 0.43, 0.11, 9.81
RHO, AREA = 1.2, math.pi*R*R
KD = 0.5*RHO*0.25*AREA/M
KL = 0.5*RHO*0.20*AREA/M
E_BOUNCE, H_KEEP, MU_ROLL = 0.60, 0.78, 0.08
def simulate(speed, elev_deg, side_spin, aim_off_deg):
    el = math.radians(elev_deg); az = math.radians(aim_off_deg)
    v = Vector((math.sin(az)*math.cos(el), math.cos(az)*math.cos(el), math.sin(el)))*speed
    p = Vector((0, 0, R)); q = Quaternion()
    spin = side_spin; dt = 1.0/600; t = 0.0
    rolling = False; out = []; ev = {"bounces": []}
    step = 0; lastapex = 0.0
    while t < 20:
        if step % 10 == 0: out.append((p.copy(), q.copy()))
        sp = v.length
        if not rolling:
            a = Vector((0, 0, -G)) - KD*sp*v
            if sp > 0.1:
                a += KL*spin*sp*Vector((0, 0, 1)).cross(v)
            v += a*dt; p += v*dt
            spin *= (1 - 0.25*dt)
            lastapex = max(lastapex, p.z - R)
            w = Vector((0, 0, spin*40.0))
            if p.z <= R and v.z < 0:
                p.z = R
                ev["bounces"].append({"t": round(t, 2), "dist": round(p.y, 1), "apex_before": round(lastapex, 2), "speed_in": round(sp, 1)})
                lastapex = 0.0
                v.z = -v.z*E_BOUNCE; v.x *= H_KEEP; v.y *= H_KEEP; spin *= 0.5
                if v.z < 0.6:
                    v.z = 0; rolling = True; ev["roll_start"] = {"t": round(t, 2), "dist": round(p.y, 1), "speed": round(v.length, 1)}
        else:
            if sp < 0.05: break
            dec = MU_ROLL*G + KD*sp*sp
            v -= v.normalized()*min(sp, dec*dt); p += v*dt
            w = Vector((0, 0, 1)).cross(v)/R
        if w.length > 1e-6:
            q = Quaternion(w.normalized(), w.length*dt) @ q
        t += dt; step += 1
    ev["stop"] = {"t": round(t, 2), "dist": round(p.y, 1), "side": round(p.x, 1)}
    ev["max_side"] = round(max(abs(o[0].x) for o in out), 2)
    return out, ev
def mat(name, col):
    m = bpy.data.materials.new(name); m.diffuse_color = (col[0], col[1], col[2], 1); return m
def ball(name, x0, frames):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=24, ring_count=12)
    o = bpy.context.object; o.name = name
    o.data.materials.append(mat(name+"_w", (0.95, 0.95, 0.95))); o.data.materials.append(mat(name+"_k", (0.05, 0.05, 0.05)))
    for i, poly in enumerate(o.data.polygons): poly.material_index = 1 if (i//3) % 4 == 0 else 0
    o.rotation_mode = 'QUATERNION'
    for i, (p, q) in enumerate(frames):
        o.location = (p.x + x0, p.y, p.z); o.rotation_quaternion = q
        o.keyframe_insert("location", frame=i+1); o.keyframe_insert("rotation_quaternion", frame=i+1)
    return o
report = {}
shots = [("Bong_Thang", -4, 25, 18, 0.0, 0.0), ("Bong_Xoay", 4, 25, 16, -1.0, -9.0), ("Bong_Sut_Cang", 0, 32, 8, 0.0, 0.0)]
nmax = 0
for name, x0, spd, el, spin, aim in shots:
    fr, ev = simulate(spd, el, spin, aim); ball(name, x0, fr); report[name] = ev; nmax = max(nmax, len(fr))
sc.frame_start = 1; sc.frame_end = nmax + 30
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 45, 0)); g = bpy.context.object; g.scale = (30, 110, 1); g.name = "San_co"
g.data.materials.append(mat("co", (0.12, 0.45, 0.14)))
for d in range(10, 100, 10):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, d, 0.01)); c = bpy.context.object; c.scale = (30, 0.08, 0.02); c.name = "Vach_%dm" % d
    c.data.materials.append(mat("vach%d" % d, (1, 1, 1)))
bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.2, -0.5, 0.9)); pz = bpy.context.object; pz.scale = (0.45, 0.25, 1.8); pz.name = "Nguoi_1m8"
bpy.ops.object.light_add(type='SUN', location=(0, 0, 20)); bpy.context.object.data.energy = 3
bpy.ops.object.camera_add(location=(55, 30, 14)); cam = bpy.context.object; sc.camera = cam
tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt); tgt.location = (0, 30, 2)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
cam.data.lens = 28
json.dump(report, open(r"F:\KungfuKick\blender\ball_ref_report.json", "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=r"F:\KungfuKick\blender\ball_ref.blend")
