--!strict
-- TUTORIAL FOR THE FIRST 3 KICKS, visual part (batch Q). Teaches through play itself: no screen-blocking panel, no locked controls, no pausing the game.
-- Only ONE short Coach prompt at a time, in a single shared bubble; the target is circled by a gold outline ring that gently grows and shrinks
-- (with Reduce motion on, the ring stays still). The bubble does not block touches on what lies beneath, except the "Skip" button itself.
-- The step is decided by the SERVER (Attribute TutStep: 1, 4, 5, 7, 0 = done; TutFinale goes up by 1 when it has just been finished properly);
-- this module only derives sub-steps from what is happening on the client: S2 = holding the button on the first kick, S6 = the Dojo panel is open.
-- While the ball is flying, or the Discovery screen, the result card or the WELCOME BACK card is showing, the bubble is hidden.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE:WaitForChild("Econ"))
local UILayout = require(script.Parent.UILayout)
local SFX = require(script.Parent.SFX)
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local IconData = require(script.Parent.IconData)
local PowerBar = require(script.Parent.PowerBar)
local TeamUI = require(script.Parent.TeamUI)
local GameUI = require(script.Parent.GameUI)
local TrainingSpot = require(script.Parent.TrainingSpot)

local Tutorial = {}

local C = UIStyle.C
local player = Players.LocalPlayer
-- the line for each step
Tutorial.Lines = {
	[1] = "Step into a white ring on the kick pad, then hold the mouse",
	[2] = "Release when the marker nears the top!",
	[3] = "Players on the pitch earn Cash every second", -- shown inside the Discovery screen (TeamUI.reveal)
	[4] = "Kick again. Nearer the top, the ball flies farther",
	[41] = "Perfect! Now do that one more time", -- S4 when kick 1 was a Perfect
	[5] = "Follow the arrow to the Training Wall on your pitch",
	[6] = "Stand in the ring to train Kick Power",
	[7] = "Kick Power up! Back to the kick pad, pass more Marks!",
	[8] = "Great! Marks you pass pay Cash. Next goal is on this line",
}
Tutorial.FinaleSeconds = 4

local root: Frame
local bubble: Frame, label: TextLabel, skip: TextButton, tip: Frame, tap: TextButton
local ring: Frame, ringScale: UIScale, ringTween: Tween
local action: RemoteFunction
local phase = "idle" -- idle | hold | busy (reported by KKEClient: holding the button, kick playing out)
local shown = 0 -- step currently shown (0 = hidden)
local preview: number? = nil -- /kk tut step n: visual preview only
local previewUntil = 0
local finaleUntil = 0
local guided = false
local kickStep = 0
local noteShown = false

local function attr(name: string): number
	local v = player:GetAttribute(name)
	return if typeof(v) == "number" then v else 0
end

-- position and size of an element in the root frame's coordinate space (1280 x 720 design units)
local function rectOf(obj: GuiObject): (Vector2, Vector2)
	local b = UILayout.metrics.b
	local origin = root.AbsolutePosition
	return (obj.AbsolutePosition - origin) / b, obj.AbsoluteSize / b
end

local function setRing(target: GuiObject?, round: boolean?)
	if not target or not target.Visible then
		ring.Visible = false
		return
	end
	local pos, size = rectOf(target)
	local pad = 8
	ring.Position = UDim2.fromOffset(pos.X + size.X / 2, pos.Y + size.Y / 2)
	ring.Size = UDim2.fromOffset(size.X + pad * 2, size.Y + pad * 2)
	local corner = ring:FindFirstChildOfClass("UICorner") :: UICorner
	corner.CornerRadius = if round then UDim.new(0.5, 0) else UDim.new(0, 20)
	ring.Visible = true
	if UIMotion.reduced then -- Reduce motion: the ring stays still
		ringTween:Pause()
		ringScale.Scale = 1
	elseif ringTween.PlaybackState ~= Enum.PlaybackState.Playing then
		ringTween:Play()
	end
end

-- place the bubble: anchor + position (design units), the pointer tip faces side ("right" | "down" | "up")
local function place(anchor: Vector2, x: number, y: number, side: string)
	bubble.AnchorPoint = anchor
	bubble.Position = UDim2.fromOffset(x, y)
	if side == "right" then
		tip.AnchorPoint, tip.Position = Vector2.new(0.5, 0.5), UDim2.new(1, 0, 0.5, 0)
	elseif side == "down" then
		tip.AnchorPoint, tip.Position = Vector2.new(0.5, 0.5), UDim2.new(0.75, 0, 1, 0)
	else
		tip.AnchorPoint, tip.Position = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0, 0)
	end
