import io
p = "F:/KungfuKick/tools/patch_af4_fix234.py"; s = io.open(p, encoding="utf-8").read()
a = s.index("# ---------------------------------------------------------------- Features"); b = s.index("# ---------------------------------------------------------------- BallSim")
io.open("F:/KungfuKick/tools/patch_af4_fix234b.py", "w", encoding="utf-8", newline="\n").write(s[:a] + s[b:])
