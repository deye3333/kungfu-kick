-- BuildGateSmash.lua (batch GS1): replaces the template ReplicatedStorage.KK_MapV2.KKB_ZoneGate with the SPLIT gate of
-- blender\brick\build_gs1.py (asset KKB_GS1): same shape, but the sign board ("..__board") and the beam in three segments
-- ("..__beamL/M/R", Group = "tint": club colour) are their own meshes, so client\GateSmash.lua can hide them when the ball breaks them.
-- Paste into the Studio Command Bar (Edit mode). Idempotent. RUN IT AGAIN AFTER tools\BuildBrick.lua (that script rebuilds the one-mesh
-- gate; the game still works with it, the gate then only shakes instead of losing its board).
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local ASSET = 115087891840369 -- roblox_assets\brick\KKB_GS1.fbx
local TEX = { stud = "rbxassetid://86702431349468", normal = "rbxassetid://114108310014090", rough = "rbxassetid://115027790081037" }
local kit = game:GetService("ReplicatedStorage"):WaitForChild("KK_MapV2")
local old = kit:FindFirstChild("KKB_ZoneGate")
local pack = game:GetObjects("rbxassetid://" .. ASSET)[1]
local ped: MeshPart? = nil
local parts: { MeshPart } = {}
for _, d in ipairs(pack:GetDescendants()) do
	if d:IsA("MeshPart") then
		if d.Name == "KKB_Pedestal__stud" then
			ped = d
		elseif d.Name:match("^KKB_ZoneGate__") then
			table.insert(parts, d)
		end
	end
end
assert(ped and (ped.Size - Vector3.new(2, 2, 2)).Magnitude < 0.02, "pedestal")
assert(#parts == 6, "gate meshes: " .. #parts)
local origin = (ped :: MeshPart).CFrame * CFrame.new(0, -1, 0)
local m = Instance.new("Model")
m.Name = "KKB_ZoneGate"
for _, src in ipairs(parts) do
	local group = src.Name:match("__(.+)$")
	local p = src:Clone()
	for _, ch in ipairs(p:GetChildren()) do
		ch:Destroy()
	end
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	p.CastShadow = true
	p.Material = Enum.Material.SmoothPlastic
	p.Color = Color3.new(1, 1, 1)
	pcall(function()
		p.RenderFidelity = Enum.RenderFidelity.Precise
		p.CollisionFidelity = Enum.CollisionFidelity.Box
	end)
	p.CFrame = origin:ToObjectSpace(src.CFrame)
	p:SetAttribute("Group", if group:match("^beam") then "tint" else if group == "board" then "stud" else group)
	local sa = Instance.new("SurfaceAppearance")
	sa.AlphaMode = Enum.AlphaMode.Overlay
	sa.ColorMap = TEX.stud
	sa.NormalMap = TEX.normal
	sa.RoughnessMap = TEX.rough
	sa.Parent = p
	p.Parent = m
end
pack:Destroy()
m.WorldPivot = if old and old:IsA("Model") then old:GetPivot() else CFrame.identity
local stud = m:FindFirstChild("KKB_ZoneGate__stud") :: MeshPart
assert((stud.Size - Vector3.new(118, 38, 8)).Magnitude < 0.1 and (stud.Position - Vector3.new(0, 19, 0)).Magnitude < 0.1, "gate frame " .. tostring(stud.Size) .. " " .. tostring(stud.Position))
if old then
	old:Destroy()
end
m.Parent = kit
local list = {}
for _, p in ipairs(m:GetChildren()) do
	table.insert(list, ("%s %s at %s group %s"):format(p.Name, tostring((p :: MeshPart).Size), tostring((p :: MeshPart).Position), tostring(p:GetAttribute("Group"))))
end
table.sort(list)
return table.concat(list, "\n")
