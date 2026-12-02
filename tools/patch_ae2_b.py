import io
p = "F:\\KungfuKick\\src\\client\\Stations.lua"
t = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")
def rep(tag, old, new):
    global t
    if old not in t: print("NOT FOUND", tag); return
    t = t.replace(old, new, 1)
def cut(tag, start, end, new):
    global t
    a = t.find(start); b = t.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0: print("NOT FOUND", tag); return
    t = t[:a] + new + t[b:]
cut("refresh", "\tlocal goal = UDim2.fromScale(math.clamp(have / math.max(need, 1), 0, 1), 1)\n", "end\n\nlocal function floatText(",
    "\tlocal v = math.clamp(have / math.max(need, 1), 0, 1)\n"
    "\tif xpHolder.Visible and v > xpBar.value then -- the fill tweens to the new value, a flash runs along it, the bar bumps (batch AE1)\n"
    "\t\txpBar.set(v, true)\n\t\txpBar.flash()\n\t\tUIMotion.pop(xpHolder, 1.05, 0.2)\n"
    "\telse\n\t\txpBar.set(v)\n\tend\n")
rep("label", "\txpLabel.Text = (\"Level %d    %s / %s\")", "\txpLabel.Text = (\"Level %d   %s / %s\")")
rep("decl", "local xpFlash: Frame? = nil\n", "local xpBar: any = nil\n")
rep("stop", "\tstopButton = button(\"STOP TRAINING\", UDim2.fromOffset(380, 72), UDim2.new(0.5, 0, 1, -204), C.pink, function()\n\t\tstoppedByPlayer = true\n\t\tinvoke(\"stop\")\n\tend)\n",
    "\t-- batch AE2: STOP TRAINING is a small pill at the bottom right, above the streak pill, out of the middle band where the drill is shown\n"
    "\tlocal stopHolder, stopFace, stopLabel = UIStyle.button(PowerBar.gui :: any, \"STOP TRAINING\", 14, { size = UDim2.fromOffset(136, 34), pos = UDim2.new(1, -16, 1, -306), anchor = Vector2.new(1, 1), color = C.pink, radius = 17, stroke = 3, shadow = 3 }, function()\n"
    "\t\tstoppedByPlayer = true\n\t\tinvoke(\"stop\")\n\tend)\n"
    "\tstopHolder.Name = \"StopTraining\"\n\tstopHolder.Visible = false\n\tstopButton = stopHolder\n\tlocal _ = stopLabel\n"
    "\tif stopFace:IsA(\"GuiObject\") then -- small hover feedback (the press feedback comes with UIStyle.button)\n"
    "\t\tstopFace.MouseEnter:Connect(function()\n\t\t\tif not UIMotion.reduced then\n\t\t\t\tUIMotion.scaleOf(stopHolder).Scale = 1.06\n\t\t\tend\n\t\tend)\n"
    "\t\tstopFace.MouseLeave:Connect(function()\n\t\t\tUIMotion.scaleOf(stopHolder).Scale = 1\n\t\tend)\n\tend\n")
cut("bar", "\tlocal holder, face = UIStyle.box(PowerBar.gui :: any, { size = UDim2.fromOffset(560, 40)", "\tfloatLayer = Instance.new(\"Frame\")",
    "\t-- batch AE2: the Level bar is the shared pill bar (client/UIBar): 20 design units tall, 34% of the screen wide (320 to 560), bottom centre\n"
    "\txpBar = UIBar.new(PowerBar.gui :: any, { name = \"LevelBar\", size = UDim2.new(0.34, 0, 0, 20), pos = UDim2.new(0.5, 0, 1, -168), anchor = Vector2.new(0.5, 1), height = 20, inset = 3, track = if UIStyle.Theme == \"Cartoon\" then C.barBack else C.panel, fill = if UIStyle.Theme == \"Cartoon\" then C.barFill else TRAIN_COLOR, fill2 = if UIStyle.Theme == \"Cartoon\" then C.barFill2 else nil, textSize = 13 })\n"
    "\txpHolder = xpBar.holder\n\txpHolder.Visible = false\n\txpFill = xpBar.fill\n\txpLabel = xpBar.label\n"
    "\tlocal limit = Instance.new(\"UISizeConstraint\")\n\tlimit.MinSize, limit.MaxSize = Vector2.new(320, 20), Vector2.new(560, 20)\n\tlimit.Parent = xpHolder\n")
rep("req", "local TrainFeel = require(script.Parent.TrainFeel)\n", "local TrainFeel = require(script.Parent.TrainFeel)\nlocal UIBar = require(script.Parent.UIBar)\n")
io.open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)

# SettingsUI: UI Scale row
p = "F:\\KungfuKick\\src\\client\\SettingsUI.lua"
t = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")
rep("req", "local SFX = require(script.Parent.SFX)\n", "local SFX = require(script.Parent.SFX)\nlocal UILayout = require(script.Parent.UILayout)\n")
rep("height", "local height = SettingsUI.ROW_TOP + 5 * SettingsUI.ROW_STEP + 10", "local height = SettingsUI.ROW_TOP + 6 * SettingsUI.ROW_STEP + 10")
SCALE = r'''
-- UI SCALE (batch AE2): slider 60% to 140% in 5% steps, live preview while dragging, value label, RESET. The value is applied at once
-- (client/UILayout.setUserScale: every screen HUD root = automatic scale x this value; 3D world labels are not affected) and sent to the
-- server only when the drag ends. The drag is measured from where it started, so the slider does not run away while the UI resizes under it.
local uiScale = 1
local setScaleLook: ((number) -> ())? = nil
local function applyScale(v: number)
	uiScale = math.floor(math.clamp(v, 0.6, 1.4) * 20 + 0.5) / 20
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
		local u = (v - 0.6) / 0.8
		fill.Size = UDim2.fromScale(u, 1)
		knob.Position = UDim2.fromScale(u, 0.5)
		pct.Text = ("%d%%"):format(math.floor(v * 100 + 0.5))
	end
	local dragging, x0, v0, width = false, 0, 1, 150
	track.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			dragging = true
			width = math.max(track.AbsoluteSize.X, 1)
			applyScale(0.6 + 0.8 * math.clamp((input.Position.X - track.AbsolutePosition.X) / width, 0, 1)) -- a click jumps to that value
			x0, v0 = input.Position.X, uiScale
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch) then
			applyScale(v0 + 0.8 * (input.Position.X - x0) / width)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch) then
			dragging = false
			SFX.play("ui_click")
			sendScale() -- only sent when the drag ends
		end
	end)
	setScaleLook(uiScale)
end

function SettingsUI.init(remotes: Instance)'''
rep("row", "\nfunction SettingsUI.init(remotes: Instance)", SCALE)
rep("call", "\taddToggle(\"reduced\", \"Reduce motion\", \"Less shake and screen jolts\")\n", "\taddScaleRow() -- first row: always within reach\n\taddToggle(\"reduced\", \"Reduce motion\", \"Less shake and screen jolts\")\n")
rep("sync", "\tfor _, name in ipairs({ \"reduced\", \"legend\" }) do\n\t\tsync(name)\n",
    "\tlocal function syncScale()\n\t\tlocal v = player:GetAttribute(\"Set_uiScale\")\n\t\tapplyScale(if typeof(v) == \"number\" and v == v then v else 1)\n\tend\n\tsyncScale()\n\tplayer:GetAttributeChangedSignal(\"Set_uiScale\"):Connect(syncScale)\n"
    "\tfor _, name in ipairs({ \"reduced\", \"legend\" }) do\n\t\tsync(name)\n")
io.open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
print("done")
