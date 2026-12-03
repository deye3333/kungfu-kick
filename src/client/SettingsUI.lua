--!strict
-- SETTINGS PANEL (batch Q): the gear button at the bottom of the HUD's left button column opens the "SETTINGS" panel (same style as the Collection, 520 wide).
-- Every row is built by ONE shared function (SettingsUI.addRow): title, a short description line, control on the right; the audio batch only needs
-- extra addRow calls for the 2 volume sliders (SettingsUI.ROW_STEP and the height reset are already allowed for), no rebuilding of the panel.
-- Saving: remote SettingsAction(name, value); the client applies at once, the server confirms (on false it is reverted).
-- The server pushes saved values through Attribute "Set_<name>" (nil = the player has not chosen: use the default).
local Players = game:GetService("Players")
local GuiService = game:GetService("GuiService")
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local IconData = require(script.Parent.IconData)
local PowerBar = require(script.Parent.PowerBar)
local TeamUI = require(script.Parent.TeamUI)
local SFX = require(script.Parent.SFX)
local UILayout = require(script.Parent.UILayout)
local UserInputService = game:GetService("UserInputService")

local SettingsUI = {}

local C = UIStyle.C
local player = Players.LocalPlayer
local WIDTH = 520
SettingsUI.ROW_TOP, SettingsUI.ROW_STEP, SettingsUI.ROW_HEIGHT = 44, 84, 72
local rows = 0
local body: GuiObject
local action: RemoteFunction
local toggles: { [string]: (boolean) -> () } = {}
local values: { [string]: boolean } = { reduced = false, legend = false }

-- device default for "Reduce motion" (follow it if Roblox lets us read it, otherwise off)
local function deviceReduced(): boolean
	local ok, v = pcall(function()
		return (GuiService :: any).ReducedMotionEnabled
	end)
	return ok and v == true
end

local function apply(name: string, value: boolean)
	values[name] = value
	if name == "reduced" then
		UIMotion.reduced = value -- every module with motion reads this flag
	elseif name == "legend" then
		(PowerBar :: any).alwaysLegend = value
	end
	local set = toggles[name]
	if set then
		set(value)
	end
end

-- One settings row: title, description, and a control frame on the right (returns that frame to hold a toggle / button / slider).
function SettingsUI.addRow(title: string, desc: string, controlWidth: number): Frame
	local y = SettingsUI.ROW_TOP + rows * SettingsUI.ROW_STEP
	rows += 1
	local _, face = UIStyle.box(body, { size = UDim2.fromOffset(WIDTH - 44, SettingsUI.ROW_HEIGHT), pos = UDim2.fromOffset(22, y), color = C.panel2, radius = 16, stroke = 4 })
	TeamUI.T(face, title, 20, C.white, 16, 12, WIDTH - 44 - controlWidth - 40, 24)
	TeamUI.T(face, desc, 15, C.sub, 16, 38, WIDTH - 44 - controlWidth - 40, 20)
	local slot = Instance.new("Frame")
	slot.Name = "Control"
	slot.BackgroundTransparency = 1
	slot.AnchorPoint = Vector2.new(1, 0.5)
	slot.Position = UDim2.new(1, -14, 0.5, 0)
	slot.Size = UDim2.fromOffset(controlWidth, 44)
	slot.Parent = face
	return slot
end

