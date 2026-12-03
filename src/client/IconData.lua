--!strict
-- UI ICONS VERSION 2 rendered from Blender meshes (blender/build_icons_v1.py): one 1024 x 1024 sprite sheet, 200 x 200 cells, step 204, margin 2, 5 columns x 4 rows.
-- 8 belts, Gems, Cash, Chi, 4 upgrades, 4 portraits by position, Coach. The old 12-icon set (Assets.IconSheet) is still used elsewhere.
local IconData = {}

-- batch AC12: the same 20 icons re-rendered in style v1 (blender/build_icons_v3.py: bevelled shapes, style ink outline, gradient), same layout.
-- The Cartoon theme uses the new sheets, the Classic theme the old ones (client/UITheme.lua).
local CARTOON = require(script.Parent.UITheme).Name == "Cartoon"
IconData.SheetClassic, IconData.SheetCartoon = "rbxassetid://140308232756643", "rbxassetid://81524417291490"
IconData.Sheet = if CARTOON then IconData.SheetCartoon else IconData.SheetClassic
IconData.Cell, IconData.Step, IconData.Margin, IconData.Cols = 200, 204, 2, 5
IconData.Names = { "belt_white", "belt_yellow", "belt_orange", "belt_green", "belt_blue", "belt_brown", "belt_red", "belt_black", "gem", "cash",
	"chi", "up_power", "up_pierce", "up_luck", "up_train", "pos_gk", "pos_df", "pos_mf", "pos_fw", "coach" }
IconData.Belts = { "belt_white", "belt_yellow", "belt_orange", "belt_green", "belt_blue", "belt_brown", "belt_red", "belt_black" } -- by belt number 0..7 (+1)
IconData.Upgrades = { Power = "up_power", Roll = "up_pierce", Luck = "up_luck", Train = "up_train" }
local POS = { Keeper = "pos_gk", Defender = "pos_df", Midfielder = "pos_mf", Striker = "pos_fw" }

-- SAFE ICONS (batch AC13): every ImageLabel that shows a sheet is remembered, so a sheet can be swapped for all of them at once.
-- In the Cartoon theme each new sheet is preloaded; if it fails, or has not loaded after 5 seconds (image still in moderation), the icons
-- fall back to the old sheet (same layout) instead of staying blank. A late success switches back to the new sheet.
local applied: { [ImageLabel]: string } = setmetatable({}, { __mode = "k" }) :: any
local function swap(key: string, id: string)
	(IconData :: any)[key] = id
	for img, k in pairs(applied) do
		if k == key then
			img.Image = id
		end
	end
end
local function guard(key: string, new: string, old: string)
	local state = "wait"
	task.spawn(function()
		local probe = Instance.new("ImageLabel") -- PreloadAsync reports a real status for an Instance (a bare id string always fails)
		probe.Image = new
		local ok = pcall(function()
			game:GetService("ContentProvider"):PreloadAsync({ probe }, function(_, status)
				if status == Enum.AssetFetchStatus.Success then
					if state == "old" then
						swap(key, new)
					end
					state = "ok"
				else
					state = "fail"
				end
			end)
		end)
		if not ok or state ~= "ok" then
			state = "fail"
			swap(key, old)
		end
	end)
	task.delay(5, function()
		if state == "wait" then
			state = "old"
			swap(key, old)
		end
	end)
end
IconData.fallback = {} :: { [string]: boolean } -- for checks: which sheets are being guarded

local index: { [string]: number } = {}
for i, name in ipairs(IconData.Names) do
	index[name] = i - 1
end

-- 4 BATCH Q ICONS (blender/build_icons_v2.py): separate 512 x 512 sprite sheet, 2 x 2, cell 252, step 256, margin 2: gear, pointing hand, speaker, check mark
IconData.SheetQClassic, IconData.SheetQCartoon = "rbxassetid://126914478549953", "rbxassetid://78014174810876"
IconData.SheetQ = if CARTOON then IconData.SheetQCartoon else IconData.SheetQClassic
local Q = { cell = 252, step = 256, margin = 2, cols = 2, names = { gear = 0, hand = 1, speaker = 2, check = 3 } }

