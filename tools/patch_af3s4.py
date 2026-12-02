import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    return p, s.replace("\n", nl)


SRC = "F:\\KungfuKick\\src\\"
out = [
    patch(SRC + "client\\SecretShotFX.lua", [
        ("\tbox.Size = UDim2.fromScale(0.46, 0.18)\n", "\tbox.Size = UDim2.fromScale(0.46, 0.14) -- ends above the zone name that appears when the ball enters a club zone\n"),
    ]),
    patch(SRC + "client\\BallTrail.lua", [
        ("\tlocal ribColor = if perfect then Color3.new(1, 1, 1) else color:Lerp(Color3.new(1, 1, 1), 0.45)\n",
         "\tlocal ribColor = if tint then tint:Lerp(Color3.new(1, 1, 1), 0.25) elseif perfect then Color3.new(1, 1, 1) else color:Lerp(Color3.new(1, 1, 1), 0.45)\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
