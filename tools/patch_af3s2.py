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
    patch(SRC + "server\\init.server.lua", [
        ("\tlocal secret = SecretShot.pick(Features.SecretShots, (s :: any).forceSecret, function()\n\t\treturn rng:NextNumber()\n\tend)\n"
         "\t(s :: any).forceSecret = nil\n",
         "\tlocal dev: any = s\n"
         "\tlocal secret = SecretShot.pick(Features.SecretShots, dev.forceSecret, function()\n\t\treturn rng:NextNumber()\n\tend)\n"
         "\tdev.forceSecret = nil\n"),
    ]),
    patch(SRC + "server\\ProfileSchema.lua", [
        ("\tfor tier = 1, SecretShot.Count do\n\t\tout.stats.secret[tier] = int(book[tier], 0, out.stats.kicks, 0)\n\tend\n",
         "\tfor i = 1, SecretShot.Count do\n\t\tout.stats.secret[i] = int(book[i], 0, out.stats.kicks, 0)\n\tend\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