-- on / off toggle for one setting name
local function addToggle(name: string, title: string, desc: string)
	local slot = SettingsUI.addRow(title, desc, 84)
	local holder, face = UIStyle.box(slot, { size = UDim2.fromOffset(84, 44), color = C.locked, radius = 22, stroke = 4 }, "TextButton")
	holder.Name = "Toggle_" .. name
	local knob = Instance.new("Frame")
	knob.Size = UDim2.fromOffset(32, 32)
	knob.AnchorPoint = Vector2.new(0, 0.5)
	knob.Position = UDim2.new(0, 6, 0.5, 0)
	knob.BackgroundColor3 = C.white
	knob.BorderSizePixel = 0
	knob.Parent = face
	UIStyle.corner(knob, 16)
	UIStyle.stroke(knob, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	toggles[name] = function(on: boolean)
		face.BackgroundColor3 = if on then C.green else C.locked
		knob.Position = if on then UDim2.new(1, -38, 0.5, 0) else UDim2.new(0, 6, 0.5, 0)
	end;
	(face :: TextButton).Activated:Connect(function()
		local want = not values[name]
		apply(name, want) -- apply at once
		task.spawn(function()
			local ok, saved = pcall(function()
				return action:InvokeServer(name, want)
			end)
			if not (ok and saved == true) and values[name] == want then
				apply(name, not want) -- server refused: revert
			end
		end)
	end)
	toggles[name](values[name])
end

-- volume slider 0..100% (5% steps) with a speaker icon: applied to the SoundGroup at once, only sent to the server on release
local sliders: { [string]: (number) -> () } = {}
local volumes: { [string]: number } = { sfxVol = SFX.Defaults.sfx, ambVol = SFX.Defaults.amb }
local function applyVolume(name: string, v: number)
	volumes[name] = v
	SFX.setVolume(if name == "sfxVol" then "sfx" else "amb", v)
	local set = sliders[name]
	if set then
		set(v)
	end
end
local function addSlider(name: string, title: string, desc: string)
	local slot = SettingsUI.addRow(title, desc, 236)
	IconData.new(slot, "speaker", 30).Position = UDim2.new(0, 0, 0.5, -15)
	local track = Instance.new("TextButton")
	track.Name = "Slider_" .. name
	track.Text = ""
	track.AutoButtonColor = false
	track.AnchorPoint = Vector2.new(0, 0.5)
	track.Position = UDim2.new(0, 38, 0.5, 0)
	track.Size = UDim2.fromOffset(150, 32)
	track.BackgroundTransparency = 1
	track.Parent = slot
	local rail = Instance.new("Frame")
	rail.AnchorPoint = Vector2.new(0, 0.5)
	rail.Position = UDim2.new(0, 0, 0.5, 0)
	rail.Size = UDim2.new(1, 0, 0, 12)
	rail.BackgroundColor3 = Color3.fromHex("141B33")
	rail.BorderSizePixel = 0
	rail.Parent = track
	UIStyle.corner(rail, 6)
	UIStyle.stroke(rail, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local fill = Instance.new("Frame")
	fill.Size = UDim2.fromScale(0.7, 1)
	fill.BackgroundColor3 = C.blue
	fill.BorderSizePixel = 0
	fill.Parent = rail
	UIStyle.corner(fill, 6)
	local knob = Instance.new("Frame")
	knob.AnchorPoint = Vector2.new(0.5, 0.5)
	knob.Position = UDim2.fromScale(0.7, 0.5)
	knob.Size = UDim2.fromOffset(22, 22)
	knob.BackgroundColor3 = C.white
	knob.BorderSizePixel = 0
	knob.Parent = track
	UIStyle.corner(knob, 11)
	UIStyle.stroke(knob, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local pct = TeamUI.T(slot, "70%", 16, C.white, 192, 0, 44, 44, Enum.TextXAlignment.Right)
	sliders[name] = function(v: number)
		fill.Size = UDim2.fromScale(v, 1)
		knob.Position = UDim2.fromScale(v, 0.5)
		pct.Text = ("%d%%"):format(math.floor(v * 100 + 0.5))
	end
	local dragging = false
	local function at(x: number)
		local v = math.clamp((x - track.AbsolutePosition.X) / math.max(track.AbsoluteSize.X, 1), 0, 1)
		v = math.floor(v * 20 + 0.5) / 20
		if v ~= volumes[name] then
			applyVolume(name, v) -- apply at once
		end
	end
	track.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			dragging = true
			at(input.Position.X)
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch) then
			at(input.Position.X)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch) then
			dragging = false
			local want = volumes[name]
			SFX.play("ui_click")
			task.spawn(function() -- only send when the slider is released
				pcall(function()
					return action:InvokeServer(name, want)
				end)
			end)
		end
	end)
	sliders[name](volumes[name])
end

