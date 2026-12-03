-- BuildSecretFX.lua (batch G5): builds ReplicatedStorage.KK_SecretFX from asset KKB_SecretDome (blender\secret\export_secret_lua.py ->
-- roblox_assets\brick\KKB_SecretDome.fbx): KKB_SecretDome__fx, KKB_SecretTilesA__fx, KKB_SecretTilesB__fx. Used by src\client\SecretCutscene.lua.
-- Paste into the Studio Command Bar (Edit mode). Idempotent.
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local RS = game:GetService("ReplicatedStorage")
local old = RS:FindFirstChild("KK_SecretFX")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "KK_SecretFX"
local pack = game:GetObjects("rbxassetid://78585193979914")[1]
for _, d in ipairs(pack:GetDescendants()) do
	if d:IsA("MeshPart") then
		local p = d:Clone()
		for _, ch in ipairs(p:GetChildren()) do
			ch:Destroy()
		end
		p.Anchored = true
		p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
		p.Material = Enum.Material.Neon
		p.Color = Color3.new(1, 1, 1)
		p.CFrame = CFrame.new()
		pcall(function()
			p.CollisionFidelity = Enum.CollisionFidelity.Box
		end)
		pcall(function()
			p.DoubleSided = true
		end)
		p.Parent = folder
	end
end
pack:Destroy()
folder.Parent = RS
return #folder:GetChildren()
