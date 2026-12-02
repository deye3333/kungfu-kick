--!strict
-- Shared UI motion: buttons sink when pressed, panels pop open, button groups slide out / in, counting numbers, shake, flash.
-- Uses TweenService; each (object, kind) has only one running tween, starting a new one cancels the old one.
-- No Instances created per frame. UIMotion.reduced = true drops the secondary motion (weak phones).
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")

local UIMotion = {}
UIMotion.reduced = false

local running: { [Instance]: { [string]: Tween } } = {}

function UIMotion.tween(obj: Instance, key: string, info: TweenInfo, goal: { [string]: any }): Tween
	local slot = running[obj]
	if not slot then
		slot = {}
		running[obj] = slot
		obj.Destroying:Once(function()
			running[obj] = nil
		end)
	end
	if slot[key] then
		slot[key]:Cancel()
	end
	local t = TweenService:Create(obj, info, goal)
	slot[key] = t
	t:Play()
	return t
end

-- an object's own UIScale (created once)
function UIMotion.scaleOf(obj: GuiObject): UIScale
	local s = obj:FindFirstChild("MotionScale")
	if not s then
		local n = Instance.new("UIScale")
		n.Name = "MotionScale"
		n.Parent = obj
		s = n
	end
	return s :: UIScale
end

-- pop: scale from `from` back to 1 with Back easing
function UIMotion.pop(obj: GuiObject, from: number, time: number?)
	local s = UIMotion.scaleOf(obj)
	if UIMotion.reduced then
		s.Scale = 1
		return
	end
	s.Scale = from
	UIMotion.tween(s, "scale", TweenInfo.new(time or 0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
end

-- Button with a hard shadow: hover scales to 1.05, pressing sinks the face into the shadow + 0.95, release springs back.
-- face: the button face (child of holder), depth: the shadow offset (px).
function UIMotion.pressable(holder: GuiObject, face: GuiButton, depth: number)
	local home = face.Position
	local s = UIMotion.scaleOf(holder)
	local fast = TweenInfo.new(0.06)
	local back = TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	face.MouseEnter:Connect(function()
		if not UIMotion.reduced then
			UIMotion.tween(s, "scale", TweenInfo.new(0.1), { Scale = 1.05 })
		end
	end)
	face.MouseLeave:Connect(function()
		UIMotion.tween(s, "scale", TweenInfo.new(0.1), { Scale = 1 })
		UIMotion.tween(face, "pos", fast, { Position = home })
	end)
	face.MouseButton1Down:Connect(function()
		UIMotion.tween(face, "pos", fast, { Position = home + UDim2.fromOffset(0, depth * 0.8) })
		UIMotion.tween(s, "scale", fast, { Scale = 0.95 })
	end)
	face.MouseButton1Up:Connect(function()
		UIMotion.tween(face, "pos", back, { Position = home })
		UIMotion.tween(s, "scale", back, { Scale = 1 })
	end)
end

-- Centre-screen panel: opens with scale 0.85 -> 1, Back easing, 0.2 s + the dark backdrop fading in; closes in 0.12 s.
function UIMotion.panel(panel: GuiObject, dim: GuiObject?, open: boolean)
	local s = UIMotion.scaleOf(panel)
	if open then
		panel.Visible = true
		s.Scale = if UIMotion.reduced then 1 else 0.85
		UIMotion.tween(s, "scale", TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
		if dim then
			dim.Visible = true
			dim.BackgroundTransparency = 1
			UIMotion.tween(dim, "fade", TweenInfo.new(0.2), { BackgroundTransparency = 0.45 })
		end
	else
		local t = UIMotion.tween(s, "scale", TweenInfo.new(0.12), { Scale = 0.85 })
		t.Completed:Once(function(state)
			if state == Enum.PlaybackState.Completed then
				panel.Visible = false
			end
		end)
		if dim then
			local d = UIMotion.tween(dim, "fade", TweenInfo.new(0.12), { BackgroundTransparency = 1 })
			d.Completed:Once(function(state)
				if state == Enum.PlaybackState.Completed then
					dim.Visible = false
				end
			end)
		end
	end
end

-- HUD group slides out to the nearest edge (away = offset when hidden) or slides in; delay staggers the groups coming in.
function UIMotion.slide(obj: GuiObject, home: UDim2, away: UDim2, show: boolean, delay: number?)
	local goal = if show then home else home + away
	if UIMotion.reduced then
		obj.Position = goal
		obj.Visible = show
		return
	end
	if show then
		obj.Visible = true
	end
	local info = TweenInfo.new(0.2, if show then Enum.EasingStyle.Back else Enum.EasingStyle.Quad, if show then Enum.EasingDirection.Out else Enum.EasingDirection.In, 0, false, delay or 0)
	local t = UIMotion.tween(obj, "pos", info, { Position = goal })
	if not show then
		t.Completed:Once(function(state)
			if state == Enum.PlaybackState.Completed then
				obj.Visible = false
			end
		end)
	end
end

-- number counting from `from` to `to` over `time` seconds (one Heartbeat connection, disconnects itself when done or when a new count starts)
local counting: { [TextLabel]: RBXScriptConnection } = {}
function UIMotion.count(label: TextLabel, from: number, to: number, fmt: (number) -> string, time: number?)
	if counting[label] then
		counting[label]:Disconnect()
		counting[label] = nil
	end
	if UIMotion.reduced or from == to then
		label.Text = fmt(to)
		return
	end
	local dur, t = time or 0.4, 0
	counting[label] = RunService.Heartbeat:Connect(function(dt)
		t += dt
		local a = math.clamp(t / dur, 0, 1)
		label.Text = fmt(from + (to - from) * (1 - (1 - a) ^ 3))
		if a >= 1 then
			counting[label]:Disconnect()
			counting[label] = nil
		end
	end)
end

-- horizontal shake (not enough Cash)
function UIMotion.shake(obj: GuiObject)
	local home = obj.Position
	local info = TweenInfo.new(0.05, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 3, true)
	obj.Position = home - UDim2.fromOffset(6, 0)
	local t = UIMotion.tween(obj, "shake", info, { Position = home + UDim2.fromOffset(6, 0) })
	t.Completed:Once(function()
		obj.Position = home
	end)
end

-- background flash (card just bought, Perfect zone)
function UIMotion.flash(obj: GuiObject, color: Color3, base: Color3)
	obj.BackgroundColor3 = color
	UIMotion.tween(obj, "flash", TweenInfo.new(0.35), { BackgroundColor3 = base })
end

return UIMotion
