# Batch AC12: UIStyle reads client\UITheme.lua ("Cartoon" / "Classic"). Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def patch(rel, pairs):
    p = os.path.join(ROOT, rel)
    with io.open(p, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new, 1)
    with io.open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


patch(r"src\client\UIStyle.lua", [
    ("req", "local Assets = require(script.Parent.Assets)\n",
     "local Assets = require(script.Parent.Assets)\nlocal UITheme = require(script.Parent.UITheme)\n\nlocal T = UITheme.get() -- batch AC12: \"Cartoon\" (style v1) or \"Classic\" (the UI before AC12); see client\\UITheme.lua\n"),
    ("face", "UIStyle.FACE = Font.new(\"rbxasset://fonts/families/Nunito.json\", Enum.FontWeight.Heavy)\n",
     "UIStyle.FACE = T.face\nUIStyle.TITLE = T.title -- titles, numbers and button labels\nUIStyle.Theme = UITheme.Name\n"),
    ("colors", "-- old names still used in a few places\n",
     "UIStyle.C.kick = UIStyle.C.red -- the KICK button\nUIStyle.C.barBack, UIStyle.C.barFill, UIStyle.C.barFill2 = UIStyle.C.ink, UIStyle.C.blue, UIStyle.C.blue -- progress bars: track, fill (top / bottom)\n"
     "for key, hex in pairs(T.colors) do -- theme colours replace the defaults above\n\tUIStyle.C[key] = Color3.fromHex(hex)\nend\n"
     "-- old names still used in a few places\n"),
    ("text", "\tl.FontFace = UIStyle.FACE\n\tl.TextSize = size\n\tl.TextColor3 = color or UIStyle.C.white\n\tl.Text = text\n\tl.Parent = parent\n\tUIStyle.stroke(l, if size >= 80 then 10 elseif size >= 30 then 6 elseif size >= 18 then 4 else 2.5)\n",
     "\tl.FontFace = if size >= T.titleFrom then UIStyle.TITLE else UIStyle.FACE\n\tl.TextSize = size\n\tl.TextColor3 = color or UIStyle.C.white\n\tl.Text = text\n\tl.Parent = parent\n\tUIStyle.stroke(l, T.textStroke(size))\n"),
    ("box1", "\tlocal radius, depth = p.radius or 18, p.shadow or 0\n",
     "\tlocal radius, depth = p.radius or 18, p.shadow or 0\n"
     "\tlocal strokeW = p.stroke or 5\n"
     "\tif T.radius then\n\t\tradius = T.radius(radius)\n\tend\n"
     "\tif T.shadow then\n\t\tdepth = T.shadow(depth)\n\tend\n"
     "\tif T.boxStroke and strokeW >= T.boxStroke then\n\t\tstrokeW = T.boxStroke\n\tend\n"),
    ("box2", "\t\tlocal ss = UIStyle.stroke(shadow, p.stroke or 5)\n", "\t\tlocal ss = UIStyle.stroke(shadow, strokeW)\n"),
    ("box3", "\tlocal fs = UIStyle.stroke(face, p.stroke or 5)\n\tfs.ApplyStrokeMode = Enum.ApplyStrokeMode.Border\n\treturn holder, face\n",
     "\tlocal fs = UIStyle.stroke(face, strokeW)\n\tfs.ApplyStrokeMode = Enum.ApplyStrokeMode.Border\n"
     "\tif T.gloss and (class == \"TextButton\" or (p.color ~= nil and p.color ~= UIStyle.C.panel and p.color ~= UIStyle.C.panel2 and p.color ~= UIStyle.C.ink)) then\n"
     "\t\t-- cartoon gloss: the face colour runs a little darker towards the bottom, with a soft light strip under the top edge.\n"
     "\t\t-- The gradient MULTIPLIES BackgroundColor3, so code that recolours the face later (blink, disabled) keeps working.\n"
     "\t\tlocal g = Instance.new(\"UIGradient\")\n"
     "\t\tg.Name = \"Gloss\"\n"
     "\t\tg.Rotation = 90\n"
     "\t\tg.Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, Color3.new(1, 1, 1)), ColorSequenceKeypoint.new(0.55, Color3.new(1, 1, 1)), ColorSequenceKeypoint.new(1, Color3.fromRGB(206, 196, 214)) })\n"
     "\t\tg.Parent = face\n"
     "\t\tlocal shine = Instance.new(\"Frame\")\n"
     "\t\tshine.Name = \"Shine\"\n"
     "\t\tshine.BackgroundColor3 = Color3.new(1, 1, 1)\n"
     "\t\tshine.BackgroundTransparency = 0.7\n"
     "\t\tshine.BorderSizePixel = 0\n"
     "\t\tshine.Position = UDim2.new(0, 7, 0, 5)\n"
     "\t\tshine.Size = UDim2.new(1, -14, 0.3, 0)\n"
     "\t\tshine.ZIndex = face.ZIndex\n"
     "\t\tshine.Parent = face\n"
     "\t\tUIStyle.corner(shine, math.max(radius - 6, 4))\n"
     "\tend\n"
     "\treturn holder, face\n"),
    ("btn", "\tl.FontFace = UIStyle.FACE\n\tl.TextSize = textSize\n\tl.TextColor3 = UIStyle.C.ink\n\tl.Text = text\n\tl.Parent = b\n",
     "\tl.FontFace = UIStyle.TITLE\n\tl.TextSize = textSize\n\tl.TextColor3 = T.buttonText or UIStyle.C.ink\n\tl.Text = text\n\tl.Parent = b\n"
     "\tif T.buttonText then\n\t\tUIStyle.stroke(l, T.textStroke(textSize)) -- cartoon: white label with a thin ink outline\n\tend\n"),
    ("doc", "-- Heavy Nunito text (full Vietnamese diacritics support) in white with a thick ink outline; dark panels and buttons, 5-6px ink outline, rounded corners,\n",
     "-- THEMES (batch AC12): colours, fonts, outline, corner and shadow sizes come from client\\UITheme.lua (\"Cartoon\" = style v1, \"Classic\" = the look below).\n"
     "-- Heavy Nunito text (full Vietnamese diacritics support) in white with a thick ink outline; dark panels and buttons, 5-6px ink outline, rounded corners,\n"),
])
patch(r"src\client\PowerBar.lua", [
    ("kick", "pos = UDim2.new(1, -30, 1, -34), anchor = Vector2.new(1, 1), color = C.red, radius = 66", "pos = UDim2.new(1, -30, 1, -34), anchor = Vector2.new(1, 1), color = C.kick, radius = 66"),
    ("fill", "\tprogressFill.BackgroundColor3 = C.green\n",
     "\tprogressFill.BackgroundColor3 = if UIStyle.Theme == \"Cartoon\" then Color3.new(1, 1, 1) else C.green\n"
     "\tif UIStyle.Theme == \"Cartoon\" then -- style v1 progress fill: #7FF6FF to #22C8E8\n"
     "\t\tlocal g = Instance.new(\"UIGradient\")\n\t\tg.Rotation = 90\n\t\tg.Color = ColorSequence.new(C.barFill, C.barFill2)\n\t\tg.Parent = progressFill\n\tend\n"),
])
patch(r"src\client\Stations.lua", [
    ("xp", "\txpFill.BackgroundColor3 = TRAIN_COLOR\n",
     "\txpFill.BackgroundColor3 = if UIStyle.Theme == \"Cartoon\" then Color3.new(1, 1, 1) else TRAIN_COLOR\n"
     "\tif UIStyle.Theme == \"Cartoon\" then -- style v1 progress fill: #7FF6FF to #22C8E8\n"
     "\t\tlocal g = Instance.new(\"UIGradient\")\n\t\tg.Rotation = 90\n\t\tg.Color = ColorSequence.new(C.barFill, C.barFill2)\n\t\tg.Parent = xpFill\n\tend\n"),
])
print("patched")
