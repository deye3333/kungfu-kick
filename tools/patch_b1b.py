import io

ROOT = "F:\\KungfuKick\\src\\"


def patch(rel, pairs):
    p = ROOT + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", rel)


# ---------------------------------------------------------------- shared/MapV2: build only the listed pieces (Brick mode keeps the lane pieces)
patch("shared\\MapV2.lua", [
    ("-- builds the whole Layout table into `parent`; returns the number of pieces placed\nfunction MapV2.build(parent: Instance): number\n",
     "-- builds the whole Layout table into `parent`; returns the number of pieces placed.\n-- only (batch B1b): when given, only the pieces named in it are built (Brick start area: the Cartoon pieces of the lane stay)\nfunction MapV2.build(parent: Instance, only: { [string]: boolean }?): number\n"),
    ("\t\tif (MapV2.Decor[name] and not Features.DecorHouses) or (name == \"BeltShrine\" and not Features.Rebirth) then\n",
     "\t\tif only and not only[name] then\n\t\t\tcontinue\n\t\tend\n\t\tif (MapV2.Decor[name] and not Features.DecorHouses) or (name == \"BeltShrine\" and not Features.Rebirth) then\n"),
])

# ---------------------------------------------------------------- server/MapBuilder
patch("server\\MapBuilder.lua", [
    ("local Features = require(KKE.Features)\n",
     "local Features = require(KKE.Features)\nlocal BrickStart = require(script.Parent.BrickStart)\n"),
    ("\tlocal v2 = MapBuilder.UseV2 and MapV2.ready()\n",
     "\tlocal v2 = MapBuilder.UseV2 and MapV2.ready()\n"
     "\t-- batch B1b: art style v2 \"Brick\": the static scenery of the start area comes from server/BrickStart; texts, the Coach, the price tags and\n"
     "\t-- every interaction spot stay where they are\n"
     "\tlocal brick = v2 and BrickStart.on()\n"),
    ("\t\tMapKit.place(\"GrassLane\", MapKit.at(0, d), map)\n",
     "\t\tif not brick then\n\t\t\tMapKit.place(\"GrassLane\", MapKit.at(0, d), map)\n"
     "\t\telseif d == 0 then -- Brick: only the first 20 studs of the lane need this tile; it lies a little lower under the brick ground behind the kick line\n"
     "\t\t\tMapKit.place(\"GrassLane\", MapKit.at(0, d, 0, -0.08), map)\n\t\tend\n"),
    ("\tMapKit.sign(hall, if v2 then CFrame.new(0, 9.4 * 0.55, -9.9 * 0.55)",
     "\tlocal _ = brick or MapKit.sign(hall, if v2 then CFrame.new(0, 9.4 * 0.55, -9.9 * 0.55)"),
    ("\tMapKit.place(\"UpgradePad\", pad, map)\n",
     "\tif not brick then -- Brick: the pad is the CoachPad piece of BrickStart.Layout\n\t\tMapKit.place(\"UpgradePad\", pad, map)\n\tend\n"),
    ("\tlocal shopSign = MapKit.sign(shop,", "\tif not brick then -- Brick: the text is part of the Shop template\n\tlocal shopSign = MapKit.sign(shop,"),
    ("\tshopSign.TextStrokeTransparency = 0\n", "\tshopSign.TextStrokeTransparency = 0\n\tend\n"),
    ("\t\tItemKit.place(\"Shop_Pedestal\", at, map).Name = \"Pedestal_\" .. key\n",
     "\t\tlocal stand = if brick then BrickStart.part(\"Pedestal\", BrickStart.at(86, -12 + (i - 1) * 8), map) else nil\n"
     "\t\tif not stand then\n\t\t\tstand = ItemKit.place(\"Shop_Pedestal\", at, map)\n\t\tend\n"
     "\t\t(stand :: Instance).Name = \"Pedestal_\" .. key\n"),
    ("\t\tMapV2.build(map)\n",
     "\t\tMapV2.build(map, if brick then BrickStart.KeepCartoon else nil)\n\t\tif brick then\n\t\t\tBrickStart.build(map)\n\t\tend\n"),
])

