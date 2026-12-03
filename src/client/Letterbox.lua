--!strict
-- KICK FILM DRESSING (batch AC7): two black bars at the top and bottom of the screen while the kick is filmed, and a white flash.
--   Letterbox.show()  bars slide in over 0.15 s (each 9% of the screen height, 7% on a small screen)
--   Letterbox.hide()  bars slide out over 0.25 s
--   Letterbox.flash() the whole screen flashes white and fades over 0.35 s
-- With Reduce motion the bars appear and disappear at once and the flash is skipped.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UIMotion = require(script.Parent.UIMotion)

local Letterbox = {}

local gui: ScreenGui? = nil
local top: Frame, bottom: Frame, white: Frame

local function build()
	if gui then
		return
	end
	local g = Instance.new("ScreenGui")
	g.Name = "KKELetterbox"
	g.IgnoreGuiInset = true
	g.ResetOnSpawn = false
	g.DisplayOrder = 40
	g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	gui = g
	local function bar(anchorY: number): Frame
		local f = Instance.new("Frame")
		f.BackgroundColor3 = Color3.new(0, 0, 0)
		f.BorderSizePixel = 0
		f.AnchorPoint = Vector2.new(0, anchorY)
		f.Position = UDim2.fromScale(0, anchorY)
		f.Size = UDim2.fromScale(1, 0)
		f.Parent = g
		return f
	end
	top, bottom = bar(0), bar(1)
	white = Instance.new("Frame")
	white.BackgroundColor3 = Color3.new(1, 1, 1)
	white.BorderSizePixel = 0
	white.Size = UDim2.fromScale(1, 1)
	white.BackgroundTransparency = 1
	white.Visible = false
	white.Parent = g
end

local function height(): number
	local camera = workspace.CurrentCamera
	return if camera and camera.ViewportSize.Y < 520 then 0.07 else 0.09
end

local function slide(to: number, seconds: number)
	build()
	local goal = { Size = UDim2.fromScale(1, to) }
	if UIMotion.reduced then
		top.Size, bottom.Size = goal.Size, goal.Size
		return
	end
	local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(top, info, goal):Play()
	TweenService:Create(bottom, info, goal):Play()
end

function Letterbox.show()
	slide(height(), 0.15)
end

function Letterbox.hide()
	slide(0, 0.25)
end

function Letterbox.flash()
	build()
	if UIMotion.reduced then
		return
	end
	white.BackgroundTransparency = 0
	white.Visible = true
	local tween = TweenService:Create(white, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 })
	tween.Completed:Connect(function()
		white.Visible = false
	end)
	tween:Play()
end

return Letterbox
