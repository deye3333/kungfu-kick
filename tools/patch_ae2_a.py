import io
ROOT = "F:\\KungfuKick\\src\\"
def edit(rel, pairs):
    p = ROOT + rel
    t = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    t = t.replace("\r\n", "\n")
    for tag, old, new in pairs:
        if old not in t:
            print("NOT FOUND", rel, tag); continue
        t = t.replace(old, new, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)

# ---------------- UILayout: user scale
edit("client\\UILayout.lua", [
 ("roots", "local roots: { { frame: Frame, scale: UIScale } } = {}", "local roots: { { frame: Frame, scale: UIScale, minHeight: number? } } = {}\n-- batch AE2: the player's own UI Scale (Settings, 0.6 to 1.4). Final scale of every root = automatic scale x this value.\nUILayout.userScale = 1"),
 ("apply", "\t\tr.scale.Scale = m.b\n\t\tr.frame.Position = UDim2.fromOffset(m.X, m.Y)\n\t\tr.frame.Size = UDim2.fromOffset(m.W / m.b, m.H / m.b)\n",
  "\t\tlocal s = m.b * UILayout.userScale\n\t\tif r.minHeight then -- a root that holds panels keeps at least this many design units of height, so a panel always fits\n\t\t\ts = math.min(s, math.max(m.H / r.minHeight, m.b * 0.6))\n\t\tend\n\t\tr.scale.Scale = s\n\t\tr.frame.Position = UDim2.fromOffset(m.X, m.Y)\n\t\tr.frame.Size = UDim2.fromOffset(m.W / s, m.H / s)\n"),
 ("root", "function UILayout.root(screen: ScreenGui): Frame\n", "function UILayout.root(screen: ScreenGui, minHeight: number?): Frame\n"),
 ("ins", "\ttable.insert(roots, { frame = f, scale = s })\n", "\ttable.insert(roots, { frame = f, scale = s, minHeight = minHeight })\n"),
 ("api", "---------------------------------------------------------------- cluster:", "-- batch AE2: sets the player's UI Scale (clamped 0.6 to 1.4) and re-applies every root at once\nfunction UILayout.setUserScale(v: number)\n\tUILayout.userScale = math.clamp(v, 0.6, 1.4)\n\tapplyRoots()\nend\n\n---------------------------------------------------------------- cluster:"),
])
edit("client\\TeamUI.lua", [("root", "gui = UILayout.root(gui) :: any", "gui = UILayout.root(gui, 610) :: any")])

# ---------------- server Settings
edit("server\\Settings.lua", [
 ("names", "local last: { [Player]: number } = {}\n",
  "Settings.Scales = { uiScale = true } -- batch AE2: the player's UI Scale, number 0.6..1.4, rounded to 0.05\n\n"
  "-- clamp a UI Scale sent by the client: only finite numbers; returns nil on wrong type, NaN or infinity\n"
  "function Settings.cleanScale(value: any): number?\n"
  "\tif typeof(value) ~= \"number\" or value ~= value or value == math.huge or value == -math.huge then\n\t\treturn nil\n\tend\n"
  "\treturn math.floor(math.clamp(value, 0.6, 1.4) * 20 + 0.5) / 20\nend\n"
  "local last: { [Player]: number } = {}\nlocal lastScale: { [Player]: number } = {}\n"),
 ("push", "\tfor name in pairs(Settings.Volumes) do\n\t\tlocal v = p.settings[name]\n\t\tplayer:SetAttribute(\"Set_\" .. name, if type(v) == \"number\" then v else nil)\n\tend\n",
  "\tfor name in pairs(Settings.Volumes) do\n\t\tlocal v = p.settings[name]\n\t\tplayer:SetAttribute(\"Set_\" .. name, if type(v) == \"number\" then v else nil)\n\tend\n"
  "\tfor name in pairs(Settings.Scales) do\n\t\tlocal v = p.settings[name]\n\t\tplayer:SetAttribute(\"Set_\" .. name, if type(v) == \"number\" then v else nil)\n\tend\n"),
 ("set", "\tif Settings.Volumes[name] then\n", "\tif Settings.Scales[name] then\n\t\tvalue = Settings.cleanScale(value)\n\t\tif value == nil then\n\t\t\treturn false\n\t\tend\n\t\tlocal t = os.clock()\n\t\tif t - (lastScale[player] or 0) < 1 then\n\t\t\treturn false -- at most one UI Scale write a second; extras are dropped\n\t\tend\n\t\tlastScale[player] = t\n\t\tp.settings[name] = value\n\t\tplayer:SetAttribute(\"Set_\" .. name, value)\n\t\treturn true\n\telseif Settings.Volumes[name] then\n"),
 ("remove", "\tlast[player] = nil\n", "\tlast[player] = nil\n\tlastScale[player] = nil\n"),
])
edit("server\\ProfileSchema.lua", [
 ("san", "\t\t\tout.settings[key] = math.floor(math.clamp(val, 0, 1) * 20 + 0.5) / 20\n",
  "\t\t\tout.settings[key] = math.floor(math.clamp(val, 0, 1) * 20 + 0.5) / 20\n"
  "\t\telseif key == \"uiScale\" and type(val) == \"number\" and val == val and val ~= math.huge and val ~= -math.huge then -- batch AE2\n"
  "\t\t\tout.settings[key] = math.floor(math.clamp(val, 0.6, 1.4) * 20 + 0.5) / 20\n"),
])
edit("server\\DataTest.lua", [
 ("case", "\n\treturn out\nend\nreturn DataTest",
  "\tcase(\"uiScale: default on an old profile, clamp low and high, NaN, string, table, save and load round trip\", function()\n"
  "\t\tlocal Settings = require(script.Parent.Settings)\n"
  "\t\tlocal c = Settings.cleanScale\n"
  "\t\tlocal okClean = c(0.1) == 0.6 and c(9) == 1.4 and c(0.83) == 0.85 and c(1) == 1 and c(0 / 0) == nil and c(math.huge) == nil and c(\"big\") == nil and c({}) == nil and c(true) == nil\n"
  "\t\tlocal old = ProfileSchema.sanitize({ v = 3, settings = { reduced = true } })\n"
  "\t\tlocal low = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 0.2 } })\n"
  "\t\tlocal high = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 7 } })\n"
  "\t\tlocal bad = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 0 / 0 } })\n"
  "\t\tlocal bad2 = ProfileSchema.sanitize({ v = 3, settings = { uiScale = \"1.2\" } })\n"
  "\t\tlocal bad3 = ProfileSchema.sanitize({ v = 3, settings = { uiScale = { 1 } } })\n"
  "\t\tlocal again = ProfileSchema.sanitize({ v = 3, settings = { uiScale = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 1.23 } }).settings.uiScale } })\n"
  "\t\tlocal ok = okClean and old.settings.uiScale == nil and low.settings.uiScale == 0.6 and high.settings.uiScale == 1.4 and bad.settings.uiScale == nil and bad2.settings.uiScale == nil and bad3.settings.uiScale == nil and again.settings.uiScale == 1.25\n"
  "\t\treturn ok, (\"old profile: %s (client default 1.0); 0.2 became %s; 7 became %s; NaN, text, table dropped; 1.23 saved and loaded as %s\"):format(tostring(old.settings.uiScale), tostring(low.settings.uiScale), tostring(high.settings.uiScale), tostring(again.settings.uiScale))\n"
  "\tend)\n\n\treturn out\nend\nreturn DataTest"),
])
print("done")
