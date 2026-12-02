--!strict
-- PITCH CUT (batch AC9): right after the Discovery scene closes with its white flash, the camera cuts to a fixed view of the player's own
-- pitch, the new footballer pops up on its pad with a 3D dust burst and a "NEW!" tag for 1.2 s, then the camera glides back to where it was.
-- The character never moves. A tap, click or the space bar skips it. Client only: it uses the recruit data the kick result already carries.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local PlotView = require(script.Parent.PlotView)
local VfxKit = require(script.Parent.VfxKit)
local UIMotion = require(script.Parent.UIMotion)
local TeamConfig = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("TeamConfig"))

local PitchCut = {}

local HOLD = 1.2 -- seconds the pitch view stays
local BACK = 0.45 -- seconds of the glide back
local INK = Color3.fromHex("14112B")
local GOLD = Color3.fromHex("FFC83D")
local DUST = Color3.fromHex("FFF8EA")

local function ownPad(slot: number): BasePart?
	local folder = workspace:FindFirstChild("KKEPlots")
	if not folder then
		return nil
	end
	for _, plot in ipairs(folder:GetChildren()) do
		if plot:GetAttribute("Owner") == Players.LocalPlayer.UserId then
			local pad = plot:FindFirstChild("Pad" .. slot, true)
			return if pad and pad:IsA("BasePart") then pad else nil
		end
	end
	return nil
end

local function newTag(pad: BasePart): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "NewTag"
	gui.Size = UDim2.fromOffset(220, 90)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 7.2, 0)
	gui.AlwaysOnTop = true
	gui.Adornee = pad
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.LuckiestGuy
	label.Text = "NEW!"
	label.TextScaled = true
	label.TextColor3 = GOLD
	label.Rotation = -6
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Thickness = 4
	stroke.Parent = label
	label.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Scale = if UIMotion.reduced then 1 else 0.2
	scale.Parent = label
	if not UIMotion.reduced then
		TweenService:Create(scale, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	end
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	return gui
end

-- yields until the scene is over (at most HOLD + BACK seconds). Does nothing when the pad cannot be found.
function PitchCut.play(slot: number, rarity: number?)
	local pad = ownPad(slot)
	local camera = workspace.CurrentCamera
	if not pad or not camera then
		return
	end
	local fromCF, fromType = camera.CFrame, camera.CameraType
	local at = pad.Position
	-- fixed view from the open strip between the pitches and the kick zone (world +Z side of the pitch), above the fence and the gate
	local shot = CFrame.lookAt(at + Vector3.new(3, 12, 17), at + Vector3.new(0, 2.2, 0))
	local skipped = false
	local input = UserInputService.InputBegan:Connect(function(io: InputObject)
		local t = io.UserInputType
		if t == Enum.UserInputType.MouseButton1 or t == Enum.UserInputType.Touch or io.KeyCode == Enum.KeyCode.Space or io.KeyCode == Enum.KeyCode.ButtonA then
			skipped = true
		end
	end)
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = shot
	-- the footballer pops up on its pad, dust bursts around its feet, "NEW!" above its head
	-- batch AD1: the reward effect grows with the rarity: a 3D light pillar in the rarity colour, a ring spreading over the grass, chunky stars,
	-- and the footballer pops up with a stretch and squash
	local r = math.clamp(math.floor(rarity or 1), 1, #TeamConfig.Rarities)
	local color = TeamConfig.Rarities[r].color
	local k = 1 + 0.2 * (r - 1)
	PlotView.pop(pad, k)
	VfxKit.puffRing(at + Vector3.new(0, 0.4, 0), Vector3.yAxis, 1.2, if UIMotion.reduced then 5 else 9, 1.2 * k, 0.7, DUST)
	VfxKit.ring(at + Vector3.new(0, 0.35, 0), Vector3.yAxis, 1, 4.5 * k, 0.6, color, 0.22, 16)
	VfxKit.stars(at + Vector3.new(0, 2.5, 0), 4 + r * 2, 13 + 2 * r, 0.8 * k, 1.0, color:Lerp(Color3.fromHex("FFC83D"), 0.4))
	if VfxKit.Meshes:FindFirstChild("Pillar3") and not UIMotion.reduced then
		local pillar = VfxKit.mesh("Pillar3", color, Enum.Material.Neon, 0.35)
		local tall, wide, t = 22 * k, 2.4 * k, 0
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / 0.9, 0, 1)
			local w = wide * (if u < 0.15 then u / 0.15 else 1 - ((u - 0.15) / 0.85) ^ 2)
			pillar.Size = Vector3.new(math.max(w, 0.02), tall, math.max(w, 0.02))
			pillar.CFrame = CFrame.new(at + Vector3.new(0, tall / 2, 0))
			pillar.Transparency = 0.35 + 0.5 * u
			if u >= 1 then
				VfxKit.free(pillar)
				return true
			end
			return false
		end)
	end
	local tag = newTag(pad)
	local t = 0
	while t < HOLD and not skipped do
		t += RunService.RenderStepped:Wait()
		camera.CFrame = shot -- nothing else may move the camera during the hold
	end
	tag:Destroy()
	if skipped or UIMotion.reduced then
		camera.CFrame = fromCF
	else
		local t1 = 0
		while t1 < BACK and not skipped do
			t1 += RunService.RenderStepped:Wait()
			local a = TweenService:GetValue(math.clamp(t1 / BACK, 0, 1), Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
			camera.CFrame = shot:Lerp(fromCF, a)
		end
		camera.CFrame = fromCF
	end
	input:Disconnect()
	camera.CameraType = fromType
end

return PitchCut
