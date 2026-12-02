--!strict
-- NOTICE CARD (batch PK1): what another player just did (secret shot, a big mark), told by the server (server/Notices). A small card at the
-- top of the screen for 3 seconds (at most 3 waiting) and a system line in the chat. The text comes from the server as it is shown.
local Players = game:GetService("Players")
local TextChatService = game:GetService("TextChatService")
local TweenService = game:GetService("TweenService")
local UIStyle = require(script.Parent.UIStyle)

local NoticeCard = {}

local SHOW, FADE, MAX_QUEUE, MAX_LEN = 3, 0.2, 3, 140
local queue: { string } = {}
local running = false
local gui: ScreenGui? = nil
NoticeCard.shown = 0 -- [DEV] cards shown so far

local function build(): (Frame, TextLabel, UIStroke)
	local g = Instance.new("ScreenGui")
	g.Name = "KKE_Notice"
	g.ResetOnSpawn = false
	g.IgnoreGuiInset = true
	g.DisplayOrder = 40
	g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	gui = g
	local card = Instance.new("Frame")
	card.Name = "Card"
	card.AnchorPoint = Vector2.new(0.5, 0)
	card.Position = UDim2.new(0.5, 0, 0, 150)
	card.Size = UDim2.new(0.46, 0, 0, 46)
	card.BackgroundColor3 = UIStyle.C.panel
	card.Visible = false
	card.Parent = g
	UIStyle.corner(card, 14)
	local stroke = UIStyle.stroke(card, 4)
	local limit = Instance.new("UISizeConstraint")
	limit.MinSize = Vector2.new(300, 46)
	limit.MaxSize = Vector2.new(760, 46)
	limit.Parent = card
	local label = UIStyle.text(card, "", 20, UIStyle.C.goldLight)
	label.Size = UDim2.new(1, -24, 1, -10)
	label.Position = UDim2.fromOffset(12, 5)
	label.TextScaled = true
	label.TextWrapped = true
	local size = Instance.new("UITextSizeConstraint")
	size.MaxTextSize = 20
	size.MinTextSize = 10
	size.Parent = label
	return card, label, stroke
end

local card: Frame, label: TextLabel, stroke: UIStroke

local function run()
	running = true
	if not gui then
		card, label, stroke = build()
	end
	local textStroke = label:FindFirstChildOfClass("UIStroke")
	while #queue > 0 do
		local text = table.remove(queue, 1) :: string
		label.Text = text
		card.BackgroundTransparency, label.TextTransparency, stroke.Transparency = 1, 1, 1
		if textStroke then
			textStroke.Transparency = 1
		end
		card.Visible = true
		NoticeCard.shown += 1
		local info = TweenInfo.new(FADE)
		for _, goal in ipairs({ 0, 1 }) do
			TweenService:Create(card, info, { BackgroundTransparency = if goal == 0 then 0.08 else 1 }):Play()
			TweenService:Create(label, info, { TextTransparency = goal }):Play()
			TweenService:Create(stroke, info, { Transparency = goal }):Play()
			if textStroke then
				TweenService:Create(textStroke, info, { Transparency = goal }):Play()
			end
			task.wait(if goal == 0 then SHOW - FADE else FADE)
		end
		card.Visible = false
	end
	running = false
end

function NoticeCard.push(text: string)
	if #queue >= MAX_QUEUE then
		return
	end
	table.insert(queue, text)
	if not running then
		task.spawn(run)
	end
end

function NoticeCard.init(remotes: Instance)
	local note = remotes:WaitForChild("Notice", 10)
	if not note or not note:IsA("RemoteEvent") then
		return
	end
	note.OnClientEvent:Connect(function(text: any)
		if typeof(text) ~= "string" or #text == 0 or #text > MAX_LEN then
			return
		end
		NoticeCard.push(text)
		local channels = TextChatService:FindFirstChild("TextChannels")
		local general = channels and channels:FindFirstChild("RBXGeneral")
		if general and general:IsA("TextChannel") then
			general:DisplaySystemMessage(text)
		end
	end)
end

return NoticeCard
