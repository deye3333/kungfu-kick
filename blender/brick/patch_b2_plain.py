import io

p = "F:\\KungfuKick\\blender\\brick\\build_b2.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
for a, b in [
    # checker is for the ground only: gate towers and clouds are plain stud bricks
    ("p = K.Piece('ZoneGate'); ST = (P['stoneA'], P['stoneB'], 4); GD = (P['gold'],)", "p = K.Piece('ZoneGate'); ST = (P['stoneA'],); GD = (P['gold'],)"),
    ("MAKERS = (lane_floor,",
     "def cloud(w):\n"
     "    \"\"\"Plain white stud bricks (K.cloud uses the grey checker, which reads as a missing texture in the sky).\"\"\"\n"
     "    p = K.Piece('CloudB%d' % w); c = P['white']\n"
     "    p.box(-w, -8, 8, w, 8, 16, c, bottom=True); p.box(-w // 2, -8, 16, w // 2 + 8, 8, 24, c, bottom=True)\n"
     "    p.box(-w - 10, -8, 0, w // 3, 8, 8, c, bottom=True); return p\n\n\n"
     "MAKERS = (lane_floor,"),
    ("lambda: K.cloud(16), lambda: K.cloud(30), K.lantern", "lambda: cloud(16), lambda: cloud(30), K.lantern"),
    ("REUSED = ('Cloud30', 'Lantern6'", "REUSED = ('Lantern6'"),
    ("put('Cloud16' if i % 3 else 'Cloud30'", "put('CloudB16' if i % 3 else 'CloudB30'"),
]:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