-- UI SCALE (batch AE2): slider 60% to 120% in 5% steps (batch U1: was 140%), live preview while dragging, value label, RESET. The value is applied at once
-- (client/UILayout.setUserScale: every screen HUD root = automatic scale x this value; 3D world labels are not affected) and sent to the
-- server only when the drag ends. The drag is measured from where it started, so the slider does not run away while the UI resizes under it.
local uiScale = 1
local setScaleLook: ((number) -> ())? = nil
local function applyScale(v: number)
	uiScale = math.floor(math.clamp(v, 0.6, 1.2) * 20 + 0.5) / 20
	UILayout.setUserScale(uiScale)
	if setScaleLook then
		setScaleLook(uiScale)
	end
end
local function sendScale()
	local want = uiScale
	task.spawn(function()
		pcall(function()
			return action:InvokeServer("uiScale", want)
		end)
	end)
end
local function addScaleRow()
	local slot = SettingsUI.addRow("UI Scale", "Size of the HUD", 296)
	local track = Instance.new("TextButton")
	track.Name = "Slider_uiScale"
	track.Text = ""
	track.AutoButtonColor = false
	track.AnchorPoint = Vector2.new(0, 0.5)
	track.Position = UDim2.new(0, 0, 0.5, 0)
	track.Size = UDim2.fromOffset(150, 32)
	track.BackgroundTransparency = 1
	track.Parent = slot
	local rail = Instance.new("Frame")
	rail.AnchorPoint = Vector2.new(0, 0.5)
	rail.Position = UDim2.new(0, 0, 0.5, 0)
	rail.Size = UDim2.new(1, 0, 0, 12)
	rail.BackgroundColor3 = Color3.fromHex("141B33")
	rail.BorderSizePixel = 0
	rail.Parent = track
	UIStyle.corner(rail, 6)
	UIStyle.stroke(rail, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local fill = Instance.new("Frame")
	fill.BackgroundColor3 = C.blue
	fill.BorderSizePixel = 0
	fill.Parent = rail
	UIStyle.corner(fill, 6)
	local knob = Instance.new("Frame")
	knob.AnchorPoint = Vector2.new(0.5, 0.5)
	knob.Size = UDim2.fromOffset(22, 22)
	knob.BackgroundColor3 = C.white
	knob.BorderSizePixel = 0
	knob.Parent = track
	UIStyle.corner(knob, 11)
	UIStyle.stroke(knob, 3, C.ink).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local pct = TeamUI.T(slot, "100%", 16, C.white, 154, 0, 50, 44, Enum.TextXAlignment.Right)
	pct.Name = "Value_uiScale"
	local _, _, resetLabel = UIStyle.button(slot, "RESET", 14, { size = UDim2.fromOffset(78, 36), pos = UDim2.fromOffset(214, 4), color = C.gold, radius = 12, stroke = 3, shadow = 3 }, function()
		applyScale(1)
		SFX.play("ui_click")
		sendScale()
	end)
	resetLabel.TextColor3 = C.ink
	setScaleLook = function(v: number)
		local u = (v - 0.6) / 0.6
		fill.Size = UDim2.fromScale(u, 1)
		knob.Position = UDim2.fromScale(u, 0.5)
		pct.Text = ("%d%%"):format(math.floor(v * 100 + 0.5))
	end
	local dragging, x0, v0, width = false, 0, 1, 150
	track.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			dragging = true
			width = math.max(track.AbsoluteSize.X, 1)
			applyScale(0.6 + 0.6 * math.clamp((input.Position.X - track.AbsolutePosition.X) / width, 0, 1)) -- a click jumps to that value
			x0, v0 = input.Position.X, uiScale
		end
	end)
	UserInputService.InputChanged:Connect(function(input: InputObject)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch) then
			applyScale(v0 + 0.6 * (input.Position.X - x0) / width)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch) then
			dragging = false
			SFX.play("ui_click")
			sendScale() -- only sent when the drag ends
		end
	end)
	local look = setScaleLook :: (number) -> () -- assigned just above
	look(uiScale)
end

