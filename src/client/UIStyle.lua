--!strict
-- Shared UI style for every screen (1280x720 design frame, scaled to the screen with UIScale).
-- THEMES (batch AC12): colours, fonts, outline, corner and shadow sizes come from client\UITheme.lua ("Cartoon" = style v1, "Classic" = the look below).
-- Heavy Nunito text (full Vietnamese diacritics support) in white with a thick ink outline; dark panels and buttons, 5-6px ink outline, rounded corners,
-- "hard shadow" = an ink block of the same shape offset a few px down. Placeholder icons are rounded outlined colour blocks (images not uploaded yet):
-- each block has an "IconKey" Attribute so it can be replaced by an ImageLabel later.
local UIMotion = require(script.Parent.UIMotion)
local SFX = require(script.Parent.SFX)
local Assets = require(script.Parent.Assets)
local UITheme = require(script.Parent.UITheme)

local T = UITheme.get() -- batch AC12: "Cartoon" (style v1) or "Classic" (the UI before AC12); see client\UITheme.lua

local UIStyle = {}

UIStyle.FACE = T.face
UIStyle.TITLE = T.title -- titles, numbers and button labels
UIStyle.Theme = UITheme.Name
UIStyle.C = {
	ink = Color3.fromHex("0B1020"),
	panel = Color3.fromHex("1B2440"),
	panel2 = Color3.fromHex("26325A"),
	gold = Color3.fromHex("FFC531"),
	goldLight = Color3.fromHex("FFE04A"),
	green = Color3.fromHex("4BE36A"),
	greenLight = Color3.fromHex("C8FFD2"),
	red = Color3.fromHex("E5383B"),
	blue = Color3.fromHex("39B6FF"),
	purple = Color3.fromHex("7A4DD8"),
	sub = Color3.fromHex("C9D2EE"),
	locked = Color3.fromHex("8791B3"),
	white = Color3.new(1, 1, 1),
	pink = Color3.fromHex("FF8AD8"),
}
UIStyle.C.kick = UIStyle.C.red -- the KICK button
UIStyle.C.barBack, UIStyle.C.barFill, UIStyle.C.barFill2 = UIStyle.C.ink, UIStyle.C.blue, UIStyle.C.blue -- progress bars: track, fill (top / bottom)
for key, hex in pairs(T.colors) do -- theme colours replace the defaults above
	UIStyle.C[key] = Color3.fromHex(hex)
end
-- old names still used in a few places
UIStyle.DARK, UIStyle.ORANGE, UIStyle.GREEN, UIStyle.WHITE = UIStyle.C.panel, UIStyle.C.gold, UIStyle.C.green, UIStyle.C.white

function UIStyle.corner(o: Instance, r: number)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r)
	c.Parent = o
end

function UIStyle.stroke(o: Instance, thickness: number, color: Color3?): UIStroke
	local s = Instance.new("UIStroke")
	s.Thickness = thickness
	s.Color = color or UIStyle.C.ink
	s.LineJoinMode = Enum.LineJoinMode.Round
	s.Parent = o
	return s
end

-- ink-outlined text: 10px for huge numbers (size >= 80), 6px for large text (>= 30), 4px for small text, thinner for very small text
function UIStyle.text(parent: Instance, text: string, size: number, color: Color3?): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.FontFace = if size >= T.titleFrom then UIStyle.TITLE else UIStyle.FACE
	l.TextSize = size
	l.TextColor3 = color or UIStyle.C.white
	l.Text = text
	l.Parent = parent
	UIStyle.stroke(l, T.textStroke(size))
	return l
end

export type BoxProps = {
	size: UDim2,
	pos: UDim2?,
	anchor: Vector2?,
	color: Color3?,
	radius: number?,
	stroke: number?,
	shadow: number?,
}

