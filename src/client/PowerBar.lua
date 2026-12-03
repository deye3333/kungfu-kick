-- Main HUD (1280x720 design frame): 3 screens
--   "main"   standing on the pitch: left button column (Collection, Shop), Team button on the right, 3 stat rows bottom left,
--            10-slot player bar bottom centre, round KICK button bottom right.
--   "kick"   holding the button: only the Power row + the vertical power meter beside the character + the timing guide (first 5 kicks).
--   "flight" ball in flight: very large Luck, zone name, metres + progress bar to the next Mark, fast-forward label, Cash.
-- The timing mechanic is unchanged (hold then release, F key or touch); this file only handles the visuals. The server still scores the timing.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local KickSim = require(KKE.KickSim)
local UILayout = require(script.Parent.UILayout)
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local IconData = require(script.Parent.IconData)

local C = UIStyle.C
local PowerBar = {}
PowerBar.alwaysLegend = nil :: boolean? -- set by SettingsUI (Settings > always show the meter legend)

local gui: ScreenGui
local bar: Frame, marker: Frame, perfectZone: Frame, hint: TextLabel, tierLabel: TextLabel, multLabel: TextLabel
local legend: Frame
local resultLabel: TextLabel, kickHolder: Frame, kickFace: TextButton
local flightTop: Frame, luckLabel: TextLabel, zoneLabel: TextLabel, zoneSwatch: Frame
local flightBottom: Frame, meterLabel: TextLabel, progressFill: Frame, remainLabel: TextLabel
local fastHolder: Frame, fastLabel: TextLabel, speedLabel: TextLabel
local benchLabel: TextLabel, powerLabel: TextLabel, cashLabel: TextLabel, rateLabel: TextLabel
local slotBar: Frame
local flashLayer: Frame
local formulaHolder: Frame? = nil
local formulaLabel: TextLabel
local shotHolder: Frame, shotLabel: TextLabel
local moveHolder: Frame, moveLabel: TextLabel
local shotTotal = 0
PowerBar.special = false -- Chi full: this kick is a Special Move (set by GameUI)
local t0: number? = nil
local kicks = 0
local shownCash = 0
local lastLuck = 0
local callbacks: { [string]: () -> () } = {}
local chipSwatch: { Frame } = {}
local chipCount: TextLabel
local chipRate: TextLabel

