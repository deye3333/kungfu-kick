import io

p = "F:\\KungfuKick\\src\\client\\ImpactFX.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
for a, b in [
    ("ImpactFX.Linger = { 0, 0.05, 0.12, 0.22, 0.35 }", "ImpactFX.Linger = { 0, 0.1, 0.16, 0.24, 0.35 }"),
    ("x, floor, z, 2, 3, 2.5, 0.25, 0, 1.4, lane, 0.5, 0.25)", "x, floor, z, 2, 3, 2.5, 0.25, 0, 1.4, lane, 0.5, 0.4)"),
    ("Vector3.new(32 * k, 16 * k, 32 * k), 0.4, 0.55, 0.1, 0.48, trail, NEON)", "Vector3.new(32 * k, 16 * k, 32 * k), 0.4, 0.82, 0.1, 0.48, trail, NEON)"),
    ("Vector3.new(22, 11, 22), 0.12, 0.1, 0.05, 0.2, WHITE, NEON)", "Vector3.new(22, 11, 22), 0.12, 0.35, 0.05, 0.2, WHITE, NEON)"),
]:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
