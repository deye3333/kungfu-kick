import io
def edit(p, pairs):
    t = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    t = t.replace("\r\n", "\n")
    for tag, old, new in pairs:
        if old not in t: print("NOT FOUND", tag); continue
        t = t.replace(old, new, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
R = "F:\\KungfuKick\\src\\client\\"
edit(R + "UILayout.lua", [
 ("measure", "\t\tm.b = math.max(math.min(v.X / 1280, v.Y / 720), 0.35)\n\t\tm.k = 1\n", "\t\tm.auto = math.max(math.min(v.X / 1280, v.Y / 720), 0.35)\n\t\tm.b = m.auto * UILayout.userScale -- batch AE2: real px per design unit = automatic scale x the player's UI Scale\n\t\tm.k = 1\n"),
 ("metrics", "local metrics = { W = 1280, H = 720, X = 0, Y = 0, k = 1, b = 1,", "local metrics = { W = 1280, H = 720, X = 0, Y = 0, k = 1, b = 1, auto = 1,"),
 ("apply", "\t\tlocal s = m.b * UILayout.userScale\n\t\tif r.minHeight then -- a root that holds panels keeps at least this many design units of height, so a panel always fits\n\t\t\ts = math.min(s, math.max(m.H / r.minHeight, m.b * 0.6))\n\t\tend\n",
           "\t\tlocal s = m.b\n\t\tif r.minHeight then -- a root that holds panels keeps at least this many design units of height, so a panel always fits\n\t\t\ts = math.min(s, math.max(m.H / r.minHeight, m.auto * 0.6))\n\t\tend\n"),
 ("set", "\tUILayout.userScale = math.clamp(v, 0.6, 1.4)\n\tapplyRoots()\nend\n", "\tUILayout.userScale = math.clamp(v, 0.6, 1.4)\n\tif UILayout.refresh then\n\t\tUILayout.refresh(true)\n\telse\n\t\tapplyRoots()\n\tend\nend\n"),
])
edit(R + "PowerBar.lua", [("slot", "\tslotBar.AnchorPoint = Vector2.new(0, 1)\n\tslotBar.Position = UDim2.new(0, 259, 1, -20)", "\tslotBar.AnchorPoint = Vector2.new(0.5, 1) -- batch AE2: centred on the screen at any width and UI Scale (was 259 from the left of a 1280 frame)\n\tslotBar.Position = UDim2.new(0.5, 0, 1, -20)")])
print("ok")