-- Block with an ink outline + hard shadow. Returns (holder, face): holder for positioning, face to hold content.
-- With class = "TextButton" the face is a button (holder is still a Frame).
function UIStyle.box(parent: Instance, p: BoxProps, class: string?): (Frame, GuiObject)
	local holder = Instance.new("Frame")
	holder.BackgroundTransparency = 1
	holder.Size = p.size
	holder.Position = p.pos or UDim2.new()
	holder.AnchorPoint = p.anchor or Vector2.zero
	holder.Parent = parent
	local radius, depth = p.radius or 18, p.shadow or 0
	local strokeW = p.stroke or 5
	if T.radius then
		radius = T.radius(radius)
	end
	if T.shadow then
		depth = T.shadow(depth)
	end
	if T.boxStroke and strokeW >= T.boxStroke then
		strokeW = T.boxStroke
	end
	if depth > 0 then
		local shadow = Instance.new("Frame")
		shadow.Name = "Shadow"
		shadow.Size = UDim2.fromScale(1, 1)
		shadow.Position = UDim2.fromOffset(0, depth)
		shadow.BackgroundColor3 = UIStyle.C.ink
		shadow.BorderSizePixel = 0
		shadow.Parent = holder
		UIStyle.corner(shadow, radius)
		local ss = UIStyle.stroke(shadow, strokeW)
		ss.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	end
	local face = Instance.new(class or "Frame") :: GuiObject
	face.Name = "Face"
	face.Size = UDim2.fromScale(1, 1)
	face.BackgroundColor3 = p.color or UIStyle.C.panel
	face.BorderSizePixel = 0
	if face:IsA("TextButton") then
		face.Text = ""
		face.AutoButtonColor = false
	end
	face.Parent = holder
	UIStyle.corner(face, radius)
	local fs = UIStyle.stroke(face, strokeW)
	fs.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	if T.gloss and (class == "TextButton" or (p.color ~= nil and p.color ~= UIStyle.C.panel and p.color ~= UIStyle.C.panel2 and p.color ~= UIStyle.C.ink)) then
		-- cartoon gloss: the face colour runs a little darker towards the bottom, with a soft light strip under the top edge.
		-- The gradient MULTIPLIES BackgroundColor3, so code that recolours the face later (blink, disabled) keeps working.
		local g = Instance.new("UIGradient")
		g.Name = "Gloss"
		g.Rotation = 90
		g.Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, Color3.new(1, 1, 1)), ColorSequenceKeypoint.new(0.55, Color3.new(1, 1, 1)), ColorSequenceKeypoint.new(1, Color3.fromRGB(206, 196, 214)) })
		g.Parent = face
		local shine = Instance.new("Frame")
		shine.Name = "Shine"
		shine.BackgroundColor3 = Color3.new(1, 1, 1)
		shine.BackgroundTransparency = 0.7
		shine.BorderSizePixel = 0
		shine.Position = UDim2.new(0, 7, 0, 5)
		shine.Size = UDim2.new(1, -14, 0.3, 0)
		shine.ZIndex = face.ZIndex
		shine.Parent = face
		UIStyle.corner(shine, math.max(radius - 6, 4))
	end
	return holder, face
end

-- text button: sinks into its shadow when pressed, grows slightly on hover. Returns (holder, face, label).
function UIStyle.button(parent: Instance, text: string, textSize: number, p: BoxProps, onClick: () -> ()): (Frame, TextButton, TextLabel)
	local holder, face = UIStyle.box(parent, p, "TextButton")
	local b = face :: TextButton
	local l = Instance.new("TextLabel") -- ink text on a light background, no outline
	l.BackgroundTransparency = 1
	l.Size = UDim2.fromScale(1, 1)
	l.FontFace = UIStyle.TITLE
	l.TextSize = textSize
	l.TextColor3 = T.buttonText or UIStyle.C.ink
	l.Text = text
	l.Parent = b
	if T.buttonText then
		UIStyle.stroke(l, T.textStroke(textSize)) -- cartoon: white label with a thin ink outline
	end
	UIMotion.pressable(holder, b, p.shadow or 0)
	-- dragging to scroll does not count as a click: only accept when the finger / mouse moved no more than 10 px between press and release
	local downAt: Vector3? = nil
	b.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			downAt = input.Position
		end
	end)
	b.Activated:Connect(function(input)
		local at = downAt
		downAt = nil
		if at and input and typeof(input) == "Instance" and input:IsA("InputObject") and (input.Position - at).Magnitude > 10 then
			return
		end
		SFX.play("ui_click") -- every button
		onClick()
	end)
	return holder, b, l
end

