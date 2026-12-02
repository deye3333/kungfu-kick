# Batch AC13: style v1 items / people packs, x2 button, guide arrows. Prints NOT FOUND for any miss.
import io, os, re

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


items = []
for line in io.open(os.path.join(ROOT, r"blender\items3_out.txt"), encoding="utf-8-sig"):
    m = re.match(r"ITEM3\s+(.*)$", line.strip())
    if m:
        items.append("\t" + m.group(1).replace("-0.000", "0").replace("\"", "\""))
patch(r"src\shared\ItemData.lua", [
    ("items", "for name, info in pairs(ItemData.Style3Items) do\n",
     "-- batch AC13 (pack Style3Asset2, blender\\build_items3.py): boots, balls, shop pedestal / shelf / tag and the guide arrows passed through\n"
     "-- kk3_post (vivid colours, ink outline; arrows gold and bevelled). The Chi (Aura_*) meshes keep their old look.\n"
     "ItemData.Style3Asset2 = \"89694921111166\"\n"
     "for name, info in pairs({\n" + "\n".join(items) + "\n}) do\n\tItemData.Style3Items[name] = info\nend\n"
     "for name, info in pairs(ItemData.Style3Items) do\n"),
])
patch(r"src\shared\MapKit.lua", [
    ("mods", "\tWallPillar = { size = Vector3.new(10.200, 35.650, 4.980), centre = Vector3.new(0, 17.685, 0) },\n",
     "\tWallPillar = { size = Vector3.new(10.200, 35.650, 4.980), centre = Vector3.new(0, 17.685, 0) },\n"
     "\t-- batch AC13 (pack Style3People, blender\\build_people3.py): footballers on the pitches, spectator rows, hills\n"
     "\tPlayerTorso = { size = Vector3.new(2.079, 2.039, 1.099), centre = Vector3.new(0, 0, 0) },\n"
     "\tPlayerHead = { size = Vector3.new(1.299, 1.279, 1.374), centre = Vector3.new(0, 0.020, -0.008) },\n"
     "\tPlayerArmLeft = { size = Vector3.new(0.919, 1.859, 0.919), centre = Vector3.new(0, 0.090, 0) },\n"
     "\tPlayerArmRight = { size = Vector3.new(0.919, 1.859, 0.919), centre = Vector3.new(0, 0.090, 0) },\n"
     "\tPlayerLegLeft = { size = Vector3.new(0.979, 2.059, 1.299), centre = Vector3.new(0, 0, -0.010) },\n"
     "\tPlayerLegRight = { size = Vector3.new(0.979, 2.059, 1.299), centre = Vector3.new(0, 0, -0.010) },\n"
     "\tPitchBall = { size = Vector3.new(1.934, 2.170, 1.930), centre = Vector3.new(0, 0, 0) },\n"
     "\tSpectator_A = { size = Vector3.new(34.351, 3.120, 0.851), centre = Vector3.new(0, 1.560, 0) },\n"
     "\tSpectator_B = { size = Vector3.new(34.817, 3.141, 0.851), centre = Vector3.new(0, 1.571, 0) },\n"
     "\tSpectator_C = { size = Vector3.new(34.817, 3.141, 1.145), centre = Vector3.new(0, 1.571, -0.147) },\n"
     "\tMountainBackdrop = { size = Vector3.new(275.759, 58.800, 118.000), centre = Vector3.new(-10.924, 29.400, 13.000) },\n"),
    ("pack", "MapKit.Style3Modules = {\n", "MapKit.Style3People = \"76974448886735\"\nMapKit.Style3Modules = {\n"),
])
patch(r"tools\BuildPlace.lua", [
    ("map", "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3Lane) -- lane tile, stand, mark post (style v1)\n",
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3Lane) -- lane tile, stand, mark post (style v1)\n"
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"MapKit\")) :: any).Style3People) -- footballers, spectators, hills (style v1)\n"),
    ("items", "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"ItemData\")) :: any).Style3Asset) -- the Coach (style v1)\n",
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"ItemData\")) :: any).Style3Asset) -- the Coach (style v1)\n"
     "\tstyle3Replace(folder, (require(KKE:WaitForChild(\"ItemData\")) :: any).Style3Asset2) -- boots, balls, shop props, guide arrows (style v1)\n"),
])
patch(r"src\client\Stations.lua", [
    ("color", 'local TAP_COLOR = Color3.fromHex("B45CFF")', 'local TAP_COLOR = Color3.fromHex("9B4DFF")'),
    ("layout", "\ttapLabel.Size = UDim2.fromScale(1, 0.42)\n\ttapLabel.Position = UDim2.fromScale(0, 0.56)\n\tlocal tapIcon = IconData.new(tapFace, \"hand\", 62) -- pointing hand (icon sheet Q)\n\ttapIcon.AnchorPoint = Vector2.new(0.5, 0)\n\ttapIcon.Position = UDim2.fromScale(0.5, 0.08)\n\ttapIcon.ZIndex = 3\n",
     "\t-- batch AC13 (reference sheet): round purple button, white pointing hand, yellow \"x2\" with an ink outline in the lower right corner\n"
     "\ttapLabel.FontFace = Font.fromEnum(Enum.Font.LuckiestGuy)\n"
     "\ttapLabel.TextSize = 40\n"
     "\ttapLabel.TextColor3 = Color3.fromHex(\"FFE14D\")\n"
     "\ttapLabel.TextXAlignment = Enum.TextXAlignment.Right\n"
     "\ttapLabel.Size = UDim2.fromScale(0.5, 0.36)\n"
     "\ttapLabel.Position = UDim2.fromScale(0.46, 0.6)\n"
     "\ttapLabel.ZIndex = 4\n"
     "\tif not tapLabel:FindFirstChildOfClass(\"UIStroke\") then\n\t\tUIStyle.stroke(tapLabel, 3)\n\tend\n"
     "\tlocal tapIcon = IconData.new(tapFace, \"hand\", 86) -- shown at once: the hand of icon sheet Q\n"
     "\ttapIcon.AnchorPoint = Vector2.new(0.5, 0.5)\n"
     "\ttapIcon.Position = UDim2.fromScale(0.44, 0.44)\n"
     "\ttapIcon.ZIndex = 3\n"
     "\ttask.spawn(function() -- the new white hand (blender\\build_hand3.py) replaces it once its image has really loaded\n"
     "\t\tlocal HAND = \"rbxassetid://89861523207907\"\n"
     "\t\tpcall(function()\n"
     "\t\t\tgame:GetService(\"ContentProvider\"):PreloadAsync({ HAND }, function(_, status)\n"
     "\t\t\t\tif status == Enum.AssetFetchStatus.Success then\n"
     "\t\t\t\t\ttapIcon.Image = HAND\n"
     "\t\t\t\t\ttapIcon.ImageRectOffset, tapIcon.ImageRectSize = Vector2.zero, Vector2.zero\n"
     "\t\t\t\t\ttapIcon:SetAttribute(\"NewHand\", true)\n"
     "\t\t\t\tend\n"
     "\t\t\tend)\n"
     "\t\tend)\n"
     "\tend)\n"),
])
patch(r"src\client\GameUI.lua", [
    ("bob", "MapKit.GroundY + 7 + math.sin(now * 3) * 0.6, at.Z) * CFrame.Angles(0, now * 1.5, 0), 1.5)",
     "MapKit.GroundY + 7 + math.sin(now * 1.6) * 0.55, at.Z) * CFrame.Angles(0, now * 0.9, 0), 1.5) -- batch AC13: slow bob"),
    ("mat1", "\tarrow.Material = Enum.Material.Neon\n", "\tarrow.Material = Enum.Material.SmoothPlastic -- style v1: gold rounded arrow with an ink outline (was Neon)\n"),
    ("mat2", "\t\tc.Material = Enum.Material.Neon\n", "\t\tc.Material = Enum.Material.SmoothPlastic\n"),
])
print("patched", len(items), "items")
