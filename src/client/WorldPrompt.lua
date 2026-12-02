--!strict
-- WORLD PROMPT (batch AD2): a small cartoon button floating in the 3D world above a buy point: a key cap ("F") and a short text (a price).
-- States: "ok" = green (#5CFF7A to #2FD45A), "no" = red (#FF5A4E to #E8473D), "max" = grey. It pops in with a small bounce (0.15 s),
-- shrinks away when hidden, bounces on accept() and wobbles on refuse() (about 4 beats in 0.35 s, the text blinks).
-- The prompt only draws and reports a tap (touch / click); the caller decides what a key press or a tap does and asks the server.
--   local p = WorldPrompt.new(parent, worldPosition, { key = "F", size = Vector2.new(300, 96), button = UDim2.fromOffset(170, 40) })
--   p.set("$156", "ok")   p.show(true)   p.accept()   p.refuse()   p.onTap = function() end   p.destroy()
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local UIMotion = require(script.Parent.UIMotion)

local WorldPrompt = {}

local INK = Color3.fromHex("14112B")
local CREAM = Color3.fromHex("FFF8EA")
local LOOK = {
	ok = { Color3.fromHex("5CFF7A"), Color3.fromHex("2FD45A") },
	no = { Color3.fromHex("FF5A4E"), Color3.fromHex("E8473D") },
	max = { Color3.fromHex("C9C4D6"), Color3.fromHex("9E98B0") },
}

export type Options = { key: string?, size: Vector2?, button: UDim2?, maxDistance: number? }
export type Prompt = {
	set: (text: string, state: string) -> (),
	show: (on: boolean) -> (),
	accept: () -> (),
	refuse: () -> (),
	destroy: () -> (),
	onTap: (() -> ())?,
	state: string,
	shown: boolean,
}

function WorldPrompt.new(parent: Instance, at: Vector3, opts: Options?): Prompt
	local o: Options = opts or {}
	local size = o.size or Vector2.new(190, 56)
	local anchor = Instance.new("Part")
	anchor.Name = "WorldPrompt"
	anchor.Anchored = true
	anchor.CanCollide, anchor.CanQuery, anchor.CanTouch, anchor.CastShadow = false, false, false, false
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = at
	anchor.Parent = parent
	local gui = Instance.new("BillboardGui")
	gui.Name = "Prompt"
	gui.Size = UDim2.fromOffset(size.X, size.Y)
	gui.AlwaysOnTop = true
	gui.Active = true
	gui.LightInfluence = 0
	gui.MaxDistance = o.maxDistance or 60
	gui.Enabled = false
	gui.ResetOnSpawn = false
	gui.Adornee = anchor
	gui.Parent = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui") -- a BillboardGui only takes clicks / taps from PlayerGui
	local button = Instance.new("TextButton")
	button.Name = "Button"
	button.Text = ""
	button.AutoButtonColor = false
	button.AnchorPoint = Vector2.new(0.5, 1)
	button.Position = UDim2.new(0.5, 0, 1, -2)
	button.Size = o.button or UDim2.new(1, -8, 1, -8)
	button.BackgroundColor3 = Color3.new(1, 1, 1)
	button.BorderSizePixel = 0
	button.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = button
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Thickness = 3
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = button
	local grad = Instance.new("UIGradient")
	grad.Rotation = 90
	grad.Parent = button
	local scale = Instance.new("UIScale")
	scale.Scale = 0
	scale.Parent = button
	local cap = Instance.new("TextLabel") -- the key cap
	cap.Name = "Key"
	cap.AnchorPoint = Vector2.new(0, 0.5)
	cap.Position = UDim2.new(0, 6, 0.5, 0)
	cap.Size = UDim2.new(0.82, 0, 0.82, 0)
	cap.SizeConstraint = Enum.SizeConstraint.RelativeYY
	cap.BackgroundColor3 = CREAM
	cap.BorderSizePixel = 0
	cap.Font = Enum.Font.LuckiestGuy
	cap.TextScaled = true
	cap.TextColor3 = INK
	cap.Text = o.key or "F"
	cap.Parent = button
	local capCorner = Instance.new("UICorner")
	capCorner.CornerRadius = UDim.new(0.3, 0)
	capCorner.Parent = cap
	local capStroke = Instance.new("UIStroke")
	capStroke.Color = INK
	capStroke.Thickness = 2
	capStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	capStroke.Parent = cap
	local label = Instance.new("TextLabel")
	label.Name = "Text"
	label.BackgroundTransparency = 1
	label.AnchorPoint = Vector2.new(1, 0.5)
	label.Position = UDim2.new(1, -10, 0.5, 1)
	label.Size = UDim2.new(1, -56, 0.78, 0)
	label.Font = Enum.Font.LuckiestGuy
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.Text = ""
	label.Parent = button
	local labelStroke = Instance.new("UIStroke")
	labelStroke.Color = INK
	labelStroke.Thickness = 2.5
	labelStroke.Parent = label

	local self = { state = "ok", shown = false, onTap = nil } :: any
	local home = button.Position
	local wobble: RBXScriptConnection? = nil
	local function stopWobble()
		if wobble then
			wobble:Disconnect()
			wobble = nil
		end
		button.Rotation = 0
		button.Position = home
		label.TextTransparency = 0
	end

	function self.set(text: string, state: string)
		local look = LOOK[state] or LOOK.ok
		self.state = state
		label.Text = text
		grad.Color = ColorSequence.new(look[1], look[2])
	end

	function self.show(on: boolean)
		if self.shown == on then
			return
		end
		self.shown = on
		stopWobble()
		if on then
			gui.Enabled = true
			if UIMotion.reduced then
				scale.Scale = 1
			else
				scale.Scale = 0.4
				TweenService:Create(scale, TweenInfo.new(0.15, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
			end
		else
			local t = TweenService:Create(scale, TweenInfo.new(if UIMotion.reduced then 0 else 0.1), { Scale = 0 })
			t.Completed:Once(function()
				if not self.shown then
					gui.Enabled = false
				end
			end)
			t:Play()
		end
	end

	-- a purchase went through: one happy bounce
	function self.accept()
		stopWobble()
		if UIMotion.reduced then
			return
		end
		scale.Scale = 1.25
		TweenService:Create(scale, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	end

	-- refused: wobble sideways with a little twist, about 4 beats in 0.35 s; the text blinks
	function self.refuse()
		stopWobble()
		if UIMotion.reduced then
			label.TextTransparency = 0.5
			task.delay(0.2, function()
				label.TextTransparency = 0
			end)
			return
		end
		local t0 = os.clock()
		wobble = RunService.RenderStepped:Connect(function()
			local u = (os.clock() - t0) / 0.35
			if u >= 1 then
				stopWobble()
				return
			end
			local s = math.sin(u * math.pi * 8) * (1 - u)
			button.Position = home + UDim2.fromOffset(s * 9, 0)
			button.Rotation = s * 7
			label.TextTransparency = if math.sin(u * math.pi * 8) > 0 then 0.45 else 0
		end)
	end

	function self.destroy()
		stopWobble()
		gui:Destroy()
		anchor:Destroy()
	end

	button.Activated:Connect(function()
		if self.shown and self.onTap then
			self.onTap()
		end
	end)
	self.set("", "ok")
	return self :: Prompt
end

return WorldPrompt