function SettingsUI.init(remotes: Instance)
	action = remotes:WaitForChild("SettingsAction") :: RemoteFunction
	local tutorialAction = remotes:WaitForChild("TutorialAction") :: RemoteFunction
	local height = SettingsUI.ROW_TOP + 6 * SettingsUI.ROW_STEP + 10
	body = TeamUI.makePanel("settings", "SETTINGS", Vector2.new(WIDTH, height))
	-- batch BL1: which build is running (the place version of the published game, "Studio" in Studio). Read-only, nothing is sent or saved.
	local build = TeamUI.T(body, if game:GetService("RunService"):IsStudio() then "Build Studio" else "Build v" .. game.PlaceVersion, 12, C.sub, 16, SettingsUI.ROW_TOP + 6 * SettingsUI.ROW_STEP - 8, WIDTH - 32, 16, Enum.TextXAlignment.Center)
	build.Name = "BuildLabel"
	build.TextTransparency = 0.35
	addScaleRow() -- first row: always within reach
	addToggle("reduced", "Reduce motion", "Less shake and screen jolts")
	addToggle("legend", "Always show timing guide", "Show the 4 timing tiers on every kick")
	local slot = SettingsUI.addRow("Replay tutorial", "Relearn the first 3 kicks", 132)
	local _, _, replayLabel = UIStyle.button(slot, "REPLAY", 18, { size = UDim2.fromOffset(132, 44), color = C.gold, radius = 14, stroke = 4, shadow = 4 }, function()
		task.spawn(function()
			local ok, done = pcall(function()
				return tutorialAction:InvokeServer("replay")
			end)
			if ok and done == true then
				TeamUI.show("settings", false)
			else
				TeamUI.say("The tutorial is already running.")
			end
		end)
	end)
	replayLabel.TextColor3 = C.ink
	addSlider("sfxVol", "Effects volume", "Kicks, landings, buttons")
	addSlider("ambVol", "Ambient volume", "Village wind, stands, birds")

	-- gear button: bottom of the left button column, 44 x 44 in the 1280 x 720 frame; only shown on the main screen
	local gearHolder, gearFace = UIStyle.box(PowerBar.gui :: any, { size = UDim2.fromOffset(44, 44), pos = UDim2.fromOffset(50, 474), color = C.panel, radius = 12, stroke = 4, shadow = 4 }, "TextButton")
	gearHolder.Name = "GearButton"
	IconData.new(gearFace, "gear", 32).Position = UDim2.fromOffset(6, 6)
	UIMotion.pressable(gearHolder, gearFace :: TextButton, 4);
	(gearFace :: TextButton).Activated:Connect(function()
		TeamUI.show("settings", not TeamUI.isOpen("settings"))
	end)
	local setMode = PowerBar.setMode
	PowerBar.setMode = function(mode: string)
		setMode(mode)
		gearHolder.Visible = mode == "main" and not PowerBar.focused() -- batch AC9: also hidden while standing in the kick zone
	end

	-- saved values (pushed by the server through Attributes); if not chosen yet, "Reduce motion" follows the device setting
	local function sync(name: string)
		local v = player:GetAttribute("Set_" .. name)
		if typeof(v) == "boolean" then
			apply(name, v)
		elseif name == "reduced" then
			apply(name, deviceReduced())
		else
			apply(name, false)
		end
	end
	for _, name in ipairs({ "sfxVol", "ambVol" }) do -- saved volume; 70% if not chosen yet
		local function syncVolume()
			local v = player:GetAttribute("Set_" .. name)
			applyVolume(name, if typeof(v) == "number" then math.clamp(v, 0, 1) else (if name == "sfxVol" then SFX.Defaults.sfx else SFX.Defaults.amb))
		end
		syncVolume()
		player:GetAttributeChangedSignal("Set_" .. name):Connect(syncVolume)
	end
	local function syncScale()
		local v = player:GetAttribute("Set_uiScale")
		applyScale(if typeof(v) == "number" and v == v then v else 1)
	end
	syncScale()
	player:GetAttributeChangedSignal("Set_uiScale"):Connect(syncScale)
	for _, name in ipairs({ "reduced", "legend" }) do
		sync(name)
		player:GetAttributeChangedSignal("Set_" .. name):Connect(function()
			sync(name)
		end)
	end
end

return SettingsUI
