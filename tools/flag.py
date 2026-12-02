# sets a boolean switch in src\shared\Features.lua (no BOM, LF):  python tools\flag.py FlightV2 true
import sys
p = r"F:\KungfuKick\src\shared\Features.lua"
s = open(p, encoding="utf-8-sig").read().replace("\r\n", "\n")
name, value = sys.argv[1], sys.argv[2]
assert value in ("true", "false")
a, b = "Features.%s = true" % name, "Features.%s = false" % name
assert s.count(a) + s.count(b) == 1
s = s.replace(a, "Features.%s = %s" % (name, value)).replace(b, "Features.%s = %s" % (name, value))
open(p, "w", encoding="utf-8", newline="\n").write(s)
print(name, value)
