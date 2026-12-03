# Kungfu Kick Evolution - AF3a: secret shot tier 1 "SKY BICYCLE" cutscene preview (bicycle kick + anime style charge).
# Run:  blender -b --factory-startup -P build_secret_bicycle_v1.py [-- render]
# Writes secret_bicycle_v1.blend and secret_bicycle_v1_report.json next to this file. "render" also writes check stills to preview/.
# Rig: R15 block rig from ..\kick_mocap.blend (armature "R15", mesh "Body"). Lane direction is +Y, 1 unit = 1 stud, 30 fps.
import bpy, math, random, json, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'kick_mocap.blend')
OUT = os.path.join(HERE, 'secret_bicycle_v1.blend')
FPS, F0, F1 = 30, 1, 150
CONTACT, RELEASE = 78, 85            # the foot meets the ball / end of the freeze
TIER = dict(name='SKY BICYCLE', odds='1 in 100', hi=(0.30, 0.92, 1.0), white=(1.0, 1.0, 1.0), mid=(0.08, 0.27, 0.80), deep=(0.012, 0.035, 0.14))
random.seed(7)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ------------------------------------------------------------------ tracks
def pchip(keys):
    xs = [float(k[0]) for k in keys]; ys = [float(k[1]) for k in keys]; n = len(xs)
    if n == 1: return lambda f: ys[0]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]; d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * h[i] + h[i - 1]; w2 = h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def ev(f):
        if f <= xs[0]: return ys[0]
        if f >= xs[-1]: return ys[-1]
        i = 0
        while xs[i + 1] < f: i += 1
        t = (f - xs[i]) / h[i]; t2 = t * t; t3 = t2 * t
        return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1]
    return ev


def vtrack(keys):
    c = [pchip([(k[0], k[1][i]) for k in keys]) for i in range(3)]
    return lambda f: Vector((c[0](f), c[1](f), c[2](f)))


def const(v): return lambda f: Vector(v)


def Rx(a): return Matrix.Rotation(math.radians(a), 3, 'X')
def Rz(a): return Matrix.Rotation(math.radians(a), 3, 'Z')


# Hips (LowerTorso joint, 2.006 when standing straight). The player ends 3.4 studs down the lane, facing the kick spot.
T_P = vtrack([(1, (0, 0, 1.80)), (18, (0, 0, 1.80)), (21, (0.05, 0.12, 1.72)), (24, (0, 0.05, 1.78)), (29, (0, 0, 1.70)), (33, (0, 0, 1.45)),
              (35, (0, 0.02, 1.22)), (36, (0, 0.08, 1.85)), (44, (0, 0.35, 3.2)), (54, (0, 0.7, 4.1)), (66, (0, 1.0, 4.45)), (78, (0, 1.2, 4.4)),
              (85, (0, 1.2, 4.4)), (89, (0, 1.75, 4.5)), (92, (0, 2.2, 4.3)), (95, (0, 2.65, 3.9)), (98, (0, 3.0, 3.1)), (100, (0, 3.2, 2.35)),
              (102, (0, 3.35, 1.6)), (103, (0, 3.4, 1.3)), (106, (0, 3.4, 1.05)), (118, (0, 3.4, 1.72)), (150, (0, 3.4, 1.72))])
T_YAW = pchip([(1, 0), (24, 0), (29, 95), (33, 180), (150, 180)])
T_PITCH = pchip([(1, 0), (18, 0), (21, -4), (24, 0), (33, -10), (35, -16), (36, 6), (44, 30), (54, 62), (66, 92), (78, 108), (85, 108), (89, 150),
                 (92, 180), (95, 218), (98, 262), (100, 300), (102, 330), (103, 340), (106, 346), (118, 360), (150, 360)])   # + = lean back; 108 to 360 = back flip
T_BEND = pchip([(1, 4), (8, 2), (12, 8), (18, 5), (24, 0), (33, -12), (35, -20), (37, 10), (44, 14), (54, 6), (66, -6), (78, -12), (85, -12),
                (89, -26), (95, -32), (100, -26), (103, -18), (106, -22), (118, 0), (123, 0), (129, -9), (136, -9), (143, 0), (150, 0)])                   # + = arch back
T_TWIST = pchip([(1, 0), (18, 0), (21, -12), (24, 0), (54, 0), (66, -10), (78, 14), (85, 14), (90, 0), (150, 0)])
T_NOD = pchip([(1, 26), (8, 26), (12, -8), (18, -4), (21, 18), (24, 5), (33, -12), (36, -28), (54, -20), (66, -4), (78, 14), (85, 14), (89, 40),
               (95, 50), (100, 30), (103, 15), (107, 18), (118, -2), (123, -2), (129, 16), (136, 16), (143, 0), (150, 0)])                                  # + = chin down
G = {'Left': pchip([(1, 1), (33, 1), (36, 0), (100, 0), (103, 1), (150, 1)]),                                    # 1 = ankle follows the world target
     'Right': pchip([(1, 1), (36, 1), (39, 0), (100, 0), (103, 1), (150, 1)])}
FW = {'Left': vtrack([(1, (-0.75, 0, 0.209)), (25, (-0.75, 0, 0.209)), (27, (-0.1, -0.5, 0.55)), (29, (0.62, -0.12, 0.209)), (36, (0.62, -0.12, 0.209)),
                      (98, (0.85, 3.1, 0.209)), (150, (0.85, 3.1, 0.209))]),
      'Right': vtrack([(1, (0.75, 0, 0.209)), (18, (0.75, 0, 0.209)), (21, (0.42, 0.98, 0.26)), (23, (0.4, 1.15, 0.95)), (25.5, (0.3, 0.35, 0.209)),
                       (29, (0.3, 0.35, 0.209)), (31, (-0.2, 0.6, 0.5)), (33, (-0.62, 0.1, 0.209)), (39, (-0.62, 0.1, 0.209)), (98, (-0.75, 3.75, 0.209)),
                       (150, (-0.75, 3.75, 0.209))])}


def to_body(s, f): return tuple((Rz(T_YAW(f)) @ Rx(T_PITCH(f))).transposed() @ (FW[s](f) - T_P(f)))      # world ankle target in the pelvis frame


