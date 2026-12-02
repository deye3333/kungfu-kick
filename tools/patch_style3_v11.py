# Style v1.1 edits to blender\build_style3.py (batch AC9): outline by real size, daytime windows, mini pitch module, pads, balls.
import io, re

path = r"F:\KungfuKick\blender\build_style3.py"
with io.open(path, encoding="utf-8", newline="") as fh:
    t = fh.read()


def rep(tag, old, new):
    global t
    if old not in t:
        print("NOT FOUND", tag)
        return
    t = t.replace(old, new)


# windows: plain cream yellow, no Neon
t, n = re.subn(r'k\.box\(P\["gold"\], (\([^)]*\), \([^)]*\)), bevel=([0-9.]+), glow=True\)', r'k.box(WINDOW, \1, bevel=\2)', t)
print("windows", n)
rep("win", "P = PAL\n", "P = PAL\nWINDOW = (0xFF, 0xE9, 0xA8)  # style v1.1: daytime windows are plain cream yellow, not Neon\n")
rep("lantern", '    k.ball(P["lantern"], c, r, squash=(1, 1, 0.85), sub=1, glow=True)\n',
    '    k.ball(P["lantern"], c, r, squash=(1, 1, 0.85), sub=1)\n'
    '    k.cyl(P["gold"], (c[0], c[1], c[2] - r * 0.14), r * 1.03, r * 1.03, r * 0.28, n=8, bevel=0, glow=True)  # style v1.1: only a small glowing core band\n')
# outline by REAL size: the big buildings are placed at 0.55 (gate 0.45), so 0.15 on screen needs 0.27 / 0.33 in the model
for name, old, new in (("Shop", "0.12", "0.27"), ("Dojo", "0.12", "0.27"), ("BeltShrine", "0.12", "0.27"), ("VillageGate", "0.1", "0.33")):
    rep("ol" + name, 'Kit3("%s", %s)' % (name, old), 'Kit3("%s", %s)' % (name, new))
rep("olhouse", "    k = Kit3(name, 0.1)\n    k.box(P[\"stone\"], (0, 0, 0.4), (w, d, 0.8), bevel=0.3)", "    k = Kit3(name, 0.27)\n    k.box(P[\"stone\"], (0, 0, 0.4), (w, d, 0.8), bevel=0.3)")

