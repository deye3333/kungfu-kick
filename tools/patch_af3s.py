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
    patch(SRC + "shared\\Features.lua", [
        ("Features.BrickLane = true\n",
         "Features.BrickLane = true\n"
         "-- SECRET SHOTS (batch AF3s): the server rolls a rare kick tier for every accepted kick (shared/SecretShot). false = never rolled, the game\n"
         "-- plays exactly as before; the owner's dev command /kk secret 1-4 still forces the next kick, to try it out.\n"
         "Features.SecretShots = false\n"),
    ]),
    patch(SRC + "shared\\KickSim.lua", [
        ("local Econ = require(script.Parent.Econ)\n", "local Econ = require(script.Parent.Econ)\nlocal SecretShot = require(script.Parent.SecretShot)\n"),
        ("function KickSim.resolveKick(st: any, ri: number, _seed: number?)\n",
         "-- batch AF3s: secretTier (0 / nil = none) is decided by the SERVER (shared/SecretShot.pick); its force multiplies E next to the Chi special.\n"
         "function KickSim.resolveKick(st: any, ri: number, _seed: number?, secretTier: number?)\n"),
        ("\tlocal E = Pw * Econ.Rhythm[ri] * (if special then 2 else 1)\n",
         "\tlocal secret = SecretShot.clean(secretTier)\n"
         "\tlocal E = Pw * Econ.Rhythm[ri] * (if special then 2 else 1) * SecretShot.force(secret)\n"),
        ("\t\tspecial = special,\n\t\td = d,\n", "\t\tspecial = special,\n\t\tsecretTier = secret, -- 0 = a normal kick\n\t\td = d,\n"),
    ]),
    patch(SRC + "server\\init.server.lua", [
        ("local Features = require(KKE.Features)\n", "local Features = require(KKE.Features)\nlocal SecretShot = require(KKE.SecretShot)\n"),
        ("local ReportKick = remote(\"RemoteEvent\", \"ReportKick\")\n",
         "local ReportKick = remote(\"RemoteEvent\", \"ReportKick\")\n"
         "local SecretNote = remote(\"RemoteEvent\", \"SecretNote\") -- batch AF3s: server -> all clients (display name, tier) for secret shots of tier 3 and 4\n"),
        ("\tlocal res = KickSim.resolveKick(p.kick, ri, s.seed)\n",
         "\t-- SECRET SHOT (batch AF3s): one random number per accepted kick, decided here; nothing from the client is read for it. The dev command\n"
         "\t-- /kk secret n (place owner, server/DevCommands) forces the tier of the next kick once, also while the feature is switched off.\n"
         "\tlocal secret = SecretShot.pick(Features.SecretShots, (s :: any).forceSecret, function()\n\t\treturn rng:NextNumber()\n\tend)\n"
         "\t(s :: any).forceSecret = nil\n"
         "\tlocal res = KickSim.resolveKick(p.kick, ri, s.seed, secret)\n"
         "\tif secret > 0 then\n"
         "\t\tlocal book = p.stats.secret or table.create(SecretShot.Count, 0)\n"
         "\t\tbook[secret] = (book[secret] or 0) + 1\n"
         "\t\tp.stats.secret = book\n"
         "\t\tif secret >= SecretShot.AnnounceFrom then\n\t\t\tSecretNote:FireAllClients(player.DisplayName, secret)\n\t\tend\n"
         "\tend\n"),
    ]),
    patch(SRC + "server\\ProfileSchema.lua", [
        ("local Econ = require(KKE:WaitForChild(\"Econ\"))\n", "local Econ = require(KKE:WaitForChild(\"Econ\"))\nlocal SecretShot = require(KKE:WaitForChild(\"SecretShot\"))\n"),
        ("\t\tstats = { kicks = 0, perfects = 0, cashTotal = 0, playSec = 0 },",
         "\t\tstats = { kicks = 0, perfects = 0, cashTotal = 0, playSec = 0, secret = table.create(SecretShot.Count, 0) }, -- secret[tier] = secret shots landed (batch AF3s)"),
        ("\tout.stats.playSec = num(st.playSec, 0, 1e10, 0)\n",
         "\tout.stats.playSec = num(st.playSec, 0, 1e10, 0)\n"
         "\t-- batch AF3s: secret shot book, one counter per tier. Missing on older profiles (filled with 0); never more than the kicks made.\n"
         "\tlocal book = tbl(st.secret)\n"
         "\tout.stats.secret = table.create(SecretShot.Count, 0)\n"
         "\tfor tier = 1, SecretShot.Count do\n\t\tout.stats.secret[tier] = int(book[tier], 0, out.stats.kicks, 0)\n\tend\n"),
        ("playSec = (st.playSec or 0) + math.max(now - (p.sessionStart or now), 0), lastSeen = now }\n",
         "playSec = (st.playSec or 0) + math.max(now - (p.sessionStart or now), 0), lastSeen = now, secret = st.secret }\n"),
        ("\tp.stats = { kicks = d.stats.kicks, perfects = d.stats.perfects, cashTotal = d.stats.cashTotal, playSec = d.stats.playSec }\n",
         "\tp.stats = { kicks = d.stats.kicks, perfects = d.stats.perfects, cashTotal = d.stats.cashTotal, playSec = d.stats.playSec, secret = table.clone(d.stats.secret) }\n"),
    ]),
    patch(SRC + "server\\DataTest.lua", [
        ("\n\treturn out\nend\nreturn DataTest\n",
         "\tcase(\"secret shot book: missing on an old profile, clamped, wrong types dropped, save and load round trip\", function()\n"
         "\t\tlocal old = ProfileSchema.sanitize({ v = 3, cash = 10, stats = { kicks = 9 } })\n"
         "\t\tlocal dirty = ProfileSchema.sanitize({ v = 5, stats = { kicks = 50, secret = { 3, -2, \"x\", 0 / 0, 7 } } })\n"
         "\t\tlocal wrong = ProfileSchema.sanitize({ v = 5, stats = { kicks = 5, secret = \"many\" } })\n"
         "\t\tlocal over = ProfileSchema.sanitize({ v = 5, stats = { kicks = 5, secret = { 1e9, 2.7, 0, 0 } } })\n"
         "\t\tlocal p = { kick = KickSim.newState(1) }\n"
         "\t\tProfileSchema.apply(p, (ProfileSchema.sanitize(nil)), clock.t)\n"
         "\t\tlocal fresh = #p.stats.secret == 4 and p.stats.secret[1] == 0 and p.stats.secret[4] == 0\n"
         "\t\tp.stats.kicks = 2000\n"
         "\t\tp.stats.secret = { 12, 5, 1, 0 }\n"
         "\t\tlocal back = ProfileSchema.sanitize(ProfileSchema.toSaved(p, 0, clock.t))\n"
         "\t\tlocal function same(t: any, a: number, b: number, c: number, d: number): boolean\n"
         "\t\t\treturn type(t) == \"table\" and #t == 4 and t[1] == a and t[2] == b and t[3] == c and t[4] == d\n"
         "\t\tend\n"
         "\t\tlocal ok = same(old.stats.secret, 0, 0, 0, 0) and old.stats.kicks == 9 and same(dirty.stats.secret, 3, 0, 0, 0) and same(wrong.stats.secret, 0, 0, 0, 0)\n"
         "\t\t\tand same(over.stats.secret, 5, 2, 0, 0) and fresh and same(back.stats.secret, 12, 5, 1, 0)\n"
         "\t\treturn ok, (\"old v3 profile: %s; dirty {3,-2,'x',NaN,7}: %s; text: %s; over the kick count: %s; saved and loaded: %s\"):format(\n"
         "\t\t\ttable.concat(old.stats.secret, \",\"), table.concat(dirty.stats.secret, \",\"), table.concat(wrong.stats.secret, \",\"), table.concat(over.stats.secret, \",\"), table.concat(back.stats.secret, \",\"))\n"
         "\tend)\n"
         "\n\treturn out\nend\nreturn DataTest\n"),
    ]),
    patch(SRC + "server\\DevCommands.lua", [
        ("local Econ = require(KKE.Econ)\n", "local Econ = require(KKE.Econ)\nlocal SecretShot = require(KKE.SecretShot)\n"),
        ("\t\telseif cmd == \"selftest\" then\n",
         "\t\telseif cmd == \"secret\" then -- batch AF3s: 1-4 = the next kick is that secret shot (also while Features.SecretShots is off) | off | test (Studio)\n"
         "\t\t\tif a == \"test\" then\n"
         "\t\t\t\tif RunService:IsStudio() then\n"
         "\t\t\t\t\tlocal ok, detail = SecretShot.selfTest()\n"
         "\t\t\t\t\tmsg = (if ok then \"SECRET TEST PASS: \" else \"SECRET TEST FAIL: \") .. detail\n"
         "\t\t\t\t\tprint(\"[KKE] \" .. msg)\n"
         "\t\t\t\telse\n\t\t\t\t\tmsg = \"secret test runs in Studio only\"\n\t\t\t\tend\n"
         "\t\t\telse\n"
         "\t\t\t\tlocal n = SecretShot.clean(tonumber(a))\n"
         "\t\t\t\ts.forceSecret = if n > 0 then n else nil\n"
         "\t\t\t\tmsg = if n > 0 then (\"the next kick is %s (%s)\"):format(SecretShot.Tiers[n].name, SecretShot.oddsText(n)) else \"no secret shot forced\"\n"
         "\t\t\tend\n"
         "\t\telseif cmd == \"selftest\" then\n"),
        ("· reset · selftest ·", "· reset · secret 1-4|off|test · selftest ·"),
    ]),
    patch(SRC + "client\\BallTrail.lua", [
        ("function BallTrail.attach(_ball: BasePart, radius: number, curl: number, perfect: boolean): (",
         "-- batch AF3s: tint = colour of a secret shot (replaces the swerve colour)\n"
         "function BallTrail.attach(_ball: BasePart, radius: number, curl: number, perfect: boolean, tint: Color3?): ("),
        ("\tlocal color = if curl == 0 then IVORY elseif curl > 0 then CYAN else ORANGE\n",
         "\tlocal color = tint or (if curl == 0 then IVORY elseif curl > 0 then CYAN else ORANGE)\n"),
    ]),
    patch(SRC + "client\\BallSim.lua", [
        ("BallTrail.attach(ball, F.BallRadius, plan.curl, plan.perfect == true)\n", "BallTrail.attach(ball, F.BallRadius, plan.curl, plan.perfect == true, plan.trailTint)\n"),
        ("\t\t\tsecretTier = nil,\n", "\t\t\tsecretTier = if typeof(outcome.secretTier) == \"number\" and outcome.secretTier > 0 then outcome.secretTier else nil, -- batch AF3s: from the server's result\n"),
        ("secretTier (nil for now)", "secretTier (1-4 on a secret shot, from the server's result; nil otherwise)"),
    ]),
    patch(SRC + "client\\init.client.lua", [
        ("local Tuning = require(script.Tuning)\n",
         "local Tuning = require(script.Tuning)\nlocal SecretShot = require(KKE.SecretShot)\nlocal SecretShotFX = require(script.SecretShotFX)\nlocal SecretCutscene = require(script.SecretCutscene)\n"
         "Tuning.Secret = SecretShot.Tiers -- batch AF3s: the secret shot table (shared, because the server rolls with it)\n"
         "task.spawn(SecretShotFX.init, remotes)\n"),
        ("\tplan.perfect = res.tier == \"PERFECT\" or o.special -- brighter, thicker trail\n",
         "\t-- SECRET SHOT (batch AF3s): the tier is in the server's result; the client only shows it (banner, trail colour, level 5 impact, cutscene frame)\n"
         "\tlocal secretTier = SecretShot.clean(o.secretTier)\n"
         "\tplan.trailTint = if secretTier > 0 then SecretShot.Tiers[secretTier].color else nil\n"
         "\tif secretTier > 0 then\n"
         "\t\theadline = \"SECRET SHOT · \" .. headline\n"
         "\t\tSecretShotFX.banner(secretTier)\n"
         "\t\tSecretCutscene.play(secretTier, { character = player.Character, kickCFrame = kickCF, outcome = o })\n"
         "\tend\n"
         "\tplan.perfect = res.tier == \"PERFECT\" or o.special or secretTier > 0 -- brighter, thicker trail\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
