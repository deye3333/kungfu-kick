# Batch AD1, part D: PowerBar (round gradient power meter with aura, mouse hold, bench bar, BAG tile) and TeamUI (BAG). Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def load(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as fh:
        return fh.read()


def save(rel, text):
    with io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def patch(rel, pairs):
    text = load(rel)
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new, 1)
    save(rel, text)


def cut(rel, tag, start, end, new):
    text = load(rel)
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    save(rel, text[:a] + new + text[b:])


PB = r"src\client\PowerBar.lua"
BAR = r'''	-- POWER METER (batch AD1): ONE evenly rounded pill, 60 px wide, 4 px ink outline. The colour is a single continuous gradient from the
	-- bottom up: red #FF2E2E, orange #FF7A1A (35%), amber #FFC21A (65%), yellow #FFF06A (88%), white-hot #FFFFFF (100%); the fill is itself a
	-- rounded frame, so nothing square sticks out. The Perfect zone at the top is marked with two small ink ticks; the timing thresholds
	-- are untouched (Balance.Rhythm). While charging, the meter has a soft pulsing neon aura in the colour under the marker; the outline and
	-- the marker take that colour too (PowerBar.chargeColor is also used for the 3D charge aura and the contact shock ring).
	local barHolder, barFace = UIStyle.box(gui, { size = UDim2.fromOffset(60, 384), pos = UDim2.fromOffset(758, 138), color = Color3.fromHex("2A2440"), radius = 30, stroke = 4, shadow = 6 })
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
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.BorderSizePixel = 0
	fill.BackgroundColor3 = Color3.new(1, 1, 1)
	fill.Position = UDim2.fromOffset(7, 7)
	fill.Size = UDim2.new(1, -14, 1, -14)
	fill.Parent = barFace
	UIStyle.corner(fill, 23)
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
	for _, sx in ipairs({ 0, 1 }) do -- two small ink ticks where the Perfect zone begins
		local tick = Instance.new("Frame")
		tick.AnchorPoint = Vector2.new(sx, 0.5)
		tick.Position = UDim2.fromScale(sx, 1 - PowerBar.perfectFrom)
		tick.Size = UDim2.fromOffset(13, 4)
		tick.BackgroundColor3 = C.ink
		tick.BorderSizePixel = 0
		tick.Parent = fill
	end
	perfectZone = Instance.new("Frame") -- kept only as the target of the old "entered Perfect" flash
	perfectZone.BackgroundTransparency = 1
	perfectZone.Size = UDim2.new()
	perfectZone.Parent = fill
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
'''
cut(PB, "bar", "\tlocal barHolder, barFace = UIStyle.box(gui, { size = UDim2.fromOffset(88, 384)", "\thint = UIStyle.text(barHolder, \"RELEASE TO KICK!\", 34, C.white)\n", BAR + "\thint = UIStyle.text(barHolder, \"RELEASE TO KICK!\", 34, C.white)\n")
patch(PB, [
    ("vars", "local CollectionService = game:GetService(\"CollectionService\")\n",
     "local CollectionService = game:GetService(\"CollectionService\")\n"
     "-- power meter colours (batch AD1): position on the meter (0 = bottom, 1 = top) -> colour\n"
     "local METER_STOPS = { { 0, Color3.fromHex(\"FF2E2E\") }, { 0.35, Color3.fromHex(\"FF7A1A\") }, { 0.65, Color3.fromHex(\"FFC21A\") }, { 0.88, Color3.fromHex(\"FFF06A\") }, { 1, Color3.fromHex(\"FFFFFF\") } }\n"
     "local function meterColor(p: number): Color3\n"
     "\tfor i = 2, #METER_STOPS do\n\t\tlocal a, b = METER_STOPS[i - 1], METER_STOPS[i]\n\t\tif p <= b[1] then\n\t\t\treturn a[2]:Lerp(b[2], math.clamp((p - a[1]) / (b[1] - a[1]), 0, 1))\n\t\tend\n\tend\n\treturn METER_STOPS[#METER_STOPS][2]\nend\n"
     "PowerBar.chargeColor = Color3.new(1, 1, 1) -- colour under the marker while charging (also the 3D aura and the contact ring)\n"
     "local glows: { Frame } = {}\nlocal barStroke: UIStroke? = nil\nlocal glowOn = false\n"),
    ("tick", "\t\t\tlocal p = KickSim.barPos(workspace:GetServerTimeNow() - t0)\n\t\t\tmarker.Position = UDim2.fromScale(0.5, 1 - p)\n",
     "\t\t\tlocal p = KickSim.barPos(workspace:GetServerTimeNow() - t0)\n\t\t\tmarker.Position = UDim2.fromScale(0.5, 1 - p)\n"
     "\t\t\t-- neon aura in the colour under the marker, gently pulsing; outline and marker take the colour\n"
     "\t\t\tlocal col = meterColor(p)\n\t\t\tPowerBar.chargeColor = col\n\t\t\tglowOn = true\n"
     "\t\t\tlocal pulse = if UIMotion.reduced then 0 else 0.05 * math.sin(os.clock() * 9)\n"
     "\t\t\tfor i, g in ipairs(glows) do\n\t\t\t\tg.BackgroundColor3 = col\n\t\t\t\tg.BackgroundTransparency = 0.55 + 0.13 * i + pulse\n\t\t\tend\n"
     "\t\t\tmarker.BackgroundColor3 = col:Lerp(Color3.new(1, 1, 1), 0.4)\n"
     "\t\t\tif barStroke then\n\t\t\t\tbarStroke.Color = col\n\t\t\tend\n"),
    ("tickoff", "\t\t\tinPerfect = now\n\t\tend\n\tend)\nend\n",
     "\t\t\tinPerfect = now\n\t\telseif glowOn then -- not charging: no aura, ink outline\n\t\t\tglowOn = false\n"
     "\t\t\tfor _, g in ipairs(glows) do\n\t\t\t\tg.BackgroundTransparency = 1\n\t\t\tend\n"
     "\t\t\tif barStroke then\n\t\t\t\tbarStroke.Color = C.ink\n\t\t\tend\n"
     "\t\tend\n\tend)\nend\n"),
    ("input", "\tUserInputService.InputBegan:Connect(function(input, processed)\n\t\tif not processed and input.KeyCode == Enum.KeyCode.F then\n\t\t\tdown()\n\t\tend\n\tend)\n",
     "\t-- batch AD1: charge by HOLDING the left mouse button (or a finger) anywhere on the screen that is not a UI button; the F key no longer kicks\n"
     "\tUserInputService.InputBegan:Connect(function(input, processed)\n\t\tif not processed and (input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch) then\n\t\t\tdown()\n\t\tend\n\tend)\n"),
    ("inputend", "\t\t\tor input.UserInputType == Enum.UserInputType.Touch\n\t\t\tor input.KeyCode == Enum.KeyCode.F\n", "\t\t\tor input.UserInputType == Enum.UserInputType.Touch\n"),
    ("hintF", "local kickHint = UIStyle.text(kickFace, \"hold · F\", 16, C.white)", "local kickHint = UIStyle.text(kickFace, \"hold mouse\", 16, C.white)"),
    ("pill", "\tlocal _ = pillHolder\n", "\tpillHolder.Visible = false -- batch AD1: the \"MARKS PASSED\" pill is gone from the flight screen\n"),
    ("tile", "local right = UIStyle.tile(gui, \"team\", C.green, \"Team\", function()", "local right = UIStyle.tile(gui, \"team\", C.green, \"Bag\", function() -- batch AD1: the Team panel became the BAG"),
    ("badge", "\tPowerBar.tiles = { book = left:GetChildren()[1], guide = shop, team = right }\n",
     "\tPowerBar.tiles = { book = left:GetChildren()[1], guide = shop, team = right }\n"
     "\tlocal bagHolder, bagFace = UIStyle.box(right, { size = UDim2.fromOffset(46, 28), pos = UDim2.new(1, 4, 0, -8), anchor = Vector2.new(1, 0), color = C.blue, radius = 12, stroke = 3 })\n"
     "\tbagHolder.ZIndex = 3\n\tbagCount = UIStyle.text(bagFace, \"0\", 18, C.white)\n\tbagCount.Size = UDim2.fromScale(1, 1)\n"),
    ("bagvar", "local glows: { Frame } = {}\n", "local bagCount: TextLabel? = nil\nlocal glows: { Frame } = {}\n"),
    ("slottype", "export type Slot = { icon: string?,", "export type Slot = { id: number?, icon: string?,"),
])
SLOTS = r'''-- BENCH BAR (batch AD1): bottom centre of the HUD, ONLY the players waiting off the pitch (at most 9, numbered 1 to 9); empty = nothing shown.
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
'''
cut(PB, "slots", "-- the 11-slot on-pitch bar: filled slot (rarity colour + base income above)", "-- phone-mode team chip: rarity colours of the 3 strongest players", SLOTS + "-- phone-mode team chip: rarity colours of the 3 strongest players")

