-- BuildTierFX.lua (batch G3): builds ReplicatedStorage.KK_TierFX from asset KK_TierFX (blender\tierfx\build_tierfx.py ->
-- roblox_assets\tierfx\KK_TierFX.fbx): TFX_Shard, TFX_Spiral, TFX_Bolt, TFX_Halo. Used by src\client\TierFX.lua.
-- Paste into the Studio Command Bar (Edit mode). Idempotent.
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local ASSET = 130881766920964
local RS = game:GetService("ReplicatedStorage")
local old = RS:FindFirstChild("KK_TierFX")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "KK_TierFX"
local pack = game:GetObjects("rbxassetid://" .. ASSET)[1]
local out = {}
for _, d in ipairs(pack:GetDescendants()) do
	if d:IsA("MeshPart") and d.Name:sub(1, 4) == "TFX_" then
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
		p:SetAttribute("Base", p.Size)
		p.Parent = folder
		table.insert(out, p.Name .. " " .. tostring(p.Size))
	end
end
pack:Destroy()
assert(#out == 4, "expected 4 meshes, got " .. #out)
folder.Parent = RS
return table.concat(out, " | ")