FB = {'Left': vtrack([(33, to_body('Left', 33)), (36, (-0.55, 0.85, -0.9)), (40, (-0.5, 1.35, -0.25)), (44, (-0.5, 1.5, 0.2)), (54, (-0.5, 1.5, 0.75)),
                      (62, (-0.5, 1.25, 0.95)), (70, (-0.5, 1.45, -0.1)), (76, (-0.5, 1.0, -1.1)), (78, (-0.5, 0.75, -1.35)), (85, (-0.5, 0.75, -1.35)),
                      (89, (-0.5, 0.95, -0.6)), (93, (-0.5, 0.95, -0.45)), (98, (-0.5, 0.9, -0.6)), (100, (-0.5, 0.75, -1.0)), (103, to_body('Left', 103)),
                      (150, to_body('Left', 103))]),                                                          # ankle in the pelvis frame (lead leg)
      'Right': vtrack([(36, to_body('Right', 36)), (39, (0.5, -0.25, -1.7)), (44, (0.5, -0.35, -1.6)), (54, (0.5, -0.5, -1.45)), (62, (0.5, -0.2, -1.35)),
                       (68, (0.5, 0.55, -0.95)), (73, (0.5, 1.15, -0.35)), (76, (0.5, 1.55, 0.25)), (78, (0.48, 1.62, 0.62)), (85, (0.48, 1.62, 0.62)),
                       (88, (0.5, 1.35, 1.0)), (91, (0.5, 1.1, 0.1)), (94, (0.5, 0.95, -0.45)), (98, (0.5, 0.9, -0.6)), (100, (0.5, 0.75, -1.0)),
                       (103, to_body('Right', 103)), (150, to_body('Right', 103))])}                          # kicking leg: thigh leads, shin snaps f73-78
PT = {'Left': pchip([(1, 0), (33, 0), (40, 0.6), (98, 0.5), (103, 0), (150, 0)]),
      'Right': pchip([(1, 0), (36, 0), (40, 0.5), (73, 0.6), (78, 0.9), (85, 0.9), (98, 0.4), (103, 0), (150, 0)])}   # 1 = toes pointed
KHINT = Vector((0, 1, 1.2))
HAND = {'Left': vtrack([(1, (-0.75, 0.3, -1.15)), (8, (-0.8, 0.35, -1.05)), (12, (-1.15, -0.15, -1.05)), (18, (-1.0, -0.05, -1.15)), (21, (-0.9, 0.75, -0.75)),
                        (24, (-0.8, 0.2, -1.2)), (33, (-0.8, -0.75, -1.0)), (35, (-0.75, -1.0, -0.8)), (38, (-0.7, 0.7, 0.6)), (44, (-0.85, 0.1, 1.25)),
                        (54, (-1.3, -0.2, 0.9)), (66, (-1.6, 0.0, 0.25)), (78, (-1.55, -0.35, 0.15)), (85, (-1.55, -0.35, 0.15)), (90, (-1.5, 0.3, 0.0)),
                        (96, (-1.45, 0.45, -0.2)), (100, (-1.2, 0.6, -0.6)), (103, (-0.95, 0.6, -0.9)), (107, (-0.9, 0.55, -0.95)), (114, (-0.6, 0.75, -0.75)), (120, (0.80, 0.80, -0.32)),
                        (150, (0.80, 0.80, -0.32))]),                                                          # wrist in the chest frame, from the shoulder
        'Right': vtrack([(1, (0.75, 0.3, -1.15)), (8, (0.8, 0.35, -1.05)), (12, (1.15, -0.15, -1.05)), (18, (1.0, -0.05, -1.15)), (21, (0.9, -0.7, -0.9)),
                         (24, (0.8, 0.2, -1.2)), (33, (0.8, -0.75, -1.0)), (35, (0.75, -1.0, -0.8)), (38, (0.7, 0.7, 0.6)), (44, (0.85, 0.1, 1.25)),
                         (54, (1.3, -0.2, 0.9)), (66, (1.6, 0.05, 0.35)), (78, (1.5, -0.2, 0.5)), (85, (1.5, -0.2, 0.5)), (90, (1.5, 0.3, 0.0)),
                         (96, (1.45, 0.45, -0.2)), (100, (1.2, 0.6, -0.6)), (103, (0.95, 0.6, -0.9)), (107, (0.9, 0.55, -0.95)), (114, (0.6, 0.75, -0.75)), (120, (-0.80, 0.80, -0.32)),
                         (150, (-0.80, 0.80, -0.32))])}
EHINT = {'Left': Vector((-0.5, -1, -0.4)), 'Right': Vector((0.5, -1, -0.4))}


# ------------------------------------------------------------------ scene + rig
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)          # default cube, light, camera
sc.render.fps = FPS; sc.frame_start = F0; sc.frame_end = F1; sc.render.resolution_x = 1920; sc.render.resolution_y = 1080
if os.environ.get('KK_ENGINE') == 'CYCLES':                                           # check stills on a machine without a GPU
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('KK_SAMPLES', '12')); sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2
else:
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: sc.render.engine = eng; break
        except Exception: pass
try: sc.eevee.taa_render_samples = 16; sc.eevee.taa_samples = 8
except Exception: pass
try: sc.view_settings.view_transform = 'Standard'
except Exception: pass
try: sc.sync_mode = 'FRAME_DROP'
except Exception: pass


def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c


C_CHAR, C_ENV, C_DOME, C_AURA, C_CHARGE, C_IMPACT, C_REL, C_UI = (coll(n) for n in
    ('NHAN_VAT', 'MOI_TRUONG', 'VFX_VomNen', 'VFX_Aura', 'VFX_NenLuc', 'VFX_ChamBong', 'VFX_BongLaoDi', 'CHU_VA_CAMERA'))

with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in ('R15', 'Body')]
arm = next(o for o in dst.objects if o.name == 'R15'); body = next(o for o in dst.objects if o.name == 'Body')
for o in (arm, body): C_CHAR.objects.link(o)
arm.animation_data_clear()
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
J = {b.name: b.head_local.copy() for b in arm.data.bones}
LEN = dict(l1=(J['LeftLowerLeg'] - J['LeftUpperLeg']).length, l2=(J['LeftFoot'] - J['LeftLowerLeg']).length,
           a1=(J['LeftLowerArm'] - J['LeftUpperArm']).length, a2=(J['LeftHand'] - J['LeftLowerArm']).length)
gname = {g.index: g.name for g in body.vertex_groups}; PV = {}                      # rest-pose vertices of each rigid part
for v in body.data.vertices:
    if v.groups: PV.setdefault(gname[max(v.groups, key=lambda e: e.weight).group], []).append(v.co.copy())


def frame(L, F):
    L = L.normalized(); F = F - L * F.dot(L)
    if F.length < 1e-5:
        F = Z - L * L.z
        if F.length < 1e-5: F = X - L * L.x
    F.normalize(); S = L.cross(F)
    return Matrix((F, S, L)).transposed()


def rot_from(L0, F0, L, F): return frame(L, F) @ frame(L0, F0).transposed()


