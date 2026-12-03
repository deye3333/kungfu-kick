--!strict
-- UI BAR (batch AE2): ONE shared progress bar so every bar is rounded the same way.
--   * pill track (corner radius = half the height) with one ink stroke
--   * pill fill inside it with the same inset on every side; one continuous gradient, no overlay strips
--   * correct at any value: hidden at 0; a small value is drawn at least as wide as the fill is tall (a full circle), so it never shows a
--     square corner and never spills outside the track
--   local bar = UIBar.new(parent, { size = UDim2, pos = UDim2, anchor = Vector2, height = 20, inset = 3, track = Color3, fill = Color3, fill2 = Color3 })
--   bar.set(0.42)  bar.set(0.5, true) -- tween 0.25 s   bar.flash()   bar.holder   bar.label (centred TextLabel on top, empty by default)
local TweenService = game:GetService("TweenService")
local UIMotion = require(script.Parent.UIMotion)

local UIBar = {}

local INK = Color3.fromHex("14112B")

export type Bar = {
	holder: Frame,
	fill: Frame,
	label: TextLabel,
	value: number,
	set: (v: number, animate: boolean?) -> (),
	flash: () -> (),
}

function UIBar.new(parent: Instance, o: { [string]: any }): Bar
	local height: number = o.height or 20
	local inset: number = o.inset or 3
	local holder = Instance.new("Frame")
	holder.Name = o.name or "Bar"
	holder.AnchorPoint = o.anchor or Vector2.zero
	holder.Position = o.pos or UDim2.new()
	holder.Size = o.size or UDim2.fromOffset(300, height)
	holder.BackgroundColor3 = o.track or Color3.fromHex("1B1F3A")
	holder.BorderSizePixel = 0
	holder.Parent = parent
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = holder
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Thickness = o.stroke or 3
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = holder
	local inner = Instance.new("Frame") -- the room of the fill: same inset on every side
	inner.Name = "Inner"
	inner.BackgroundTransparency = 1
	inner.Position = UDim2.fromOffset(inset, inset)
	inner.Size = UDim2.new(1, -inset * 2, 1, -inset * 2)
	inner.Parent = holder
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.BorderSizePixel = 0
	fill.BackgroundColor3 = if o.fill2 then Color3.new(1, 1, 1) else (o.fill or Color3.fromHex("39D8FF"))
	fill.Size = UDim2.fromScale(0, 1)
	fill.Visible = false
	fill.ClipsDescendants = true
	fill.Parent = inner
	local fillCorner = Instance.new("UICorner")
	fillCorner.CornerRadius = UDim.new(1, 0)
	fillCorner.Parent = fill
	local min = Instance.new("UISizeConstraint") -- never narrower than its own height: always a pill, never a square corner
	min.MinSize = Vector2.new(math.max(height - inset * 2, 1), 0)
	min.Parent = fill
	if o.fill2 then
		local g = Instance.new("UIGradient")
		g.Rotation = 90
		g.Color = ColorSequence.new(o.fill or Color3.fromHex("7FF6FF"), o.fill2)
		g.Parent = fill
	end
	local shine = Instance.new("Frame") -- short bright flash that runs along the fill (rounded like the fill, clipped by it)
	shine.Name = "Flash"
	shine.BorderSizePixel = 0
	shine.BackgroundColor3 = Color3.new(1, 1, 1)
	shine.BackgroundTransparency = 1
	shine.Size = UDim2.fromScale(0.3, 1)
	shine.Parent = fill
	local shineCorner = Instance.new("UICorner")
	shineCorner.CornerRadius = UDim.new(1, 0)
	shineCorner.Parent = shine
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.FredokaOne
	label.TextSize = o.textSize or math.max(height - 8, 10)
	label.TextColor3 = Color3.new(1, 1, 1)
	label.Text = ""
	label.ZIndex = 3
	label.Parent = holder
	local labelStroke = Instance.new("UIStroke")
	labelStroke.Color = INK
	labelStroke.Thickness = 2
	labelStroke.Parent = label

	local bar = { holder = holder, fill = fill, label = label, value = 0 } :: any
	local tween: Tween? = nil
	function bar.set(v: number, animate: boolean?)
		v = math.clamp(if v ~= v then 0 else v, 0, 1)
		bar.value = v
		if tween then
			tween:Cancel()
			tween = nil
		end
		fill.Visible = v > 0
		local goal = UDim2.fromScale(v, 1)
		if animate and v > 0 and not UIMotion.reduced then
			local t = TweenService:Create(
				fill,
				TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
				{ Size = goal }
			)
			tween = t
			t:Play()
		else
			fill.Size = goal
		end
	end
	function bar.flash()
		if UIMotion.reduced then
			return
		end
		shine.Position = UDim2.fromScale(-0.3, 0)
		shine.BackgroundTransparency = 0.35
		TweenService:Create(
			shine,
			TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
			{ Position = UDim2.fromScale(1, 0), BackgroundTransparency = 1 }
		):Play()
	end
	return bar :: Bar
end

return UIBar
