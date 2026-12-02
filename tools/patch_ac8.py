# Batch AC8: STYLE v1 "Stylized & Cartoon": new asset ids, cartoon clouds, lighting numbers. Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def load(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as fh:
        return fh.read()


def save(rel, text):
    with io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def patch(rel, pairs):
    text = load(rel)
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    save(rel, text)


def cut(rel, tag, start, end, new):
    text = load(rel)
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    save(rel, text[:a] + new + text[b:])


cut(r"src\shared\MapV2.lua", "ids", "MapV2.AssetId = {", "-- batch AC3: ONE asset holding several pieces",
    "-- STYLE v1 \"Stylized & Cartoon\" (batch AC8): every start area piece was rebuilt with blender\\kk3_kit.py (rounded shapes, ink outline as an\n"
    "-- inverted hull inside the mesh, vertex colour gradient, SmoothPlastic) and now comes from the packs below. Same names, footprints and origins\n"
    "-- as the map v2 pieces they replace, so Layout, Collide and every interaction area are unchanged.\n"
    "MapV2.AssetId = {\n"
    "\tKickZone = \"96964716177835\", -- tiled strip across the start of the lane, style v1 colours (blender\\build_kick_zone.py)\n"
    "}\n"
    "-- map v2 assets replaced in batch AC8 (kept for reference / rollback; not loaded)\n"
    "MapV2.OldAssetId = {\n"
    "\tDojo = \"103258617432824\", VillageGate = \"123082261440650\", FlagPillar = \"80253055187319\", LampPost = \"102466088203628\",\n"
    "\tStoneLantern = \"88323318959063\", BigDrum = \"127003146011846\", TrainingDummy = \"116046546222044\", WeaponRack = \"140576742391005\",\n"
    "\tPineTree = \"137529519994054\", BlossomTree = \"83271804397088\", RoundTree = \"136937167153141\", BambooClump = \"138997492650947\",\n"
    "\tRock = \"73516980219914\", Shop = \"96686971806329\", BeltShrine = \"91224994282363\", KickZone = \"119676925458498\",\n"
    "\tHouse0 = \"76209386533688\", House1 = \"98702591011145\", House2 = \"77782533316862\", StartArea = \"104200948403007\",\n"
    "}\n\n")
patch(r"src\shared\MapV2.lua", [
    ("packs", "MapV2.Packs = { StartArea = \"104200948403007\", LaneBank = \"133299119916359\", Neon = \"78956953675009\" }",
     "-- batch AC8: Town = buildings, props, trees and clouds; StartKit = sell kiosk and pitch sign (both style v1, blender\\build_style3.py);\n"
     "-- StartArea = the paving only (sand path colours)\n"
     "MapV2.Packs = { StartArea = \"125769513915643\", LaneBank = \"133299119916359\", Neon = \"78956953675009\", Town = \"133172937268742\", StartKit = \"132520742419806\" }\n"
     "-- packs made with kk3_kit: their meshes carry the ink outline as an inverted hull, so they must be single-sided\n"
     "MapV2.Style3 = { Town = true, StartKit = true }\n"
     "-- pieces that never cast a shadow\n"
     "MapV2.NoShadow = { StartPlaza = true, CloudA = true, CloudB = true, CloudC = true }\n"
     "local _packsNote = nil"),
    ("clouds", "\t-- paving (one thin mesh in lane coordinates)",
     "\t-- cartoon clouds (round white blobs, no outline, no shadow) far around the start area, 150-250 studs up\n"
     "\t{ \"CloudA\", -260, -180, 20, 1.6, 190 }, { \"CloudC\", 280, -140, -30, 1.4, 220 }, { \"CloudB\", -40, -330, 10, 1.8, 170 },\n"
     "\t{ \"CloudB\", -330, 60, 60, 1.5, 240 }, { \"CloudA\", 340, 120, -70, 1.7, 200 }, { \"CloudC\", -200, 300, 40, 1.5, 230 },\n"
     "\t{ \"CloudB\", 180, 340, -20, 1.9, 180 }, { \"CloudA\", 20, 480, 0, 2.2, 250 }, { \"CloudC\", -420, -260, 80, 1.6, 210 }, { \"CloudB\", 430, -300, -50, 1.7, 160 },\n"
     "\t-- paving (one thin mesh in lane coordinates)"),
])
patch(r"src\shared\TrainingTiers.lua", [
    ("ids", "\tTrainWall1 = \"101269436839786\", TrainWall2 = \"103375558216805\", TrainWall3 = \"94877726903557\",\n",
     "\t-- batch AC8 (style v1): the tier 1-3 walls come from ONE pack made with kk3_kit (old singles: 101269436839786, 103375558216805, 94877726903557)\n"
     "\tStyle3Walls = \"134743354556381\",\n"),
    ("single", "-- balls are always SmoothPlastic whatever their mesh group",
     "-- pieces made with kk3_kit carry their ink outline as an inverted hull: their MeshParts must be single-sided\n"
     "TrainingTiers.SingleSided = { TrainWall1 = true, TrainWall2 = true, TrainWall3 = true }\n"
     "-- balls are always SmoothPlastic whatever their mesh group"),
])

