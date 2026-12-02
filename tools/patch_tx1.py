# batch TX1: the five build tools take the brick texture ids from shared/BrickTex instead of their own hard-written table.
import io, re

ROOT = "F:\\KungfuKick\\tools\\"
NEW = 'local TEX = require(game:GetService("ReplicatedStorage").KKE.BrickTex).current() -- batch TX1: ids live in src\\shared\\BrickTex.lua'
for name in ("BuildBrick", "BuildGateBricks", "BuildGatePosts", "BuildGateSmash", "BuildImpactFX"):
    p = ROOT + name + ".lua"
    s = io.open(p, encoding="utf-8").read()
    s2, n = re.subn(r'^local TEX = \{ stud = "rbxassetid://86702431349468".*$', lambda m: NEW, s, flags=re.M)
    assert n == 1, (name, n)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
    print(name, "ok")
