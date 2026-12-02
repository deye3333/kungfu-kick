# Batch AC10: lane, club zones and The Wall in STYLE v1 (ids + templates). Prints NOT FOUND for any miss.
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


patch(r"src\shared\ZoneData.lua", [
    ("id", 'ZoneData.AssetId = "84188363229579"\n',
     '-- STYLE v1 (batch AC10): the same pieces, rebuilt by blender\\build_zones.py with a cartoon gate and the kk3_post pass (brighter colours,\n'
     '-- bevel, ink outline as an inverted hull -> single-sided MeshParts). Old look: asset 84188363229579 with the materials listed below.\n'
     'ZoneData.AssetId = "95865657919200"\nZoneData.OldAssetId = "84188363229579"\nZoneData.Style3 = true\n'),
    ("mat", "ZoneData.Material = {\n",
     "-- style v1: everything is SmoothPlastic, only the glowing paper keeps Neon (old table kept below as OldMaterial)\n"
     "ZoneData.Material = { paper = \"Neon\" }\nZoneData.OldMaterial = {\n"),
])
patch(r"src\shared\MapV2.lua", [
    ("bank", 'LaneBank = "133299119916359"', 'LaneBank = "78316176303944"'),
    ("note", "MapV2.OldAssetId = {\n", "MapV2.OldAssetId = {\n\tLaneBank = \"133299119916359\", -- before the style v1 colours (batch AC10)\n"),
])
patch(r"src\shared\MapKit.lua", [
    ("mods", "\tUpgradePad = { size = Vector3.new(6.523, 0.483, 6.523), centre = Vector3.new(0, 0.180, 0) },\n",
     "\tUpgradePad = { size = Vector3.new(6.523, 0.483, 6.523), centre = Vector3.new(0, 0.180, 0) },\n"
     "\t-- batch AC10 (pack Style3Lane, blender\\build_lane3.py): striped lane tile, stand, mark post\n"
     "\tGrassLane = { size = Vector3.new(300.000, 1.530, 40.000), centre = Vector3.new(0, -0.235, 0) },\n"
     "\tStand = { size = Vector3.new(40.410, 11.910, 14.060), centre = Vector3.new(0, 5.850, 6.325) },\n"
     "\tWallPillar = { size = Vector3.new(10.200, 35.650, 4.980), centre = Vector3.new(0, 17.685, 0) },\n"),
    ("lane", "MapKit.Style3Modules = {\n", "MapKit.Style3Lane = \"85498703090915\" -- also holds The Wall and its frame (shared\\WallData.lua)\nMapKit.Style3Modules = {\n"),
])
patch(r"src\shared\WallData.lua", [
    ("style", "return WallData\n",
     "-- STYLE v1 (batch AC10, added by hand): The Wall and its frame rebuilt with blender\\kk3_kit.py (blender\\build_lane3.py, pack MapKit.Style3Lane),\n"
     "-- modelled at their final in-game size; the sizes below are divided by the stretch client\\WallMesh applies (wall: depth x 3; frame: 1.2 x 1.6).\n"
     "WallData.Style3Items = {\n"
     "\tWall_Brick_Full = { size = Vector3.new(119.950, 64.316, 1.467), centre = Vector3.new(0, 31.983, 0), tris = 3608 },\n"
     "\tFrame_Boss = { size = Vector3.new(113.717, 49.672, 10.999), centre = Vector3.new(0, 24.726, 0), tris = 2296 },\n"
     "}\n"
     "for name, info in pairs(WallData.Style3Items) do\n\tWallData.Items[name] = info\nend\n\nreturn WallData\n"),
])
patch(r"tools\BuildPlace.lua", [
    ("zones", "\t\t\t\t\t(p :: any).DoubleSided = true\n\t\t\t\tend)\n\t\t\t\tp:SetAttribute(\"Group\", group)\n\t\t\t\tpieces[piece] = pieces[piece] or {}",
     "\t\t\t\t\t(p :: any).DoubleSided = not (ZoneData :: any).Style3 or group == \"sign\" or group == \"paper\" -- style v1: the inverted hull is the outline\n\t\t\t\tend)\n\t\t\t\tp:SetAttribute(\"Group\", group)\n\t\t\t\tpieces[piece] = pieces[piece] or {}"),
    ("map", "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3Asset) -- mini pitch, pads (style v1)\n",
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3Asset) -- mini pitch, pads (style v1)\n"
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3Lane) -- lane tile, stand, mark post (style v1)\n"),
    ("walls", "\tfolder:SetAttribute(\"AssetId\", \"92928208882738,109723753370857\")\n",
     "\tfolder:SetAttribute(\"AssetId\", \"92928208882738,109723753370857\")\n"
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3Lane) -- The Wall and its frame (style v1)\n"),
])
print("patched")