-- HUD groups that slide out / in when the screen changes: { obj, home, away, screens they show on }
local CollectionService = game:GetService("CollectionService")
-- power meter colours (batch AD1): position on the meter (0 = bottom, 1 = top) -> colour
-- batch G4 (the owner's picture, 02/12 21:06): green at the bottom, then yellow, orange, red at the top
local METER_STOPS = { { 0, Color3.fromHex("3BE35A") }, { 0.38, Color3.fromHex("FFE23A") }, { 0.68, Color3.fromHex("FF8A1F") }, { 1, Color3.fromHex("FF2E2E") } }
local function meterColor(p: number): Color3
	for i = 2, #METER_STOPS do
		local a, b = METER_STOPS[i - 1], METER_STOPS[i]
		if p <= b[1] then
			return a[2]:Lerp(b[2], math.clamp((p - a[1]) / (b[1] - a[1]), 0, 1))
		end
	end
	return METER_STOPS[#METER_STOPS][2]
end
PowerBar.chargeColor = Color3.new(1, 1, 1) -- colour under the marker while charging (also the 3D aura and the contact ring)
local bagCount: TextLabel? = nil
local glows: { Frame } = {}
local barStroke: UIStroke? = nil
local glowOn = false
local fillClip: Frame? = nil -- batch G4: the coloured fill grows from the bottom up to the needle
local hudMode = "main"
local kickFocus = false -- true while the player stands in the kick zone: only Power and the KICK button stay
local groups: { { obj: GuiObject, home: UDim2, away: UDim2, modes: { [string]: boolean } } } = {}
local function group(obj: GuiObject, away: UDim2, modes: { string })
	local set = {}
	for _, m in ipairs(modes) do
		set[m] = true
	end
	table.insert(groups, { obj = obj, home = obj.Position, away = away, modes = set })
	if not set.kick and set.main then
		CollectionService:AddTag(obj, "HideInKick") -- batch AC9: main HUD frames that leave while the player stands in the kick zone
	end
end

local ZONE_SWATCH = { Color3.fromHex("F5EEDC"), Color3.fromHex("96693C"), Color3.fromHex("AA503C"), Color3.fromHex("AADCEB") }
local TIER_TEXT = { PERFECT = "PERFECT!", GOOD = "GOOD!", OK = "OK", MISS = "MISS" }
local TIER_COLOR = { PERFECT = C.white, GOOD = C.goldLight, OK = C.green, MISS = Color3.fromHex("FF9A8F") }

local function statRow(parent: Instance, key: string, color: Color3, y: number, size: number, textColor: Color3): (Frame, TextLabel)
	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.AnchorPoint = Vector2.new(0, 1)
	row.Position = UDim2.new(0, 28, 1, y)
	row.Size = UDim2.fromOffset(360, size + 8)
	row.Parent = parent
	local icon = UIStyle.icon(row, key, color, 40)
	icon.AnchorPoint = Vector2.new(0, 0.5)
	icon.Position = UDim2.fromScale(0, 0.5)
	local l = UIStyle.text(row, "", size, textColor)
	l.Position = UDim2.fromOffset(52, 0)
	l.Size = UDim2.new(1, -52, 1, 0)
	l.TextXAlignment = Enum.TextXAlignment.Left
	return row, l
end

function PowerBar.init(playerGui: Instance, onDown: () -> (), onUp: () -> ())
	gui = Instance.new("ScreenGui")
	gui.Name = "KKEHud"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.Parent = playerGui
	gui = UILayout.root(gui, 608, 1130) :: any -- (batch G6: the HUD needs 1130 x 608 design units, so UI Scale stops growing it there) root frame scaled to the screen (replaces UIStyle.autoScale): everything goes in this frame so /kk phone can build its mock frame

	---------------------------------------------------------------- Main screen
	-- left column: Collection, Shop
	local left = Instance.new("Frame")
	left.BackgroundTransparency = 1
	left.Position = UDim2.fromOffset(24, 168) -- UI v2: left button column
	left.Size = UDim2.fromOffset(96, 290)
	left.Parent = gui
	UIStyle.tile(left, "book", C.blue, "Collection", function()
		if callbacks.book then
			callbacks.book()
		end
	end)
	local shop = UIStyle.tile(left, "shop", C.gold, "Guide", function()
		if callbacks.shop then
			callbacks.shop()
		end
	end)
	shop.Position = UDim2.fromOffset(0, 154)
	group(left, UDim2.fromOffset(-200, 0), { "main" })
	-- right: Team
	local right = UIStyle.tile(gui, "team", C.green, "Bag", function() -- batch AD1: the Team panel became the BAG
		if callbacks.team then
			callbacks.team()
		end
	end)
	right.AnchorPoint = Vector2.new(1, 0)
	right.Position = UDim2.new(1, -28, 0, 190)
	PowerBar.tiles = { book = left:GetChildren()[1], guide = shop, team = right }
	local bagHolder, bagFace = UIStyle.box(right, { size = UDim2.fromOffset(46, 28), pos = UDim2.new(1, 4, 0, -8), anchor = Vector2.new(1, 0), color = C.blue, radius = 12, stroke = 3 })
	bagHolder.ZIndex = 3
	bagCount = UIStyle.text(bagFace, "0", 18, C.white)
	bagCount.Size = UDim2.fromScale(1, 1)
	group(right, UDim2.fromOffset(200, 0), { "main" })

	-- bottom left: 3 stat rows
	local benchRow
	benchRow, benchLabel = statRow(gui, "bench", C.blue, -146, 34, C.white)
	benchRow.Visible = false -- UI v2: the bench count is shown as a badge on the Team button
	local powerRow
	powerRow, powerLabel = statRow(gui, "power", C.gold, -96, 34, C.blue)
	local plusHolder, plus = UIStyle.button(powerRow, "+", 30, { size = UDim2.fromOffset(44, 44), pos = UDim2.new(0, 220, 0.5, 0), anchor = Vector2.new(0, 0.5), color = C.blue, radius = 12, stroke = 4, shadow = 4 }, function()
		if callbacks.upgrade then
			callbacks.upgrade()
		end
	end)
	plus.Name = "Plus"
	-- batch AC13: the "+" button follows the end of the Power text, so a long number (12.3M, 361Qa) is never covered
	local function placePlus()
		local k = math.max(powerRow.AbsoluteSize.X / 360, 0.01) -- screen scale of the row
		plusHolder.Position = UDim2.new(0, math.max(220, 52 + powerLabel.TextBounds.X / k + 14), 0.5, 0)
	end
	powerLabel:GetPropertyChangedSignal("TextBounds"):Connect(placePlus)
	powerRow:GetPropertyChangedSignal("AbsoluteSize"):Connect(placePlus)
	IconData.glyph(powerRow:FindFirstChild("Icon") :: Instance, "kick_power") -- batch G3: ball + fist (was the boot: boots are no longer bought)
	powerRow.AnchorPoint = Vector2.zero -- UI v2: Power sits top left, below the belt chip
	powerRow.Position = UDim2.fromOffset(24, 76)
	PowerBar.plusHolder, PowerBar.plusFace = plusHolder, plus
	group(powerRow, UDim2.fromOffset(-420, 0), { "main", "kick" })
	local cashRow
	cashRow, cashLabel = statRow(gui, "cash", C.green, -34, 48, C.green)
	IconData.glyph(cashRow:FindFirstChild("Icon") :: Instance, "cash")
	rateLabel = UIStyle.text(cashRow, "", 20, C.greenLight)
	rateLabel.AnchorPoint = Vector2.new(1, 0.5)
	rateLabel.Position = UDim2.new(1, -14, 0.5, 0)
	rateLabel.Size = UDim2.fromOffset(120, 24)
	rateLabel.TextXAlignment = Enum.TextXAlignment.Right
	-- UI v2: Cash is a panel-coloured chip at the top right (with +$/s); Gems sit right below (GameUI)
	cashRow.AnchorPoint = Vector2.new(1, 0)
	cashRow.Position = UDim2.new(1, -24, 0, 18)
	cashRow.Size = UDim2.fromOffset(340, 54)
	cashRow.BackgroundTransparency = 0
	cashRow.BackgroundColor3 = C.panel
	UIStyle.corner(cashRow, 18)
	UIStyle.stroke(cashRow, 5).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	cashLabel.TextSize = 36
	cashLabel.Size = UDim2.new(1, -190, 1, 0)
	group(cashRow, UDim2.fromOffset(0, -160), { "main" })

	-- bottom centre: 10-slot player bar
	slotBar = Instance.new("Frame")
	slotBar.BackgroundTransparency = 1
	slotBar.AnchorPoint = Vector2.new(0.5, 1) -- batch AE2: centred on the screen at any width and UI Scale (was 259 from the left of a 1280 frame)
	slotBar.Position = UDim2.new(0.5, 0, 1, -20) -- UI v2: 11 on-pitch slots
	slotBar.Size = UDim2.fromOffset(762, 62)
	slotBar.Parent = gui
	group(slotBar, UDim2.fromOffset(0, 160), { "main" })

	-- bottom right: round KICK button
	local kf
	kickHolder, kf = UIStyle.box(gui, { size = UDim2.fromOffset(132, 132), pos = UDim2.new(1, -30, 1, -34), anchor = Vector2.new(1, 1), color = C.kick, radius = 66, stroke = 6, shadow = 8 }, "TextButton")
	kickFace = kf :: TextButton
	local kickText = UIStyle.text(kickFace, "KICK", 34, C.white)
	kickText.Size = UDim2.fromScale(1, 1)
	local kickHint = UIStyle.text(kickFace, "hold mouse", 16, C.white)
	kickHint.Size = UDim2.new(1, 0, 0, 20)
	kickHint.Position = UDim2.new(0, 0, 1, -40)
	UIMotion.pressable(kickHolder, kickFace, 8)
	PowerBar.gui, PowerBar.kickHolder, PowerBar.kickFace, PowerBar.kickText = gui, kickHolder, kickFace, kickText
	group(kickHolder, UDim2.fromOffset(220, 0), { "main", "kick" })

	-- kick result line (above the player bar)
	resultLabel = UIStyle.text(gui, "", 24, C.white)
	resultLabel.AnchorPoint = Vector2.new(0.5, 1)
	resultLabel.Position = UDim2.new(0.5, 0, 1, -236) -- batch G6: above the Streak chip (at a large UI Scale the text ran into it)
	resultLabel.Size = UDim2.fromOffset(900, 30)

	---------------------------------------------------------------- Kick screen
	-- vertical power meter beside the character. The zones are drawn EXACTLY from the real timing thresholds in Balance.Rhythm:
	-- the marker runs 0 -> 1 -> 0 (bottom to top and back); the timing tier is the zone the marker is in on release (see the zone stack below).
	-- POWER METER (batch AD1): ONE evenly rounded pill, 60 px wide, 4 px ink outline. The colour is a single continuous gradient from the
	-- bottom up: red #FF2E2E, orange #FF7A1A (35%), amber #FFC21A (65%), yellow #FFF06A (88%), white-hot #FFFFFF (100%); the fill is itself a
	-- rounded frame, so nothing square sticks out. The Perfect zone at the top is marked with two small ink ticks; the timing thresholds
	-- are untouched (Balance.Rhythm). While charging, the meter has a soft pulsing neon aura in the colour under the marker; the outline and
	-- the marker take that colour too (PowerBar.chargeColor is also used for the 3D charge aura and the contact shock ring).
	local barHolder, barFace = UIStyle.box(gui, { size = UDim2.fromOffset(64, 384), pos = UDim2.new(0.5, -182, 0, 150), color = Color3.fromHex("2A2440"), radius = 32, stroke = 6, shadow = 6 }) -- batch G4: left of the character (the ball lies to the right), thick ink outline
	PowerBar.barFace = barFace
	bar = barHolder
	for _, extra in ipairs({ "Gloss", "Shine" }) do -- the theme gloss of coloured boxes does not belong on the groove
		local e = barFace:FindFirstChild(extra)
		if e then
			e:Destroy()
		end
	end
	barStroke = barFace:FindFirstChildOfClass("UIStroke")
	for i = 1, 3 do
		local g = Instance.new("Frame")
		g.Name = "Glow" .. i
		g.AnchorPoint = Vector2.new(0.5, 0.5)
		g.Position = UDim2.fromScale(0.5, 0.5)
		g.Size = UDim2.new(1, 14 * i, 1, 14 * i)
		g.BackgroundTransparency = 1
		g.BorderSizePixel = 0
		g.ZIndex = 0
		g.Parent = barHolder
		UIStyle.corner(g, 30 + 7 * i)
		glows[i] = g
	end
	-- batch G4: "inner" is the groove inside the outline; the coloured fill is a full-height gradient pill seen through a clip frame that
	-- grows from the bottom to the needle, so the bar FILLS as the needle climbs
	local inner = Instance.new("Frame")
	inner.Name = "Inner"
	inner.BackgroundTransparency = 1
	inner.Position = UDim2.fromOffset(8, 8)
	inner.Size = UDim2.new(1, -16, 1, -16)
	inner.Parent = barFace
	local clip = Instance.new("Frame")
	clip.Name = "Clip"
	clip.BackgroundTransparency = 1
	clip.ClipsDescendants = true
	clip.AnchorPoint = Vector2.new(0, 1)
	clip.Position = UDim2.fromScale(0, 1)
	clip.Size = UDim2.fromScale(1, 0)
	clip.Parent = inner
	fillClip = clip
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.BorderSizePixel = 0
	fill.BackgroundColor3 = Color3.new(1, 1, 1)
	fill.AnchorPoint = Vector2.new(0, 1)
	fill.Position = UDim2.fromScale(0, 1)
	fill.Size = UDim2.new(1, 0, 0, 384 - 16)
	fill.Parent = clip
	UIStyle.corner(fill, 24)
	local grad = Instance.new("UIGradient")
	grad.Rotation = 90 -- keypoint 0 = top
	local seq = {}
	for i = #METER_STOPS, 1, -1 do
		table.insert(seq, ColorSequenceKeypoint.new(1 - METER_STOPS[i][1], METER_STOPS[i][2]))
	end
	grad.Color = ColorSequence.new(seq)
	grad.Parent = fill
	local R = Balance.Rhythm
	PowerBar.perfectFrom = R.Zones[#R.Zones - 1].top
	-- batch G4: the Perfect zone is a bright band at the top of the groove (always lit, above the fill) with an ink line under it and its name beside it
	perfectZone = Instance.new("Frame")
	perfectZone.Name = "PerfectBand"
	perfectZone.BackgroundColor3 = C.white
	perfectZone.BorderSizePixel = 0
	perfectZone.Size = UDim2.fromScale(1, 1 - PowerBar.perfectFrom)
	perfectZone.ZIndex = 2
	perfectZone.Parent = inner
	UIStyle.corner(perfectZone, 24)
	UIStyle.stroke(perfectZone, 3, C.gold).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local tag = UIStyle.text(barHolder, "PERFECT", 22, C.goldLight)
	tag.Name = "PerfectTag"
	tag.AnchorPoint = Vector2.new(0, 0.5)
	tag.Position = UDim2.new(1, 14, (1 - PowerBar.perfectFrom) / 2, 8)
	tag.Size = UDim2.fromOffset(130, 26)
	tag.TextXAlignment = Enum.TextXAlignment.Left
	marker = Instance.new("Frame")
	marker.AnchorPoint = Vector2.new(0.5, 0.5)
	marker.Size = UDim2.fromOffset(80, 12)
	marker.Position = UDim2.fromScale(0.5, 1)
	marker.BackgroundColor3 = C.white
	marker.BorderSizePixel = 0
	marker.ZIndex = 3
	marker.Parent = barHolder
	UIStyle.corner(marker, 6)
	UIStyle.stroke(marker, 4).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	hint = UIStyle.text(barHolder, "RELEASE TO KICK!", 34, C.white)
	hint.AnchorPoint = Vector2.new(0.5, 1) -- batch G4: above the bar (under it the text lay over the ball)
	hint.Position = UDim2.new(0.5, 0, 0, -18)
	hint.Size = UDim2.fromOffset(360, 40)
	tierLabel = UIStyle.text(barHolder, "", 44, C.white) -- batch G4: result and multiplier to the LEFT of the bar (the character stands on its right)
	tierLabel.AnchorPoint = Vector2.new(1, 0.5)
	tierLabel.Position = UDim2.new(0, -26, 0.36, 0)
	tierLabel.Size = UDim2.fromOffset(300, 54)
	tierLabel.TextXAlignment = Enum.TextXAlignment.Right
	tierLabel.Rotation = -6
	tierLabel.Visible = false
	multLabel = UIStyle.text(barHolder, "", 26, C.gold)
	multLabel.AnchorPoint = Vector2.new(1, 0.5)
	multLabel.Position = UDim2.new(0, -30, 0.36, 46)
	multLabel.Size = UDim2.fromOffset(240, 30)
	multLabel.TextXAlignment = Enum.TextXAlignment.Right
	multLabel.Visible = false
	bar.Visible = false

	-- timing guide: only shown for the first few kicks
	local legendHolder, legendFace = UIStyle.box(gui, { size = UDim2.fromOffset(310, 226), pos = UDim2.new(1, -40, 0, 96), anchor = Vector2.new(1, 0), color = C.panel, radius = 18, stroke = 5, shadow = 7 })
	legend = legendHolder
	local lines = {
		{ "Timing: release near the top", 22, C.gold },
		{ "White-hot top: Perfect x1.5 · +20 Chi", 19, C.white },
		{ "Yellow: Good x1.3 · +15 Chi", 19, Color3.fromHex("FFF06A") },
		{ "Orange: OK x1 · +10 Chi", 19, Color3.fromHex("FF9A3D") },
		{ "Red (bottom): Miss x0.7 · +5 Chi", 19, Color3.fromHex("FF9A8F") },
		{ "Perfect also multiplies Luck by 1.25.", 15, C.sub },
		{ "A Miss resets your Streak.", 15, C.sub },
	}
	for i, line in ipairs(lines) do
		local l = UIStyle.text(legendFace, line[1] :: string, line[2] :: number, line[3] :: Color3)
		l.Position = UDim2.fromOffset(18, 10 + (i - 1) * 31)
		l.Size = UDim2.new(1, -30, 0, 28)
		l.TextXAlignment = Enum.TextXAlignment.Left
	end
	legend.Visible = false

	---------------------------------------------------------------- Flight screen
	flightTop = Instance.new("Frame")
	flightTop.BackgroundTransparency = 1
	flightTop.AnchorPoint = Vector2.new(0.5, 0)
	flightTop.Position = UDim2.new(0.5, 0, 0, 18)
	flightTop.Size = UDim2.fromOffset(700, 210)
	flightTop.Parent = gui
	luckLabel = UIStyle.text(flightTop, "1.00X", 92, C.goldLight)
	luckLabel.Size = UDim2.new(1, 0, 0, 96)
	local caption = UIStyle.text(flightTop, "L U C K", 30, C.white)
	caption.Position = UDim2.fromOffset(0, 96)
	caption.Size = UDim2.new(1, 0, 0, 34)
	local pillHolder, pill = UIStyle.box(flightTop, { size = UDim2.fromOffset(300, 46), pos = UDim2.new(0.5, 0, 0, 140), anchor = Vector2.new(0.5, 0), color = C.panel, radius = 23, stroke = 5, shadow = 6 })
	zoneSwatch = Instance.new("Frame")
	zoneSwatch.Size = UDim2.fromOffset(18, 18)
	zoneSwatch.AnchorPoint = Vector2.new(0, 0.5)
	zoneSwatch.Position = UDim2.new(0, 22, 0.5, 0)
	zoneSwatch.BorderSizePixel = 0
	zoneSwatch.Parent = pill
	UIStyle.corner(zoneSwatch, 5)
	UIStyle.stroke(zoneSwatch, 3).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	zoneLabel = UIStyle.text(pill, "", 24, C.greenLight)
	zoneLabel.Position = UDim2.fromOffset(48, 0)
	zoneLabel.Size = UDim2.new(1, -62, 1, 0)
	group(flightTop, UDim2.fromOffset(0, -260), { "flight" })
	pillHolder.Visible = false -- batch AD1: the "MARKS PASSED" pill is gone from the flight screen

	flightBottom = Instance.new("Frame")
	flightBottom.BackgroundTransparency = 1
	flightBottom.AnchorPoint = Vector2.new(0.5, 1)
	flightBottom.Position = UDim2.new(0.5, 0, 1, -34)
	flightBottom.Size = UDim2.fromOffset(560, 130)
	flightBottom.Parent = gui
	meterLabel = UIStyle.text(flightBottom, "0 m", 54, C.white)
	meterLabel.Size = UDim2.new(1, 0, 0, 60)
	local _, track = UIStyle.box(flightBottom, { size = UDim2.fromOffset(520, 26), pos = UDim2.new(0.5, 0, 0, 66), anchor = Vector2.new(0.5, 0), color = if UIStyle.Theme == "Cartoon" then C.barBack else C.panel, radius = 13, stroke = 5 })
	progressFill = Instance.new("Frame")
	progressFill.BorderSizePixel = 0
	progressFill.BackgroundColor3 = if UIStyle.Theme == "Cartoon" then Color3.new(1, 1, 1) else C.green
	if UIStyle.Theme == "Cartoon" then -- style v1 progress fill: #7FF6FF to #22C8E8
		local g = Instance.new("UIGradient")
		g.Rotation = 90
		g.Color = ColorSequence.new(C.barFill, C.barFill2)
		g.Parent = progressFill
	end
	progressFill.Size = UDim2.fromScale(0, 1)
	progressFill.Parent = track
	UIStyle.corner(progressFill, 13)
	remainLabel = UIStyle.text(flightBottom, "", 22, C.greenLight)
	remainLabel.Position = UDim2.fromOffset(0, 100)
	remainLabel.Size = UDim2.new(1, 0, 0, 26)
	group(flightBottom, UDim2.fromOffset(0, 220), { "flight" })

	-- UI v2: bottom left running total "This kick +$"; top left the name of the Special Move in flight; bottom centre (on kick) the power formula
	local sh, sf = UIStyle.box(gui, { size = UDim2.fromOffset(250, 66), pos = UDim2.new(0, 28, 1, -26), anchor = Vector2.new(0, 1), color = C.panel, radius = 18, stroke = 5, shadow = 6 })
	shotHolder = sh
	local cap = UIStyle.text(sf, "This kick", 16, C.sub)
	cap.Position = UDim2.fromOffset(16, 4)
	cap.Size = UDim2.fromOffset(120, 18)
	cap.TextXAlignment = Enum.TextXAlignment.Left
	shotLabel = UIStyle.text(sf, "+$0", 32, C.green)
	shotLabel.Position = UDim2.fromOffset(16, 22)
	shotLabel.Size = UDim2.new(1, -24, 0, 38)
	shotLabel.TextXAlignment = Enum.TextXAlignment.Left
	group(shotHolder, UDim2.fromOffset(-420, 0), { "flight" })
	local mh, mf = UIStyle.box(gui, { size = UDim2.fromOffset(330, 60), pos = UDim2.fromOffset(24, 18), color = C.gold, radius = 18, stroke = 5, shadow = 6 })
	moveHolder = mh
	local mcap = UIStyle.text(mf, "SPECIAL MOVE x2", 15, C.ink)
	mcap.Position = UDim2.fromOffset(16, 4)
	mcap.Size = UDim2.new(1, -24, 0, 18)
	mcap.TextXAlignment = Enum.TextXAlignment.Left
	moveLabel = UIStyle.text(mf, "", 22, C.ink)
	moveLabel.Position = UDim2.fromOffset(16, 24)
	moveLabel.Size = UDim2.new(1, -24, 0, 28)
	moveLabel.TextXAlignment = Enum.TextXAlignment.Left
	for _, l in ipairs({ mcap, moveLabel }) do
		local st = l:FindFirstChildOfClass("UIStroke")
		if st then
			st.Enabled = false
		end
	end
	moveHolder.Visible = false
	local fh, ff = UIStyle.box(gui, { size = UDim2.fromOffset(560, 52), pos = UDim2.new(0, 300, 1, -26), anchor = Vector2.new(0, 1), color = C.panel, radius = 18, stroke = 5, shadow = 6 })
	formulaHolder = fh
	formulaLabel = UIStyle.text(ff, "", 22, C.white)
	formulaLabel.Size = UDim2.fromScale(1, 1)
	formulaLabel.RichText = true
	fh.Visible = false

	-- top right: fast-forward label + speed
	local fastFace
	fastHolder, fastFace = UIStyle.box(gui, { size = UDim2.fromOffset(250, 48), pos = UDim2.new(1, -30, 0, 30), anchor = Vector2.new(1, 0), color = C.red, radius = 16, stroke = 5, shadow = 6 })
	fastLabel = UIStyle.text(fastFace, "", 26, C.white)
	fastLabel.Size = UDim2.fromScale(1, 1)
	speedLabel = UIStyle.text(gui, "", 22, C.white)
	speedLabel.AnchorPoint = Vector2.new(1, 0)
	speedLabel.Position = UDim2.new(1, -30, 0, 92)
	speedLabel.Size = UDim2.fromOffset(250, 26)
	speedLabel.TextXAlignment = Enum.TextXAlignment.Right
	fastHolder.Visible = false
	speedLabel.Visible = false

	-- very faint white flash on PERFECT
	flashLayer = Instance.new("Frame")
	flashLayer.Size = UDim2.fromScale(1, 1)
	flashLayer.BackgroundColor3 = C.white
	flashLayer.BackgroundTransparency = 1
	flashLayer.BorderSizePixel = 0
	flashLayer.Active = false
	flashLayer.ZIndex = 50
	flashLayer.Parent = gui

	-- initial "hidden" position for groups that are not on the Main screen
	for _, g in ipairs(groups) do
		if not g.modes.main then
			g.obj.Position = g.home + g.away
			g.obj.Visible = false
		end
	end

	---------------------------------------------------------------- SHORT-SCREEN LAYOUT (UILayout, numbers in UILayout.Phone; per MainPhone.dc.html)
	-- Each HUD cluster is wrapped: desktop keeps its old position, phone mode places it by the real px of the mockup, anchored to an edge / corner.
	local PH = UILayout.Phone
	local function homeOf(obj: GuiObject): (UDim2) -> ()
		return function(pos: UDim2)
			for _, g in ipairs(groups) do
				if g.obj == obj then
					g.home = pos
					obj.Position = if obj.Visible then pos else pos + g.away
					return
				end
			end
			obj.Position = pos
		end
	end
	local function kickBottom(L: any): number -- bottom of the KICK button: just above the jump button, at least KickGap away, no lower than the safe bottom edge
		return math.min(L.jump.y - PH.KickGap, L.H - L.B)
	end
	UILayout.cluster(cashRow, { home = homeOf(cashRow), f = function()
		return PH.Cash.height / 54
	end, at = function(L)
		return Vector2.new(1, 0), L.W - L.M, PH.Cash.top * L.k
	end })
	UILayout.cluster(powerRow, { home = homeOf(powerRow), f = function()
		return PH.Power.plus / 44
	end, at = function(L)
		return Vector2.zero, L.M, PH.Power.top * L.k
	end })
	local tileF = PH.Tiles.size / 96
	UILayout.cluster(right, { home = homeOf(right), f = function()
		return tileF
	end, at = function(L)
		return Vector2.new(1, 0), L.W - L.M, PH.Tiles.top * L.k
	end })
	local guideCap: TextLabel? = nil
	for _, ch in ipairs(shop:GetChildren()) do
		if ch:IsA("TextLabel") then
			guideCap = ch
		end
	end
	UILayout.cluster(left, { home = homeOf(left), f = function()
		return tileF
	end, at = function(L)
		return Vector2.new(1, 0), L.W - L.M - (PH.Tiles.size + PH.Tiles.gap) * L.k, PH.Tiles.top * L.k
	end, apply = function(mode: string)
		local phone = mode == "phone" -- phone: Collection and Guide sit side by side, with a short caption
		shop.Position = if phone then UDim2.fromOffset(96 + PH.Tiles.gap / tileF, 0) else UDim2.fromOffset(0, 154)
		left.Size = if phone then UDim2.fromOffset(192 + PH.Tiles.gap / tileF, 132) else UDim2.fromOffset(96, 290)
		if guideCap then
			guideCap.Text = if phone then "Guide" else "Guide"
		end
	end })
	-- the 11-slot bar is hidden in phone mode (replaced by the team chip). batch G6: centred, but pushed left when the frame is narrow
	-- (large UI Scale) so it never runs under the Chi bar and the KICK button (262 units from the right edge)
	UILayout.cluster(slotBar, { hide = true, home = homeOf(slotBar), desk = function(root: Frame)
		local w = root.Size.X.Offset
		return UDim2.new(0, math.min(w / 2, w - 262 - 381), 1, -20)
	end })
	UILayout.cluster(kickHolder, { home = homeOf(kickHolder), f = function()
		return PH.Kick.size / 132
	end, at = function(L)
		return Vector2.new(1, 1), L.W - L.M, kickBottom(L)
	end })
	PowerBar.kickBottom = kickBottom
	UILayout.cluster(bar, { f = function(L)
		return math.max(PH.PowerBar.length / L.k, PH.PowerBar.length) / 384
	end, at = function(L)
		return Vector2.zero, L.W * 0.52, PH.PowerBar.top * L.k
	end, apply = function(mode: string)
		local phone = mode == "phone" -- the "RELEASE TO KICK!" text moves to the left of the meter so it does not drop off the bottom of the screen
		hint.AnchorPoint = if phone then Vector2.new(1, 0.5) else Vector2.new(0.5, 1)
		hint.Position = if phone then UDim2.new(0, -18, 0.86, 0) else UDim2.new(0.5, 0, 0, -18)
		hint.TextXAlignment = if phone then Enum.TextXAlignment.Right else Enum.TextXAlignment.Center
	end })
	UILayout.cluster(legend, { f = function() -- timing guide (first kicks): to the right of the power meter, above the Streak chip
		return 0.5
	end, at = function(L)
		return Vector2.zero, L.W * 0.52 + 62 * L.k, 6 * L.k
	end })
	-- team chip (phone mode only): 3 rarity-colour swatches of the 3 strongest players on the pitch, "TEAM a/11", "+$/s"; tapping opens the Team panel
	do
		local holder, face = UIStyle.box(gui, { size = UDim2.fromOffset(196, PH.TeamChip.height), pos = UDim2.new(0.5, 0, 1, -20), anchor = Vector2.new(0.5, 1), color = C.panel, radius = 12, stroke = 3, shadow = 3 }, "TextButton")
		holder.Name = "TeamChip"
		for i = 1, 3 do
			local sw = Instance.new("Frame")
			sw.Position = UDim2.new(0, 6 + (i - 1) * 19, 0.5, -10)
			sw.Size = UDim2.fromOffset(16, 20)
			sw.BackgroundColor3 = Color3.fromHex("141B33")
			sw.BorderSizePixel = 0
			sw.Parent = face
			UIStyle.corner(sw, 5)
			UIStyle.stroke(sw, 2).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
			chipSwatch[i] = sw
		end
		chipCount = UIStyle.text(face, "TEAM 0/11", 11, C.sub)
		chipCount.Position = UDim2.fromOffset(66, 0)
		chipCount.Size = UDim2.new(0, 58, 1, 0)
		chipCount.TextXAlignment = Enum.TextXAlignment.Left
		chipRate = UIStyle.text(face, "+$0/s", 14, C.green)
		chipRate.Position = UDim2.fromOffset(124, 0)
		chipRate.Size = UDim2.new(0, 52, 1, 0)
		chipRate.TextXAlignment = Enum.TextXAlignment.Left
		local arrow = UIStyle.text(face, ">", 13, C.sub)
		arrow.AnchorPoint = Vector2.new(1, 0)
		arrow.Position = UDim2.new(1, -5, 0, 0)
		arrow.Size = UDim2.new(0, 10, 1, 0)
		UIMotion.pressable(holder, face :: TextButton, 3);
		(face :: TextButton).Activated:Connect(function()
			if callbacks.team then
				callbacks.team()
			end
		end)
		group(holder, UDim2.fromOffset(0, 160), { "main" })
		UILayout.cluster(holder, { phoneOnly = true, home = homeOf(holder), f = function()
			return 1
		end, at = function(L)
			return Vector2.new(0.5, 1), L.W / 2, L.H - L.B - PH.TeamChip.bottom * L.k
		end })
	end

	---------------------------------------------------------------- input: hold the KICK button or the F key, release to kick
	local held = false
	local function down()
		if not held then
			held = true
			onDown()
		end
	end
	local function up()
		if held then
			held = false
			onUp()
		end
	end
	kickFace.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			down()
		end
	end)
	-- batch AD1: charge by HOLDING the left mouse button (or a finger) anywhere on the screen that is not a UI button; the F key no longer kicks
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and (input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch) then
			down()
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if
			input.UserInputType == Enum.UserInputType.MouseButton1
			or input.UserInputType == Enum.UserInputType.Touch
		then
			up()
		end
	end)

	local inPerfect = false
	RunService.RenderStepped:Connect(function()
		if t0 then
			-- the marker follows the server's real timing exactly
			local p = KickSim.barPos(workspace:GetServerTimeNow() - t0)
			marker.Position = UDim2.fromScale(0.5, 1 - p)
			if fillClip then
				fillClip.Size = UDim2.fromScale(1, p)
			end
			-- neon aura in the colour under the marker, gently pulsing; outline and marker take the colour
			local col = meterColor(p)
			PowerBar.chargeColor = col
			glowOn = true
			local pulse = if UIMotion.reduced then 0 else 0.05 * math.sin(os.clock() * 9)
			for i, g in ipairs(glows) do
				g.BackgroundColor3 = col
				g.BackgroundTransparency = 0.55 + 0.13 * i + pulse
			end
			marker.BackgroundColor3 = col:Lerp(Color3.new(1, 1, 1), 0.4) -- (batch G4: the outline stays ink)
			local now = p > PowerBar.perfectFrom
			if now and not inPerfect then
				UIMotion.flash(perfectZone, C.goldLight, C.white) -- the white zone flashes when the marker enters the Perfect zone
			end
			inPerfect = now
		elseif glowOn then -- not charging: no aura, ink outline
			glowOn = false
			for _, g in ipairs(glows) do
				g.BackgroundTransparency = 1
			end
			if barStroke then
				barStroke.Color = C.ink
			end
		end
	end)
end

function PowerBar.onButton(name: string, fn: () -> ())
	callbacks[name] = fn
end

-- change HUD screen: groups not on the new screen slide out to the nearest edge, groups on it slide in staggered
function PowerBar.setMode(mode: string)
	hudMode = mode
	local n = 0
	for _, g in ipairs(groups) do
		local show = g.modes[mode] == true and not (kickFocus and CollectionService:HasTag(g.obj, "HideInKick"))
		if show then
			n += 1
		end
		UIMotion.slide(g.obj, g.home, g.away, show, if show then n * 0.04 else 0)
	end
	if mode ~= "flight" then
		fastHolder.Visible = false
		speedLabel.Visible = false
	end
	if mode == "hidden" or mode == "flight" then
		resultLabel.Visible = mode == "flight"
	else
		resultLabel.Visible = true
	end
end

-- KICK FOCUS (batch AC9): every frame tagged "HideInKick" slides away while the player stands in the kick zone, and comes back when the
-- Discovery scene / result card closes or the player steps off the zone. Only visibility changes: no button logic is touched.
function PowerBar.focused(): boolean
	return kickFocus
end

function PowerBar.setFocus(on: boolean)
	if kickFocus == on then
		return
	end
	kickFocus = on
	for _, obj in ipairs(CollectionService:GetTagged("HideInKick")) do -- tagged frames of other modules (not sliding groups)
		local known = false
		for _, g in ipairs(groups) do
			if g.obj == obj then
				known = true
				break
			end
		end
		if not known and obj:IsA("GuiObject") then
			if on then
				obj:SetAttribute("KickHidden", obj.Visible)
				obj.Visible = false
			elseif obj:GetAttribute("KickHidden") == true then
				obj.Visible = true
				obj:SetAttribute("KickHidden", nil)
			end
		end
	end
	if hudMode == "main" then
		PowerBar.setMode("main")
	end
end

function PowerBar.start(serverT0: number)
	t0 = serverT0
	tierLabel.Visible = false
	multLabel.Visible = false
	hint.Visible = true
	bar.Visible = true
	UIMotion.pop(bar, 0.8, 0.2)
	legend.Visible = kicks < 10 or PowerBar.alwaysLegend == true -- the guide only shows for the first 10 kicks, unless "Always show timing guide" is on in Settings
	hint.Text = if PowerBar.special then "RELEASE TO UNLEASH!" else "RELEASE TO KICK!"
	if formulaHolder then
		formulaHolder.Visible = false
	end
	PowerBar.setMode("kick")
end

function PowerBar.stop()
	t0 = nil
	hint.Visible = false
	UIMotion.pop(bar, 1.1, 0.22) -- batch G4: a light bounce on release
	task.delay(1.1, function()
		if not t0 then
			bar.Visible = false
			legend.Visible = false
		end
	end)
end

-- the timing result pops up beside the power meter + the power multiplier; PERFECT adds a very faint white flash
function PowerBar.showTier(tier: string, mult: number)
	kicks += 1
	tierLabel.Text = TIER_TEXT[tier] or tier
	tierLabel.TextColor3 = TIER_COLOR[tier] or C.white
	tierLabel.Visible = true
	UIMotion.pop(tierLabel, 1.6, 0.3)
	multLabel.Text = "Power x" .. UIStyle.num(mult)
	multLabel.Visible = true
	if tier == "PERFECT" and not UIMotion.reduced then
		flashLayer.BackgroundTransparency = 0.75
		UIMotion.tween(flashLayer, "fade", TweenInfo.new(0.08), { BackgroundTransparency = 1 })
		-- batch G4: the bar shakes for 0.3 s and the Perfect band flashes gold
		UIMotion.flash(perfectZone, C.gold, C.white)
		local face = PowerBar.barFace :: GuiObject
		local home = face.Position
		task.spawn(function()
			local started = os.clock()
			while os.clock() - started < 0.3 do
				local k = 1 - (os.clock() - started) / 0.3
				face.Position = home + UDim2.fromOffset(math.sin(os.clock() * 70) * 7 * k, math.cos(os.clock() * 55) * 3 * k)
				RunService.RenderStepped:Wait()
			end
			face.Position = home
		end)
	end
end

function PowerBar.setResult(text: string)
	resultLabel.Text = text
end

function PowerBar.setCombo(_text: string) end -- combo was removed along with the lane objects

export type Flight = { luck: number, zone: number, meters: number, nextN: number, remain: number, frac: number, fast: number, speed: number }

-- update the flight screen every frame
local ORANGE_F = Color3.fromHex("FF9A3D")
local flightSeen = { luck = -1, meters = -1, remain = -1, nextN = -1, frac = -1, fast = -1, speed = -1 } -- values already shown: only write properties when the displayed number changes
function PowerBar.setFlight(f: Flight)
	local S = flightSeen
	local luck100 = math.floor(f.luck * 100 + 0.5)
	if luck100 ~= S.luck then
		S.luck = luck100
		luckLabel.Text = ("%.2f"):format(f.luck) .. "X"
		-- Luck colour: gold -> orange -> pink by level
		local a = math.clamp((f.luck - 1) / 5, 0, 1)
		luckLabel.TextColor3 = if a < 0.5 then C.goldLight:Lerp(ORANGE_F, a * 2) else ORANGE_F:Lerp(C.pink, (a - 0.5) * 2)
	end
	if f.luck - lastLuck >= 0.1 then -- a small bounce each time it goes up a notch
		lastLuck = f.luck
		UIMotion.pop(luckLabel, 1.08, 0.18)
	end
	local zoneText = ("Marks passed: %d"):format(math.max(f.zone - 1, 0))
	if zoneLabel.Text ~= zoneText then
		zoneLabel.Text = zoneText
		zoneSwatch.BackgroundColor3 = if f.zone - 1 >= 10 then C.gold else C.white
		UIMotion.pop(zoneLabel.Parent.Parent :: GuiObject, 0.6, 0.25) -- the zone label "flips" when a Mark is passed
	end
	local meters = math.floor(f.meters + 0.5)
	if meters ~= S.meters then
		S.meters = meters
		meterLabel.Text = UIStyle.meters(f.meters)
	end
	local frac = math.floor(math.clamp(f.frac, 0, 1) * 500 + 0.5)
	if frac ~= S.frac then
		S.frac = frac
		progressFill.Size = UDim2.fromScale(frac / 500, 1)
	end
	local remain = math.floor(f.remain + 0.5)
	if remain ~= S.remain or f.nextN ~= S.nextN then
		S.remain, S.nextN = remain, f.nextN
		remainLabel.Text = if f.nextN >= 20 and (require(KKE:WaitForChild("Features")) :: any).EndlessLane ~= true then ("The Wall in %s"):format(UIStyle.meters(f.remain)) else ("Mark %d in %s"):format(f.nextN, UIStyle.meters(f.remain))
	end
	local fast10 = if f.fast > 1.05 then math.floor(f.fast * 10 + 0.5) else 0
	if fast10 ~= S.fast then
		S.fast = fast10
		fastHolder.Visible = fast10 > 0
		if fast10 > 0 then
			fastLabel.Text = "FAST FORWARD x" .. ("%.1f"):format(f.fast)
		end
	end
	local speed = math.floor(f.speed + 0.5)
	if speed ~= S.speed then
		S.speed = speed
		speedLabel.Visible = true
		speedLabel.Text = (if f.speed < 10000 then UIStyle.dots(f.speed) else UIStyle.num(f.speed)) .. " m/s" -- batch EL1b: real speed, shortened when large
	end
end

-- this kick's power formula (shown on release): Power X x1.5 Perfect [x2 Special Move] = Y
function PowerBar.showFormula(power: number, tierName: string, mult: number, special: boolean)
	if not formulaHolder then
		return
	end
	local total = power * mult * (if special then 2 else 1)
	formulaLabel.Text = ("<font color=\"#39B6FF\">Power %s</font>  <font color=\"#C9D2EE\">x%s %s</font>%s  <font color=\"#C9D2EE\">=</font>  %s"):format(
		UIStyle.num(power), UIStyle.num(mult), tierName, if special then "  <font color=\"#FFC531\">x2 Special Move</font>" else "", UIStyle.num(total))
	formulaHolder.Visible = true
	UIMotion.pop(formulaHolder, 0.85, 0.18)
	task.delay(1.6, function()
		if formulaHolder then
			formulaHolder.Visible = false
		end
	end)
end

-- name of the Special Move in flight (nil = none)
function PowerBar.setMove(name: string?)
	moveHolder.Visible = name ~= nil
	moveLabel.Text = name or ""
end

-- cash pop when a Mark is passed (already multiplied by Ball and Streak); a first-time pass gets gold text plus Gems. Added to the "This kick" total.
function PowerBar.popWall(n: number, amount: number, first: boolean, gems: number, broke: boolean)
	shotTotal += amount
	shotLabel.Text = "+" .. UIStyle.money(shotTotal)
	UIMotion.pop(shotLabel, 1.12, 0.15)
	if UIMotion.reduced then
		return
	end
	local side = if n % 2 == 0 then 0.24 else 0.76
	local holder = Instance.new("Frame")
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = UDim2.fromScale(side, 0.5)
	holder.Size = UDim2.fromOffset(360, 120)
	holder.Rotation = if n % 2 == 0 then -4 else 3
	holder.Parent = gui
	local title = UIStyle.text(holder, if first then ("MARK %d · NEW RECORD!"):format(n) elseif broke then ("Mark %d passed"):format(n) else ("Mark %d reached"):format(n), if first then 24 else 20, if first then C.gold else C.sub)
	title.Size = UDim2.new(1, 0, 0, 28)
	local money = UIStyle.text(holder, "+" .. UIStyle.money(amount), if first then 52 else 34, C.green)
	money.Position = UDim2.fromOffset(0, 28)
	money.Size = UDim2.new(1, 0, 0, 58)
	if gems > 0 then
		local g = UIStyle.text(holder, "", 26, Color3.fromHex("2FE0CF"))
		g.Position = UDim2.fromOffset(0, 88)
		g.Size = UDim2.new(1, 0, 0, 30)
		IconData.inline(g, ("{gem} +%d Gems"):format(gems))
	end
	UIMotion.pop(holder, 0.5, 0.2)
	task.delay(if first then 1.1 else 0.6, function()
		local t = UIMotion.tween(holder, "pos", TweenInfo.new(0.4, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new(0, 150, 1, -60) })
		t.Completed:Once(function()
			holder:Destroy()
		end)
	end)
end

-- flight distance: add the remaining distance cash to "This kick" when the ball stops
function PowerBar.addShot(amount: number)
	shotTotal += amount
	shotLabel.Text = "+" .. UIStyle.money(shotTotal)
end

-- start a flight
local flightSerial = 0
function PowerBar.beginFlight()
	shotTotal = 0
	shotLabel.Text = "+$0"
	lastLuck = 0
	for key in pairs(flightSeen) do
		flightSeen[key] = -1
	end
	zoneLabel.Text = ""
	PowerBar.setMode("flight")
	-- batch AF5b: the timing line and the distance come in 0.3 s after the ball has left the foot, so they do not sit on the ball
	flightSerial += 1
	local serial = flightSerial
	resultLabel.Visible = false
	meterLabel.Visible = false
	task.delay(0.3, function()
		if serial == flightSerial then
			meterLabel.Visible = true
			if hudMode == "flight" then
				resultLabel.Visible = true
			end
		end
	end)
end

-- "+$X" text flying from the centre of the screen to the Cash chip (Mark passed, reward claimed)
function PowerBar.flyCash(amount: number)
	if UIMotion.reduced then
		return
	end
	local l = UIStyle.text(gui, "+" .. UIStyle.money(amount), 40, C.green)
	l.AnchorPoint = Vector2.new(0.5, 0.5)
	l.Position = UDim2.fromScale(0.5, 0.45)
	l.Size = UDim2.fromOffset(300, 46)
	UIMotion.pop(l, 0.5, 0.2)
	task.delay(0.45, function()
		local t = UIMotion.tween(l, "pos", TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new(0, 150, 1, -60) })
		t.Completed:Once(function()
			l:Destroy()
		end)
	end)
