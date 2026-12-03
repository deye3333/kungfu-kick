--!strict
-- Assets uploaded to Roblox for Kungfu Kick. The ONLY place where ids need filling in after an upload; if left empty the game uses shapes built from parts.
--   IconSheet: image F:\KungfuKick\ui_assets\icons_sheet.png (1024 x 768, 4 x 3 grid, each cell 256 x 256), drawn by tools\make_icons.ps1.
local Assets = {}

-- Mesh set made in Blender (the wall's round break cluster + effect meshes): Model asset 119073648557229, exported with tools/export_game_meshes.py
-- from F:\KungfuKick\roblox_assets\KKE_Meshes.fbx. In the place it already sits in ReplicatedStorage.KKE.Meshes (34 template MeshParts, normalised to scale 1).
-- (Asset 106383476695928 was the first version, its normals were smoothed, NO longer used.)
Assets.MeshModel = 119073648557229
-- Second mesh pack (star flash, smoke puffs, smoke rim, tail trail segments): 113536826472600, also in ReplicatedStorage.KKE.Meshes.
Assets.MeshModel2 = 113536826472600
-- Smoke flipbook, 4 x 4 frames, 1024 x 1024, baked from Blender's volumetric smoke with tools/render_smoke_flipbook.py
Assets.SmokeFlipbook = "rbxassetid://84226171502316"

Assets.IconSheet = "rbxassetid://72723208360307" -- e.g. "rbxassetid://1234567890"

local ORDER = { "book", "shop", "team", "cash", "power", "luck", "pierce", "train", "lock", "close", "plus", "ball" }
local ALIAS = { bench = "team" } -- icon keys in the UI that share an image

-- an icon's cell position on the sprite sheet; nil if there is no image yet or no icon for that key
function Assets.iconRect(key: string): (Vector2?, Vector2?)
	if Assets.IconSheet == "" then
		return nil, nil
	end
	local index = table.find(ORDER, ALIAS[key] or key)
	if not index then
		return nil, nil
	end
	local i = index - 1
	return Vector2.new((i % 4) * 256, math.floor(i / 4) * 256), Vector2.new(256, 256)
end

return Assets
