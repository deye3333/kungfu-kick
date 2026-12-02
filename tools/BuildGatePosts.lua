-- BuildGatePosts.lua (batch AF4, gate boards off): builds the templates ReplicatedStorage.KK_MapV2.KKB_GatePostL / KKB_GatePostR from
-- blender\brick\build_gateposts.py (asset KKB_GatePosts): the two posts of the zone gate with nothing across the lane. Each post is its
-- own Model of two meshes ("..__stud", "..__tint": club colour), placed relative to the gate centre like KKB_ZoneGate.
-- client\ZoneScenery.lua uses them while Features.GateBoards is false. The full gate template KKB_ZoneGate is not touched.
-- Paste into the Studio Command Bar (Edit mode). Idempotent.
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local ASSET = 131360635416094 -- roblox_assets\brick\KKB_GatePosts.fbx
local TEX = { stud = "rbxassetid://86702431349468", normal = "rbxassetid://114108310014090", rough = "rbxassetid://115027790081037" }
local kit = game:GetService("ReplicatedStorage"):WaitForChild("KK_MapV2")
local gate = kit:FindFirstChild("KKB_ZoneGate")
local pack = game:GetObjects("rbxassetid://" .. ASSET)[1]
local ped: MeshPart? = nil
local parts: { MeshPart } = {}
for _, d in ipairs(pack:GetDescendants()) do
	if d:IsA("MeshPart") then
		if d.Name == "KKB_Pedestal__stud" then
			ped = d
		elseif d.Name:match("^KKB_GatePost[LR]__") then
			table.insert(parts, d)
		end
	end
end
assert(ped and (ped.Size - Vector3.new(2, 2, 2)).Magnitude < 0.02, "pedestal")
assert(#parts == 4, "post meshes: " .. #parts)
local origin = (ped :: MeshPart).CFrame * CFrame.new(0, -1, 0)
local pivot = if gate and gate:IsA("Model") then gate:GetPivot() else CFrame.identity
local list = {}
for _, side in ipairs({ "L", "R" }) do
	local name = "KKB_GatePost" .. side
	local old = kit:FindFirstChild(name)
	local m = Instance.new("Model")
	m.Name = name
	for _, src in ipairs(parts) do
		if src.Name:match("^" .. name .. "__") then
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
			p.CFrame = pivot * origin:ToObjectSpace(src.CFrame)
			p:SetAttribute("Group", group)
			local sa = Instance.new("SurfaceAppearance")
			sa.AlphaMode = Enum.AlphaMode.Overlay
			sa.ColorMap = TEX.stud
			sa.NormalMap = TEX.normal
			sa.RoughnessMap = TEX.rough
			sa.Parent = p
			p.Parent = m
			local rel = pivot:PointToObjectSpace(p.Position)
			table.insert(list, ("%s %s at %s group %s"):format(p.Name, tostring(p.Size), tostring(rel), group))
		end
	end
	m.WorldPivot = pivot
	if old then
		old:Destroy()
	end
	m.Parent = kit
end
pack:Destroy()
table.sort(list)
return table.concat(list, "\n")