end

-- Cash: counts up to the new value, bounces when it increases
function PowerBar.setCash(value: number, perSec: number)
	if value > shownCash + 0.5 and value - shownCash >= 1 then
		UIMotion.pop(cashLabel, 1.15, 0.2)
	end
	-- Cash is always shown rounded (no flickering decimals when income per second is below 1)
	UIMotion.count(cashLabel, shownCash, value, function(n: number): string
		return UIStyle.money(math.floor(n + 0.5))
	end, 0.4)
	shownCash = value
	rateLabel.Text = if perSec > 0 then "+" .. UIStyle.money(perSec) .. "/s" else ""
end

function PowerBar.setPower(text: string)
	powerLabel.Text = "Power " .. text
end

-- the Power number jumps (training level-up)
function PowerBar.popPower()
	UIMotion.pop(powerLabel, 1.35, 0.3)
end

function PowerBar.setBench(text: string)
	benchLabel.Text = text
end

export type Slot = { id: number?, icon: string?, income: string?, color: Color3?, variant: string?, variantColor: Color3?, price: string?, locked: boolean? }

-- BENCH BAR (batch AD1): bottom centre of the HUD, ONLY the players waiting off the pitch (at most 9, numbered 1 to 9); empty = nothing shown.
-- Players on the pitch, locked slots and unlock prices are no longer listed here (they live in the BAG). onClick(id): a cell was pressed.
function PowerBar.setBagCount(n: number)
	if bagCount then
		bagCount.Text = tostring(n)
	end
