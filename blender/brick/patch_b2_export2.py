import io
def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl)); print("ok", p)
D = "F:\\KungfuKick\\blender\\brick\\"
patch(D + "kkb_common.py", [
    ("        if name in BRIGHT: v = min(v * BRIGHT[name], 1.0)\n        P[name] = ", "        P[name] = "),
])
patch(D + "build_b2.py", [
    ("        c = (P['white'], P['whiteB']) if j % 2 == 0 else (P['standA'], P['standB'])\n        p.box(-20, 2 * j, 2 * j, 20, 12, 2 * j + 2, c[0], c[1], 4)\n    p.box(-20, 12, 0, 20, 14, 15, P['standA'], P['standB'], 4)\n",
     "        p.box(-20, 2 * j, 2 * j, 20, 12, 2 * j + 2, P['white'] if j % 2 == 0 else P['standA'])   # plain stud bricks: the checker is for the ground only\n    p.box(-20, 12, 0, 20, 14, 15, P['standA'])\n"),
    ("    pieces = [mk() for mk in MAKERS]; pieces = [p for p in pieces if p.name not in REUSED] + [K.pedestal()]\n",
     "    for ob in list(bpy.data.objects):\n        if ob.name.startswith('KKB_'): ob.name = 'L_' + ob.name          # the export builds its own objects under the plain names\n"
     "    pieces = [mk() for mk in MAKERS]; pieces = [p for p in pieces if p.name not in REUSED] + [K.pedestal()]\n"),
])