def ik2(H, A, l1, l2, hint, tag=None):
    v = A - H; d = v.length; dmax = (l1 + l2) * 0.999
    if d > dmax:
        if tag: STAT['clamp'].append(tag)
        v = v * (dmax / d); d = dmax; A = H + v
    d = max(d, abs(l1 - l2) + 1e-3); u = v.normalized()
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    k = hint - u * hint.dot(u)
    if k.length < 1e-5: k = Z - u * u.z
    k.normalize()
    return H + u * a + k * h, A, k


FOOT0 = Matrix((Y, X, Z)).transposed()
STAT = {'clamp': [], 'lift': []}


def pose(f):
    """World (armature space) rotation delta from the rest pose and joint position for each R15 part at frame f."""
    P = T_P(f); psi = T_YAW(f); Rlt = Rz(psi) @ Rx(T_PITCH(f)); Rut = Rlt @ Rx(T_BEND(f)) @ Rz(T_TWIST(f)); Rhd = Rut @ Rx(-T_NOD(f))
    out = {'LowerTorso': (Rlt, P)}
    ut = P + Rlt @ (J['UpperTorso'] - J['LowerTorso']); out['UpperTorso'] = (Rut, ut)
    out['Head'] = (Rhd, ut + Rut @ (J['Head'] - J['UpperTorso']))
    ex = {}
    for s in ('Left', 'Right'):
        H = P + Rlt @ (J[s + 'UpperLeg'] - J['LowerTorso']); g = min(1.0, max(0.0, G[s](f)))
        A = FW[s](f) * g + (P + Rlt @ FB[s](f)) * (1 - g); pt = PT[s](f); Tg = Rz(psi) @ Y
        Rgnd = Matrix((Tg, Tg.cross(Z), Z)).transposed() @ FOOT0.transposed()
        for it in range(3):                                                  # floor guard: lift the ankle until the whole foot is above the ground
            K, A, k = ik2(H, A, LEN['l1'], LEN['l2'], Rlt @ KHINT, (f, s + 'Leg') if it == 0 else None)
            Lsh = (A - K).normalized(); Fsh = (k - Lsh * k.dot(Lsh)).normalized(); Ssh = Lsh.cross(Fsh)
            T = (Fsh * (1 - pt) + Lsh * pt).normalized(); Rair = Matrix((T, Ssh, Ssh.cross(T))).transposed() @ FOOT0.transposed()
            Rf = Rair.to_quaternion().slerp(Rgnd.to_quaternion(), g).to_matrix()
            low = min((A + Rf @ (v - J[s + 'Foot'])).z for v in PV[s + 'Foot'])
            if low >= -1e-4: break
            if it == 0: STAT['lift'].append((f, s, round(-low, 3)))
            A = A + Z * (-low)
        out[s + 'UpperLeg'] = (rot_from(J[s + 'LowerLeg'] - J[s + 'UpperLeg'], Y, K - H, k), H)
        out[s + 'LowerLeg'] = (rot_from(J[s + 'Foot'] - J[s + 'LowerLeg'], Y, A - K, k), K)
        out[s + 'Foot'] = (Rf, A); ex[s + 'Ankle'] = A; ex[s + 'Toe'] = A + Rf @ Vector((0, 0.7, -0.08))
        S = ut + Rut @ (J[s + 'UpperArm'] - J['UpperTorso']); W = S + Rut @ HAND[s](f)
        E, W, ke = ik2(S, W, LEN['a1'], LEN['a2'], Rut @ EHINT[s], (f, s + 'Arm'))
        out[s + 'UpperArm'] = (rot_from(J[s + 'LowerArm'] - J[s + 'UpperArm'], Y, E - S, -ke), S)
        Rla = rot_from(J[s + 'Hand'] - J[s + 'LowerArm'], Y, W - E, -ke)
        out[s + 'LowerArm'] = (Rla, E); out[s + 'Hand'] = (Rla, W)
    return out, ex


