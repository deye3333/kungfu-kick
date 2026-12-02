-- BuildImpactFX.lua (batch AF2): templates of the ground impact effect. Paste the whole file into the Studio Command Bar (Edit mode).
-- Idempotent: rebuilds ReplicatedStorage.KK_ImpactFX (one MeshPart per piece, named FX<piece>) from the asset below.
-- Meshes: blender\brick\build_fx_impact.py -> roblox_assets\brick\KKB_FX_Impact.fbx. Used by src\client\ImpactFX.lua.
--   stud pieces (FXBrick1, FXBrick2, FXPillar, FXChip): Brick recipe (white, SurfaceAppearance Overlay), coloured in game, never scaled
--   fx pieces (FXCrack, FXRing, FXDome, FXColumn, FXDust, FXDirt): plain white, no texture; size, material and colour are set in game
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local ASSET = 86563595305011 -- KKB_FX_Impact.fbx
local TEX = { stud = "rbxassetid://86702431349468", normal = "rbxassetid://114108310014090", rough = "rbxassetid://115027790081037" }
local SIZE = { -- expected size of every mesh (Roblox axes)
	FXBrick1 = Vector3.new(1, 1, 1), FXBrick2 = Vector3.new(2, 1, 2), FXPillar = Vector3.new(2, 4, 2), FXChip = Vector3.new(0.5, 0.5, 0.5),
	FXCrack = Vector3.new(1.14, 1, 1), FXRing = Vector3.new(2, 0.12, 2), FXDome = Vector3.new(2, 1, 2), FXColumn = Vector3.new(2, 1, 2),
	FXDust = Vector3.new(1, 1, 1), FXDirt = Vector3.new(2, 0.1, 2),
}
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local pack = game:GetObjects("rbxassetid://" .. ASSET)[1]
local folder = Instance.new("Folder")
folder.Name = "KK_ImpactFX"
folder:SetAttribute("AssetId", tostring(ASSET))
local n = 0
for _, src in ipairs(pack:GetDescendants()) do
	local piece, group = src.Name:match("^KKB_(FX%w+)__(%w+)$")
	if src:IsA("MeshPart") and piece then
		assert((src.Size - SIZE[piece]).Magnitude < 0.03, piece .. " size " .. tostring(src.Size))
		local p = src:Clone()
		for _, ch in ipairs(p:GetChildren()) do
			ch:Destroy()
		end
		p.Name = piece
		p.Anchored = true
		p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
		p.Material = Enum.Material.SmoothPlastic
		p.Color = Color3.new(1, 1, 1)
		p.CFrame = CFrame.new()
		pcall(function()
			p.RenderFidelity = Enum.RenderFidelity.Precise
			p.CollisionFidelity = Enum.CollisionFidelity.Box
		end)
		p:SetAttribute("Group", group)
		if group == "stud" then
			local sa = Instance.new("SurfaceAppearance")
			sa.AlphaMode = Enum.AlphaMode.Overlay
			sa.ColorMap = TEX.stud
			sa.NormalMap = TEX.normal
			sa.RoughnessMap = TEX.rough
			sa.Parent = p
		end
		p.Parent = folder
		n += 1
	end
end
pack:Destroy()
assert(n == 10, "expected 10 meshes, got " .. n)
local old = ReplicatedStorage:FindFirstChild("KK_ImpactFX")
if old then
	old:Destroy()
end
folder.Parent = ReplicatedStorage
print("BuildImpactFX:", n, "templates")
return n
