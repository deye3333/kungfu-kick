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
    patch(SRC + "shared\\SecretShot.lua", [
        ("local function comma(n: number): string\n",
         "-- the tier colour for things that glow (trail, banner text): a dark tier colour (HEAVEN BREAKER) gives its edge colour instead\n"
         "function SecretShot.glow(tier: number): Color3\n"
         "\tlocal info = SecretShot.Tiers[tier]\n"
         "\treturn if info.color.R + info.color.G + info.color.B < 1 then info.edge else info.color\n"
         "end\n\n"
         "local function comma(n: number): string\n"),
    ]),
    patch(SRC + "client\\SecretShotFX.lua", [
        ("\tbox.Position = UDim2.fromScale(0.5, 0.2)\n\tbox.Size = UDim2.fromScale(0.46, 0.2)\n",
         "\tbox.Position = UDim2.fromScale(0.5, 0.225) -- under the LUCK counter of the flight HUD\n\tbox.Size = UDim2.fromScale(0.46, 0.18)\n"),
        ("\t-- a dark tier colour (HEAVEN BREAKER) is written in its edge colour so it reads on the sky\n"
         "\tlocal main = if info.color.R + info.color.G + info.color.B < 1 then info.edge else info.color\n",
         "\tlocal main = SecretShot.glow(t) -- a dark tier colour (HEAVEN BREAKER) is written in its edge colour so it reads on the sky\n"),
    ]),
    patch(SRC + "client\\init.client.lua", [
        ("\tplan.trailTint = if secretTier > 0 then SecretShot.Tiers[secretTier].color else nil\n",
         "\tplan.trailTint = if secretTier > 0 then SecretShot.glow(secretTier) else nil\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
