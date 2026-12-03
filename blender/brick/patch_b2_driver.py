import io

p = "F:\\KungfuKick\\blender\\brick\\build_b2.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
for a, b in [
    # own grass edge: one colour per tooth (K.drips cuts a 2-stud checker into the mesh: twice the triangles)
    ("    K.drips(p, 'y', HALF, -SEG // 2, SEG // 2, BANK, -1, T, rng); K.drips(p, 'y', -HALF, -SEG // 2, SEG // 2, BANK, 1, T, rng)\n",
     "    for fixed, sign in ((HALF, -1), (-HALF, 1)):\n"
     "        a, depth, n = -SEG // 2, 4, 0\n"
     "        while a < SEG // 2:\n"
     "            w = min(rng.choice((2, 2, 4)), SEG // 2 - a); depth = max(2, min(6, depth + rng.choice((-2, 0, 2, 2, -2)))); n += 1\n"
     "            t0, t1 = (fixed, fixed + .3) if sign > 0 else (fixed - .3, fixed)\n"
     "            p.box(t0, a, BANK - depth, t1, a + w, BANK, T[n % 2]); a += w\n"),
    ("p = K.Piece('ZoneGate'); ST = (P['stoneA'], P['stoneB'], 1); GD = (P['gold'], P['goldB'], 1)",
     "p = K.Piece('ZoneGate'); ST = (P['stoneA'], P['stoneB'], 4); GD = (P['gold'],)"),
    ("        p.box(xa - 1, -4, 0, xb + 1, 4, 2, P['dark'], P['darkB'], 1)\n", "        p.box(xa - 1, -4, 0, xb + 1, 4, 2, P['dark'])\n"),
    ("p = K.Piece('MarkPillar'); DK = (P['dark'], P['darkB'], 1)", "p = K.Piece('MarkPillar'); DK = (P['dark'],)"),
    ("    p.box(-3, -3, 30, 3, 3, 31, P['gold'], P['goldB'], 1, bottom=True); p.box(-1, -1, 31, 1, 1, 34, W, grp='tint')\n"
     "    p.box(-2, -2, 34, 2, 2, 35, P['gold'], P['goldB'], 1, bottom=True)\n",
     "    p.box(-3, -3, 30, 3, 3, 31, P['gold'], bottom=True); p.box(-1, -1, 31, 1, 1, 34, W, grp='tint')\n"
     "    p.box(-2, -2, 34, 2, 2, 35, P['gold'], bottom=True)\n"),
    ("p = K.Piece('ZoneFlag'); p.box(-.5, -.5, 0, .5, .5, 12, P['dark'], P['darkB'], 1)", "p = K.Piece('ZoneFlag'); p.box(-.5, -.5, 0, .5, .5, 12, P['dark'])"),
    ("p.box(-1, -1, 12, 1, 1, 13, P['gold'], P['goldB'], 1, bottom=True)\n    return p", "p.box(-1, -1, 12, 1, 1, 13, P['gold'], bottom=True)\n    return p"),
    ("bsdf.inputs[nme].default_value = 0.15", "bsdf.inputs[nme].default_value = 0.0"),
    ("os.environ.get('KKB_SUN', '0.5')", "os.environ.get('KKB_SUN', '0.62')"),
    ("K.lin('#%02X%02X%02X' % (84, 190, 255))", "K.lin('#%02X%02X%02X' % (62, 191, 230))   # the sky as it shows in game (B1b)"),
]:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