-- placeholder icon: rounded colour square with an ink outline (replaced by an ImageLabel once images exist; key stored in an Attribute)
function UIStyle.icon(parent: Instance, key: string, color: Color3, size: number): Frame
	local f = Instance.new("Frame")
	f.Name = "Icon"
	f.Size = UDim2.fromOffset(size, size)
	f.BackgroundColor3 = color
	f.BorderSizePixel = 0
	f:SetAttribute("IconKey", key)
	f.Parent = parent
	UIStyle.corner(f, math.floor(size / 4))
	local s = UIStyle.stroke(f, math.max(2, math.floor(size / 10)))
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	-- icon image available (Assets.IconSheet has an id): draw the white icon glyph over the colour square; otherwise keep the plain square
	local offset, rect = Assets.iconRect(key)
	if offset and rect then
		local img = Instance.new("ImageLabel")
		img.Name = "Glyph"
		img.BackgroundTransparency = 1
		img.AnchorPoint = Vector2.new(0.5, 0.5)
		img.Position = UDim2.fromScale(0.5, 0.5)
		img.Size = UDim2.fromScale(0.84, 0.84)
		img.Image = Assets.IconSheet
		img.ImageRectOffset, img.ImageRectSize = offset, rect
		img.ScaleType = Enum.ScaleType.Fit
		img.Parent = f
	end
	return f
end

-- large square menu-style button: dark tile + icon + gold caption below. Returns the holder (caption included).
function UIStyle.tile(parent: Instance, key: string, iconColor: Color3, caption: string, onClick: () -> ()): Frame
	local wrap = Instance.new("Frame")
	wrap.BackgroundTransparency = 1
	wrap.Size = UDim2.fromOffset(96, 132)
	wrap.Parent = parent
	local holder, face = UIStyle.box(wrap, { size = UDim2.fromOffset(96, 96), radius = 22, stroke = 5, shadow = 7 }, "TextButton")
	local icon = UIStyle.icon(face, key, iconColor, 48)
	icon.AnchorPoint = Vector2.new(0.5, 0.5)
	icon.Position = UDim2.fromScale(0.5, 0.5)
	local cap = UIStyle.text(wrap, caption, 26, UIStyle.C.gold)
	cap.AnchorPoint = Vector2.new(0.5, 0)
	cap.Position = UDim2.new(0.5, 0, 0, 100)
	cap.Size = UDim2.fromOffset(180, 30)
	UIMotion.pressable(holder, face :: TextButton, 7);
	(face :: TextButton).Activated:Connect(onClick)
	return wrap
end

-- UIScale = min(vw / 1280, vh / 720): all UI coordinates are in the 1280x720 frame
function UIStyle.autoScale(gui: ScreenGui)
	local scale = Instance.new("UIScale")
	scale.Parent = gui
	local function fit()
		local v = workspace.CurrentCamera.ViewportSize
		scale.Scale = math.max(math.min(v.X / 1280, v.Y / 720), 0.35)
	end
	fit()
	workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
end

---------------------------------------------------------------- number formatting (English style)
local SUFFIX = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" } -- up to 1e36; larger numbers are written as 1.59e196

-- 3 significant digits, decimal point, K/M/B/T suffix: 0.07 · 8.5 · 137 · 4.88K · 1.2M
function UIStyle.num(n: number): string
	if n ~= n then -- never "nan" or "inf" on the screen
		n = 0
	end
	local sign = if n < 0 then "-" else ""
	n = math.min(math.abs(n), 1e308)
	if n >= 1e36 then
		local e = math.floor(math.log10(n))
		return sign .. ("%.2fe%d"):format(n / 10 ^ e, e)
	end
	local i = 1
	while n >= 1000 and i < #SUFFIX do
		n /= 1000
		i += 1
	end
	local text: string
	if n >= 100 or (i == 1 and n == math.floor(n)) then
		text = ("%d"):format(math.floor(n + 0.5))
	elseif n >= 10 then
		text = ("%.1f"):format(n)
	else
		text = ("%.2f"):format(n)
	end
	return sign .. text .. SUFFIX[i]
end

function UIStyle.money(n: number): string
	return "$" .. UIStyle.num(n)
end

-- integer with comma thousands separators: 1,742
function UIStyle.dots(n: number): string
	local s = ("%d"):format(math.floor(n + 0.5))
	local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	if out:sub(1, 1) == "," then
		out = out:sub(2)
	end
	return out
end

-- metres: below 1 million written in full with thousands separators, abbreviated above that
function UIStyle.meters(n: number): string
	n = if n ~= n then 0 else math.max(n, 0) -- a distance is never negative
	if n < 1e6 then
		return UIStyle.dots(n) .. " m"
	end
	return UIStyle.num(n) .. " m"
end

return UIStyle