# ---------------------------------------------------------------- server/Plots
patch("server\\Plots.lua", [
    ("local Econ = require(KKE:WaitForChild(\"Econ\"))\n",
     "local Econ = require(KKE:WaitForChild(\"Econ\"))\nlocal BrickStart = require(script.Parent.BrickStart)\n"),
    ("\tplaceScaled(\"MiniPitchLabel\", origin, model, SCALE, MapData.Accent[(index - 1) % #MapData.Accent + 1])\n",
     "\tlocal accent = placeScaled(\"MiniPitchLabel\", origin, model, SCALE, MapData.Accent[(index - 1) % #MapData.Accent + 1])\n"
     "\t-- batch B1b (art style v2 \"Brick\"): the Brick pitch is the visual; the Cartoon module stays as the invisible PrimaryPart and collider\n"
     "\tlocal brickAt = if BrickStart.on() then BrickStart.pitchOrigin(index) else nil\n"
     "\tif brickAt and BrickStart.place(\"Pitch\", brickAt, model) then\n"
     "\t\tfor _, p in ipairs({ base, accent }) do\n\t\t\tp.Transparency = 1\n\t\t\tp.CastShadow = false\n\t\tend\n"
     "\telse\n\t\tbrickAt = nil\n\tend\n"),
    ("\t\tlocal pad = placeScaled(\"PlayerPad\", pitch * CFrame.new(pos.x * SCALE, 0.1, pos.z * SCALE), model, 0.85, PAD_LOCKED)\n",
     "\t\tlocal padAt = pitch * CFrame.new(pos.x * SCALE, 0.1, pos.z * SCALE)\n"
     "\t\tlocal pad: BasePart? = nil\n"
     "\t\tif brickAt then -- a 2 x 2 slot tile on the pitch slab, on whole studs (at most half a stud from the slot position)\n"
     "\t\t\tpad = BrickStart.part(\"SlotTile\", BrickStart.at(math.round(padAt.X), math.round(padAt.Z), 0, BrickStart.SlabTop), model)\n"
     "\t\t\tif pad then\n\t\t\t\tpad.Color = PAD_LOCKED\n\t\t\tend\n"
     "\t\tend\n"
     "\t\tif not pad then\n\t\t\tpad = placeScaled(\"PlayerPad\", padAt, model, 0.85, PAD_LOCKED)\n\t\tend\n"
     "\t\tassert(pad)\n"),
    ("\tlocal label = MapKit.sign(origin, CFrame.new(0.05, 7.0 * SCALE, 0) * CFrame.Angles(0, math.rad(90), 0), Vector2.new(10.6 * SCALE, 2.4 * SCALE), Enum.NormalId.Back, \"Empty pitch\", model, Color3.new(1, 1, 1))\n",
     "\tlocal label: TextLabel\n"
     "\tif brickAt then -- on the dark board above the gate (the board front is 19.8 studs in front of the pitch centre)\n"
     "\t\tlabel = MapKit.sign(CFrame.new(brickAt.Position + Vector3.new(0, 13.5, 19.73)), CFrame.identity, Vector2.new(9.6, 2.3), Enum.NormalId.Back, \"Empty pitch\", model, Color3.new(1, 1, 1))\n"
     "\t\tlabel.Font = Enum.Font.FredokaOne\n\t\tlabel.TextStrokeColor3 = Color3.new(0, 0, 0)\n\t\tlabel.TextStrokeTransparency = 0\n"
     "\telse\n"
     "\t\tlabel = MapKit.sign(origin, CFrame.new(0.05, 7.0 * SCALE, 0) * CFrame.Angles(0, math.rad(90), 0), Vector2.new(10.6 * SCALE, 2.4 * SCALE), Enum.NormalId.Back, \"Empty pitch\", model, Color3.new(1, 1, 1))\n"
     "\tend\n"),
])
