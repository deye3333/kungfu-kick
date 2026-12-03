import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    return p, s.replace("\n", nl)


D = "F:\\KungfuKick\\blender\\brick\\"
out = [
    patch(D + "kkb_common.py", [
        ("        P[name] = '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))",
         "        if name in BRIGHT: v = min(v * BRIGHT[name], 1.0)\n"
         "        P[name] = '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))"),
        ("KEEP = ('yel', 'cyan', 'pink', 'lime', 'sky')          # neon / highlight colours stay\n",
         "KEEP = ('yel', 'cyan', 'pink', 'lime', 'sky')          # neon / highlight colours stay\n"
         "# batch B2: the reds are raised to full value (in game a red face not turned to the sun measured V 0.79, sample A wants 0.86 .. 0.93)\n"
         "BRIGHT = {'redA': 1 / 0.925, 'redB': 1 / 0.925}\n"),
        ("        r, g, b = colorsys.hsv_to_rgb(h, s * k, v)\n",
         "        if name in BRIGHT: v = min(v * BRIGHT[name], 1.0)\n        r, g, b = colorsys.hsv_to_rgb(h, s * k, v)\n"),
    ]),
    patch(D + "build_b1.py", [
        ("import sys, bpy, colorsys, json\n", "import sys, bpy, colorsys, json, math\n"),
        ("assert K.P['grassA'] == '#68D94E' and K.P['redA'] == '#EC5F5C', (K.P['grassA'], K.P['redA'])\nP = K.P\n",
         "assert K.P['grassA'] == '#68D94E' and K.P['redA'] == '#FF6763', (K.P['grassA'], K.P['redA'])\nP = K.P\n\n\n"
         "def target_wall(name, a, b):\n"
         "    \"\"\"batch B2: training wall of a red / orange tier: red bullseye with a white ring between (a plain red or white one reads badly there).\"\"\"\n"
         "    p = K.Piece(name); p.box(-3, -.5, 0, 3, .5, 6, P[a], P[b], 1)\n"
         "    for i in range(6):\n"
         "        for k in range(6):\n"
         "            dd = math.hypot(i - 2.5, k - 2.5)\n"
         "            if dd < 2.6:\n"
         "                c = (P['redA'], P['redB']) if (dd < .8 or dd >= 1.6) else (P['white'], P['whiteB'])\n"
         "                p.box(i - 3, -.65, k, i - 2, -.5, k + 1, c[0], c[1], 1)\n"
         "    return p\n"),
        ("    pieces.append(K.train_wall(name='TrainWall%d' % n, a='tw%dA' % n, b='tw%dB' % n,\n"
         "                               t=('white', 'whiteB') if n in white_eye else ('redA', 'redB')))\n",
         "    if n in white_eye: pieces.append(target_wall('TrainWall%d' % n, 'tw%dA' % n, 'tw%dB' % n))\n"
         "    else: pieces.append(K.train_wall(name='TrainWall%d' % n, a='tw%dA' % n, b='tw%dB' % n, t=('redA', 'redB')))\n"),
    ]),
    patch(D + "build_b2.py", [
        ("    for xa, xb in ((-HALF - 80, -HALF), (HALF, HALF + 80)): p.box(xa, 0, 0, xb, LONG, BANK, P['dirtA'], P['dirtB'], 4, top=T)\n    return p\n",
         "    for xa, xb in ((-HALF - WIDE, -HALF), (HALF, HALF + WIDE)): p.box(xa, 0, 0, xb, LONG, BANK, P['dirtA'], P['dirtB'], 4, top=T)\n    return p\n\n\n"
         "def lane_apron():\n"
         "    \"\"\"Ground beside the lane between the kick line and the first bank step (d = 0 .. 32), both sides, out to the cliffs of the start area.\"\"\"\n"
         "    p = K.Piece('LaneApron')\n"
         "    for xa, xb in ((-HALF - WIDE, -HALF), (HALF, HALF + WIDE)): p.box(xa, 0, -2, xb, 32, 0, P['grassA'], P['grassB'], 4)\n"
         "    return p\n"),
        ("    for xa, xb in ((-HALF - 80, -HALF), (HALF, HALF + 80)):\n        for k in range(BANK // 2):",
         "    for xa, xb in ((-HALF - WIDE, -HALF), (HALF, HALF + WIDE)):\n        for k in range(BANK // 2):"),
        ("SEG = 40            # conveyor segment of client\\Stands.lua\n",
         "SEG = 40            # conveyor segment of client\\Stands.lua\n"
         "WIDE = 108          # width of a bank: out to x = 168, the outer edge of the cliffs of the Brick start area\n"
         "EXPORT = 'export' in sys.argv\n"),
        ("MAKERS = (lane_floor, lane_bank, bank_edge, bank_end, stand,", "MAKERS = (lane_floor, lane_bank, lane_apron, bank_edge, bank_end, stand,"),
        ("put('BankEnd', 0, 32); put(", "put('BankEnd', 0, 32); put('LaneApron', 0, 0); put("),
        ("    print('B2_RENDER_DONE')\n",
         "    print('B2_RENDER_DONE')\n"
         "if EXPORT:\n"
         "    # phase 2: the new pieces in ONE FBX, every piece at its own origin, plus the 2 x 2 x 2 pedestal as the origin reference of the\n"
         "    # template builder (tools\\BuildBrick.lua). Meta: bounding box centre / size (Roblox axes) and triangles per mesh.\n"
         "    OUT = r'F:\\KungfuKick\\roblox_assets\\brick'\n"
         "    pieces = [mk() for mk in MAKERS]; pieces = [p for p in pieces if p.name not in REUSED] + [K.pedestal()]\n"
         "    names = K.export_fbx(pieces, OUT + r'\\KKB_B2.fbx'); total = 0\n"
         "    with open(OUT + r'\\KKB_B2_meta.lua', 'w') as f:\n"
         "        f.write('-- generated by blender\\\\brick\\\\build_b2.py: bounding box centre and size (Roblox axes, piece origin = 0) and triangles of every mesh\\nreturn {\\n')\n"
         "        for nm in sorted(names):\n"
         "            me = bpy.data.objects[nm].data; xs, ys, zs = zip(*[v.co[:] for v in me.vertices]); t = len(me.polygons) * 2; total += t\n"
         "            f.write('\\t[\"%s\"] = { c = Vector3.new(%.4f, %.4f, %.4f), s = Vector3.new(%.4f, %.4f, %.4f), t = %d },\\n' % (\n"
         "                nm, -(min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys), t))\n"
         "        f.write('}\\n')\n"
         "    print('B2_EXPORT', len(names), 'meshes', total, 'tris', sorted(names))\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
