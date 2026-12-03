--!strict
-- Places the ITEMS made in Blender (ReplicatedStorage.KKE.ItemMeshes, assets in ItemData.AssetId, built by blender/build_items_v1.py):
-- boots, balls, Chi (aura), guide arrows, the shop's stands / shelves / price tags, the Coach split into 3 parts.
-- Each item is one vertex-coloured MeshPart with its own origin (sole of the foot, ball centre, ground under the feet...). No shapes are built from Parts.
local ItemData = require(script.Parent.ItemData)

local ItemKit = {}

-- attaching to a CHARACTER: rotate the origin 180 degrees about the vertical axis so the boot toe / item front matches the character's look direction (-Z)
ItemKit.FLIP = CFrame.Angles(0, math.pi, 0)

local meshes: Instance? = nil
local function templates(): Instance
	if not meshes then
		meshes = script.Parent:WaitForChild("ItemMeshes")
	end
	return meshes :: Instance
end

function ItemKit.has(name: string): boolean
	return ItemData.Items[name] ~= nil
end

-- clones an item, real size x scale (not positioned yet)
function ItemKit.clone(name: string, parent: Instance?, scale: number?): MeshPart
	local p = (templates():FindFirstChild(name) :: MeshPart):Clone()
	p.Size = ItemData.Items[name].size * (scale or 1)
	-- SHADOWS: boots, balls, the Coach, shop stands and shelves cast shadows; Chi (effect), guide arrows and price tags do not
	p.CastShadow = not (name:sub(1, 5) == "Aura_" or name:sub(1, 6) == "Arrow_" or name == "Shop_Tag")
	pcall(function()
		-- style v1 items (kk3_kit) carry their ink outline as an inverted hull and must stay single-sided
		(p :: any).DoubleSided = not ((ItemData :: any).Style3Items and (ItemData :: any).Style3Items[name]) -- some thin faces (V shapes, fins, feathers, lotus petals) exported from Blender have inward-facing normals: draw both sides
	end)
	p.Parent = parent
	return p
end

-- CFrame of the MeshPart when the item's ORIGIN is placed at `origin`
function ItemKit.cf(name: string, origin: CFrame, scale: number?): CFrame
	return origin * CFrame.new(ItemData.Items[name].centre * (scale or 1))
end

function ItemKit.place(name: string, origin: CFrame, parent: Instance?, scale: number?): MeshPart
	local p = ItemKit.clone(name, nil, scale)
	p.CFrame = ItemKit.cf(name, origin, scale)
	p.Parent = parent
	return p
end

-- names of the meshes in one group (e.g. "aura_4" -> Aura_4_Head, Aura_4_Claws), in a fixed order by name
function ItemKit.group(group: string): { string }
	local list = {}
	for name, info in pairs(ItemData.Items) do
		if info.group == group then
			table.insert(list, name)
		end
	end
	table.sort(list)
	return list
end

-- sets the real icon (cut from the sheet) on an ImageLabel. kind: "shoe" | "ball" | "aura"; tier: the tier. Returns false if that tier has no icon (aura tier 0).
function ItemKit.icon(image: ImageLabel, kind: string, tier: number): boolean
	local index = if kind == "shoe" then tier elseif kind == "ball" then 7 + tier elseif kind == "aura" and tier >= 1 then 13 + tier else -1
	if index < 0 then
		image.Image = ""
		return false
	end
	local cell = ItemData.IconCell
	image.Image = ItemData.IconSheet
	image.ImageRectSize = Vector2.new(cell, cell)
	image.ImageRectOffset = Vector2.new((index % ItemData.IconCols) * cell, math.floor(index / ItemData.IconCols) * cell)
	return true
end

return ItemKit
