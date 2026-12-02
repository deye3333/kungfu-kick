import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p)


patch("F:\\KungfuKick\\src\\client\\ImpactFX.lua", [
    ("function ImpactFX.stats(): (number, number)\n",
     "-- dev (/kk impact test): 20 impacts in a row (levels 5 to 1, four times) in front of the kick line, one every 0.25 s, so they overlap and the\n"
     "-- pools run dry; then waits for the pool to be whole again. Result in workspace attribute KKE_ImpactTest.\n"
     "function ImpactFX.selfTest()\n"
     "\tif not ready then\n\t\tworkspace:SetAttribute(\"KKE_ImpactTest\", \"FAIL: pool not ready\")\n\t\treturn\n\tend\n"
     "\ttask.spawn(function()\n"
     "\t\tworkspace:SetAttribute(\"KKE_ImpactTest\", \"running\")\n"
     "\t\tworstCpu, worstFrame = 0, 0\n"
     "\t\tlocal peak, spawnMs = 0, 0\n"
     "\t\tfor i = 1, 20 do\n"
     "\t\t\tlocal t0 = os.clock()\n"
     "\t\t\tImpactFX.play(5 - (i - 1) % 5, (i % 3 - 1) * 8, 0.2, Lane.originZ + 40 + (i % 4) * 12, Vector3.zAxis, TRAIL[i % 3 + 1], 1 + i % 10, 120)\n"
     "\t\t\tspawnMs = math.max(spawnMs, (os.clock() - t0) * 1000)\n"
     "\t\t\tpeak = math.max(peak, busy)\n"
     "\t\t\ttask.wait(0.25)\n"
     "\t\tend\n"
     "\t\tlocal t0 = os.clock()\n"
     "\t\twhile #active > 0 and os.clock() - t0 < 12 do\n\t\t\ttask.wait(0.1)\n\t\tend\n"
     "\t\tlocal far = 0\n"
     "\t\tfor _, pool in pairs(pools) do\n\t\t\tfor _, it in ipairs(pool.items) do\n"
     "\t\t\t\tif it.part.Position.Y < -500 and not it.on then\n\t\t\t\t\tfar += 1\n\t\t\t\tend\n\t\t\tend\n\t\tend\n"
     "\t\tworkspace:SetAttribute(\"KKE_ImpactTest\", (\"%s: 20 impacts, peak busy %d/%d, after: busy %d, parked %d/%d, worst spawn %.2f ms, worst update %.2f ms, worst frame %.1f ms\"):format(\n"
     "\t\t\tif busy == 0 and far == total then \"PASS\" else \"FAIL\", peak, total, busy, far, total, spawnMs, worstCpu, worstFrame))\n"
     "\tend)\nend\n\n"
     "function ImpactFX.stats(): (number, number)\n"),
])
patch("F:\\KungfuKick\\src\\client\\init.client.lua", [
    ("\t\tImpactFX.force(c.level)\n\t\tPowerBar.setResult((\"[DEV] next kick: ground impact level %d\"):format(c.level))\n",
     "\t\tif c.level == 0 then\n\t\t\tImpactFX.selfTest()\n\t\t\tPowerBar.setResult(\"[DEV] ground impact: 20 in a row (result: workspace attribute KKE_ImpactTest)\")\n"
     "\t\telse\n\t\t\tImpactFX.force(c.level)\n\t\t\tPowerBar.setResult((\"[DEV] next kick: ground impact level %d\"):format(c.level))\n\t\tend\n"),
])
patch("F:\\KungfuKick\\src\\server\\DevCommands.lua", [
    ("\t\t\tnote:FireClient(player, { cmd = \"impact\", level = math.clamp(math.floor(tonumber(a) or 1), 1, 5) })\n",
     "\t\t\tnote:FireClient(player, { cmd = \"impact\", level = if a == \"test\" then 0 else math.clamp(math.floor(tonumber(a) or 1), 1, 5) }) -- test = 20 in a row\n"),
])
