import io

p = "F:\\KungfuKick\\src\\server\\BrickStart.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
a = "\tBankEnd = { { 114, 4, 4, 108, 8, 8 }, { -114, 4, 4, 108, 8, 8 } }, -- the bank steps at the start of the lane (d = 32 .. 40)\n"
b = "\tBankEnd = {}, -- the bank steps at the start of the lane (d = 32 .. 40): filled below\n"
c = "} :: { [string]: { { number } } }\n"
d = c + ("-- batch B2c: the four 2-stud steps of BankEnd can be walked up: the collision is eight 1-stud steps (a Humanoid does not climb 2 studs)\n"
         "for i = 1, 8 do\n"
         "\tfor _, side in ipairs({ 1, -1 }) do\n"
         "\t\ttable.insert(BrickStart.Collide.BankEnd, { side * 114, i / 2, (i - 1 + 8) / 2, 108, i, 9 - i })\n"
         "\tend\n"
         "end\n")
assert s.count(a) == 1 and s.count(c) == 1
s = s.replace(a, b).replace(c, d)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