# ---------------------------------------------------------------- BuildPlace: lighting numbers of style v1, single-sided style 3 pieces
cut(r"tools\BuildPlace.lua", "light", "\tL.ClockTime = 9.5\n", "\tlocal function effect(class: string, name: string): any",
    "\t-- STYLE v1 \"Stylized & Cartoon\" (batch AC8): bright, soft, saturated\n"
    "\tL.ClockTime = 14\n"
    "\tL.GeographicLatitude = -8\n"
    "\tL.Brightness = 3\n"
    "\tL.Ambient = Color3.fromRGB(110, 105, 125)\n"
    "\tL.OutdoorAmbient = Color3.fromRGB(150, 150, 170)\n"
    "\tL.ColorShift_Top = Color3.fromRGB(255, 244, 224)\n"
    "\tL.EnvironmentDiffuseScale = 0.5\n"
    "\tL.EnvironmentSpecularScale = 0.25\n"
    "\tL.ShadowSoftness = 0.35\n"
    "\tL.ExposureCompensation = 0\n"
    "\tlocal atm = L:FindFirstChildOfClass(\"Atmosphere\") or Instance.new(\"Atmosphere\")\n"
    "\tatm.Density, atm.Offset, atm.Haze, atm.Glare = 0.26, 0.1, 1, 0\n"
    "\tatm.Color = Color3.fromRGB(199, 225, 255)\n"
    "\tatm.Decay = Color3.fromRGB(106, 150, 200)\n"
    "\tatm.Parent = L\n")
patch(r"tools\BuildPlace.lua", [
    ("bloom", "bloom.Intensity, bloom.Size, bloom.Threshold = 0.3, 20, 1.4", "bloom.Intensity, bloom.Size, bloom.Threshold = 0.6, 28, 1.25"),
    ("grade", "grade.Brightness, grade.Contrast, grade.Saturation = 0.01, 0.08, 0.12\n\tgrade.TintColor = Color3.fromRGB(255, 250, 242)",
     "grade.Brightness, grade.Contrast, grade.Saturation = 0, 0.08, 0.18\n\tgrade.TintColor = Color3.fromRGB(255, 250, 240)"),
    ("clouds", "\tlocal clouds = workspace.Terrain:FindFirstChildOfClass(\"Clouds\") or Instance.new(\"Clouds\")\n\tclouds.Cover, clouds.Density = 0.5, 0.55\n\tclouds.Parent = workspace.Terrain\n",
     "\tlocal clouds = workspace.Terrain:FindFirstChildOfClass(\"Clouds\") -- style v1: no dynamic clouds; cartoon cloud meshes are MapV2 pieces\n\tif clouds then\n\t\tclouds:Destroy()\n\tend\n"),
    ("packloop", "\tfor _, id in pairs(MapV2.Packs) do\n\t\tlocal pack = load(tonumber(id) :: number)\n",
     "\tfor packName, id in pairs(MapV2.Packs) do\n\t\tlocal pack = load(tonumber(id) :: number)\n\t\tlocal style3 = MapV2.Style3[packName] == true\n"),
    ("packshadow", "\t\t\t\t\tc.CastShadow = piece ~= \"StartPlaza\"\n\t\t\t\t\tc.Material = (Enum.Material :: any)[MapV2.Material[group] or \"SmoothPlastic\"]\n",
     "\t\t\t\t\tc.CastShadow = not MapV2.NoShadow[piece] and group ~= \"paper\"\n"
     "\t\t\t\t\tc.Material = if style3 and group ~= \"paper\" then Enum.Material.SmoothPlastic else (Enum.Material :: any)[MapV2.Material[group] or \"SmoothPlastic\"]\n"
     "\t\t\t\t\tpcall(function()\n\t\t\t\t\t\t(c :: any).DoubleSided = not style3 -- kk3 pieces: single-sided, the inverted hull is the outline\n\t\t\t\t\tend)\n"),
    ("trainsingle", "\t\t\t\t\tpcall(function()\n\t\t\t\t\t\t(p :: any).DoubleSided = true\n\t\t\t\t\tend)\n\t\t\t\t\tp:SetAttribute(\"Group\", group)\n\t\t\t\t\tp:SetAttribute(\"AssetId\", id)\n",
     "\t\t\t\t\tpcall(function()\n\t\t\t\t\t\t(p :: any).DoubleSided = not TrainingTiers.SingleSided[piece]\n\t\t\t\t\tend)\n\t\t\t\t\tp:SetAttribute(\"Group\", group)\n\t\t\t\t\tp:SetAttribute(\"AssetId\", id)\n"),
])
print("patched")
