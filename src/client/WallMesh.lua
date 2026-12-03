--!strict
-- THE WALL mesh builder (batch W2). The only part kept from the old wall-break module: it places the Blender-made full-wall mesh
-- and its frame (ReplicatedStorage.KKE.WallMeshes, sizes in shared/WallData). The Wall has no HP and never breaks, so there is
-- no tile grid, crack or debris code any more (the old module lives in the backups only).
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local WallData = require(KKE.WallData)
local WallMeshes = KKE:WaitForChild("WallMeshes")

local WallMesh = {}

-- info: { cx, groundY, width, height, mat = material key of the mesh set ("Brick", "Paper", "Wood", "Glass") }; wall: { rz = drawn z, thick, boss = use the big gold frame }

-- the frame around the wall: 2 pillars + a top beam; `boss` picks the larger gold-trimmed frame with banners
function WallMesh.frame(wall: any, model: Model, info: any): BasePart
	local name = if wall.boss then "Frame_Boss" else "Frame_" .. info.mat
	local data = WallData.Items[name]
	local p = (WallMeshes:FindFirstChild(name) :: BasePart):Clone()
	local k = info.height / (if wall.boss then 40 else 32)
	p.Size = Vector3.new(data.size.X * info.width / 100, data.size.Y * k, data.size.Z)
	p.CFrame = CFrame.new(info.cx, info.groundY + data.centre.Y * k, wall.rz + data.centre.Z)
	p.Parent = model
	return p
end

-- ONE mesh for the whole wall face, stretched to width x height
function WallMesh.full(wall: any, model: Model, info: any): { BasePart }
	local name = "Wall_" .. info.mat .. "_Full"
	local data = WallData.Items[name]
	local p = (WallMeshes:FindFirstChild(name) :: BasePart):Clone()
	p.Size = Vector3.new(info.width, info.height, data.size.Z * wall.thick)
	p.CFrame = CFrame.new(info.cx, info.groundY + info.height / 2, wall.rz + data.centre.Z * wall.thick)
	p.Transparency = info.transparency or 0
	p.Parent = model
	return { p }
end

return WallMesh