# ---------------------------------------------------------------- TeamUI: the Team panel becomes the BAG
TU = r"src\client\TeamUI.lua"
patch(TU, [
    ("title", "local face = makePanel(\"team\", \"TEAM\", Vector2.new(1120, 620), \"cash\")", "local face = makePanel(\"team\", \"BAG\", Vector2.new(1120, 620), \"cash\") -- batch AD1: the Team panel is the BAG now"),
    ("decl", "local pitch: Frame, benchGrid: Frame, detail: Frame\n", "local pitch: Frame, benchGrid: any, detail: Frame\nlocal swapFor: number? = nil -- BAG swap mode: this benched player waits for an EQUIPPED card to be tapped\n"),
    ("grid", "\tbenchGrid = Instance.new(\"Frame\")\n\tbenchGrid.BackgroundTransparency = 1\n",
     "\tbenchGrid = Instance.new(\"ScrollingFrame\") -- batch AD1: every owned player (up to 27 cards), so it scrolls\n\tbenchGrid.BorderSizePixel = 0\n\tbenchGrid.ScrollBarThickness = 8\n\tbenchGrid.ScrollingDirection = Enum.ScrollingDirection.Y\n\tbenchGrid.CanvasSize = UDim2.new()\n\tbenchGrid.BackgroundTransparency = 1\n"),
    ("best", "UIStyle.button(face, \"BEST LINEUP\", 20,", "UIStyle.button(face, \"EQUIP BEST\", 20,"),
    ("note", "\"When the bench is full, the weakest player is sold automatically. Sell price is 30 seconds of that player's income. Pitch positions are just for show.\"",
     "\"EQUIPPED players stand on your pitch and earn Cash. When the bag is full, the weakest spare player is sold automatically. Sell price is 30 seconds of that player's income.\""),
    ("sorted", "T(face, \"Sorted by income, highest first\", 15, C.sub, 800, 48, 298, 20, Enum.TextXAlignment.Right)", "T(face, \"Equipped first, then by income\", 15, C.sub, 860, 48, 238, 20, Enum.TextXAlignment.Right)"),
    ("btitle", "benchTitle = T(face, \"\", 24, C.white, 540, 44, 190, 30)", "benchTitle = T(face, \"\", 22, C.white, 540, 44, 330, 30)"),
    ("full", "local bh, bf = UIStyle.box(face, { size = UDim2.fromOffset(64, 28), pos = UDim2.fromOffset(726, 45),", "local bh, bf = UIStyle.box(face, { size = UDim2.fromOffset(64, 28), pos = UDim2.fromOffset(1030, 14),"),
    ("empty", "T(detail, \"Select a player to field or sell.\", 17, C.sub, 16, 0, 500, 74)", "T(detail, if swapFor then \"Pitch full: tap an EQUIPPED player to swap out.\" else \"Select a player to equip, unequip or sell.\", 17, C.sub, 16, 0, 500, 74)"),
    ("act", "UIStyle.button(detail, if c.slot then \"BENCH\" else \"FIELD\", 17,", "UIStyle.button(detail, if c.slot then \"UNEQUIP\" else \"EQUIP\", 15,"),
    ("nofree", "\t\t\t\tsay(\"No free slot. Bench a player or unlock another slot.\")\n", "\t\t\t\tswapFor = c.id -- pitch full: the next EQUIPPED card tapped is swapped out\n\t\t\t\tsay(\"Pitch full: tap an EQUIPPED player to swap out, or unlock another slot.\")\n"),
    ("hud", "\tfor i = 1, TeamConfig.SlotCount do -- 11-slot bar on the HUD: the next slot shows its unlock price, the rest are locked\n\t\tif not slots[i] then\n"
            "\t\t\tslots[i] = if i == state.unlocked + 1 and state.slotCost then { price = UIStyle.money(state.slotCost) } elseif i > state.unlocked then { locked = true } else {}\n\t\tend\n\tend\n\tPowerBar.setSlots(slots)\n",
     "\t-- batch AD1: the HUD bar lists ONLY the players off the pitch (first 9, strongest first). Pressing one equips it when a pitch slot is free,\n"
     "\t-- otherwise the BAG opens in swap mode for that player.\n"
     "\tlocal spare: { PowerBar.Slot } = {}\n"
     "\tfor i, c in ipairs(bench) do\n\t\tif i > 9 then\n\t\t\tbreak\n\t\tend\n"
     "\t\tlocal R = TeamConfig.Rarities[c.rarity]\n"
     "\t\tspare[i] = { id = c.id, income = UIStyle.money(c.income) .. \"/s\", color = R.color, icon = IconData.posOf(c.name), variant = if c.variant == 2 then \"RAINBOW\" elseif c.variant == 1 then \"GOLD\" else nil, variantColor = if c.variant == 2 then C.pink else C.gold }\n"
     "\tend\n"
     "\tPowerBar.setSlots(spare, function(id: number)\n"
     "\t\tlocal free = firstFreeSlot()\n"
     "\t\tif free then\n\t\t\tsend(\"place\", id, free)\n"
     "\t\telse\n\t\t\tselected, swapFor = id, id\n\t\t\tTeamUI.show(\"team\", true)\n\t\t\tsay(\"Pitch full: tap an EQUIPPED player to swap out.\")\n\t\tend\n"
     "\tend)\n"
     "\tPowerBar.setBagCount(#state.cards)\n"),
])
GRID = r'''	-- BAG GRID (batch AD1): every owned player, EQUIPPED ones first. An equipped card has a green outline #5CFF7A, a light green face and an
	-- EQUIPPED ribbon; a spare card has an EQUIP button. Tapping a card selects it (the box below shows EQUIP / UNEQUIP / SELL);
	-- in swap mode tapping an EQUIPPED card swaps the waiting player in.
	benchTitle.Text = ("ON PITCH %d/%d  ·  BAG %d/%d"):format(onField, TeamConfig.SlotCount, #bench, TeamConfig.BenchMax)
	benchFull.Visible = #bench >= TeamConfig.BenchMax
	benchGrid:ClearAllChildren()
	local cells = {}
	local all: { CardInfo } = {}
	for _, c in ipairs(state.cards) do
		if c.slot then
			table.insert(all, c)
		end
	end
	for _, c in ipairs(bench) do
		table.insert(all, c)
	end
	local EQUIPPED = Color3.fromHex("5CFF7A")
	benchGrid.CanvasSize = UDim2.fromOffset(0, math.ceil(#all / 4) * 74 + 4)
	for i, c in ipairs(all) do
		local col, row = (i - 1) % 4, math.floor((i - 1) / 4)
		local on = c.slot ~= nil
		local cell = Instance.new("TextButton")
		cell.Text = ""
		cell.AutoButtonColor = false
		cell.Position = UDim2.fromOffset(4 + col * 136, 4 + row * 74)
		cell.Size = UDim2.fromOffset(128, 66)
		cell.BackgroundColor3 = if on then (if UIStyle.Theme == "Cartoon" then Color3.fromHex("D5F7DC") else Color3.fromHex("1F4D33")) else C.panel2
		cell.BorderSizePixel = 0
		cell.Parent = benchGrid
		UIStyle.corner(cell, 14)
		local st = UIStyle.stroke(cell, 4, if c.id == selected then C.gold elseif on then EQUIPPED else C.ink)
		st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		local R = TeamConfig.Rarities[c.rarity]
		local _, nick, short = splitName(c.name)
		local p = portrait(cell, 30, if c.variant > 0 then C.gold else R.color, R.color, c.name)
		p.Position = UDim2.fromOffset(6, 5)
		T(cell, short, 13, C.sub, 42, 3, 28, 16)
		if c.variant > 0 then
			T(cell, if c.variant == 2 then "RAINBOW" else "GOLD", 11, if c.variant == 2 then C.pink else C.gold, 70, 4, 56, 14)
		end
		T(cell, nick, 14, C.white, 42, 18, 84, 17).TextTruncate = Enum.TextTruncate.AtEnd
		T(cell, UIStyle.money(c.income) .. "/s", 14, C.green, 8, 42, 60, 18)
		local tag = Instance.new(if on then "Frame" else "TextButton")
		tag.Position = UDim2.fromOffset(64, 42)
		tag.Size = UDim2.fromOffset(60, 19)
		tag.BackgroundColor3 = if on then EQUIPPED else C.blue
		tag.BorderSizePixel = 0
		tag.Parent = cell
		UIStyle.corner(tag, 8)
		if tag:IsA("TextButton") then
			tag.Text = ""
			tag.AutoButtonColor = false
		end
		local tl = T(tag, if on then "EQUIPPED" else "EQUIP", 11, C.ink, 0, 0, 60, 19, Enum.TextXAlignment.Center)
		local ts = tl:FindFirstChildOfClass("UIStroke")
		if ts then
			ts.Enabled = false
		end
		local function equip()
			local free = firstFreeSlot()
			if free then
				swapFor = nil
				send("place", c.id, free)
			else
				selected, swapFor = c.id, c.id
				say("Pitch full: tap an EQUIPPED player to swap out.")
				refresh()
			end
		end
		if tag:IsA("TextButton") then
			tag.Activated:Connect(equip)
		end
		cell.Activated:Connect(function()
			if on and swapFor and cardById(swapFor) and c.slot then
				local id = swapFor
				swapFor = nil
				selected = id
				send("swap", id, c.slot)
				return
			end
			if not on then
				swapFor = nil
			end
			selected = c.id
			refresh()
		end)
		table.insert(cells, cell)
	end
'''
cut(TU, "grid", "\t-- 4 x 4 bench, sorted by income (highest first)\n", "\tif panels.team.Visible and not benchGrid:GetAttribute(\"Shown\") then\n", GRID + "\tif panels.team.Visible and not benchGrid:GetAttribute(\"Shown\") then\n")
patch(r"src\client\Stations.lua", [
    ("sellmsg", "TeamUI.say(\"Sell spot: pick a benched player in the Team panel, or sell all Common\")", "TeamUI.say(\"Sell spot: pick a spare player in the BAG, or sell all Common\")"),
])
print("patched D")
