# Batch AC9 config + code patch. Prints NOT FOUND for any miss.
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


patch(r"src\shared\MapV2.lua", [
    ("town", "Town = \"133172937268742\"", "Town = \"138763819622455\""),
    ("note", "-- packs made with kk3_kit:", "-- (style v1.1, batch AC9: Town re-exported with outlines sized for the 0.55 placement and daytime windows; first version 133172937268742)\n-- packs made with kk3_kit:"),
])
patch(r"src\shared\MapKit.lua", [
    ("style", "-- SHADOWS: every map module casts a shadow",
     "-- STYLE v1 (batch AC9): these map v1 modules were rebuilt with blender\\kk3_kit.py (pack asset below, blender\\build_style3.py). Their templates in\n"
     "-- KKE.MapMeshes are replaced by the new single-sided meshes (tools\\BuildPlace.lua); size and centre below replace the generated MapData values.\n"
     "-- Old look: map v1 asset 110920776693841.\n"
     "MapKit.Style3Asset = \"85198268474395\"\n"
     "MapKit.Style3Modules = {\n"
     "\tMiniPitch = { size = Vector3.new(47.010, 10.228, 50.121), centre = Vector3.new(-23.200, 5.006, 0.000) },\n"
     "\tMiniPitchLabel = { size = Vector3.new(2.810, 7.360, 51.210), centre = Vector3.new(-1.000, 6.175, 0.000) },\n"
     "\tPlayerPad = { size = Vector3.new(2.634, 0.181, 2.634), centre = Vector3.new(0, 0.058, 0) },\n"
     "\tUpgradePad = { size = Vector3.new(6.523, 0.483, 6.523), centre = Vector3.new(0, 0.180, 0) },\n"
     "}\n"
     "for name, info in pairs(MapKit.Style3Modules) do\n"
     "\tlocal old = MapData.Modules[name]\n"
     "\tMapData.Modules[name] = { size = info.size, centre = info.centre, tris = if old then old.tris else 0 }\n"
     "end\n"
     "-- SHADOWS: every map module casts a shadow"),
])
patch(r"src\shared\TrainingTiers.lua", [
    ("balls", "\tTrainBall1 = \"87622162986709\", TrainBall2 = \"108777600513204\", TrainBall3 = \"119522565266289\",\n",
     "\t-- batch AC9 (style v1): the tier 1-3 balls come from ONE pack made with kk3_kit (old singles: 87622162986709, 108777600513204, 119522565266289)\n"
     "\tStyle3Balls = \"125967429587690\",\n"),
    ("single", "TrainingTiers.SingleSided = { TrainWall1 = true, TrainWall2 = true, TrainWall3 = true }",
     "TrainingTiers.SingleSided = { TrainWall1 = true, TrainWall2 = true, TrainWall3 = true, TrainBall1 = true, TrainBall2 = true, TrainBall3 = true }"),
])
patch(r"tools\BuildPlace.lua", [
    ("bloom", "bloom.Intensity, bloom.Size, bloom.Threshold = 0.6, 28, 1.25", "bloom.Intensity, bloom.Size, bloom.Threshold = 0.45, 24, 1.5 -- style v1.1"),
])

# ---------------------------------------------------------------- client: x2 button gets the hand icon
patch(r"src\client\Stations.lua", [
    ("hand", "\ttapHolder.Visible = false\n\ttapLabel.Text = \"x2\\nTAP\"\n",
     "\ttapHolder.Visible = false\n"
     "\ttapLabel.Text = \"x2\"\n"
     "\ttapLabel.Size = UDim2.fromScale(1, 0.42)\n"
     "\ttapLabel.Position = UDim2.fromScale(0, 0.56)\n"
     "\tlocal tapIcon = IconData.new(tapFace, \"hand\", 62) -- pointing hand (icon sheet Q)\n"
     "\ttapIcon.AnchorPoint = Vector2.new(0.5, 0)\n"
     "\ttapIcon.Position = UDim2.fromScale(0.5, 0.08)\n"
     "\ttapIcon.ZIndex = 3\n"),
    ("req", "local NeonRings = require(script.Parent.NeonRings)\n", "local NeonRings = require(script.Parent.NeonRings)\nlocal IconData = require(script.Parent.IconData)\n"),
])
print("patched")
