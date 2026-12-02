-- BuildGateBricks.lua (batch GS2): adds the 2 x 4 brick template FXBrick4 to ReplicatedStorage.KK_ImpactFX (blender\brick\build_gs2.py,
-- asset KKB_GS2). Used by src\client\GateBurst.lua (Features.GateSmashV2). Paste into the Studio Command Bar (Edit mode). Idempotent.
-- RUN IT AGAIN AFTER tools\BuildImpactFX.lua (that script rebuilds the folder without this piece; the game then keeps the first look).
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local ASSET = 116841487200969 -- roblox_assets\brick\KKB_GS2.fbx
local TEX = { stud = "rbxassetid://86702431349468", normal = "rbxassetid://114108310014090", rough = "rbxassetid://115027790081037" }
local folder = game:GetService("ReplicatedStorage"):WaitForChild("KK_ImpactFX")
local pack = game:GetObjects("rbxassetid://" .. ASSET)[1]
local src: MeshPart? = nil
for _, d in ipairs(pack:GetDescendants()) do
	if d:IsA("MeshPart") and d.Name == "KKB_FXBrick4__stud" then
		src = d
	end
end
assert(src and (src.Size - Vector3.new(4, 1, 2)).Magnitude < 0.03, "FXBrick4 size " .. tostring(src and src.Size))
local p = (src :: MeshPart):Clone()
for _, ch in ipairs(p:GetChildren()) do
	ch:Destroy()
end
p.Name = "FXBrick4"
p.Anchored = true
p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
p.Material = Enum.Material.SmoothPlastic
p.Color = Color3.new(1, 1, 1)
p.CFrame = CFrame.new()
pcall(function()
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.CollisionFidelity = Enum.CollisionFidelity.Box
end)
p:SetAttribute("Group", "stud")
local sa = Instance.new("SurfaceAppearance")
sa.AlphaMode = Enum.AlphaMode.Overlay
sa.ColorMap = TEX.stud
sa.NormalMap = TEX.normal
sa.RoughnessMap = TEX.rough
sa.Parent = p
pack:Destroy()
local old = folder:FindFirstChild("FXBrick4")
if old then
	old:Destroy()
end
p.Parent = folder
return "FXBrick4 " .. tostring(p.Size) .. " " .. p.MeshId
