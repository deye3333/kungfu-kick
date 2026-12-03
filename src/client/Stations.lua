--!strict
-- STATIONS (batch W1; training moved into the mini pitches in batch AA1), HUD side for the local player:
--   * TRAINING SPOT on the player's own mini pitch (walls, rings, labels and the drill itself are drawn by client/TrainingSpot).
--     Stepping into the neon ring starts training (server clock, 1 rep per second): the character glides onto the stance facing the wall and is locked there;
--     a big STOP button and a Level + XP bar show while training. Walking, leaving the ring or STOP ends it (the server checks ownership and distance).
--   * UPGRADE PAD behind the stance: standing on it shows the UPGRADE button (price and XP per rep of the next tier).
--   * SELL SPOT on the player's own pitch: red dashed ring; standing in it turns on sell mode in the Team panel and shows "SELL ALL COMMON".
-- The server decides everything (server/Training, server/Team); this module only draws and sends start / stop / upgrade / sell.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE.Econ)
local MapKit = require(KKE.MapKit)
local ItemKit = require(KKE.ItemKit)
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local PowerBar = require(script.Parent.PowerBar)
local TeamUI = require(script.Parent.TeamUI)
local SFX = require(script.Parent.SFX)
local GameUI = require(script.Parent.GameUI)
local TrainingSpot = require(script.Parent.TrainingSpot)
local NeonRings = require(script.Parent.NeonRings)
local IconData = require(script.Parent.IconData)
local TrainingTiers = require(KKE.TrainingTiers)

local UserInputService = game:GetService("UserInputService")
local WorldPrompt = require(script.Parent.WorldPrompt)
local TrainFeel = require(script.Parent.TrainFeel)
local UIBar = require(script.Parent.UIBar)
local TweenService = game:GetService("TweenService")
local Stations = {}

local C = UIStyle.C
local player = Players.LocalPlayer
local PLAZA_UP = 0.12
local TRAIN_COLOR = Color3.fromHex("39B6FF")
local PAD_COLOR = Color3.fromHex("4BE36A")
local SELL_COLOR = Color3.fromHex("E5383B")
local TAP_COLOR = Color3.fromHex("9B4DFF") -- purple of the x2 tap bonus
local currentTap: number? = nil -- id of the tap prompt on offer

local folder: Folder
local trainingAction: RemoteFunction
local trainButton: Frame, stopButton: Frame, upgradeButton: Frame, sellAllButton: Frame
local upgradeText: TextLabel
local xpHolder: Frame, xpFill: Frame, xpLabel: TextLabel
local floatLayer: Frame
local xpBar: any = nil
local busyKick = false
local stoppedByPlayer = false

local function attr(name: string): number
	local v = player:GetAttribute(name)
	return if typeof(v) == "number" then v else 0
end

local function rootPos(): Vector3?
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.Position else nil
end

-- dashed flat ring on the ground (simple ground marker made of thin flat segments)
local function dashedRing(x: number, d: number, radius: number, color: Color3, name: string)
	local model = Instance.new("Model")
	model.Name = name
	local count = math.max(12, math.floor(radius * 4))
	for i = 1, count do
		local a = (i / count) * math.pi * 2
		local seg = Instance.new("Part")
		seg.Anchored = true
		seg.CanCollide, seg.CanQuery, seg.CanTouch, seg.CastShadow = false, false, false, false
		seg.Material = Enum.Material.Neon
		seg.Color = color
		seg.Size = Vector3.new(radius * 2 * math.pi / count * 0.55, 0.06, 0.45)
		seg.CFrame = CFrame.new(x + math.cos(a) * radius, MapKit.GroundY + PLAZA_UP + 0.05, d + math.sin(a) * radius) * CFrame.Angles(0, -a + math.pi / 2, 0)
		seg.Parent = model
	end
	model.Parent = folder
	return model
end