-- portrait by position, read from the player's name ("Coiling Dragon Midfielder" -> pos_mf)
function IconData.posOf(playerName: string): string
	for pos: string, key: string in pairs(POS) do
		if playerName:sub(-#pos) == pos then -- English names end with the position ("Coiling Dragon Midfielder")
			return key
		end
	end
	return "pos_mf"
end

-- batch G3: icons that are one image each (blender/tierfx/build_tierfx.py: ball + fist, 256 x 256)
IconData.Single = { kick_power = "rbxassetid://125641803015013" } :: { [string]: string }

function IconData.apply(image: ImageLabel, name: string): boolean
	local one = IconData.Single[name]
	if one then
		image.Image = one
		image.ImageRectSize = Vector2.zero
		image.ImageRectOffset = Vector2.zero
		return true
	end
	local qi = Q.names[name]
	if qi then
		image.Image = IconData.SheetQ
		applied[image] = "SheetQ"
		image.ImageRectSize = Vector2.new(Q.cell, Q.cell)
		image.ImageRectOffset = Vector2.new(Q.margin + (qi % Q.cols) * Q.step, Q.margin + math.floor(qi / Q.cols) * Q.step)
		return true
	end
	local i = index[name]
	if not i then
		image.Image = ""
		return false
	end
	image.Image = IconData.Sheet
	applied[image] = "Sheet"
	image.ImageRectSize = Vector2.new(IconData.Cell, IconData.Cell)
	image.ImageRectOffset = Vector2.new(IconData.Margin + (i % IconData.Cols) * IconData.Step, IconData.Margin + math.floor(i / IconData.Cols) * IconData.Step)
	return true
end

function IconData.new(parent: Instance, name: string, size: number): ImageLabel
	local img = Instance.new("ImageLabel")
	img.Name = "IconV2"
	img.BackgroundTransparency = 1
	img.Size = UDim2.fromOffset(size, size)
	img.ScaleType = Enum.ScaleType.Fit
	IconData.apply(img, name)
	img.Parent = parent
	return img
end

-- swap the image of an old-style icon cell (UIStyle.icon: coloured cell + white "Glyph" shape) for a full-colour version 2 icon
function IconData.glyph(iconFrame: Instance, name: string)
	local g = iconFrame:FindFirstChild("Glyph")
	local img: ImageLabel
	if g and g:IsA("ImageLabel") then
		img = g
	else
		img = Instance.new("ImageLabel")
		img.Name = "Glyph"
		img.BackgroundTransparency = 1
		img.AnchorPoint = Vector2.new(0.5, 0.5)
		img.Position = UDim2.fromScale(0.5, 0.5)
		img.ScaleType = Enum.ScaleType.Fit
		img.Parent = iconFrame
	end
	img.Size = UDim2.fromScale(1.05, 1.05)
	img.ImageColor3 = Color3.new(1, 1, 1)
	IconData.apply(img, name)
end

-- TEXT WITH AN INLINE ICON: if text contains "{gem}" (or "{cash}", "{chi}"...) the line is rebuilt as a row [text][icon][text],
-- the icon is as tall as the line's capital letters and vertically centred on the line. Without a {..} marker it falls back to plain text as before.
local CAP = 0.82 -- capital-letter height relative to TextSize (icon cell margin already accounted for)
function IconData.inline(label: TextLabel, text: string)
	local old = label:FindFirstChild("Inline")
	local a, b, key = text:find("{(%w+)}")
	if not a or not key or not index[key] then
		if old then
			old:Destroy()
		end
		label.Text = text
		return
	end
	label.Text = ""
	local row: Frame
	if old and old:IsA("Frame") then
		row = old
		for _, c in ipairs(row:GetChildren()) do
			if not c:IsA("UIListLayout") then
				c:Destroy()
			end
		end
	else
		row = Instance.new("Frame")
		row.Name = "Inline"
		row.BackgroundTransparency = 1
		row.Size = UDim2.fromScale(1, 1)
		row.ZIndex = label.ZIndex
		local list = Instance.new("UIListLayout")
		list.FillDirection = Enum.FillDirection.Horizontal
		list.VerticalAlignment = Enum.VerticalAlignment.Center
		list.SortOrder = Enum.SortOrder.LayoutOrder
		list.Padding = UDim.new(0, math.max(2, math.floor(label.TextSize * 0.18)))
		list.Parent = row
		row.Parent = label
	end
	local list = row:FindFirstChildOfClass("UIListLayout") :: UIListLayout
	list.HorizontalAlignment = if label.TextXAlignment == Enum.TextXAlignment.Left then Enum.HorizontalAlignment.Left
		elseif label.TextXAlignment == Enum.TextXAlignment.Right then Enum.HorizontalAlignment.Right
		else Enum.HorizontalAlignment.Center
	local stroke = label:FindFirstChildOfClass("UIStroke")
	local function piece(s: string, order: number)
		if s == "" then
			return
		end
		local l = Instance.new("TextLabel")
		l.BackgroundTransparency = 1
		l.FontFace = label.FontFace
		l.TextSize = label.TextSize
		l.TextColor3 = label.TextColor3
		l.TextTransparency = label.TextTransparency
		l.Text = s
		l.AutomaticSize = Enum.AutomaticSize.X
		l.Size = UDim2.new(0, 0, 1, 0)
		l.LayoutOrder = order
		l.ZIndex = label.ZIndex
		if stroke and stroke.Enabled then
			stroke:Clone().Parent = l
		end
		l.Parent = row
	end
	piece((text:sub(1, (a :: number) - 1):gsub("%s+$", "")), 1)
	local img = IconData.new(row, key :: string, math.floor(label.TextSize * CAP + 0.5))
	img.LayoutOrder = 2
	img.ZIndex = label.ZIndex
	piece((text:sub((b :: number) + 1):gsub("^%s+", "")), 3)
end

if CARTOON then
	guard("Sheet", IconData.SheetCartoon, IconData.SheetClassic)
	guard("SheetQ", IconData.SheetQCartoon, IconData.SheetQClassic)
end

return IconData
