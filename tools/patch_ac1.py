# One-off patch for batch AC1 (training walls and balls for tiers 4-13). Exact-string replacements; prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def cut(rel, tag, start, end, new):
    path = os.path.join(ROOT, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text[:a] + new + text[b:])


NAMES = [("Stone Courtyard Wall", "Stone Vein Ball", "B8B4AA"), ("Bronze Gong Wall", "Bronze Ball", "CD8B45"), ("Iron Temple Door", "Riveted Iron Ball", "8E97A6"),
         ("Jade Screen", "Jade Ball", "5FD0A0"), ("Lantern Festival Wall", "Lantern Ball", "FF9A3D"), ("Tiger Mural Wall", "Tiger Stripe Ball", "F2A33A"),
         ("Dragon Pillar Wall", "Dragon Scale Ball", "4BD0E0"), ("Thunder Drum Wall", "Lightning Ball", "8FB4FF"), ("Golden Palace Wall", "Golden Ball", "FFD24A"),
         ("Celestial Gate", "Star Ball", "FFF4BE")]
pairs = [
    ("ids", "\tTrainBall1 = \"87622162986709\", TrainBall2 = \"108777600513204\", TrainBall3 = \"119522565266289\",\n}",
     "\tTrainBall1 = \"87622162986709\", TrainBall2 = \"108777600513204\", TrainBall3 = \"119522565266289\",\n"
     "\t-- batch AC1: ONE asset holding the walls and balls of tiers 4-13 (meshes named KK2_TrainWall<n>__<group> / KK2_TrainBall<n>__<group>);\n"
     "\t-- the template builder splits it by mesh name\n"
     "\tTrainTiers4to13 = \"90831049339175\",\n}"),
    ("mat", "fabric = \"Fabric\", gold = \"Metal\", ball = \"SmoothPlastic\",\n}",
     "fabric = \"Fabric\", gold = \"Metal\", ball = \"SmoothPlastic\",\n\tiron = \"Metal\", jade = \"Marble\", paper = \"Neon\", leaf = \"Grass\", cloud = \"SmoothPlastic\",\n}"),
    ("ballmat", "TrainingTiers.BallMaterial = \"SmoothPlastic\"", "TrainingTiers.BallMaterial = \"SmoothPlastic\"\n-- exceptions: the paper lantern ball glows\nTrainingTiers.BallMaterialOf = { TrainBall8 = \"Neon\" }"),
    ("note", "-- Tiers 4-13 are PLACEHOLDERS for now: they reuse the tier 3 wall and ball meshes until their own meshes are made (names already final).",
     "-- Every tier has its own wall and ball mesh (tiers 1-3: batch AA1; tiers 4-13: batch AC1, blender\\train_tiers_b.py). `color` tints the dust thrown off the wall."),
]
for i, (wall, ball, hexc) in enumerate(NAMES):
    n = i + 4
    old_hex = hexc if n != 13 else "C9A8FF"
    pairs.append(("t%d" % n, "\ttier(\"%s\", \"%s\", 3, \"%s\", true)," % (wall, ball, old_hex), "\ttier(\"%s\", \"%s\", %d, \"%s\", false)," % (wall, ball, n, hexc)))
patch(r"src\shared\TrainingTiers.lua", pairs)

patch(r"src\server\DevCommands.lua", [
    ("cmd", "\t\telseif cmd == \"belt\" then\n",
     "\t\telseif cmd == \"tier\" then -- training wall tier (the wall and ball of the player's own pitch change at once)\n"
     "\t\t\tlocal n = int(a, 1, Econ.Train.TierMax)\n\t\t\tp.gymTier = n\n\t\t\tmsg = (\"training wall tier %d\"):format(n)\n"
     "\t\telseif cmd == \"belt\" then\n"),
    ("help", "· best 0-20 ·", "· tier 1-13 · best 0-20 ·"),
])

NEW_BUILD = '''local function buildTraining()
	local TrainingTiers = require(KKE:WaitForChild("TrainingTiers"))
	local RS = game:GetService("ReplicatedStorage")
	local folder = Instance.new("Folder")
	folder.Name = "KK_Training"
	-- every asset (single pieces and the tier 4-13 pack) is split by mesh name: "KK2_<piece>__<group>" -> piece
	local pieces: { [string]: { MeshPart } } = {}
	local holder = Instance.new("Model")
	for _, id in pairs(TrainingTiers.AssetId) do
		local m = load(tonumber(id) :: number)
		for _, p in ipairs(m:GetDescendants()) do
			if p:IsA("MeshPart") then
				local piece, group = p.Name:match("^KK2_(%w+)__(%w+)$")
				if piece then
					p.Anchored = true
					p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
					p.Color = Color3.new(1, 1, 1)
					p.TextureID = ""
					p.CastShadow = group ~= "paper"
					p.Material = (Enum.Material :: any)[TrainingTiers.Material[group] or "SmoothPlastic"]
					pcall(function()
						p.CollisionFidelity = Enum.CollisionFidelity.Box
					end)
					pcall(function()
						(p :: any).DoubleSided = true
					end)
					p:SetAttribute("Group", group)
					p:SetAttribute("AssetId", id)
					pieces[piece] = pieces[piece] or {}
					table.insert(pieces[piece], p)
				end
			end
		end
		m.Parent = holder
	end
	for piece, parts in pairs(pieces) do
		if piece:find("Ball") then
			local ball = parts[1]:Clone()
			ball.Name = "KK2_" .. piece
			ball.Material = (Enum.Material :: any)[TrainingTiers.BallMaterialOf[piece] or TrainingTiers.BallMaterial]
			ball.CFrame = CFrame.new()
			ball.Parent = folder
		else
			local model = Instance.new("Model")
			model.Name = "KK2_" .. piece
			for _, p in ipairs(parts) do
				p:Clone().Parent = model
			end
			local cf, size = model:GetBoundingBox()
			model.WorldPivot = CFrame.new(cf.Position.X, cf.Position.Y - size.Y / 2, cf.Position.Z)
			model:PivotTo(CFrame.new())
			model.Parent = folder
		end
	end
	holder:Destroy()
'''
cut(r"tools\BuildPlace.lua", "build", "local function buildTraining()", "\tlocal old = RS:FindFirstChild(\"KK_Training\")", NEW_BUILD)
print("patched")