local function billboard(x: number, y: number, d: number, width: number, height: number): TextLabel
	local anchor = Instance.new("Part")
	anchor.Anchored = true
	anchor.Transparency = 1
	anchor.CanCollide, anchor.CanQuery, anchor.CanTouch, anchor.CastShadow = false, false, false, false
	anchor.Size = Vector3.one
	anchor.Position = Vector3.new(x, y, d)
	anchor.Parent = folder
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(width, height)
	bb.AlwaysOnTop = true
	bb.MaxDistance = 110
	bb.Parent = anchor
	local label = UIStyle.text(bb, "", 20, C.white)
	label.Size = UDim2.fromScale(1, 1)
	return label
end

local function refreshLabels()
	local tier = math.clamp(math.floor(attr("GymTier")), 1, Econ.Train.TierMax)
	if tier >= Econ.Train.TierMax then
		upgradeText.Text = "MAX TIER"
	else
		local price = math.ceil(Econ.trainTierPrice(tier) * Econ.S(attr("Belt") + 1))
		upgradeText.Text = ("UPGRADE TO TIER %d · %s"):format(tier + 1, UIStyle.money(price))
	end
	local level = math.floor(attr("Up_Power"))
	local need = Econ.trainXpFor(level)
	local have = attr("TrainXp")
	xpLabel.Text = ("Level %d   %s / %s"):format(level, UIStyle.num(math.floor(have)), UIStyle.num(math.ceil(need)))
	local v = math.clamp(have / math.max(need, 1), 0, 1)
	if xpHolder.Visible and v > xpBar.value then -- the fill tweens to the new value, a flash runs along it, the bar bumps (batch AE1)
		xpBar.set(v, true)
		xpBar.flash()
		UIMotion.pop(xpHolder, 1.05, 0.2)
	else
		xpBar.set(v)
	end
end

local function floatText(text: string, color: Color3)
	local l = UIStyle.text(floatLayer, text, 26, color)
	l.AnchorPoint = Vector2.new(0.5, 0.5)
	l.Size = UDim2.fromOffset(260, 34)
	l.Position = UDim2.new(0.5, math.random(-60, 60), 0.5, 0)
	local t0 = os.clock()
	local conn: RBXScriptConnection
	conn = RunService.RenderStepped:Connect(function()
		local u = (os.clock() - t0) / 0.9
		if u >= 1 then
			conn:Disconnect()
			l:Destroy()
			return
		end
		l.Position = UDim2.new(0.5, l.Position.X.Offset, 0.5, -70 * (if UIMotion.reduced then 0.3 else 1) * u)
		l.TextTransparency = math.max(u * 1.4 - 0.4, 0)
	end)
end

local function invoke(what: string)
	task.spawn(function()
		local ok, okFlag, msg = pcall(function()
			return trainingAction:InvokeServer(what)
		end)
		if ok and typeof(msg) == "string" and msg ~= "" then
			TeamUI.say(msg)
		end
		if ok and okFlag and what == "upgrade" then
			SFX.play("buy")
			require(script.Parent.VfxKit).celebrate("upgrade")
		end
	end)
end

local function button(text: string, size: UDim2, pos: UDim2, color: Color3, onClick: () -> ()): (Frame, TextLabel)
	local holder, _, label = UIStyle.button(PowerBar.gui :: any, text, 22, { size = size, pos = pos, anchor = Vector2.new(0.5, 1), color = color, radius = 18, stroke = 5, shadow = 6 }, onClick)
	holder.Visible = false
	return holder, label
end

function Stations.setBusy(b: boolean)
	busyKick = b
end