ORDER = ['LowerTorso', 'UpperTorso', 'Head'] + [s + p for s in ('Left', 'Right') for p in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot')]
POSES = {f: pose(f) for f in range(F0, F1 + 1)}
lastq = {}
for f in range(F0, F1 + 1):
    parts, ex = POSES[f]; D = {}
    for name in ORDER:
        R, hp = parts[name]; b = arm.data.bones[name]
        Dm = Matrix.Translation(hp) @ R.to_4x4() @ Matrix.Translation(-b.head_local) @ b.matrix_local; D[name] = Dm
        basis = ((D[b.parent.name] @ b.parent.matrix_local.inverted() @ b.matrix_local).inverted() @ Dm) if b.parent else (b.matrix_local.inverted() @ Dm)
        pb = arm.pose.bones[name]; q = basis.to_quaternion()
        if name in lastq and lastq[name].dot(q) < 0: q.negate()
        lastq[name] = q.copy(); pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
        if not b.parent: pb.location = basis.to_translation(); pb.keyframe_insert('location', frame=f)
    for s in ('Left', 'Right'):
        b = arm.data.bones.get('IK_' + s)
        if b:
            pb = arm.pose.bones[b.name]; pb.location = (b.matrix_local.inverted() @ Matrix.Translation(ex[s + 'Ankle'] - b.head_local) @ b.matrix_local).to_translation()
            pb.keyframe_insert('location', frame=f)
if arm.animation_data and arm.animation_data.action: arm.animation_data.action.name = 'Secret_SkyBicycle'

# lowest point of the body per frame (rigid boxes from the mesh vertex groups)
hv = PV['Head']; hx0, hx1 = min(v.x for v in hv), max(v.x for v in hv); hy1 = max(v.y for v in hv); hz0, hz1 = min(v.z for v in hv), max(v.z for v in hv)
fme = bpy.data.meshes.new('Mat'); fv, ff = [], []
for sx in (-1, 1):
    cx = (hx0 + hx1) / 2 + sx * (hx1 - hx0) * 0.22; cz = hz0 + (hz1 - hz0) * 0.58; w = (hx1 - hx0) * 0.085; h = (hz1 - hz0) * 0.13; n0 = len(fv)
    fv += [(cx + a * w, hy1 + b * 0.03, cz + c * h) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    ff += [tuple(n0 + q for q in fc) for fc in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
fme.from_pydata(fv, [], ff); fme.update(); em = bpy.data.materials.new('Mat_Den'); em.diffuse_color = (0.03, 0.03, 0.05, 1); em.use_nodes = True
next(x for x in em.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.03, 0.03, 0.05, 1); fme.materials.append(em)
face = bpy.data.objects.new('Mat', fme); C_CHAR.objects.link(face); face.vertex_groups.new(name='Head').add(list(range(len(fv))), 1.0, 'REPLACE')
face.modifiers.new('Armature', 'ARMATURE').object = arm; face.parent = arm
LOW = {}
for f in range(F0, F1 + 1):
    parts = POSES[f][0]; lo = (9.0, '')
    for name, vs in PV.items():
        R, hp = parts[name]
        z = min((hp + R @ (v - J[name])).z for v in vs)
        if z < lo[0]: lo = (z, name)
    LOW[f] = lo


# ------------------------------------------------------------------ helpers for the effects
import bmesh


def mat(name, col, emit=0.0, rough=0.6):
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    n = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = (*col, 1); n.inputs['Roughness'].default_value = rough
    if emit > 0:
        n.inputs['Emission Color'].default_value = (*col, 1); n.inputs['Emission Strength'].default_value = emit
        n.inputs['Base Color'].default_value = (0, 0, 0, 1)                          # glowing pieces show their own colour only
        try: n.inputs['Specular IOR Level'].default_value = 0.0
        except Exception: pass
    m.diffuse_color = (*col, 1); return m


M_HI = mat('FX_Sang', TIER['hi'], 2.4); M_WHITE = mat('FX_Trang', (1, 1, 1), 3.0); M_FLASH = mat('FX_Chop', (1, 1, 1), 4.0)
M_DOME = mat('FX_VomToi', (0.010, 0.030, 0.12), 1.0); M_FLOOR = mat('FX_SanToi', (0.018, 0.050, 0.17), 1.0)
M_TA = mat('FX_O_XanhDam', (0.025, 0.10, 0.38), 1.0); M_TB = mat('FX_O_Xanh', (0.05, 0.26, 0.72), 1.0); M_TC = mat('FX_O_Lo', (0.22, 0.74, 1.0), 1.1)
M_BLACK = mat('FX_Den', (0, 0, 0), 0.0, 1.0)
try: next(x for x in M_BLACK.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value = 0.0
except Exception: pass
M_GA = mat('Gach_LanA', (0.150, 0.760, 0.105)); M_GB = mat('Gach_LanB', (0.125, 0.690, 0.090)); M_DUST = mat('Bui', (0.93, 0.90, 0.82))
M_BAND = mat('UI_Nen', (0.02, 0.03, 0.07), 0.0, 1.0)
CUBE = None


def fx_flags(o, shadow=False):
    for a, v in (('visible_shadow', shadow), ('visible_diffuse', shadow), ('visible_glossy', shadow)):
        try: setattr(o, a, v)
        except Exception: pass


def box(name, size, m, c, shadow=False):
    global CUBE
    if CUBE is None:
        CUBE = bpy.data.meshes.new('FX_Cube'); h = 0.5
        vs = [(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
        CUBE.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); CUBE.update()
    me = CUBE.copy(); me.materials.append(m); o = bpy.data.objects.new(name, me); c.objects.link(o)
    o['base'] = tuple(size); o.scale = size; fx_flags(o, shadow); return o


def sphere(name, r, m, c):
    me = bpy.data.meshes.new(name); b2 = bmesh.new(); bmesh.ops.create_uvsphere(b2, u_segments=32, v_segments=16, radius=r); b2.to_mesh(me); b2.free()
    me.materials.append(m); o = bpy.data.objects.new(name, me); c.objects.link(o); fx_flags(o); return o


def ring(name, r_out, r_in, m, c, z=0.03, seg=48):
    """Flat ring on the ground (a disc when r_in is 0)."""
    me = bpy.data.meshes.new(name); b2 = bmesh.new()
    vo = [b2.verts.new((r_out * math.cos(2 * math.pi * i / seg), r_out * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    if r_in > 0:
        vi = [b2.verts.new((r_in * math.cos(2 * math.pi * i / seg), r_in * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
        for i in range(seg): b2.faces.new((vo[i], vo[(i + 1) % seg], vi[(i + 1) % seg], vi[i]))
    else: b2.faces.new(vo)
    b2.to_mesh(me); b2.free(); me.materials.append(m); o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = (0, 0, z); fx_flags(o); return o


def empty(name, c):
    o = bpy.data.objects.new(name, None); o.empty_display_size = 0.5; c.objects.link(o); return o


def key(o, f, loc=None, rot=None, s=None):
    """s = factor on the box's base size (number or 3 numbers); 0 hides the piece."""
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None:
        b = o.get('base', (1, 1, 1)); s = (s, s, s) if isinstance(s, (int, float)) else s
        o.scale = tuple(max(b[i] * s[i], 0.0008) for i in range(3)); o.keyframe_insert('scale', frame=f)


def show(o, keys):
    """Uniform scale keys [(frame, scale)] for objects without a base size (spheres, rings, empties)."""
    for f, s in keys: s = max(s, 0.001); o.scale = (s, s, s); o.keyframe_insert('scale', frame=f)


def rnd(a, b): return random.uniform(a, b)
def rdir():
    while True:
        v = Vector((rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)))
        if 0.2 < v.length < 1: return v.normalized()


IN0, IN1 = 2, 5                                                      # the aura space opens over these frames
# ------------------------------------------------------------------ environment, lights, world
gm = bpy.data.materials.new('San_Lan')
if gm.node_tree is None: gm.use_nodes = True
nt = gm.node_tree; bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); ck = nt.nodes.new('ShaderNodeTexChecker'); tc = nt.nodes.new('ShaderNodeTexCoord')
ck.inputs['Scale'].default_value = 0.25; ck.inputs['Color1'].default_value = (0.150, 0.760, 0.105, 1); ck.inputs['Color2'].default_value = (0.125, 0.690, 0.090, 1)
nt.links.new(tc.outputs['Object'], ck.inputs['Vector']); nt.links.new(ck.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.8
gmesh = bpy.data.meshes.new('San'); gmesh.from_pydata([(-200, -120, 0), (200, -120, 0), (200, 900, 0), (-200, 900, 0)], [], [(0, 1, 2, 3)]); gmesh.materials.append(gm)
ground = bpy.data.objects.new('San_Lan', gmesh); ground.location = (0, 0, -0.012); C_ENV.objects.link(ground)
pm = bpy.data.materials.new('O_Sut')
if pm.node_tree is None: pm.use_nodes = True
nt = pm.node_tree; bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); ck = nt.nodes.new('ShaderNodeTexChecker'); tc = nt.nodes.new('ShaderNodeTexCoord')
ck.inputs['Scale'].default_value = 0.5; ck.inputs['Color1'].default_value = (1.0, 0.67, 0.27, 1); ck.inputs['Color2'].default_value = (1.0, 0.81, 0.32, 1)
nt.links.new(tc.outputs['Object'], ck.inputs['Vector']); nt.links.new(ck.outputs['Color'], bs.inputs['Base Color'])
pmesh = bpy.data.meshes.new('OSut'); pmesh.from_pydata([(-17, -4.5, 0), (17, -4.5, 0), (17, 1.5, 0), (-17, 1.5, 0)], [], [(0, 1, 2, 3)]); pmesh.materials.append(pm)
pad = bpy.data.objects.new('O_Sut', pmesh); C_ENV.objects.link(pad)
edge = box('O_Sut_VienNeon', (34, 0.4, 0.3), M_WHITE, C_ENV); edge.location = (0, 1.7, 0.15)
for o in (ground, pad):                                               # the game has no bounce light: keep the grass from tinting the player green
    for a in ('visible_diffuse', 'visible_glossy'):
        try: setattr(o, a, False)
        except Exception: pass

sun = bpy.data.objects.new('Nang', bpy.data.lights.new('Nang', 'SUN')); C_ENV.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(-140)); sun.data.angle = math.radians(6)
rim = bpy.data.objects.new('Den_Vien', bpy.data.lights.new('Den_Vien', 'SUN')); C_ENV.objects.link(rim); rim.rotation_euler = (math.radians(-62), 0, math.radians(75)); rim.data.color = (0.80, 0.92, 1.0)
# Impact frames: CONTACT..CONTACT+1 = black silhouettes on white (every light off), CONTACT+2..CONTACT+4 = lit player on black with white spikes.
C0, C1, C2, C3 = CONTACT, CONTACT + 1, CONTACT + 2, CONTACT + 4
for f, e in ((1, 1.6), (C0 - 1, 1.6), (C0, 0.0), (C3, 0.0), (C3 + 1, 1.6)): sun.data.energy = e; sun.data.keyframe_insert('energy', frame=f)
for f, e in ((1, 0.0), (IN1 + 1, 0.9), (C0 - 1, 0.9), (C0, 0.0), (C1, 0.0), (C2, 4.0), (C3, 4.0), (C3 + 1, 0.9), (RELEASE, 0.9), (RELEASE + 3, 0.0)): rim.data.energy = e; rim.data.keyframe_insert('energy', frame=f)
world = bpy.data.worlds.new('Troi'); sc.world = world
if world.node_tree is None: world.use_nodes = True
wnt = world.node_tree
for n in list(wnt.nodes): wnt.nodes.remove(n)
wo = wnt.nodes.new('ShaderNodeOutputWorld'); wmix = wnt.nodes.new('ShaderNodeMixShader'); wlp = wnt.nodes.new('ShaderNodeLightPath')
bg_l = wnt.nodes.new('ShaderNodeBackground'); bg_c = wnt.nodes.new('ShaderNodeBackground')      # bg_l lights the scene (neutral, like the game's Ambient), bg_c is the sky the camera sees
bg_l.label = 'Anh_Sang_Moi_Truong'; bg_c.label = 'Mau_Troi'
wnt.links.new(wlp.outputs['Is Camera Ray'], wmix.inputs[0]); wnt.links.new(bg_l.outputs[0], wmix.inputs[1]); wnt.links.new(bg_c.outputs[0], wmix.inputs[2]); wnt.links.new(wmix.outputs[0], wo.inputs[0])
SKY = (0.089, 0.515, 1.0)                                            # (84, 190, 255) in the game
for f, c in ((1, SKY), (IN0, SKY), (IN1, (0.010, 0.030, 0.12)), (RELEASE, (0.010, 0.030, 0.12)), (RELEASE + 2, SKY)):
    bg_c.inputs[0].default_value = (*c, 1); bg_c.inputs[0].keyframe_insert('default_value', frame=f)
bg_c.inputs[1].default_value = 1.0
DAY, NIGHT = ((0.92, 0.95, 1.0), 0.72), ((0.80, 0.88, 1.0), 0.50)     # ambient: daylight, and the dimmer aura space
for f, (c, st) in ((1, DAY), (IN0, DAY), (IN1, NIGHT), (C0 - 1, NIGHT), (C0, (NIGHT[0], 0.0)), (C3, (NIGHT[0], 0.0)), (C3 + 1, NIGHT), (RELEASE, NIGHT), (RELEASE + 2, DAY)):
    bg_l.inputs[0].default_value = (*c, 1); bg_l.inputs[0].keyframe_insert('default_value', frame=f); bg_l.inputs[1].default_value = st; bg_l.inputs[1].keyframe_insert('default_value', frame=f)


# ------------------------------------------------------------------ ball: flicked up, drops slowly into the strike point, leaves along the lane
toe = lambda f: POSES[f][1]['RightToe']
vdir = (toe(CONTACT) - toe(CONTACT - 2)).normalized()
PC = toe(CONTACT) + vdir * 0.62                                     # ball centre at the contact frame
REST = Vector((0.36, 1.55, 0.75))
B_PRE = vtrack([(1, REST), (20, REST), (22, (0.36, 1.7, 1.4)), (30, (0.15, 2.9, 4.6)), (42, (-0.25, 3.9, 7.1)), (54, (-0.44, 3.65, 7.7)), (CONTACT, tuple(PC))])
FLY = Vector((0.02, 1.0, 0.07)).normalized()


def ball_pos(f):
    if f <= RELEASE: return B_PRE(f)
    t = f - RELEASE; return PC + FLY * (7.0 + 9.0 * (t - 1))


bme = bpy.data.meshes.new('Bong')
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.75); bm.to_mesh(bme); bm.free()
for p in bme.polygons: p.use_smooth = True
MB = mat('Bong', (0.96, 0.97, 1.0), 0.0, 0.35); bme.materials.append(MB); ball = bpy.data.objects.new('Ball', bme); C_CHAR.objects.link(ball)
bn = next(x for x in MB.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); bn.inputs['Emission Color'].default_value = (*TIER['hi'], 1)
for f, e in ((24, 0.0), (54, 1.2), (CONTACT - 1, 3.0), (CONTACT, 0.0), (CONTACT + 1, 0.0), (CONTACT + 2, 5.0), (RELEASE, 5.0), (110, 2.0)):
    bn.inputs['Emission Strength'].default_value = e; bn.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
BS = pchip([(1, 1), (24, 1), (54, 0.78), (CONTACT - 1, 0.6)])
for f in range(F0, F1 + 1):
    ball.location = ball_pos(f); ball.keyframe_insert('location', frame=f)
    if f < CONTACT: s = BS(f) * (1 + 0.035 * math.sin(f * 1.9) * (f > 54)); sc3 = (s, s, s)
    elif f <= RELEASE: sc3 = (0.80, 0.34, 0.80)
    elif f <= RELEASE + 6: sc3 = (0.85, 1.7, 0.85)
    else: sc3 = (1, 1, 1)
    ball.scale = sc3; ball.keyframe_insert('scale', frame=f)
    ball.rotation_euler = (-0.5 * f if f > RELEASE else 0.12 * f, 0, 0.3 * f); ball.keyframe_insert('rotation_euler', frame=f)
glow = bpy.data.objects.new('Bong_DenSang', bpy.data.lights.new('Bong_DenSang', 'POINT')); C_CHARGE.objects.link(glow); glow.parent = ball
glow.data.color = tuple(0.4 * c + 0.6 for c in TIER['hi']); glow.data.shadow_soft_size = 1.0
for f, e in ((24, 0), (54, 150), (CONTACT - 1, 600), (CONTACT, 0), (CONTACT + 1, 0), (CONTACT + 2, 3000), (CONTACT + 4, 3000), (CONTACT + 5, 900), (RELEASE + 1, 900), (104, 0)): glow.data.energy = e; glow.data.keyframe_insert('energy', frame=f)


# ------------------------------------------------------------------ aura space: dark dome and floor, tiles on the dome, rising streaks (opens f2-f5, breaks at release)
dome = sphere('Vom_NenToi', 38, M_DOME, C_DOME); show(dome, ((IN0, 0), (IN1, 1), (RELEASE, 1), (RELEASE + 1, 0)))
floor = ring('Vom_SanToi', 37.5, 0, M_FLOOR, C_DOME, z=0.02); show(floor, ((IN0, 0), (IN1, 1), (RELEASE, 1), (RELEASE + 1, 0)))
r1 = ring('Vom_VongChan', 3.25, 3.0, M_HI, C_DOME, z=0.05)
show(r1, [(IN0, 0), (IN1 + 2, 1.18), (IN1 + 5, 1.0)] + [(f, 1.0 + 0.06 * ((f // 6) % 2)) for f in range(14, RELEASE - 1, 6)] + [(RELEASE, 1.0), (RELEASE + 4, 3.2), (RELEASE + 5, 0)])
r2 = ring('Vom_VongNgoai', 9.1, 8.95, M_TB, C_DOME, z=0.04); show(r2, ((IN1, 0), (IN1 + 4, 1), (RELEASE, 1), (RELEASE + 1, 0)))
show(sphere('Cham_ChopTrang', 33, M_FLASH, C_IMPACT), ((CONTACT - 1, 0), (CONTACT, 1), (CONTACT + 1, 1), (CONTACT + 2, 0)))
show(sphere('Cham_NenDen', 34.5, M_BLACK, C_IMPACT), ((CONTACT + 1, 0), (CONTACT + 2, 1), (CONTACT + 4, 1), (CONTACT + 5, 0)))
show(ring('Cham_SanTrang', 32.5, 0, M_FLASH, C_IMPACT, z=0.035), ((CONTACT - 1, 0), (CONTACT, 1), (CONTACT + 1, 1), (CONTACT + 2, 0), (RELEASE - 1, 0), (RELEASE, 1), (RELEASE + 1, 0)))
show(ring('Cham_SanDen', 34.0, 0, M_BLACK, C_IMPACT, z=0.036), ((CONTACT + 1, 0), (CONTACT + 2, 1), (CONTACT + 4, 1), (CONTACT + 5, 0)))
show(sphere('Lao_ChopTrang', 32, M_FLASH, C_REL), ((RELEASE - 1, 0), (RELEASE, 1), (RELEASE + 1, 0)))
R = 36.0
for row, (el, n, turn) in enumerate(((8, 20, 26), (24, 18, -20), (40, 14, 16), (56, 10, -12), (72, 6, 10))):   # elevation, bricks, degrees turned until release
    sp = empty('Vom_Xoay_%d' % row, C_DOME)
    for f, a_ in ((IN1, 0), (RELEASE, turn), (RELEASE + 27, turn * 1.8)): key(sp, f, rot=(0, 0, math.radians(a_)))
    for i in range(n):
        az = math.radians(360 * (i + 0.5 * (row % 2)) / n); e = math.radians(el)
        d = Vector((math.cos(e) * math.cos(az), math.cos(e) * math.sin(az), math.sin(e)))
        m = M_TC if (i * 7 + row * 3) % 9 == 0 else (M_TA if (i + row) % 2 else M_TB)
        o = box('Vom_O_%d_%02d' % (row, i), (2 * math.pi * R * math.cos(e) / n * 0.62, 0.4, R * math.radians(16) * 0.62), m, C_DOME)
        o.parent = sp; rot = d.to_track_quat('Y', 'Z').to_euler(); p0 = d * R
        key(o, IN1 - 1 + row, loc=p0 - Z * 12, rot=rot, s=0); key(o, IN1 + 3 + row * 2, loc=p0, s=1); key(o, RELEASE, loc=p0, rot=rot, s=1)
        key(o, RELEASE + 18 + i % 4, loc=p0 * rnd(1.9, 2.6) + Z * rnd(-6, 14), rot=(rot.x + rnd(-3, 3), rot.y + rnd(-3, 3), rot.z + rnd(-3, 3)), s=0.25)
        key(o, RELEASE + 23 + i % 4, s=0)
for i in range(18):
    az = rnd(0, 2 * math.pi); r = rnd(23, 33); o = box('Vom_Vet_%02d' % i, (0.32, 0.32, rnd(7, 12)), M_HI if i % 3 else M_WHITE, C_DOME); f = IN1 + 1 + rnd(0, 20)
    key(o, IN1, loc=(r * math.cos(az), r * math.sin(az), -8), s=0)
    while f < RELEASE:
        key(o, f, loc=(r * math.cos(az), r * math.sin(az), -8), s=1); key(o, min(f + 20, RELEASE), loc=(r * math.cos(az), r * math.sin(az), 34), s=1); key(o, min(f + 21, RELEASE + 1), s=0); f += 22


# ------------------------------------------------------------------ aura around the player: cubes streaming up, energy bricks lifted off the floor
for i in range(26):
    az = rnd(0, 2 * math.pi); r = rnd(1.5, 2.7); o = box('Aura_Khoi_%02d' % i, (rnd(.16, .36),) * 3, M_HI if i % 2 else M_WHITE, C_AURA); f = IN1 + rnd(0, 13); key(o, IN1 - 1, loc=(r * math.cos(az), r * math.sin(az), 0), s=0)
    while f < 62:
        key(o, f, loc=(r * math.cos(az), r * math.sin(az), 0.1), rot=(0, 0, 0), s=1); key(o, f + 13, loc=(r * 0.8 * math.cos(az + 0.9), r * 0.8 * math.sin(az + 0.9), rnd(5, 7.5)), rot=(2, 1, 3), s=0.3); key(o, f + 14, s=0); f += 15
SECT = [(-75, 45)] * 9 + [(250, 310)] * 5                             # azimuth sectors (degrees from +X) that never come between the camera and the player
for i, (a0, a1) in enumerate(SECT):
    n_in = 9 if i < 9 else 5; j = i if i < 9 else i - 9
    az = math.radians(a0 + (a1 - a0) * (j + rnd(0.15, 0.85)) / n_in); r = rnd(4.2, 8.0); h = rnd(0.8, 3.6); sz = random.choice(((2, 2, 0.6), (2, 1, 0.6), (1, 1, 0.6), (2, 2, 0.6)))
    o = box('San_GachNoi_%02d' % i, sz, M_TA if i % 3 else M_TB, C_AURA)
    p = Vector((r * math.cos(az), r * math.sin(az), 0)); key(o, IN1, loc=p - Z * 0.3, rot=(0, 0, 0), s=0); key(o, IN1 + 1, loc=p - Z * 0.3, s=1); key(o, IN1 + 9 + i % 5, loc=p + Z * h, rot=(rnd(-.3, .3), rnd(-.3, .3), rnd(-.6, .6)))
    for f in range(24, CONTACT, 13): key(o, f + i % 4, loc=p + Z * (h + rnd(-0.3, 0.3)))
    key(o, RELEASE, loc=p + Z * h, s=1); key(o, RELEASE + 11, loc=p * 2.6 + Z * rnd(-1, 4), rot=(rnd(-4, 4), rnd(-4, 4), rnd(-4, 4)), s=0.5); key(o, RELEASE + 12, s=0)


# ------------------------------------------------------------------ charge: shards pulled into the ball, speed lines, foot trail
for i in range(40):
    f0 = 24 + i * 1.2 + rnd(0, 2); dur = rnd(11, 15); d = rdir(); d.z = abs(d.z) * 0.8 + 0.1; d.normalize(); tgt = ball_pos(min(f0 + dur, CONTACT))
    o = box('Nen_Manh_%02d' % i, (rnd(.26, .5),) * 3, M_HI if i % 3 else M_WHITE, C_CHARGE); st = tgt + d * rnd(9, 14)
    key(o, f0 - 1, loc=st, s=0); key(o, f0, loc=st, rot=(0, 0, 0), s=1); key(o, f0 + dur * 0.55, loc=st.lerp(tgt, 0.25), s=0.9); key(o, f0 + dur, loc=tgt, rot=(3, 2, 4), s=0.2); key(o, f0 + dur + 1, s=0)
for i in range(36):
    f0 = 44 + i * 0.9; d = rdir(); d.z = abs(d.z) * 0.6; d.normalize(); o = box('Nen_VetLao_%02d' % i, (0.15, 0.15, rnd(5, 9)), M_WHITE if i % 3 else M_HI, C_CHARGE); rot = d.to_track_quat('Z', 'Y').to_euler()
    tg = ball_pos(min(f0 + 7, CONTACT)); key(o, f0 - 1, loc=tg + d * 22, rot=rot, s=0); key(o, f0, loc=tg + d * 22, s=1); key(o, f0 + 7, loc=tg + d * 3.5, s=(1, 1, 0.5)); key(o, f0 + 8, s=0)
for i, f in enumerate(range(66, CONTACT)):
    o = box('Chan_Vet_%02d' % i, (0.34,) * 3, M_HI, C_CHARGE); key(o, f - 1, loc=toe(f), s=0); key(o, f, loc=toe(f), rot=(i * .4, i * .3, 0), s=1); key(o, RELEASE, s=0.45); key(o, RELEASE + 1, s=0)


# ------------------------------------------------------------------ impact frame: spikes from the contact point (flash and black spheres are above)
for i in range(18):
    a = math.radians(i * 20 + rnd(-6, 6)); d = Vector((0, math.cos(a), math.sin(a))); o = box('Cham_Tia_%02d' % i, (0.24, 0.24, 1.0), M_WHITE if i % 2 else M_HI, C_IMPACT)
    rot = d.to_track_quat('Z', 'Y').to_euler(); L = rnd(7, 12); key(o, CONTACT - 1, loc=PC + d * 1.4, rot=rot, s=0)
    for f, ln in ((CONTACT, 1.0), (CONTACT + 2, L * 0.65), (RELEASE - 1, L)): key(o, f, loc=PC + d * (1.0 + ln / 2), s=(1, 1, ln))
    key(o, RELEASE, s=0)


# ------------------------------------------------------------------ release: shock rings, cone, ball trail, lane ripple, landing dust
for k, (f0, f1, r1_) in enumerate(((RELEASE, 97, 9.0), (RELEASE + 2, 101, 13.0))):
    rg = empty('Lao_VongSoc_%d' % k, C_REL)
    for f, s, y in ((f0 - 1, 0.001, 0.8), (f0, 0.8, 0.8), (f1, r1_, 0.8 + 0.9 * (f1 - f0)), (f1 + 1, 0.001, 0.8 + 0.9 * (f1 - f0))):
        rg.location = PC + Y * y; rg.keyframe_insert('location', frame=f); rg.scale = (s, s, s); rg.keyframe_insert('scale', frame=f)
    for q in range(16):
        a = 2 * math.pi * q / 16; b = box('Lao_VongSoc_%d_%02d' % (k, q), (0.26, 0.2, 0.26), M_WHITE if q % 2 else M_HI, C_REL); b.parent = rg; b.location = (math.cos(a), 0, math.sin(a)); b.rotation_euler = (0, a, 0)
cone = empty('Lao_NonGio', C_REL)
for f in range(RELEASE - 1, 108):
    s = 0.001 if (f < RELEASE + 1 or f > 105) else min(1.0 + 0.08 * (f - RELEASE), 1.8)
    cone.location = ball_pos(max(f, RELEASE + 1)); cone.keyframe_insert('location', frame=f); cone.scale = (s, s, s); cone.keyframe_insert('scale', frame=f)
for q in range(12):
    a = 2 * math.pi * q / 12; d = Vector((math.cos(a) * 0.42, -1, math.sin(a) * 0.42)).normalized()
    b = box('Lao_NonGio_%02d' % q, (0.22, 0.22, 5.0), M_HI if q % 2 else M_WHITE, C_REL); b.parent = cone; b.location = d * 3.4; b.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
for i, f in enumerate(range(RELEASE + 1, RELEASE + 17)):
    o = box('Lao_Duoi_%02d' % i, (0.7, 7.5, 0.7), M_HI if i % 2 else M_WHITE, C_REL); p = ball_pos(f) - FLY * 4
    key(o, f - 1, loc=p, s=0); key(o, f, loc=p, s=1); key(o, f + 12, s=(0.12, 1, 0.12)); key(o, f + 13, s=0)
for r_, y in enumerate(range(8, 63, 3)):
    t0 = RELEASE + 1 + (y - 8) / 4.5
    for xi, x in enumerate((-6, -3, 0, 3, 6)):
        o = box('Lan_Song_%02d_%d' % (r_, xi), (2, 2, 2.4), M_GA if (r_ + xi) % 2 else M_GB, C_REL, True); h = (2.3 - abs(x) * 0.22) * (1.0 - 0.25 * y / 60)
        key(o, t0 - 1, loc=(x, y, -1.25), s=1); key(o, t0 + 3, loc=(x, y, -1.2 + h)); key(o, t0 + 9, loc=(x, y, -1.25))
LAND = T_P(F1)
for i in range(10):
    a = 2 * math.pi * i / 10; o = box('Dap_Bui_%02d' % i, (0.55,) * 3, M_DUST, C_REL); p = Vector((LAND.x, LAND.y, 0.3))
    key(o, 102, loc=p, s=0); key(o, 103, loc=p, s=1); key(o, 113, loc=p + Vector((math.cos(a) * 3.2, math.sin(a) * 2.4, rnd(0.4, 1.6))), s=1.4); key(o, 114, s=0)


# ------------------------------------------------------------------ camera (one camera for the whole cutscene) and title
cam = bpy.data.objects.new('Cam_Cutscene', bpy.data.cameras.new('Cam_Cutscene')); C_UI.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
cam.data.clip_start = 0.05; cam.data.clip_end = 2000
P78 = T_P(CONTACT); LOOK = Vector((-0.22, (P78.y + PC.y) * 0.5, (P78.z + PC.z) * 0.5 - 0.25))
def orb(az, r, z): az = math.radians(az); return (r * math.sin(az), 1.0 + r * math.cos(az), z)      # az 0 = down the lane (+Y), negative = the kicking side (-X)


ckeys = [(1, orb(-43, 7.9, 1.0)), (18, orb(-41, 7.0, 0.9)), (24, orb(-42, 7.3, 1.1)), (36, orb(-44, 8.2, 1.0))]
for f in range(44, CONTACT + 1, 2):                                   # orbit to side-on; most of it happens before the leg whips
    t = (f - 44) / (CONTACT - 44); u = 1 - (1 - t) ** 2
    ckeys.append((f, orb(-46 - 49 * u, 8.8 - 0.4 * u, 1.2 + 2.1 * u)))
SIDE = ckeys[-1][1]
ckeys += [(RELEASE, SIDE), (90, (-7.6, -2.6, 2.6)), (96, (-3.5, -4.5, 1.6)), (122, (-3.0, -4.4, 1.35)), (150, (-2.5, -4.0, 1.25))]
C_POS = vtrack(ckeys)
C_TGT = vtrack([(1, (0, 0.2, 2.9)), (18, (0, 0.2, 3.1)), (24, (0, 0.6, 2.9)), (36, (0, 0.3, 2.6)), (44, (0, 0.7, 4.0)), (54, (0, 1.2, 5.0)), (66, (-0.2, 2.0, 5.1)), (CONTACT, tuple(LOOK)),
                (RELEASE, tuple(LOOK)), (90, (0, 6, 4.5)), (96, (0.5, 30, 5.0)), (104, (0.3, 12, 3.3)), (114, (0.1, 4.6, 2.4)), (122, (0, 3.6, 2.35)), (150, (0, 3.4, 2.55))])
C_LENS = pchip([(1, 28), (44, 26), (CONTACT, 34), (RELEASE, 35), (96, 24), (150, 26)])
lq = None
for f in range(F0, F1 + 1):
    p = C_POS(f)
    if CONTACT + 1 <= f < RELEASE: p = p + Vector((rnd(-.09, .09), rnd(-.09, .09), rnd(-.09, .09)))
    elif RELEASE < f <= RELEASE + 6: k = 0.22 * (1 - (f - RELEASE) / 7); p = p + Vector((rnd(-k, k), rnd(-k, k), rnd(-k, k)))
    q = (C_TGT(f) - p).to_track_quat('-Z', 'Y')
    if lq is not None and lq.dot(q) < 0: q.negate()
    lq = q.copy(); cam.location = p; cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    cam.data.lens = C_LENS(f); cam.data.keyframe_insert('lens', frame=f)


def text(name, body, size, y, m):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.001; cu.materials.append(m)
    o = bpy.data.objects.new(name, cu); C_UI.objects.link(o); o.parent = cam; o.location = (0, y, -1.0); fx_flags(o); return o


band = box('Chu_Nen', (0.62, 0.105, 0.002), M_BAND, C_UI); band.parent = cam; band.location = (0, 0.296, -1.02)
items = [band, text('Chu_SECRET_SHOT', 'SECRET SHOT', 0.05, 0.31, M_WHITE), text('Chu_Ten', TIER['name'] + '   ' + TIER['odds'], 0.026, 0.266, M_HI)]
for o in items:
    b = tuple(o.scale)
    for f, s in ((IN1 + 1, 0.001), (IN1 + 3, 1.15), (IN1 + 6, 1.0), (31, 1.0), (34, 0.001)): o.scale = tuple(x * s for x in b); o.keyframe_insert('scale', frame=f)


# ------------------------------------------------------------------ save, report, optional check stills
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
gl = [f for f in range(F0, F1 + 1) if G['Left'](f) > 0.999 and G['Right'](f) > 0.999]
slide = max((FW[s](f) - POSES[f][1][s + 'Ankle']).length for s in ('Left', 'Right') for f in gl)
rep = dict(out=OUT, frames=[F0, F1], fps=FPS, contact=CONTACT, release=RELEASE, ball_contact=[round(x, 3) for x in PC], toe_contact=[round(x, 3) for x in toe(CONTACT)],
           toe_to_ball=round((toe(CONTACT) - PC).length, 3), kick_dir=[round(x, 3) for x in vdir], hip_peak=round(max(T_P(f).z for f in range(F0, F1 + 1)), 3),
           ik_clamps=STAT['clamp'][:40], floor_lifts=STAT['lift'][:40], planted_ankle_error=round(slide, 4), objects=len(bpy.data.objects),
           below_ground=[[f, round(LOW[f][0], 3), LOW[f][1]] for f in range(F0, F1 + 1) if LOW[f][0] < -0.02][:60],
           lowest_overall=[round(min(v[0] for v in LOW.values()), 3), min(LOW, key=lambda f: LOW[f][0])])
json.dump(rep, open(os.path.join(HERE, 'secret_bicycle_v1_report.json'), 'w'), indent=1)
print('SB1_REPORT ' + json.dumps(rep))
if 'render' in sys.argv:
    pv = os.path.join(HERE, 'preview'); os.makedirs(pv, exist_ok=True)
    sc.render.resolution_percentage = 34; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 82
    for f in (12, 30, 50, 66, 75, 78, 81, 84, 90, 104, 132, 148):
        sc.frame_set(f); sc.render.filepath = os.path.join(pv, 'sb1_f%03d.jpg' % f); bpy.ops.render.render(write_still=True)
    print('SB1_RENDER_DONE')