end

function PowerBar.setSlots(list: { Slot }, onClick: ((number) -> ())?)
	slotBar:ClearAllChildren()
	local n = math.min(#list, 9)
	local x0 = (762 - n * 70 + 8) / 2
	for i = 1, n do
		local s: Slot = list[i]
		local _, cell = UIStyle.box(slotBar, { size = UDim2.fromOffset(62, 62), pos = UDim2.fromOffset(x0 + (i - 1) * 70, 0), color = s.color or C.panel, radius = 14, stroke = 4 }, "TextButton")
		for _, extra in ipairs({ "Gloss", "Shine" }) do
			local e = cell:FindFirstChild(extra)
			if e then
				e:Destroy()
			end
		end
		local key = UIStyle.text(cell, tostring(i), 14, C.white)
		key.Position = UDim2.new(0, 5, 1, -20)
		key.Size = UDim2.fromOffset(18, 16)
		key.TextXAlignment = Enum.TextXAlignment.Left
		local face = IconData.new(cell, s.icon or "pos_mf", 54)
		face.AnchorPoint = Vector2.new(0.5, 0.5)
		face.Position = UDim2.fromScale(0.5, 0.5)
		local inc = UIStyle.text(cell, s.income or "", 15, C.green)
		inc.AnchorPoint = Vector2.new(0.5, 1)
		inc.Position = UDim2.new(0.5, 0, 0, -4)
		inc.Size = UDim2.fromOffset(90, 18)
		if s.variant then
			local tag = UIStyle.text(cell, s.variant, 11, s.variantColor or C.gold)
			tag.AnchorPoint = Vector2.new(1, 0)
			tag.Position = UDim2.new(1, -3, 0, 1)
			tag.Size = UDim2.fromOffset(56, 13)
			tag.TextXAlignment = Enum.TextXAlignment.Right
		end
		if onClick and s.id then
			local id = s.id;
			(cell :: TextButton).Activated:Connect(function()
				onClick(id)
			end)
		end
	end
end
-- phone-mode team chip: rarity colours of the 3 strongest players-- phone-mode team chip: rarity colours of the 3 strongest players on the pitch, number on the pitch, team income per second (pre-formatted text)
function PowerBar.setTeamChip(colors: { Color3 }, onField: number, rate: string)
	for i, sw in ipairs(chipSwatch) do
		sw.BackgroundColor3 = colors[i] or Color3.fromHex("141B33")
	end
	chipCount.Text = ("TEAM %d/11"):format(onField)
	chipRate.Text = rate
end

function PowerBar.setButtonEnabled(enabled: boolean)
	kickFace.BackgroundTransparency = if enabled then 0 else 0.45
end

return PowerBar
