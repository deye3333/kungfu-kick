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
    patch(SRC + "client\\ZoneScenery.lua", [
        ("\t\t\tlocal label = MapKit.sign(m:GetPivot(), CFrame.new(0, 25, -3.62), Vector2.new(38, 5), Enum.NormalId.Front, string.upper(Econ.Clubs[zone].name), m, Color3.new(1, 1, 1))\n"
         "\t\t\tlabel.Font = Enum.Font.FredokaOne\n"
         "\t\t\tlocal gui = label.Parent\n"
         "\t\t\tif gui and gui:IsA(\"SurfaceGui\") then\n\t\t\t\tgui.MaxDistance = 3000\n\t\t\tend\n",
         "\t\t\t-- batch B2c: the name fills about 80% of the board width. TextScaled stops at 100 px, so the canvas is 16 px per stud (not 40):\n"
         "\t\t\t-- one line is 5.4 studs high; a name too long for one line wraps to two.\n"
         "\t\t\tlocal label = MapKit.sign(m:GetPivot(), CFrame.new(0, 25, -3.62), Vector2.new(39, 5.8), Enum.NormalId.Front, string.upper(Econ.Clubs[zone].name), m, Color3.new(1, 1, 1))\n"
         "\t\t\tlabel.Font = Enum.Font.FredokaOne\n"
         "\t\t\tlabel.TextWrapped = true\n"
         "\t\t\tlocal pad = label:FindFirstChildOfClass(\"UIPadding\")\n"
         "\t\t\tif pad then\n\t\t\t\tpad.PaddingTop, pad.PaddingBottom = UDim.new(0.03, 0), UDim.new(0.03, 0)\n\t\t\t\tpad.PaddingLeft, pad.PaddingRight = UDim.new(0.02, 0), UDim.new(0.02, 0)\n\t\t\tend\n"
         "\t\t\tlocal gui = label.Parent\n"
         "\t\t\tif gui and gui:IsA(\"SurfaceGui\") then\n\t\t\t\tgui.CanvasSize = Vector2.new(39 * 16, 5.8 * 16)\n\t\t\t\tgui.MaxDistance = 3000\n\t\t\tend\n"),
    ]),
    patch(SRC + "client\\Lane.lua", [
        ("\t\t\tMapKit.sign(at, CFrame.new(0, 23, -2.82), Vector2.new(7.6, 5.6), Enum.NormalId.Front, label(n) .. \"\\n\" .. club.name, model, Color3.new(1, 1, 1))\n",
         "\t\t\t-- batch B2c: big mark number on the upper part of the board, the distance below it (the club name is on the zone gate)\n"
         "\t\t\tlocal num = MapKit.sign(at, CFrame.new(0, 24.05, -2.82), Vector2.new(7.6, 3.5), Enum.NormalId.Front, tostring(n), model, Color3.new(1, 1, 1))\n"
         "\t\t\tlocal dist = MapKit.sign(at, CFrame.new(0, 21.25, -2.82), Vector2.new(7.6, 2.1), Enum.NormalId.Front, VirtualDistance.fmt(KickSim.wallZ(n)), model, Color3.new(1, 1, 1))\n"
         "\t\t\tfor _, l in ipairs({ num, dist }) do\n"
         "\t\t\t\tl.Font = Enum.Font.FredokaOne\n"
         "\t\t\t\tlocal pad = l:FindFirstChildOfClass(\"UIPadding\")\n"
         "\t\t\t\tif pad then\n\t\t\t\t\tpad.PaddingTop, pad.PaddingBottom = UDim.new(0, 0), UDim.new(0.04, 0)\n\t\t\t\tend\n"
         "\t\t\t\tlocal gui = l.Parent\n"
         "\t\t\t\tif gui and gui:IsA(\"SurfaceGui\") then\n\t\t\t\t\tgui.CanvasSize = gui.CanvasSize * 0.6 -- 24 px per stud: the number may be 100 px = 4 studs high\n\t\t\t\tend\n"
         "\t\t\tend\n"),
    ]),
    patch(SRC + "server\\BrickStart.lua", [
        ("function BrickStart.place(name: string, origin: CFrame, parent: Instance): Model?\n\tlocal f = BrickStart.templates()\n\tlocal tpl = f and f:FindFirstChild(\"KKB_\" .. name)\n",
         "-- batch B2c: pieces drawn with a newer piece when that one exists in ReplicatedStorage.KK_MapV2 (the lane kit): the clouds over the start\n"
         "-- area use the plain white stud cloud of the lane (checker is for the ground only)\n"
         "BrickStart.Swap = { Cloud30 = \"CloudB30\" } :: { [string]: string }\n\n"
         "function BrickStart.place(name: string, origin: CFrame, parent: Instance): Model?\n\tlocal f = BrickStart.templates()\n\tlocal tpl = f and f:FindFirstChild(\"KKB_\" .. name)\n"
         "\tlocal kit = ReplicatedStorage:FindFirstChild(\"KK_MapV2\")\n"
         "\tlocal newer = if BrickStart.Swap[name] and kit then kit:FindFirstChild(\"KKB_\" .. BrickStart.Swap[name]) else nil\n"
         "\tif newer then\n\t\ttpl = newer\n\tend\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
