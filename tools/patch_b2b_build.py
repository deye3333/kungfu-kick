import io

p = "F:\\KungfuKick\\tools\\BuildBrick.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
for a, b in [
    ("local ASSET = 136762977611549 -- KKB_B1.fbx\n",
     "local ASSET = 134481137477606 -- KKB_B1.fbx rev b (batch B2: brighter red, target bullseye on the walls of tiers 5, 8, 9); rev a 136762977611549\n"
     "local ASSET2 = 70814343380775 -- KKB_B2.fbx (blender\\brick\\build_b2.py -- export): the pieces of the kick lane + a Pedestal as origin reference\n"),
    ("local CLIENT = { UpgradePad = \"KK_MapV2\", SellStall = \"KK_MapV2\" } -- TrainWall<n> -> KK_Training\n",
     "local CLIENT = { UpgradePad = \"KK_MapV2\", SellStall = \"KK_MapV2\", -- TrainWall<n> -> KK_Training\n"
     "\t-- batch B2: the lane is drawn by the client (client\\Stands.lua, ZoneScenery.lua, Lane.lua)\n"
     "\tLaneFloor2000 = \"KK_MapV2\", LaneBank2000 = \"KK_MapV2\", BankEdge40 = \"KK_MapV2\", Stand40 = \"KK_MapV2\", Crowd_A = \"KK_MapV2\", Crowd_B = \"KK_MapV2\",\n"
     "\tCrowd_C = \"KK_MapV2\", ZoneGate = \"KK_MapV2\", MarkPillar = \"KK_MapV2\", ZoneFlag = \"KK_MapV2\", CloudB16 = \"KK_MapV2\", CloudB30 = \"KK_MapV2\" }\n"
     "local ALSO_CLIENT = { Lantern6 = true } -- server piece that the client lane uses too: a copy goes to ReplicatedStorage.KK_MapV2\n"),
    ("local NO_SHADOW = { Cloud30 = true, SlotTile = true, KickPad = true, UpgradePad = true, CoachPad = true }\n",
     "local NO_SHADOW = { Cloud30 = true, SlotTile = true, KickPad = true, UpgradePad = true, CoachPad = true, LaneFloor2000 = true, LaneApron = true,\n"
     "\tCloudB16 = true, CloudB30 = true, Crowd_A = true, Crowd_B = true, Crowd_C = true, BankEdge40 = true, ZoneFlag = true }\n"),
    ("\tassert((pad.Size - Vector3.new(34, 0.25, 6)).Magnitude < 0.05, \"axes: kick pad size \" .. tostring(pad.Size))\n",
     "\tassert((pad.Size - Vector3.new(34, 0.25, 6)).Magnitude < 0.05, \"axes: kick pad size \" .. tostring(pad.Size))\n"
     "\t-- second pack (lane pieces): its own origin from its own Pedestal\n"
     "\tlocal pack2 = game:GetObjects(\"rbxassetid://\" .. ASSET2)[1]\n"
     "\tlocal second: { [MeshPart]: boolean } = {}\n"
     "\tlocal ped2: MeshPart? = nil\n"
     "\tfor _, d in ipairs(pack2:GetDescendants()) do\n"
     "\t\tif d:IsA(\"MeshPart\") and d.Name:match(\"^KKB_\") then\n"
     "\t\t\tif d.Name == \"KKB_Pedestal__stud\" then\n\t\t\t\tped2 = d\n\t\t\telse\n\t\t\t\ttable.insert(parts, d)\n\t\t\t\tsecond[d] = true\n\t\t\tend\n"
     "\t\tend\n\tend\n"
     "\tassert(ped2 and (ped2.Size - Vector3.new(2, 2, 2)).Magnitude < 0.02, \"pack 2: pedestal\")\n"
     "\tlocal origin2 = (ped2 :: MeshPart).CFrame * CFrame.new(0, -1, 0)\n"
     "\tlocal floor = find(\"KKB_LaneFloor2000__chk4\")\n"
     "\tassert((floor.Size - Vector3.new(120, 2, 2000)).Magnitude < 0.5, \"pack 2: lane floor size \" .. tostring(floor.Size))\n"),
    ("\t\t\tp.CFrame = origin:ToObjectSpace(src.CFrame)\n", "\t\t\tp.CFrame = (if second[src] then origin2 else origin):ToObjectSpace(src.CFrame)\n"),
    ("\tpack:Destroy()\n", "\tpack:Destroy()\n\tpack2:Destroy()\n"),
    ("\t\tm.Parent = folder\n\t\tn += 1\n",
     "\t\tm.Parent = folder\n"
     "\t\tif ALSO_CLIENT[piece] then\n"
     "\t\t\tlocal kit = ReplicatedStorage:WaitForChild(\"KK_MapV2\")\n"
     "\t\t\tlocal was = kit:FindFirstChild(m.Name)\n"
     "\t\t\tif was then\n\t\t\t\twas:Destroy()\n\t\t\tend\n"
     "\t\t\tm:Clone().Parent = kit\n"
     "\t\tend\n"
     "\t\tn += 1\n"),
]:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