-- LOCKED TRAINING (batch AC7 supplement): when the server starts the training, the local character glides onto the stance (about 0.35 s,
-- feet on the ground, facing the wall) and the movement controls are switched off (keyboard, thumbstick, jump, tap-to-move). The server also
-- zeroes WalkSpeed / jump and anchors the root, so the lock does not depend on this client. Only STOP TRAINING (or death) ends it.
local controls: any = nil
local function setControls(on: boolean)
	if controls == nil then
		local ok, module = pcall(function()
			return (require :: any)(player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule", 5))
		end)
		controls = if ok and module then module:GetControls() else false
	end
	if controls then
		if on then
			controls:Enable()
		else
			controls:Disable()
		end
	end
end

local function takeStance(cf: CFrame)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	local from = root.CFrame
	local goal = cf.Rotation + Vector3.new(cf.Position.X, root.Position.Y, cf.Position.Z)
	local t0 = os.clock()
	local conn: RBXScriptConnection
	conn = RunService.RenderStepped:Connect(function()
		local u = if UIMotion.reduced then 1 else math.clamp((os.clock() - t0) / 0.35, 0, 1)
		if root.Parent and not root.Anchored then
			root.AssemblyLinearVelocity = Vector3.zero
			root.CFrame = from:Lerp(goal, u * u * (3 - 2 * u))
		end
		if u >= 1 or not root.Parent or root.Anchored then
			conn:Disconnect()
		end
	end)
end

-- TRAINING CAMERA: while the local player trains, the camera sits close behind them so the player, the ball and the wall are all in view;
-- when training stops it eases back to where the normal camera was (about 0.3 seconds) and hands control back.
local camConn: RBXScriptConnection? = nil
local camOffset: CFrame? = nil -- the normal camera relative to the character's position when training started
local camFov: number? = nil -- field of view before training
Stations.viewSide = "" -- side chosen by TrainFeel.view for the running drill (read by tests)
-- batch AE1: a scripted three-quarter side view (client/TrainFeel.view): the kicking leg, the ball path and the wall's front face are all in
-- frame. Eases in over 0.35 s; on STOP it eases back and restores CameraType, CameraSubject and FieldOfView exactly.
local function trainingCamera(spot: CFrame?)
	local camera = workspace.CurrentCamera
	if camConn then
		camConn:Disconnect()
		camConn = nil
	end
	if spot then
		local at = rootPos()
		if camOffset == nil and at then
			camOffset = camera.CFrame.Rotation + (camera.CFrame.Position - at)
			camFov = camera.FieldOfView
		end
		local ignore: { Instance } = { folder }
		local drills = workspace:FindFirstChild("KKETraining")
		if drills then
			table.insert(ignore, drills)
		end
		if player.Character then
			table.insert(ignore, player.Character)
		end
		local goal, fov, side = TrainFeel.view(spot, TrainingTiers.Spot.WallAhead, ignore)
		Stations.viewSide = side
		local from, fromFov, t0 = camera.CFrame, camera.FieldOfView, os.clock()
		camera.CameraType = Enum.CameraType.Scriptable
		camConn = RunService.RenderStepped:Connect(function()
			local u = if UIMotion.reduced then 1 else math.clamp((os.clock() - t0) / TrainFeel.View.Ease, 0, 1)
			local e = u * u * (3 - 2 * u)
			camera.CameraType = Enum.CameraType.Scriptable
			camera.CFrame = from:Lerp(goal, e)
			camera.FieldOfView = fromFov + (fov - fromFov) * e
		end)
	elseif camOffset then
		local offset, from, t0 = camOffset, camera.CFrame, os.clock()
		local fromFov, backFov = camera.FieldOfView, camFov or 70
		camOffset, camFov = nil, nil
		camConn = RunService.RenderStepped:Connect(function()
			local u = math.clamp((os.clock() - t0) / 0.3, 0, 1)
			local at = rootPos()
			if at and not busyKick then
				local e = u * u * (3 - 2 * u)
				camera.CFrame = from:Lerp(offset.Rotation + (at + offset.Position), e)
				camera.FieldOfView = fromFov + (backFov - fromFov) * e
			end
			if u >= 1 or not at or busyKick then
				if camConn then
					camConn:Disconnect()
					camConn = nil
				end
				if not busyKick then
					camera.FieldOfView = backFov
					camera.CameraType = Enum.CameraType.Custom
					local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
					if hum then
						camera.CameraSubject = hum
					end
				end
			end
		end)
	end
end

-- big "LEVEL UP!" burst in the upper middle of the screen: pops in, holds, fades out (about 1.2 seconds in total)
local function levelUpBurst(gained: number)
	local holder = Instance.new("Frame")
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Size = UDim2.fromOffset(620, 120)
	holder.Position = UDim2.fromScale(0.5, 0.24)
	holder.ZIndex = 20
	holder.Parent = PowerBar.gui
	local title = UIStyle.text(holder, "LEVEL UP!", 62, C.goldLight)
	title.Size = UDim2.new(1, 0, 0, 76)
	title.ZIndex = 21
	local sub = UIStyle.text(holder, ("Kick Power +%d"):format(gained), 28, C.white)
	sub.Size = UDim2.new(1, 0, 0, 36)
	sub.Position = UDim2.fromOffset(0, 80)
	sub.ZIndex = 21
	for _, l in ipairs({ title, sub }) do
		local stroke = l:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Thickness = math.max(stroke.Thickness, if l == title then 6 else 4)
		end
	end
	UIMotion.pop(holder, 0.4, 0.28)
	SFX.play("tut_done")
	task.delay(0.85, function()
		local t0 = os.clock()
		local conn: RBXScriptConnection
		conn = RunService.RenderStepped:Connect(function()
			local u = (os.clock() - t0) / 0.35
			if u >= 1 then
				conn:Disconnect()
				holder:Destroy()
				return
			end
			for _, l in ipairs({ title, sub }) do
				l.TextTransparency = u
				local stroke = l:FindFirstChildOfClass("UIStroke")
				if stroke then
					stroke.Transparency = u
				end
			end
		end)
	end)
end

function Stations.init(remotes: Instance)
	trainingAction = remotes:WaitForChild("TrainingAction") :: RemoteFunction
	local setBusy = GameUI.setBusy -- a kick in progress hides every station button
	GameUI.setBusy = function(b: boolean)
		busyKick = b
		setBusy(b)
	end
	folder = Instance.new("Folder")
	folder.Name = "KKEStations"
	folder.Parent = workspace
	local st, sell = TrainingTiers.Spot, TrainingTiers.Sell -- the rings, the kiosk and the labels are drawn by client/TrainingSpot
	-- NEON MARKERS of the shared stand-in spots (the per-pitch ones are made by client/TrainingSpot). Each marker has exactly the size the code checks:
	-- Coach / Shop / Belt Up: a ring of radius MapKit.SpotOpen; the kick zone: its rectangle (Balance.KickZone).
	local SPOT_COLORS = { coach = Color3.fromHex("FFA53A"), shop = Color3.fromHex("FF8AD8"), temple = Color3.fromHex("FF7A1F") }
	for key, at in pairs(MapKit.Spots) do
		NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + NeonRings.up(0.14, 0), at.Z), MapKit.SpotOpen, SPOT_COLORS[key] or Color3.new(1, 1, 1))
	end
	-- (batch AD1: the kick pad has no neon frame any more; its five spot rings are drawn by the main client script, the pad edge is chalk)

	-- HUD (1280 x 720 design frame of the main HUD)
	trainButton = button("TRAIN", UDim2.fromOffset(260, 64), UDim2.new(0.5, 0, 1, -150), TRAIN_COLOR, function()
		stoppedByPlayer = false
		invoke("start")
	end)
	-- batch AE2: STOP TRAINING is a small pill at the bottom right, right above the streak pill, out of the middle band where the drill is shown
	local stopHolder, stopFace, stopLabel = UIStyle.button(PowerBar.gui :: any, "STOP TRAINING", 14, { size = UDim2.fromOffset(136, 34), pos = UDim2.new(1, -16, 1, -244), anchor = Vector2.new(1, 1), color = C.pink, radius = 17, stroke = 3, shadow = 3 }, function()
		stoppedByPlayer = true
		invoke("stop")
	end)
	stopHolder.Name = "StopTraining"
	stopHolder.Visible = false
	stopButton = stopHolder
	local _ = stopLabel
	if stopFace:IsA("GuiObject") then -- small hover feedback (the press feedback comes with UIStyle.button)
		stopFace.MouseEnter:Connect(function()
			if not UIMotion.reduced then
				UIMotion.scaleOf(stopHolder).Scale = 1.06
			end
		end)
		stopFace.MouseLeave:Connect(function()
			UIMotion.scaleOf(stopHolder).Scale = 1
		end)
	end
	-- batch AD2: PRESS F ONCE on the yellow disc to buy the next wall tier. The big bar at the bottom is gone; a small 3D prompt
	-- (client/WorldPrompt: key cap "F" + price) sits where the price line of the disc label was. Green = enough Cash: F buys, the button
	-- bounces. Red = not enough: F only makes the button wobble with the "deny" sound, nothing is sent. Grey "MAX" = top tier.
	-- The server still decides (own pitch, distance, Cash, 0.25 s between requests); a refusal from it wobbles the button too.
	upgradeButton, upgradeText = button("UPGRADE", UDim2.fromOffset(420, 64), UDim2.new(0.5, 0, 1, -150), PAD_COLOR, function() end) -- kept hidden (old handle)
	local padPrompt: any = nil
	local padPromptAt: Vector3? = nil
	local padState, lastPadBuy = "ok", 0
	local function padPress()
		if not padPrompt or not padPrompt.shown or padState == "max" then
			return
		end
		if padState == "no" then
			padPrompt.refuse()
			SFX.play("deny")
			return
		end
		local now = os.clock()
		if now - lastPadBuy < 0.3 then
			return -- short rest between purchases: no accidental double buy
		end
		lastPadBuy = now
		task.spawn(function()
			local ok, okFlag, msg = pcall(function()
				return trainingAction:InvokeServer("upgrade")
			end)
			if not ok or not padPrompt then
				return
			end
			if okFlag then
				padPrompt.accept()
				SFX.play("buy")
				require(script.Parent.VfxKit).celebrate("upgrade")
			else
				padPrompt.refuse()
				SFX.play("deny")
			end
			if typeof(msg) == "string" and msg ~= "" and msg ~= "Too fast." then
				TeamUI.say(msg)
			end
		end)
	end
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and input.KeyCode == Enum.KeyCode.F then
			padPress()
		end
	end)
	sellAllButton = button("SELL ALL COMMON", UDim2.fromOffset(320, 60), UDim2.new(0.5, 0, 1, -150), Color3.fromHex("FF9A3D"), function()
		TeamUI.send("sellCommon")
	end)
	-- batch AE2: the Level bar is the shared pill bar (client/UIBar): 20 design units tall, 34% of the screen wide (320 to 560), bottom centre
	xpBar = UIBar.new(PowerBar.gui :: any, { name = "LevelBar", size = UDim2.new(0.34, 0, 0, 20), pos = UDim2.new(0.5, 0, 1, -168), anchor = Vector2.new(0.5, 1), height = 20, inset = 3, track = if UIStyle.Theme == "Cartoon" then C.barBack else C.panel, fill = if UIStyle.Theme == "Cartoon" then C.barFill else TRAIN_COLOR, fill2 = if UIStyle.Theme == "Cartoon" then C.barFill2 else nil, textSize = 13 })
	xpHolder = xpBar.holder
	xpHolder.Visible = false
	xpFill = xpBar.fill
	xpLabel = xpBar.label
	local limit = Instance.new("UISizeConstraint")
	limit.MinSize, limit.MaxSize = Vector2.new(320, 20), Vector2.new(560, 20)
	limit.Parent = xpHolder
	floatLayer = Instance.new("Frame")
	floatLayer.BackgroundTransparency = 1
	floatLayer.Size = UDim2.fromOffset(300, 200)
	floatLayer.AnchorPoint = Vector2.new(0.5, 0.5)
	floatLayer.Position = UDim2.fromScale(0.5, 0.42)
	floatLayer.Parent = PowerBar.gui

	for _, name in ipairs({ "GymTier", "TrainXp", "Up_Power", "Belt" }) do
		player:GetAttributeChangedSignal(name):Connect(refreshLabels)
	end
	local lastLevel = math.floor(attr("Up_Power"))
	player:GetAttributeChangedSignal("Up_Power"):Connect(function()
		local level = math.floor(attr("Up_Power"))
		if level > lastLevel and player:GetAttribute("Training") == true then -- level-up burst, and the Power number on the HUD jumps
			levelUpBurst(level - lastLevel)
			UIMotion.pop(xpHolder, 1.15, 0.25)
			PowerBar.popPower()
		end
		lastLevel = level
	end)
	-- "+XP" pops on the Hit frame of the drill (the foot meets the ball), which is the moment the server's rep lands
	TrainingSpot.onHit = function()
		-- batch AE1: the "+XP" text is now a 3D pop beside the wall impact (client/TrainFeel.xpPop, fired by client/TrainingSpot on the Wall frame)
	end
	-- TAP BONUS (batch AC7): the server offers a prompt (id, seconds); a big round purple button shows beside the character.
	-- Tapping it sends the id back; the server decides. Reduce motion: the button does not bounce.
	local tapHolder: Frame, tapFace: any, tapLabel: TextLabel
	tapHolder, tapFace, tapLabel = UIStyle.button(PowerBar.gui :: any, "x2", 44, { size = UDim2.fromOffset(132, 132), pos = UDim2.new(0.5, 300, 0.5, 0), anchor = Vector2.new(0.5, 0.5), color = TAP_COLOR, radius = 66, stroke = 6, shadow = 7 }, function()
		local id = currentTap
		if not id then
			return
		end
		currentTap = nil
		tapHolder.Visible = false
		task.spawn(function()
			local ok, okFlag = pcall(function()
				return trainingAction:InvokeServer("tap", id)
			end)
			if ok and okFlag then
				floatText("x2!", TAP_COLOR)
				SFX.play("upgrade")
			end
		end)
	end)
	tapHolder.Visible = false
	tapLabel.Text = "x2"
	-- batch AC13 (reference sheet): round purple button, white pointing hand, yellow "x2" with an ink outline in the lower right corner
	tapLabel.FontFace = Font.fromEnum(Enum.Font.LuckiestGuy)
	tapLabel.TextSize = 40
	tapLabel.TextColor3 = Color3.fromHex("FFE14D")
	tapLabel.TextXAlignment = Enum.TextXAlignment.Right
	tapLabel.Size = UDim2.fromScale(0.5, 0.36)
	tapLabel.Position = UDim2.fromScale(0.46, 0.6)
	tapLabel.ZIndex = 4
	if not tapLabel:FindFirstChildOfClass("UIStroke") then
		UIStyle.stroke(tapLabel, 3)
	end
	local tapIcon = IconData.new(tapFace, "hand", 86) -- shown at once: the hand of icon sheet Q
	tapIcon.AnchorPoint = Vector2.new(0.5, 0.5)
	tapIcon.Position = UDim2.fromScale(0.44, 0.44)
	tapIcon.ZIndex = 3
	task.spawn(function() -- the new white hand (blender\build_hand3.py) replaces it once its image has really loaded
		local HAND = "rbxassetid://89861523207907"
		local probe = Instance.new("ImageLabel") -- PreloadAsync needs an Instance to report a real status
		probe.Image = HAND
		pcall(function()
			game:GetService("ContentProvider"):PreloadAsync({ probe }, function(_, status)
				if status == Enum.AssetFetchStatus.Success then
					tapIcon.Image = HAND
					tapIcon.ImageRectOffset, tapIcon.ImageRectSize = Vector2.zero, Vector2.zero
					tapIcon:SetAttribute("NewHand", true)
				end
			end)
		end)
	end)
	local tapEvent = remotes:WaitForChild("TrainingTap") :: RemoteEvent
	tapEvent.OnClientEvent:Connect(function(id: any, window: any)
		if typeof(id) ~= "number" or typeof(window) ~= "number" then
			return
		end
		currentTap = id
		tapHolder.Visible = true
		SFX.play("tut_pop")
		task.spawn(function()
			local t0 = os.clock()
			while currentTap == id and os.clock() - t0 < window do
				if not UIMotion.reduced then
					UIMotion.pop(tapHolder, 1.14, 0.3)
				end
				task.wait(0.36)
			end
			if currentTap == id then
				currentTap = nil
				tapHolder.Visible = false
			end
		end)
	end)
	player:GetAttributeChangedSignal("Training"):Connect(function()
		if player:GetAttribute("Training") ~= true then -- stopping cancels the prompt
			currentTap = nil
			tapHolder.Visible = false
		end
	end)
	player:GetAttributeChangedSignal("Training"):Connect(function()
		local cf = TrainingSpot.mine()
		if cf and player:GetAttribute("Training") == true then
			setControls(false)
			takeStance(cf)
			trainingCamera(cf)
		else
			setControls(true)
			trainingCamera(nil)
		end
	end)
	refreshLabels()
	-- a server hands out TeamConfig.MaxPlots pitches; a player beyond that gets a notice instead of a pitch
	local function noPitch()
		if player:GetAttribute("NoPitch") == true then
			TeamUI.say("This server has no free pitch (5 players). You can still kick; join another server to own a pitch.")
		end
	end
	player:GetAttributeChangedSignal("NoPitch"):Connect(noPitch)
	task.delay(4, noPitch)

	-- watcher: which ring is the player standing in
	local wasInRing = false
	local wasOnPad = false
	local padPending = false -- the player stepped onto the disc and the purchase has not been answered yet
	local lastPadTry = 0
	local lastAutoStart = 0
	task.spawn(function()
		while true do
			task.wait(0.15)
			local pos = rootPos()
			local training = player:GetAttribute("Training") == true
			local inTrain, onPad, inSell = false, false, false
			local spot, spotIndex = TrainingSpot.mine() -- the spot on the local player's own pitch (nil until a pitch is assigned)
			if pos and not busyKick then
				if spot then
					local stance = spot.Position
					local pad = (spot * CFrame.new(0, 0, st.PadBack)).Position
					inTrain = Vector3.new(pos.X - stance.X, 0, pos.Z - stance.Z).Magnitude <= st.Radius
					onPad = Vector3.new(pos.X - pad.X, 0, pos.Z - pad.Z).Magnitude <= st.PadRadius + 0.8 -- batch AD2: standing on the disc (the server allows PadReach + 1.5)
				end
				local sellAt = if spotIndex then TrainingTiers.sellPosition(spotIndex) else nil
				inSell = sellAt ~= nil and Vector3.new(pos.X - sellAt.X, 0, pos.Z - sellAt.Z).Magnitude <= sell.Radius
			end
			-- stepping into the ring starts training at once; retried about once a second until the server agrees (it may see the character a moment later).
			-- Pressing STOP keeps it stopped until the player leaves the ring or presses TRAIN. Leaving the ring stops it (server check).
			if not inTrain then
				stoppedByPlayer = false
			elseif not training and not stoppedByPlayer and os.clock() - lastAutoStart > 1 then
				lastAutoStart = os.clock()
				invoke("start")
			end
			-- (batch AD1: standing on the disc buys nothing; see the HOLD-TO-BUY prompt above)
			local _ = padPending, lastPadTry
			wasOnPad = onPad
			wasInRing = inTrain
			trainButton.Visible = inTrain and not training
			stopButton.Visible = training
			xpHolder.Visible = inTrain or training
			-- batch AD2: the [F] prompt above the disc: shown while standing on it, colour by Cash, updated every tick
			local tierNow = math.max(attr("GymTier"), 1)
			local showPad = onPad and not training and spot ~= nil
			if showPad and spot then
				local at = (spot * CFrame.new(0, 0, st.PadBack)).Position + Vector3.new(0, 4.6, 0)
				if not padPrompt or padPromptAt ~= at then
					if padPrompt then
						padPrompt.destroy()
					end
					padPrompt = WorldPrompt.new(folder, at, { key = "F", size = Vector2.new(300, 96), button = UDim2.fromOffset(150, 38) })
					padPrompt.onTap = padPress
					padPromptAt = at
				end
				if tierNow >= Econ.Train.TierMax then
					padState = "max"
					padPrompt.set("MAX", "max")
				else
					local price = math.ceil(Econ.trainTierPrice(tierNow) * Econ.S(attr("Belt") + 1))
					local stats = player:FindFirstChild("leaderstats")
					local cash = stats and stats:FindFirstChild("Cash")
					padState = if cash and cash:IsA("NumberValue") and cash.Value >= price then "ok" else "no"
					padPrompt.set(UIStyle.money(price), padState)
				end
			end
			if padPrompt then
				padPrompt.show(showPad)
			end
			TrainingSpot.setPadPrompt(showPad)
			upgradeButton.Visible = false
			sellAllButton.Visible = inSell
			if TeamUI.sellMode ~= inSell then
				TeamUI.sellMode = inSell
				if inSell then
					TeamUI.say("Sell spot: pick a spare player in the BAG, or sell all Common")
					TeamUI.show("team", true)
				end
			end
		end
	end)
end

return Stations