NEW = r'''
# ================================================================ mini pitch module (replaces the map v1 module "MiniPitch"; placed at 0.8)
# Blender frame of the module: origin at the gate, the pitch runs towards +X (Roblox -X), Y across. Grass 30 x 44: x = 5 .. 35, y = -22 .. 22.
def mini_pitch():
    k = Kit3("MiniPitch", 0.12)
    for i in range(6):  # bright striped grass
        k.flat(P["pitch"] if i % 2 == 0 else P["pitch2"], [(5 + i * 5, -22, 0.03), (10 + i * 5, -22, 0.03), (10 + i * 5, 22, 0.03), (5 + i * 5, 22, 0.03)])
    k.flat(P["grass2"], [(1, -24.5, 0.01), (39, -24.5, 0.01), (39, 24.5, 0.01), (1, 24.5, 0.01)])  # apron under the fence
    z = 0.05
    for a, b in (((5, -22), (35, -22)), ((35, -22), (35, 22)), ((35, 22), (5, 22)), ((5, 22), (5, -22)), ((5, 0), (35, 0))):  # touch lines + halfway line
        k.line(P["chalk"], a, b, 0.5, z)
    for j in range(16):  # centre circle
        a0, a1 = 2 * math.pi * j / 16, 2 * math.pi * (j + 1) / 16
        k.line(P["chalk"], (20 + 4.5 * math.cos(a0), 4.5 * math.sin(a0)), (20 + 4.5 * math.cos(a1), 4.5 * math.sin(a1)), 0.5, z)
    for sy in (-1, 1):  # penalty boxes
        y0, y1 = sy * 22, sy * 16
        for a, b in (((13, y0), (13, y1)), ((13, y1), (27, y1)), ((27, y1), (27, y0))):
            k.line(P["chalk"], a, b, 0.5, z)
    # fence: chunky posts and one rail, gap for the gate at the front (x = 1)
    xs, ys = (1, 10.5, 20, 29.5, 39), (-24.5, -16.3, -8.2, 8.2, 16.3, 24.5)
    for x in xs:
        for sy in (-1, 1):
            k.cyl(P["cream"], (x, sy * 24.5, 0), 0.45, 0.4, 2.6, n=6, bevel=0.2)
    for y in ys[1:-1]:
        for x in (1, 39):
            k.cyl(P["cream"], (x, y, 0), 0.45, 0.4, 2.6, n=6, bevel=0.2)
    for sy in (-1, 1):
        k.beam(P["cream"], (1, sy * 24.5, 1.8), (39, sy * 24.5, 1.8), 0.4, 0.5)
        k.beam(P["cream"], (1, sy * 24.5, 1.8), (1, sy * 8.2, 1.8), 0.4, 0.5)
    k.beam(P["cream"], (39, -24.5, 1.8), (39, 24.5, 1.8), 0.4, 0.5)
    for sy in (-1, 1):  # gate posts with golden balls
        k.cyl(P["roof_red"], (1, sy * 5.6, 0), 0.9, 0.8, 8.2, n=8)
        k.ball(P["gold"], (1, sy * 5.6, 9.0), 1.0, sub=1)
        k.box(P["stone"], (1, sy * 5.6, 0.4), (2.4, 2.4, 0.8), bevel=0.25)
    for sy in (-1, 1):  # mini goals
        for x in (15.5, 24.5):
            k.cyl(P["white"], (x, sy * 22, 0), 0.28, 0.28, 3.4, n=6, bevel=0)
            k.beam(P["white"], (x, sy * 22, 3.3), (x, sy * 24.0, 0.2), 0.3, 0.3)
        k.beam(P["white"], (15.5, sy * 22, 3.4), (24.5, sy * 22, 3.4), 0.5, 0.5)
    for i in range(3):  # small stand behind the far touch line
        k.box(P["navy"] if i % 2 == 0 else P["cream"], (41.5 + i * 1.7, 0, 0.9 + i * 1.1), (1.9, 34, 1.8 + i * 2.2), bevel=0.08)
    k.box(P["wood_d"], (46.2, 0, 3.6), (0.8, 35, 7.2), bevel=0.15)
    return k.finish()


def mini_pitch_label():
    """the tinted part of the mini pitch (the game colours it with the pitch accent): gate beam, little roof, pennants"""
    k = Kit3("MiniPitchLabel", 0.12)
    wh = P["white"]
    k.box(wh, (1, 0, 7.6), (1.4, 13.6, 1.3), bevel=0.3)
    for i in range(3):
        k.box(wh, (1, 0, 8.5 + i * 0.5), (2.6 - i * 0.6, 15.0 - i * 3.6, 0.5), bevel=0.3)
    for sy in (-1, 1):
        k.box(wh, (1, sy * 24.5, 3.2), (0.3, 2.0, 1.2), bevel=0.3)
    return k.finish()


def player_pad():
    """the 11 position markers on a pitch (tinted by the game: open / locked)"""
    k = Kit3("PlayerPad", 0.04)
    k.cyl(P["white"], (0, 0, 0), 1.3, 1.2, 0.11, n=12, bevel=0.3)
    return k.finish()


def upgrade_pad():
    """the Coach's UPGRADE pad"""
    k = Kit3("UpgradePad", 0.07)
    k.box((0x4B, 0xE3, 0x6A), (0, 0, 0.13), (6.4, 6.4, 0.26), bevel=0.35)
    for i in range(3):
        y = -1.5 + i * 1.5
        k.beam(P["cream"], (-1.4, y - 0.7, 0.3), (0, y + 0.3, 0.3), 0.5, 0.12, bevel=0.3)
        k.beam(P["cream"], (1.4, y - 0.7, 0.3), (0, y + 0.3, 0.3), 0.5, 0.12, bevel=0.3)
    return k.finish()


# ================================================================ training balls 1-3 (radius 0.75, one mesh each)
def band(k, col, axis, r=0.77, w=0.1):
    a = Vector(axis).normalized()
    k.rod(col, tuple(-a * w / 2), tuple(a * w / 2), r, n=14, bevel=0)


def ball_leather():
    k = Kit3("TrainBall1", 0.05)
    k.ball((0xB8, 0x74, 0x3C), (0, 0, 0), 0.75)
    for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        band(k, P["wood_d"], axis)
    for d in ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1)):
        k.ball(P["cream"], tuple(Vector(d).normalized() * 0.72), 0.12, sub=1)
    return k.finish()


def ball_rattan():
    k = Kit3("TrainBall2", 0.05)
    k.ball((0xE8, 0xC8, 0x78), (0, 0, 0), 0.75)
    for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, -1, 0), (0, 1, 1), (0, 1, -1), (1, 0, 1), (1, 0, -1)):
        band(k, P["wood"], axis, r=0.775, w=0.08)
    return k.finish()


def ball_dojo():
    k = Kit3("TrainBall3", 0.05)
    k.ball(P["white"], (0, 0, 0), 0.75)
    band(k, P["red"], (0, 0, 1), r=0.78, w=0.34)
    band(k, P["gold"], (0, 0, 1), r=0.8, w=0.1)
    for sz in (-1, 1):
        k.ball(P["red"], (0, 0, sz * 0.6), 0.32, squash=(1, 1, 0.6), sub=1)
    return k.finish()


def roblox_box(objs):
    """bounding box of a piece in ROBLOX axes (Blender x, y, z -> Roblox -x, z, y): centre and size, for MapKit.Style3Modules"""
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [hi[i] - lo[i] for i in range(3)]
    return "size = Vector3.new(%.3f, %.3f, %.3f), centre = Vector3.new(%.3f, %.3f, %.3f)" % (s[0], s[2], s[1], -c[0], c[2], c[1])


'''
rep("new", "# ================================================================ build and export\n", NEW + "# ================================================================ build and export\n")
rep("lists", "START = [kiosk, pitch_sign]\n", "START = [kiosk, pitch_sign]\nPITCH = [mini_pitch, mini_pitch_label, player_pad, upgrade_pad]\nBALLS = [ball_leather, ball_rattan, ball_dojo]\n")
rep("run", "start_objs = run(START, \"KK3_StartKit.fbx\")\n",
    "start_objs = run(START, \"KK3_StartKit.fbx\")\npitch_objs = run(PITCH, \"KK3_Pitch.fbx\")\nrun(BALLS, \"KK3_Balls.fbx\")\n"
    "for name in (\"MiniPitch\", \"MiniPitchLabel\", \"PlayerPad\", \"UpgradePad\"):\n"
    "    print(\"MODULE\", name, \"{\", roblox_box([o for o in pitch_objs if o[\"kk_piece\"] == name]), \"},\")\n")
with io.open(path, "w", encoding="utf-8", newline="") as fh:
    fh.write(t)
print("patched")