end

local function show(step: number, text: string)
	if shown == step and label.Text == text and bubble.Visible then
		return
	end
	local first = not bubble.Visible
	shown = step
	label.Text = text
	bubble.Visible = true
	tap.Visible = step == 8 -- final line: tapping the bubble closes it
	SFX.play("tut_pop") -- bubble appears or changes text
	UIMotion.pop(bubble, if first then 0.85 else 0.94, 0.18) -- appear / change text with UIMotion like the other panels
end

local function hide()
	if shown ~= 0 or bubble.Visible then
		shown = 0
		bubble.Visible = false
		ring.Visible = false
		tap.Visible = false
	end
end

local function powerCost(): number
	local level = attr("Up_Power")
	local belt = attr("Belt")
	return math.ceil(Econ.upgradeCost("Power", level) * Econ.S(belt + 1))
end

local function cashNow(): number
	local ls = player:FindFirstChild("leaderstats")
	local cash = ls and ls:FindFirstChild("Cash")
	return if cash and cash:IsA("NumberValue") then cash.Value else 0
end

-- one update tick (10 times per second): pick the step to show from the server state + what is happening on the client
local function update()
	local now = os.clock()
	local step = attr("TutStep")
	local kickHolder = PowerBar.kickHolder :: GuiObject
	local previewing = preview ~= nil and now < previewUntil
	if previewing then
		step = preview :: number
	elseif now < finaleUntil then
		step = 8
	end
	-- S7: arrow leading back to the kick zone (only when no panel is open and no kick is in progress); off in every other case
	local zone = Balance.KickZone
	local char = game:GetService("Players").LocalPlayer.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	local _ = hrp
	local onZone = game:GetService("Players").LocalPlayer:GetAttribute("KickSpot") ~= nil -- already holding a kick spot: no arrow
	local line = if (step == 7 or step == 1) and phase == "idle" and not TeamUI.isOpen("shop") and not onZone then Vector3.new(zone.X, 0, zone.SpotZ) else nil
	local spot = TrainingSpot.point() -- the training spot on the player's own mini pitch (nil until a pitch is assigned)
	-- step 5: the arrow leads to the Training Wall; steps 1 and 7: the middle of the kick zone; otherwise off
	GameUI.guideAt(if step == 5 and phase == "idle" and spot then Vector3.new(spot.X, 0, spot.Z) else line)
	if not TeamUI.dataReady() or (step == 0 and not previewing) then
		hide()
		return
	end
	if TeamUI.isOpen("welcome") then -- WELCOME BACK card is showing: wait until it closes before prompting
		hide()
		return
	end
	local shopOpen = TeamUI.isOpen("shop")
	local otherPanel = TeamUI.isOpen("team") or TeamUI.isOpen("book") or TeamUI.isOpen("store") or TeamUI.isOpen("temple") or TeamUI.isOpen("settings")
	if (otherPanel or (shopOpen and step ~= 5 and step ~= 7)) and not previewing then -- another panel is open (or the Dojo is open before the buy step): no prompt
		hide()
		return
	end
	-- S8: final line, circles the "Next" line on the HUD
	if step == 8 then
		if phase ~= "idle" and not previewing then
			hide()
			return
		end
		local chip = GameUI.nextChip()
		setRing(chip, false)
		place(Vector2.new(0.5, 0), 640, 150, "up")
		show(8, Tutorial.Lines[8])
		return
	end
	-- S2: holding the button on the first kick (bubble beside the power meter, not covering the timing guide on the right)
	if (step == 1 and phase == "hold") or (previewing and step == 2) then
		setRing(nil)
		place(Vector2.new(1, 0.5), 636, 330, "right")
		show(2, Tutorial.Lines[2])
		return
	end
	if phase ~= "idle" and not previewing then -- ball in flight, Discovery screen, result card
		hide()
		return
	end
	local kp, ks = rectOf(kickHolder)
	local besideKick = math.min(kp.X - 118, 1010) -- left of the Chi bar, above the 11-slot bar: does not cover the KICK button
	if step == 1 then
		setRing(kickHolder, true)
		place(Vector2.new(1, 0.5), besideKick, kp.Y + ks.Y / 2 - 20, "right")
		show(1, Tutorial.Lines[1])
	elseif step == 4 then
		setRing(nil)
		place(Vector2.new(1, 0.5), besideKick, kp.Y + ks.Y / 2 - 20, "right")
		show(4, if player:GetAttribute("TutPerfect") == true and step == 4 then Tutorial.Lines[41] else Tutorial.Lines[4])
	elseif previewing and step == 6 then
		-- S6: the Dojo panel is open, circle the buy button of the Kick Power row; the bubble sits in the empty strip above the panel
		setRing(nil) -- batch W1: Kick Power comes from training, there is no buy button to circle any more
		place(Vector2.new(0.5, 0.5), 680, 52, "down")
		show(6, Tutorial.Lines[6])
	elseif step == 5 then
		guided = true -- batch W1: the arrow leads to the Training Wall on the player's pitch (set at the top of update)
		setRing(nil)
		place(Vector2.new(1, 0.5), besideKick, kp.Y + ks.Y / 2 - 20, "right")
		show(5, Tutorial.Lines[5])
	elseif step == 7 then
		setRing(nil)
		if shopOpen then
			place(Vector2.new(0.5, 0.5), 680, 52, "down")
		else
			place(Vector2.new(1, 0.5), besideKick, kp.Y + ks.Y / 2 - 20, "right")
		end
		show(7, Tutorial.Lines[7])
	else
		hide()
	end
	if step ~= 5 then
		guided = false
	end
