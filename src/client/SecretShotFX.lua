--!strict
-- SECRET SHOT, client show (batch AF3s): the banner "SECRET SHOT / <tier name> / 1 in N" and the server-wide chat line for tiers 3 and 4.
-- The tier comes from the server's kick result (outcome.secretTier); nothing here is sent back. Trail colour: BallTrail takes the tier colour
-- (client/init passes plan.trailTint); the ground impact is always level 5 (client/ImpactFX reads secretTier from BallSim.Contact).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")
local TweenService = game:GetService("TweenService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local SecretShot = require(KKE:WaitForChild("SecretShot"))

local SecretShotFX = {}

local SHOW = 3.2 -- seconds the banner stays
local gui: ScreenGui? = nil
local token = 0

local function line(parent: Instance, text: string, y: number, h: number, color: Color3, stroke: Color3): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.AnchorPoint = Vector2.new(0.5, 0)
	l.Position = UDim2.fromScale(0.5, y)
	l.Size = UDim2.fromScale(1, h)
	l.Font = Enum.Font.FredokaOne
	l.TextScaled = true
	l.Text = text
	l.TextColor3 = color
	local s = Instance.new("UIStroke")
	s.Thickness = 3
	s.Color = stroke
	s.Parent = l
	l.Parent = parent
	return l
end

-- the banner under the top of the screen; a new one replaces the old one
-- batch G5: big = the cutscene banner: larger, higher on the screen, and it keeps bouncing while it shows
function SecretShotFX.banner(tier: number, big: boolean?)
	local t = SecretShot.clean(tier)
	if t == 0 then
		return
	end
	local info = SecretShot.Tiers[t]
	token += 1
	local mine = token
	if gui then
		gui:Destroy()
	end
	local g = Instance.new("ScreenGui")
	g.Name = "KKESecretShot"
	g.ResetOnSpawn = false
	g.DisplayOrder = 40
	g.IgnoreGuiInset = true
	gui = g
	local box = Instance.new("Frame")
	box.BackgroundTransparency = 1
	box.AnchorPoint = Vector2.new(0.5, 0)
	box.Position = UDim2.fromScale(0.5, if big then 0.105 else 0.225) -- under the LUCK counter of the flight HUD
	box.Size = if big then UDim2.fromScale(0.7, 0.24) else UDim2.fromScale(0.46, 0.14) -- ends above the zone name that appears when the ball enters a club zone
	box.Parent = g
	local scale = Instance.new("UIScale")
	scale.Scale = 0.4
	scale.Parent = box
	local dark = Color3.fromRGB(22, 20, 34)
	local main = SecretShot.glow(t) -- a dark tier colour (HEAVEN BREAKER) is written in its edge colour so it reads on the sky
	line(box, "SECRET SHOT", 0, 0.26, Color3.new(1, 1, 1), dark)
	line(box, info.name, 0.26, 0.5, main, dark)
	line(box, SecretShot.oddsText(t), 0.78, 0.22, info.edge, dark)
	g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	TweenService:Create(scale, TweenInfo.new(0.28, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	if big then
		task.spawn(function()
			task.wait(0.3)
			local t0 = os.clock()
			while token == mine and gui == g and os.clock() - t0 < SHOW - 0.35 do
				local e = os.clock() - t0
				scale.Scale = 1 + 0.07 * math.abs(math.sin(e * 5.5)) * math.max(1 - e / SHOW, 0.3)
				box.Rotation = 1.5 * math.sin(e * 5.5)
				task.wait()
			end
		end)
	end
	task.delay(if big then SHOW + 0.8 else SHOW, function()
		if token ~= mine or gui ~= g then
			return
		end
		local out = TweenService:Create(scale, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = 0 })
		out:Play()
		out.Completed:Wait()
		if gui == g then
			gui = nil
		end
		g:Destroy()
	end)
end

-- server line for tiers 3 and 4: "<DisplayName> landed DRAGON WHEEL (1 in 1,000)" in the chat of everybody
function SecretShotFX.init(remotes: Instance)
	local note = remotes:WaitForChild("SecretNote", 10)
	if not note or not note:IsA("RemoteEvent") then
		return
	end
	note.OnClientEvent:Connect(function(displayName: any, tier: any)
		local t = SecretShot.clean(tier)
		if typeof(displayName) ~= "string" or t < SecretShot.AnnounceFrom then
			return
		end
		local channels = TextChatService:FindFirstChild("TextChannels")
		local general = channels and channels:FindFirstChild("RBXGeneral")
		if general and general:IsA("TextChannel") then
			general:DisplaySystemMessage(SecretShot.announceText(string.sub(displayName, 1, 40), t))
		end
	end)
end

return SecretShotFX