end

-- KKEClient reports: "hold" (holding the button), "busy" (released, kick playing out), "idle"
function Tutorial.phase(p: string)
	if p == "hold" then
		kickStep = attr("TutStep") -- step when the kick started (the server only changes step once the kick is settled, possibly before the Discovery screen)
	end
	phase = p
end

-- the S3 line in the first Discovery screen (asked for by TeamUI.reveal)
function Tutorial.revealLine(): string?
	if kickStep == 1 and not noteShown then -- only the first Discovery screen of kick 1
		noteShown = true
		return Tutorial.Lines[3]
	end
	return nil
end

-- /kk tut step n: preview the visuals of step n for 8 seconds, without changing the profile
function Tutorial.preview(step: number)
	preview, previewUntil = step, os.clock() + 8
end

function Tutorial.init(playerGui: Instance, remotes: Instance)
	action = remotes:WaitForChild("TutorialAction") :: RemoteFunction
	TeamUI.revealNote = Tutorial.revealLine -- the Discovery screen asks for the S3 line through this hook (TeamUI does not require this module back)
	local screen = Instance.new("ScreenGui")
	screen.Name = "KKETutorial"
	screen.ResetOnSpawn = false
	screen.IgnoreGuiInset = true
	screen.DisplayOrder = 7
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen.Parent = playerGui
	root = UILayout.root(screen)

	-- target ring: 3 px gold outline, gently grows and shrinks once per second
	ring = Instance.new("Frame")
	ring.Name = "Ring"
	ring.BackgroundTransparency = 1
	ring.AnchorPoint = Vector2.new(0.5, 0.5)
	ring.Visible = false
	ring.Parent = root
	local rc = Instance.new("UICorner")
	rc.Parent = ring
	local rs = Instance.new("UIStroke")
	rs.Thickness = 3
	rs.Color = C.gold
	rs.Parent = ring
	ringScale = Instance.new("UIScale")
	ringScale.Parent = ring
	ringTween = TweenService:Create(ringScale, TweenInfo.new(0.5, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Scale = 1.07 })

	-- Coach speech bubble: 36 px portrait, one line of 18 px text, small "Skip" text button; background #1B2440, 3 px #0B1020 outline, radius 14
	bubble = Instance.new("Frame")
	bubble.Name = "Bubble"
	bubble.BackgroundColor3 = C.panel
	bubble.BorderSizePixel = 0
	bubble.AutomaticSize = Enum.AutomaticSize.XY
	bubble.Active = false -- does not block touches on what lies beneath
	bubble.Visible = false
	bubble.ZIndex = 2
	bubble.Parent = root
	UIStyle.corner(bubble, 14)
	UIStyle.stroke(bubble, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft, padding.PaddingRight = UDim.new(0, 8), UDim.new(0, 10)
	padding.PaddingTop, padding.PaddingBottom = UDim.new(0, 6), UDim.new(0, 6)
	padding.Parent = bubble
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.VerticalAlignment = Enum.VerticalAlignment.Center
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, 10)
	list.Parent = bubble
	local face = Instance.new("Frame") -- Coach portrait on a gold background
	face.Name = "Coach"
	face.Size = UDim2.fromOffset(36, 36)
	face.BackgroundColor3 = C.gold
	face.BorderSizePixel = 0
	face.LayoutOrder = 1
	face.Parent = bubble
	UIStyle.corner(face, 10)
	IconData.new(face, "coach", 36).Size = UDim2.fromScale(1, 1)
	label = Instance.new("TextLabel")
	label.Name = "Line"
	label.BackgroundTransparency = 1
	label.FontFace = UIStyle.FACE
	label.TextSize = 18
	label.TextColor3 = if UIStyle.Theme == "Cartoon" then C.ink else C.white -- cream bubble in the cartoon theme
	label.AutomaticSize = Enum.AutomaticSize.X
	label.Size = UDim2.fromOffset(0, 36)
	label.LayoutOrder = 2
	label.Parent = bubble
	skip = Instance.new("TextButton")
	skip.Name = "Skip"
	skip.BackgroundTransparency = 1
	skip.FontFace = UIStyle.FACE
	skip.TextSize = 14
	skip.TextColor3 = if UIStyle.Theme == "Cartoon" then Color3.fromHex("6B6486") else C.sub
	skip.Text = "Skip"
	skip.AutoButtonColor = false
	skip.Size = UDim2.fromOffset(62, 36)
	skip.LayoutOrder = 3
	skip.Parent = bubble
	skip.Activated:Connect(function()
		preview = nil
		finaleUntil = 0
		hide()
		task.spawn(function()
			pcall(action.InvokeServer, action, "skip") -- if it fails the server still sees the tutorial as open; the next join shows it again
		end)
	end)
	-- pointer tip facing the target (a square rotated 45 degrees, under the bubble background)
	tip = Instance.new("Frame")
	tip.Name = "Tip"
	tip.Size = UDim2.fromOffset(16, 16)
	tip.Rotation = 45
	tip.BackgroundColor3 = C.panel
	tip.BorderSizePixel = 0
	tip.ZIndex = 1
	UIStyle.stroke(tip, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	-- tap layer covering the bubble for the final line (tap to close); other steps have no such layer so touches pass through
	tap = Instance.new("TextButton")
	tap.Name = "Tap"
	tap.Text = ""
	tap.BackgroundTransparency = 1
	tap.Visible = false
	tap.Activated:Connect(function()
		finaleUntil = 0
		preview = nil
		hide()
	end)
	-- the tip and the tap layer are not part of the bubble's horizontal row: they go in a separate overlay frame that follows the bubble
	local overlay = Instance.new("Frame")
	overlay.Name = "BubbleOverlay"
	overlay.BackgroundTransparency = 1
	overlay.ZIndex = 1
	overlay.Parent = root
	tip.Parent = overlay
	tap.Size = UDim2.fromScale(1, 1)
	tap.ZIndex = 5
	tap.Parent = overlay
	local function follow()
		overlay.Visible = bubble.Visible
		local b = UILayout.metrics.b
		overlay.Position = UDim2.fromOffset((bubble.AbsolutePosition.X - root.AbsolutePosition.X) / b, (bubble.AbsolutePosition.Y - root.AbsolutePosition.Y) / b)
		overlay.Size = UDim2.fromOffset(bubble.AbsoluteSize.X / b, bubble.AbsoluteSize.Y / b)
	end
	bubble:GetPropertyChangedSignal("AbsolutePosition"):Connect(follow)
	bubble:GetPropertyChangedSignal("AbsoluteSize"):Connect(follow)
	bubble:GetPropertyChangedSignal("Visible"):Connect(follow)

	player:GetAttributeChangedSignal("TutStep"):Connect(function()
		if attr("TutStep") == 1 then -- back to the first step (tutorial replay): the S3 line may show again
			noteShown = false
		elseif TeamUI.dataReady() then
			SFX.play("tut_done") -- a step was completed
		end
	end)
	player:GetAttributeChangedSignal("TutFinale"):Connect(function()
		finaleUntil = os.clock() + Tutorial.FinaleSeconds + 30 -- wait for the result card to close before counting the 4 seconds (see the loop below)
	end)
	task.spawn(function()
		local finaleShownAt: number? = nil
		while true do
			task.wait(0.1)
			if finaleUntil > 0 then -- the final line only counts its 4 seconds from when it actually appears (after the result card of kick 3)
				if shown == 8 and not finaleShownAt then
					local at = os.clock()
					finaleShownAt = at
					finaleUntil = at + Tutorial.FinaleSeconds
				elseif os.clock() >= finaleUntil then
					finaleUntil, finaleShownAt = 0, nil
				end
			else
				finaleShownAt = nil
			end
			local ok, err = pcall(update)
			if not ok then
				warn("[KKE] Tutorial:", err)
			end
		end
	end)
end

return Tutorial
