--!strict
-- Panels and scenes laid over the HUD (design frame 1280x720):
--   Team        player list, field / bench / sell, unlock more slots
--   Collection  types collected so far + public base odds
--   Shop        4 upgrade cards (buy x1 / x10 / Max), Robux tab left empty as "coming soon"
--   Discovery   cinematic scene after every valid kick
-- The client only sends requests with an id / stat name; every result (who is recruited, prices, money) is decided by the server.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local TeamConfig = require(KKE:WaitForChild("TeamConfig"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local Econ = require(KKE:WaitForChild("Econ"))
local Balance = require(KKE:WaitForChild("Balance"))
local UILayout = require(script.Parent.UILayout)
local SFX = require(script.Parent.SFX)
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local PowerBar = require(script.Parent.PowerBar)
local IconData = require(script.Parent.IconData)

local C = UIStyle.C
local TeamUI = {}
local REVEAL_SOUND = { "rv_common", "rv_uncommon", "rv_rare", "rv_epic", "rv_legend", "rv_mythic" }

type CardInfo = { id: number, name: string, rarity: number, variant: number, income: number, broke: number, slot: number? }
local state = { cards = {} :: { CardInfo }, unlocked = TeamConfig.FreeSlots, slotCost = nil :: number?, book = {} :: { [string]: number } }
local localPlayer = Players.LocalPlayer
local action: RemoteFunction
local upgradeAction: RemoteFunction
local gui: ScreenGui
local dim: Frame
local toast: TextLabel
local panels: { [string]: Frame } = {}
local listScroll: ScrollingFrame, listHeader: TextLabel, unlockLabel: TextLabel, unlockHolder: Frame
local bookCells: { [string]: { label: TextLabel, dots: { Frame }, gems: number } } = {}
local bookCount: TextLabel
local shopCash: TextLabel
type ShopCard = any
local shopCards: { [string]: ShopCard } = {}

local RARITY_UPPER = { "COMMON", "UNCOMMON", "RARE", "EPIC", "LEGENDARY", "MYTHIC" } -- kept as a table (string.upper could not uppercase the old accented names)
local UPGRADE_LOOK = {
	Power = { color = C.gold, desc = "Ball flies farther and harder" },
	Roll = { color = Color3.fromHex("FF6B5E"), desc = "The ball flies 4% farther per level." },
	Luck = { color = C.goldLight, desc = "Rare players show up more often" },
	Train = { color = C.blue, desc = "Players earn more Cash" },
}

local function upLevel(key: string): number
	local v = localPlayer:GetAttribute("Up_" .. key)
	return if typeof(v) == "number" then v else 0
end

local function cashNow(): number
	local ls = localPlayer:FindFirstChild("leaderstats")
	local c = ls and ls:FindFirstChild("Cash")
	return if c and c:IsA("NumberValue") then c.Value else 0
end

-- real income per second of one of my players (Training already applied)
local function incomeOf(c: CardInfo): number
	return c.income * Econ.Upgrades.Train.step ^ upLevel("Train")
end

-- S of the current World (upgrade and Ball prices are multiplied by S)
local function worldS(): number
	local belt = localPlayer:GetAttribute("Belt")
	return Econ.S((if typeof(belt) == "number" then belt else 0) + 1)
end

local function say(text: string)
	if text == "" then
		return
	end
	toast.Text = text
	toast.Visible = true
	UIMotion.pop(toast, 0.8, 0.2)
	task.delay(2.5, function()
		if toast.Text == text then
			toast.Visible = false
		end
	end)
end

local function send(act: string, a: number?, b: number?)
	task.spawn(function()
		local called, ok, msg = pcall(action.InvokeServer, action, act, a, b)
		if not called then
			return -- the server call failed (server error or player leaving): change nothing
		end
		if ok and (act == "sell" or act == "sellCommon") then
			SFX.play("coins") -- player sold
			require(script.Parent.VfxKit).celebrate("sell") -- style v1 stars (batch AC11)
		end
		if typeof(msg) == "string" then
			say(msg)
		end
	end)
end

local function firstFreeSlot(): number?
	local used = {}
	for _, c in ipairs(state.cards) do
		if c.slot then
			used[c.slot] = true
		end
	end
	for slot = 1, state.unlocked do
		if not used[slot] then
			return slot
		end
	end
	return nil
end

---------------------------------------------------------------- open / close panels
local onOpen: { [string]: () -> () } = {} -- what to do each time a panel opens (staggered reveal, remember the Collection)
local function closeAll()
	local any = false
	for _, p in pairs(panels) do
		if p.Visible then
			UIMotion.panel(p, if any then nil else dim, false) -- the dark backdrop fades out with the panel
			any = true
		end
	end
	if not any then
		dim.Visible = false
	else
		SFX.play("ui_close")
	end
end

local function dataReady(): boolean -- has the profile finished loading (the server sets the DataState attribute)
	return localPlayer:GetAttribute("DataState") == "ready"
end
TeamUI.dataReady = dataReady

local function toggle(name: string)
	local p = panels[name]
	if not p.Visible and not dataReady() then
		return -- profile still loading: do not open panels yet
	end
	if p.Visible then
		closeAll()
		return
	end
	for other, q in pairs(panels) do
		if other ~= name then
			q.Visible = false
		end
	end
	dim.Visible = true
	SFX.play("ui_open")
	UIMotion.panel(p, dim, true)
	if onOpen[name] then
		onOpen[name]()
	end
end

-- panel text (no ink outline) placed at absolute coordinates on the design frame
local function T(parent: Instance, text: string, size: number, color: Color3, x: number, y: number, w: number, h: number, align: Enum.TextXAlignment?): TextLabel
	local l = UIStyle.text(parent, text, size, color)
	l.Position = UDim2.fromOffset(x, y)
	l.Size = UDim2.fromOffset(w, h)
	l.TextXAlignment = align or Enum.TextXAlignment.Left
	local st = l:FindFirstChildOfClass("UIStroke")
	if st then
		if UIStyle.Theme == "Cartoon" and color ~= C.ink then
			st.Thickness = math.min(st.Thickness, 2) -- cartoon theme: panels are cream, so panel text keeps a thin ink outline
		else
			st.Enabled = false
		end
	end
	return l
end
TeamUI.T = T

-- placeholder portrait (head + shirt on a dark background, rarity-coloured ring); the icon pass replaces it with Blender renders
local function portrait(parent: Instance, size: number, shirt: Color3, ring: Color3?, playerName: string?): Frame
	local f = Instance.new("Frame")
	f.Size = UDim2.fromOffset(size, size)
	f.BackgroundColor3 = if playerName then shirt elseif UIStyle.Theme == "Cartoon" then Color3.fromHex("E6D6B4") else Color3.fromHex("141B33")
	f.BorderSizePixel = 0
	f.Parent = parent
	UIStyle.corner(f, math.floor(size * 0.27))
	local st = UIStyle.stroke(f, 4, ring)
	st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	if playerName then -- bust portrait by position (Blender render) on the rarity colour / Gold variant colour
		local img = IconData.new(f, IconData.posOf(playerName), size)
		img.Size = UDim2.fromScale(1, 1)
		return f
	end
	local head = Instance.new("Frame")
	head.AnchorPoint = Vector2.new(0.5, 0)
	head.Position = UDim2.fromScale(0.5, 0.16)
	head.Size = UDim2.fromScale(0.3, 0.3)
	head.BackgroundColor3 = Color3.fromHex("FFD9A8")
	head.BorderSizePixel = 0
	head.Parent = f
	UIStyle.corner(head, 4)
	local body = Instance.new("Frame")
	body.AnchorPoint = Vector2.new(0.5, 0)
	body.Position = UDim2.fromScale(0.5, 0.44)
	body.Size = UDim2.fromScale(0.5, 0.38)
	body.BackgroundColor3 = shirt
	body.BorderSizePixel = 0
	body.Parent = f
	UIStyle.corner(body, 4)
	return f
end
TeamUI.portrait = portrait

-- split "Coiling Dragon Midfielder" into position, nickname, short code
local POS_SHORT = { Keeper = "GK", Defender = "DF", Midfielder = "MF", Striker = "ST" } -- names end with the position ("Coiling Dragon Midfielder")
local function splitName(name: string): (string, string, string)
	-- batch W1: club players -> club name, player name, club initials
	local id = Econ.PlayerIdOf[name]
	local info = id and Econ.PlayerById[id]
	if info then
		local clubName = Econ.Clubs[info.club].name
		local initials = ""
		for word in clubName:gmatch("%a+") do
			initials ..= word:sub(1, 1)
		end
		return clubName, name, initials:sub(1, 3)
	end
	for pos: string, short: string in pairs(POS_SHORT) do
		if name:sub(-#pos) == pos then
			return pos, name:sub(1, #name - #pos - 1), short
		end
	end
	return "", name, ""
end

-- PANEL FRAME v2: gold title tag hanging on the top edge, red close button, wallet chips (Cash / Gems / per panel) at the top right edge
local wallets: { [string]: { cash: TextLabel?, gems: TextLabel? } } = {}
local function refreshWallets()
	local gems = localPlayer:GetAttribute("Gems")
	for _, w in pairs(wallets) do
		if w.cash then
			w.cash.Text = UIStyle.money(math.floor(cashNow()))
		end
		if w.gems then
			w.gems.Text = UIStyle.num(if typeof(gems) == "number" then gems else 0)
		end
	end
end
local function chip(holder: Instance, right: number, width: number, color: Color3, iconName: string?): TextLabel
	local _, f = UIStyle.box(holder, { size = UDim2.fromOffset(width, 46), pos = UDim2.new(1, -right, 0, -26), anchor = Vector2.new(1, 0), color = C.ink, radius = 18, stroke = 5 })
	local l = T(f, "", 26, color, 0, 0, width, 46, Enum.TextXAlignment.Center)
	l.Size = UDim2.fromScale(1, 1)
	if iconName then -- v2 Cash / Gems icon at the start of the chip
		local img = IconData.new(f, iconName, 34)
		img.Position = UDim2.new(0, 8, 0.5, -17)
		l.Position = UDim2.fromOffset(40, 0)
		l.Size = UDim2.new(1, -46, 1, 0)
	end
	return l
end
-- opts.footer: height of the FOOTER pinned outside the scroll area (Shrine: the hold-1-second button); opts.maxWidth: max width (real px) in phone mode.
-- Returns (panel body, pinned footer or nil). Desktop: the body covers the whole panel face as before. Phone mode (UILayout): the panel shrinks to the
-- safe-area width, is no taller than the safe area, its header stays put, and the body sits in a vertical scrolling frame.
local function makePanel(name: string, title: string, size: Vector2, wallet: string?, opts: { footer: number?, maxWidth: number? }?): (GuiObject, GuiObject?)
	local holder, face = UIStyle.box(gui, { size = UDim2.fromOffset(size.X, size.Y), pos = UDim2.new(0.5, 0, 0.5, 10), anchor = Vector2.new(0.5, 0.5), color = C.panel, radius = 30, stroke = 6, shadow = 10 })
	holder.Visible = false
	holder.ZIndex = 5
	face.Active = true -- stop clicks from passing through to the HUD
	panels[name] = holder
	local tw = game:GetService("TextService"):GetTextSize(title, 36, Enum.Font.GothamBlack, Vector2.new(2000, 100)).X -- tag width follows the text, 26 px horizontal padding as in the design
	local _, tag = UIStyle.box(holder, { size = UDim2.fromOffset(tw + 52, 52), pos = UDim2.fromOffset(34, -34), color = C.gold, radius = 20, stroke = 6, shadow = 6 })
	local tl = T(tag, title, 34, C.ink, 0, 0, 10, 10, Enum.TextXAlignment.Center)
	tl.Size = UDim2.fromScale(1, 1)
	local xh, _, x = UIStyle.button(holder, "X", 28, { size = UDim2.fromOffset(60, 60), pos = UDim2.new(1, -22, 0, -30), anchor = Vector2.new(1, 0), color = C.red, radius = 18, stroke = 6, shadow = 6 }, closeAll)
	x.TextColor3 = C.white
	xh.ZIndex = 6
	if wallet then
		local w: { cash: TextLabel?, gems: TextLabel? } = {}
		if wallet == "cash" or wallet == "both" then
			w.cash = chip(holder, if wallet == "both" then 236 else 96, 170, C.green, "cash")
		end
		if wallet == "both" then
			w.gems = chip(holder, 96, 130, Color3.fromHex("2FE0CF"), "gem")
		end
		wallets[name] = w
	end
	local footerH = if opts and opts.footer then opts.footer else 0
	local content = Instance.new("Frame")
	content.Name = "Content"
	content.BackgroundTransparency = 1
	content.Size = UDim2.fromScale(1, 1)
	content.Parent = face
	local scroll = Instance.new("ScrollingFrame")
	scroll.Name = "Scroll"
	scroll.BackgroundTransparency = 1
	scroll.BorderSizePixel = 0
	scroll.ScrollingDirection = Enum.ScrollingDirection.Y
	scroll.ScrollBarThickness = 8
	scroll.ScrollBarImageColor3 = C.gold
	scroll.Visible = false
	scroll.Parent = face
	local footer: Frame? = nil
	if footerH > 0 then
		local ft = Instance.new("Frame")
		ft.Name = "Footer"
		ft.BackgroundTransparency = 1
		ft.AnchorPoint = Vector2.new(0, 1)
		ft.Position = UDim2.fromScale(0, 1)
		ft.Size = UDim2.new(1, 0, 0, footerH)
		ft.ZIndex = 2
		ft.Parent = face
		footer = ft
	end
	local PH = UILayout.Phone
	local function unit(L: any): number -- real px per design unit of the panel
		local safeW = L.W - L.safeLeft - L.safeRight
		local kp = math.min(1, (safeW - PH.Panel.side) / size.X)
		if opts and opts.maxWidth then
			kp = math.min(kp, opts.maxWidth / size.X)
		end
		return kp
	end
	UILayout.cluster(holder, { f = function(L)
		return unit(L) / L.k
	end, at = function(L)
		local kp = unit(L)
		local top = 34 * kp + 3 -- leave room for the gold title tag and the close button sticking out above the panel edge
		local h = math.min(size.Y * kp, L.H - L.B - PH.Panel.vertical - top)
		local free = L.H - L.B - top - h
		return Vector2.new(0.5, 0), (L.safeLeft + L.W - L.safeRight) / 2, top + math.max(free, 0) / 2
	end, apply = function(mode: string, L: any)
		if mode == "phone" then
			local kp = unit(L)
			local h = math.min(size.Y * kp, L.H - L.B - PH.Panel.vertical - (34 * kp + 3))
			holder.Size = UDim2.fromOffset(size.X, h / kp)
			scroll.Visible = true
			scroll.Size = UDim2.new(1, 0, 1, -footerH)
			scroll.CanvasSize = UDim2.fromOffset(0, size.Y - footerH)
			content.Parent = scroll
			content.Size = UDim2.fromOffset(size.X, size.Y - footerH)
		else
			holder.Size = UDim2.fromOffset(size.X, size.Y)
			content.Parent = face
			content.Size = UDim2.fromScale(1, 1)
			scroll.Visible = false
		end
	end })
	return content, footer
end

---------------------------------------------------------------- Coach's Dojo (per Dojo.dc.html): Coach column + 4 upgrade rows
local PER = { Power = "+10% per level", Roll = "+4% per level", Luck = "+0.1 per level", Train = "+3% per level" }
local function nextCost(key: string): number?
	local u = Econ.Upgrades[key]
	local level = upLevel(key)
	if level >= u.max then
		return nil
	end
	return math.ceil(Econ.upgradeCost(key, level) * worldS())
end

-- levels affordable with the current cash and their total price (ONLY for display on the MAX button; the server recomputes when it gets the request)
local function maxQuote(key: string): (number, number)
	local u = Econ.Upgrades[key]
	local level, cash, S = upLevel(key), cashNow(), worldS()
	local n, total = 0, 0
	while level + n < u.max and n < 500 do
		local cost = math.ceil(Econ.upgradeCost(key, level + n) * S)
		if total + cost > cash then
			break
		end
		total += cost
		n += 1
	end
	return n, total
end

local function valueText(key: string, level: number, withLabel: boolean): string
	local u = Econ.Upgrades[key]
	if key == "Luck" then
		return "+" .. UIStyle.num(u.step * level)
	elseif key == "Power" then
		local ball = localPlayer:GetAttribute("Ball") -- batch SH1: the equipped ball carries the Kick Power multiplier
		return (if withLabel then "Power " else "") .. UIStyle.num(Econ.power(level, if typeof(ball) == "number" then ball else 0) * worldS())
	end
	return "x" .. UIStyle.num(u.step ^ level)
end

local coachHint: TextLabel
local coachInfoRemote: RemoteFunction
local function askCoach()
	task.spawn(function()
		local called, info = pcall(coachInfoRemote.InvokeServer, coachInfoRemote)
		if not called or typeof(info) ~= "table" then
			return
		end
		local text: string
		local suggest = "Power"
		if info.done then
			text = "You've reached The Wall at Mark 20. Head to the Belt Up Shrine!"
			suggest = "Train"
		elseif info.need == nil then
			text = ("Mark %d is still far off. Buy a better Ball at the Shop, then come back."):format(info.wall)
		elseif info.need == 0 then
			text = ("One Perfect kick is enough to pass Mark %d. Go kick!"):format(info.wall)
			suggest = "Luck"
		else
			text = ("%d more Kick Power levels and a plain Perfect kick will pass Mark %d."):format(info.need, info.wall)
		end
		coachHint.Text = text
		for key, card in pairs(shopCards) do
			card.badge.Visible = key == suggest -- "BEST BUY" badge on the suggested row
		end
	end)
end

local function refreshShop()
	refreshWallets()
	if not panels.shop or not panels.shop.Visible then
		return
	end
	local cash = cashNow()
	for _, key in ipairs(Econ.UpgradeOrder) do
		local card = shopCards[key]
		local u = Econ.Upgrades[key]
		local level = upLevel(key)
		local cost = nextCost(key)
		card.level.Text = "Level " .. level .. (if u.max < 1000 then "/" .. u.max else "")
		card.now.Text = valueText(key, level, true)
		card.next.Text = if cost then "→  " .. valueText(key, level + 1, false) else "MAX"
		local enough = cost ~= nil and cash >= cost
		card.buyFace.BackgroundColor3 = if enough then C.green else C.locked
		card.buyLabel.Text = if not cost then "MAXED" else "BUY " .. UIStyle.money(cost)
		local n, total = maxQuote(key)
		card.maxFace.BackgroundColor3 = if n > 0 then C.gold else C.locked
		card.maxLabel.Text = if not cost then "MAX" elseif n > 0 then ("MAX +%d levels · %s"):format(n, UIStyle.money(total)) else "MAX · not enough Cash"
	end
end

local function buy(key: string, count: any)
	local card = shopCards[key]
	task.spawn(function()
		local called, ok, msg = pcall(upgradeAction.InvokeServer, upgradeAction, key, count)
		if not called then
			ok, msg = false, nil -- the server call failed: shake the row, say nothing
		end
		if ok then
			UIMotion.flash(card.face, C.white, C.panel2) -- the row flashes on a successful purchase
			UIMotion.pop(card.next, 1.3, 0.25) -- the number pops
			workspace:SetAttribute("KKE_CoachCheer", os.clock()) -- the Coach nods / bobs (read by CoachNPC)
			require(script.Parent.VfxKit).celebrate("upgrade") -- style v1 stars and dust ring (batch AC11)
			SFX.play("upgrade")
		else
			UIMotion.shake(card.buyHolder) -- not enough cash: the button shakes sideways
			if typeof(msg) == "string" and msg:find("Not enough") then
				SFX.play("deny")
			end
		end
		if typeof(msg) == "string" then
			say(msg)
		end
		refreshShop()
		askCoach()
	end)
end

local function buildShop()
	local face = makePanel("shop", "DOJO", Vector2.new(1040, 600), "cash")
	-- Coach column: hint bubble (the server computes it with KickSim), Coach picture, note
	local _, bubble = UIStyle.box(face, { size = UDim2.fromOffset(250, 150), pos = UDim2.fromOffset(26, 54), color = C.white, radius = 20, stroke = 5 })
	coachHint = T(bubble, "", 19, C.ink, 14, 8, 222, 134)
	coachHint.TextWrapped = true
	coachHint.TextYAlignment = Enum.TextYAlignment.Top
	local _, art = UIStyle.box(face, { size = UDim2.fromOffset(250, 286), pos = UDim2.fromOffset(26, 220), color = C.panel2, radius = 22, stroke = 5 })
	local coachImg = IconData.new(art, "coach", 240) -- Coach portrait rendered from the Coach model in Blender
	coachImg.AnchorPoint = Vector2.new(0.5, 0.5)
	coachImg.Position = UDim2.fromScale(0.5, 0.52)
	local note = T(face, "Upgrade levels reset on Belt Up, but the new World earns 100x.", 16, C.sub, 26, 516, 250, 62, Enum.TextXAlignment.Center)
	note.TextWrapped = true
	-- 4 upgrade rows
	for i, key in ipairs(Econ.UpgradeOrder) do
		local u = Econ.Upgrades[key]
		local look = UPGRADE_LOOK[key]
		local rowHolder, row = UIStyle.box(face, { size = UDim2.fromOffset(716, 120), pos = UDim2.fromOffset(298, 54 + (i - 1) * 131), color = C.panel2, radius = 22, stroke = 5 })
		local icon = UIStyle.icon(row, key:lower(), look.color, 76)
		icon.Position = UDim2.fromOffset(14, 20)
		IconData.glyph(icon, IconData.Upgrades[key])
		local name = UIStyle.text(row, u.label, 28, C.white)
		name.Position = UDim2.fromOffset(104, 10)
		name.Size = UDim2.fromOffset(180, 32)
		name.TextXAlignment = Enum.TextXAlignment.Left
		local level = T(row, "", 18, C.sub, 284, 16, 150, 24)
		T(row, look.desc, 17, C.sub, 104, 44, 350, 22)
		local now = T(row, "", 20, C.white, 104, 74, 110, 30)
		local nextL = T(row, "", 24, C.goldLight, 208, 72, 130, 32)
		local _, per = UIStyle.box(row, { size = UDim2.fromOffset(132, 26), pos = UDim2.fromOffset(334, 76), color = Color3.fromHex("141B33"), radius = 9, stroke = 3 })
		T(per, PER[key], 15, C.sub, 0, 0, 132, 26, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
		local buyHolder, buyFace, buyLabel = UIStyle.button(row, "", 21, { size = UDim2.fromOffset(236, 46), pos = UDim2.fromOffset(466, 12), color = C.green, radius = 16, stroke = 5, shadow = 5 }, function()
			buy(key, 1)
		end)
		local _, maxFace, maxLabel = UIStyle.button(row, "", 15, { size = UDim2.fromOffset(236, 34), pos = UDim2.fromOffset(466, 72), color = C.gold, radius = 12, stroke = 4, shadow = 3 }, function()
			buy(key, "max")
		end)
		for _, l in ipairs({ buyLabel, maxLabel }) do
			l.TextColor3 = C.ink
			local st = l:FindFirstChildOfClass("UIStroke")
			if st then
				st.Enabled = false
			end
		end
		local badgeHolder, badgeFace = UIStyle.box(rowHolder, { size = UDim2.fromOffset(104, 30), pos = UDim2.new(1, 10, 0, -12), anchor = Vector2.new(1, 0), color = C.red, radius = 12, stroke = 4 })
		badgeHolder.ZIndex = 3
		T(badgeFace, "BEST BUY", 16, C.white, 0, 0, 104, 30, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
		badgeHolder.Visible = false
		shopCards[key] = { face = row, level = level, now = now, next = nextL, buyHolder = buyHolder, buyFace = buyFace, buyLabel = buyLabel, maxFace = maxFace, maxLabel = maxLabel, badge = badgeHolder }
		localPlayer:GetAttributeChangedSignal("Up_" .. key):Connect(refreshShop)
	end
	localPlayer:GetAttributeChangedSignal("Ball"):Connect(refreshShop)
end

---------------------------------------------------------------- Team (per DoiHinh.dc.html): income formula + 4-4-2 pitch | 4 x 4 bench + selected card + buttons
-- pitch spots in slot-unlock order: 1-2 strikers, 3-6 midfielders, 7-10 defenders, 11 keeper (just a place to stand, no position bonus)
local SPOTS = { { 35, 4 }, { 65, 4 }, { 14, 28 }, { 38, 28 }, { 62, 28 }, { 86, 28 }, { 14, 56 }, { 38, 56 }, { 62, 56 }, { 86, 56 }, { 50, 80 } }
local pitch: Frame, benchGrid: any, detail: Frame
local swapFor: number? = nil -- BAG swap mode: this benched player waits for an EQUIPPED card to be tapped
local formula: TextLabel, fieldCount: TextLabel, benchTitle: TextLabel, benchFull: GuiObject, unlockFace: GuiObject, unlockLabel2: TextLabel
local selected: number? = nil
local bookFaces: { [string]: any } = {}
local bookSeenLabel: TextLabel, bookGemLabel: TextLabel
local bookKnown: { [string]: boolean } = {} -- names already in the Collection at the last open (to show the "NEW" badge)
local bookOpened = false
local seenRemote: RemoteEvent? = nil -- TeamState: tells the server "Collection seen" so it is saved with the profile

local function cardById(id: number?): CardInfo?
	for _, c in ipairs(state.cards) do
		if c.id == id then
			return c
		end
	end
	return nil
end

local function stagger(objs: { GuiObject }) -- grid cards appear one by one 0.04 s apart (off with Reduce motion)
	if UIMotion.reduced then
		return
	end
	for i, o in ipairs(objs) do
		o.Visible = false
		task.delay((i - 1) * 0.04, function()
			if o.Parent then
				o.Visible = true
				UIMotion.pop(o, 0.8, 0.15)
			end
		end)
	end
end

local function refreshDetail()
	detail:ClearAllChildren()
	UIStyle.corner(detail, 18)
	local st = UIStyle.stroke(detail, 5, C.gold)
	st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	local c = cardById(selected)
	if not c then
		T(detail, if swapFor then "Pitch full: tap an EQUIPPED player to swap out." else "Select a player to equip, unequip or sell.", 17, C.sub, 16, 0, 500, 74)
		return
	end
	local R = TeamConfig.Rarities[c.rarity]
	local p = portrait(detail, 54, if c.variant > 0 then C.gold else R.color, R.color, c.name)
	p.Position = UDim2.fromOffset(12, 10)
	T(detail, c.name .. (if c.variant == 1 then " · GOLD" elseif c.variant == 2 then " · RAINBOW" else ""), 18, C.white, 78, 12, 250, 24).TextTruncate = Enum.TextTruncate.AtEnd
	T(detail, ("%s · %s/s"):format(R.name, UIStyle.money(c.income)), 15, C.sub, 78, 38, 250, 20)
	local _, _, l1 = UIStyle.button(detail, if c.slot then "UNEQUIP" else "EQUIP", 15, { size = UDim2.fromOffset(100, 46), pos = UDim2.fromOffset(326, 14), color = C.blue, radius = 14, stroke = 4, shadow = 4 }, function()
		if c.slot then
			send("remove", c.slot)
		else
			local slot = firstFreeSlot()
			if slot then
				send("place", c.id, slot)
			else
				swapFor = c.id -- pitch full: the next EQUIPPED card tapped is swapped out
				say("Pitch full: tap an EQUIPPED player to swap out, or unlock another slot.")
			end
		end
	end)
	local sellHolder, _, l2 = UIStyle.button(detail, "SELL " .. UIStyle.money(TeamConfig.sellPrice(c.income)), 16, { size = UDim2.fromOffset(116, 46), pos = UDim2.fromOffset(434, 14), color = Color3.fromHex("FF9A3D"), radius = 14, stroke = 4, shadow = 4 }, function()
		selected = nil
		send("sell", c.id)
	end)
	sellHolder.Visible = TeamUI.sellMode == true -- batch W1: players are sold at the Sell stall only (client/Stations turns sellMode on inside its ring)
	for _, l in ipairs({ l1, l2 }) do
		l.TextColor3 = C.ink
		local s2 = l:FindFirstChildOfClass("UIStroke")
		if s2 then
			s2.Enabled = false
		end
	end
end

local teamDirty = false -- team changed while the Team panel is closed: only mark it, rebuild when the panel opens
local refresh: () -> ()
local function refreshNow()
	refreshWallets()
	table.sort(state.cards, function(a, b)
		return if a.income == b.income then a.id < b.id else a.income > b.income
	end)
	local bySlot: { [number]: CardInfo } = {}
	local bench: { CardInfo } = {}
	local baseTotal = 0
	local slots: { PowerBar.Slot } = {}
	for _, c in ipairs(state.cards) do
		if c.slot then
			bySlot[c.slot] = c
			baseTotal += c.income
			local R = TeamConfig.Rarities[c.rarity]
			slots[c.slot] = { income = UIStyle.money(c.income) .. "/s", color = R.color, icon = IconData.posOf(c.name), variant = if c.variant == 2 then "RAINBOW" elseif c.variant == 1 then "GOLD" else nil, variantColor = if c.variant == 2 then C.pink else C.gold }
		else
			table.insert(bench, c)
		end
	end
	-- batch AD1: the HUD bar lists ONLY the players off the pitch (first 9, strongest first). Pressing one equips it when a pitch slot is free,
	-- otherwise the BAG opens in swap mode for that player.
	local spare: { PowerBar.Slot } = {}
	for i, c in ipairs(bench) do
		if i > 9 then
			break
		end
		local R = TeamConfig.Rarities[c.rarity]
		spare[i] = { id = c.id, income = UIStyle.money(c.income) .. "/s", color = R.color, icon = IconData.posOf(c.name), variant = if c.variant == 2 then "RAINBOW" elseif c.variant == 1 then "GOLD" else nil, variantColor = if c.variant == 2 then C.pink else C.gold }
	end
	PowerBar.setSlots(spare, function(id: number)
		local free = firstFreeSlot()
		if free then
			send("place", id, free)
		else
			selected, swapFor = id, id
			TeamUI.show("team", true)
			say("Pitch full: tap an EQUIPPED player to swap out.")
		end
	end)
	PowerBar.setBagCount(#state.cards)
	do -- phone-mode team chip: the 3 strongest fielded players (state.cards is already sorted by income, descending)
		local colors, onField = {}, 0
		for _, c in ipairs(state.cards) do
			if c.slot then
				onField += 1
				if #colors < 3 then
					table.insert(colors, TeamConfig.Rarities[c.rarity].color)
				end
			end
		end
		local train = localPlayer:GetAttribute("Up_Train")
		PowerBar.setTeamChip(colors, onField, "+" .. UIStyle.money(baseTotal * Econ.Upgrades.Train.step ^ (if typeof(train) == "number" then train else 0)) .. "/s")
	end
	PowerBar.setBench(("%d/%d"):format(#bench, TeamConfig.BenchMax))
	localPlayer:SetAttribute("BenchCount", #bench) -- local only: for the "BENCH FULL" badge
	if not pitch then
		return
	end
	repeat -- rebuilding the pitch and bench (300-400 instances): skipped while the Team panel is closed
	if not panels.team.Visible then
		teamDirty = true
		break
	end
	teamDirty = false
	local train = Econ.Upgrades.Train.step ^ upLevel("Train")
	formula.Text = ("<font color=\"#C9D2EE\" size=\"17\">Players</font> %s/s <font color=\"#C9D2EE\" size=\"17\">x</font> <font color=\"#39B6FF\" size=\"17\">Training x%s</font> <font color=\"#C9D2EE\" size=\"17\">=</font> <font color=\"#4BE36A\" size=\"28\">%s/s</font>"):format(
		UIStyle.money(baseTotal), UIStyle.num(train), UIStyle.money(baseTotal * train))
	-- 4-4-2 pitch
	for _, ch in ipairs(pitch:GetChildren()) do
		if ch.Name == "Spot" then
			ch:Destroy()
		end
	end
	local onField = 0
	for i, xy in ipairs(SPOTS) do
		local spot = Instance.new("TextButton")
		spot.Name = "Spot"
		spot.Text = ""
		spot.AutoButtonColor = false
		spot.BackgroundTransparency = 1
		spot.AnchorPoint = Vector2.new(0.5, 0)
		spot.Position = UDim2.fromScale(xy[1] / 100, xy[2] / 100)
		spot.Size = UDim2.fromOffset(116, 92)
		spot.ZIndex = 2
		spot.Parent = pitch
		local c = bySlot[i]
		if c then
			onField += 1
			local R = TeamConfig.Rarities[c.rarity]
			local p = portrait(spot, 46, if c.variant > 0 then C.gold else R.color, R.color, c.name)
			p.AnchorPoint = Vector2.new(0.5, 0)
			p.Position = UDim2.fromScale(0.5, 0)
			local _, nick = splitName(c.name)
			local n = UIStyle.text(spot, nick .. (if c.variant == 1 then " ★" else ""), 15, C.white)
			n.Position = UDim2.fromOffset(0, 50)
			n.Size = UDim2.new(1, 0, 0, 20)
			local inc = UIStyle.text(spot, UIStyle.money(c.income) .. "/s", 15, C.green)
			inc.Position = UDim2.fromOffset(0, 70)
			inc.Size = UDim2.new(1, 0, 0, 18)
			spot.Activated:Connect(function()
				selected = c.id
				refreshDetail()
			end)
		elseif i == state.unlocked + 1 and state.slotCost then
			local _, plus = UIStyle.box(spot, { size = UDim2.fromOffset(46, 46), pos = UDim2.fromScale(0.5, 0), anchor = Vector2.new(0.5, 0), color = C.gold, radius = 12, stroke = 4 })
			T(plus, "+", 30, C.ink, 0, 0, 46, 46, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
			local a = UIStyle.text(spot, "Open slot " .. i, 15, C.gold)
			a.Position = UDim2.fromOffset(0, 50)
			a.Size = UDim2.new(1, 0, 0, 20)
			local b = UIStyle.text(spot, UIStyle.money(state.slotCost), 15, C.goldLight)
			b.Position = UDim2.fromOffset(0, 70)
			b.Size = UDim2.new(1, 0, 0, 18)
			spot.Activated:Connect(function()
				send("unlock")
			end)
		elseif i > state.unlocked then
			local _, lockBox = UIStyle.box(spot, { size = UDim2.fromOffset(46, 46), pos = UDim2.fromScale(0.5, 0), anchor = Vector2.new(0.5, 0), color = Color3.fromHex("2F7F3E"), radius = 12, stroke = 4 })
			local lk = UIStyle.icon(lockBox, "lock", Color3.fromHex("2F7F3E"), 30)
			lk.AnchorPoint = Vector2.new(0.5, 0.5)
			lk.Position = UDim2.fromScale(0.5, 0.5)
		else
			local _, empty = UIStyle.box(spot, { size = UDim2.fromOffset(46, 46), pos = UDim2.fromScale(0.5, 0), anchor = Vector2.new(0.5, 0), color = Color3.fromHex("48B85B"), radius = 12, stroke = 4 })
			local _ = empty
		end
	end
	fieldCount.Text = ("ON FIELD %d/%d"):format(onField, TeamConfig.SlotCount)
	-- BAG GRID (batch AD1): every owned player, EQUIPPED ones first. An equipped card has a green outline #5CFF7A, a light green face and an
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
		local tag = Instance.new(if on then "Frame" else "TextButton") :: GuiObject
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
			if not on and swapFor ~= c.id then -- (the EQUIP button inside this card fires too: keep the swap it just started)
				swapFor = nil
			end
			selected = c.id
			refresh()
		end)
		table.insert(cells, cell)
	end
	if panels.team.Visible and not benchGrid:GetAttribute("Shown") then
		benchGrid:SetAttribute("Shown", true)
		stagger(cells)
	end
	if selected and not cardById(selected) then
		selected = nil
	end
	refreshDetail()
	unlockFace.BackgroundColor3 = if state.slotCost and cashNow() >= state.slotCost then C.green else C.locked
	unlockLabel2.Text = if state.slotCost then ("UNLOCK SLOT %d · %s"):format(state.unlocked + 1, UIStyle.money(state.slotCost)) else "ALL SLOTS UNLOCKED"
	until true
	-- Collection
	local seenCount, gemTotal = 0, 0
	for name, cell in pairs(bookFaces) do
		local mask = state.book[name] or 0
		local found = mask > 0
		if found then
			seenCount += 1
			gemTotal += cell.gems
		end
		cell.found.Visible, cell.unknown.Visible = found, not found
		cell.face.BackgroundColor3 = if found then C.panel2 else Color3.fromHex("141B33")
		cell.badge.Visible = found and bookOpened and not bookKnown[name]
	end
	bookSeenLabel.Text = ("Found %d/%d"):format(seenCount, #Econ.Clubs * #Econ.Rarities)
	bookGemLabel.Text = ("Earned %d"):format(gemTotal)
end
-- merge all calls within one frame into ONE rebuild
local refreshQueued = false
refresh = function()
	if refreshQueued then
		return
	end
	refreshQueued = true
	task.defer(function()
		refreshQueued = false
		refreshNow()
	end)
end

local function buildTeam()
	local face = makePanel("team", "BAG", Vector2.new(1120, 620), "cash") -- batch AD1: the Team panel is the BAG now
	formula = UIStyle.text(face, "", 22, C.white)
	formula.RichText = true
	formula.Position = UDim2.fromOffset(22, 44)
	formula.Size = UDim2.fromOffset(500, 34)
	formula.TextXAlignment = Enum.TextXAlignment.Left
	local _, pf = UIStyle.box(face, { size = UDim2.fromOffset(500, 516), pos = UDim2.fromOffset(22, 88), color = Color3.fromHex("3FA650"), radius = 20, stroke = 5 })
	pitch = pf :: Frame
	local function line(x: number, y: number, w: number, h: number, round: boolean?)
		local f = Instance.new("Frame")
		f.Position = UDim2.fromOffset(x, y)
		f.Size = UDim2.fromOffset(w, h)
		f.BackgroundTransparency = 1
		f.Parent = pitch
		local st = UIStyle.stroke(f, 4, Color3.fromHex("C8FFD2"))
		st.Transparency = 0.3
		st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		UIStyle.corner(f, if round then 48 else 6)
	end
	line(14, 14, 472, 488)
	line(14, 256, 472, 0)
	line(202, 210, 96, 96, true)
	line(155, 438, 190, 64)
	fieldCount = UIStyle.text(pitch, "", 18, C.white)
	fieldCount.Position = UDim2.new(0, 26, 1, -44)
	fieldCount.Size = UDim2.fromOffset(200, 22)
	fieldCount.TextXAlignment = Enum.TextXAlignment.Left
	-- right column
	benchTitle = T(face, "", 22, C.white, 540, 44, 330, 30)
	local bh, bf = UIStyle.box(face, { size = UDim2.fromOffset(64, 28), pos = UDim2.fromOffset(1030, 14), color = C.red, radius = 12, stroke = 4 })
	T(bf, "FULL", 15, C.white, 0, 0, 64, 28, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
	benchFull = bh
	T(face, "Equipped first, then by income", 15, C.sub, 860, 48, 238, 20, Enum.TextXAlignment.Right)
	benchGrid = Instance.new("ScrollingFrame") -- batch AD1: every owned player (up to 27 cards), so it scrolls
	benchGrid.BorderSizePixel = 0
	benchGrid.ScrollBarThickness = 8
	benchGrid.ScrollingDirection = Enum.ScrollingDirection.Y
	benchGrid.CanvasSize = UDim2.new()
	benchGrid.BackgroundTransparency = 1
	benchGrid.Position = UDim2.fromOffset(540, 82)
	benchGrid.Size = UDim2.fromOffset(558, 290)
	benchGrid.Parent = face
	detail = Instance.new("Frame")
	detail.Position = UDim2.fromOffset(540, 382)
	detail.Size = UDim2.fromOffset(558, 74)
	detail.BackgroundColor3 = C.panel2
	detail.BorderSizePixel = 0
	detail.Parent = face
	local _, _, bl = UIStyle.button(face, "EQUIP BEST", 20, { size = UDim2.fromOffset(274, 50), pos = UDim2.fromOffset(540, 468), color = C.gold, radius = 16, stroke = 5, shadow = 5 }, function()
		send("best")
	end)
	local _, uf, ul = UIStyle.button(face, "", 20, { size = UDim2.fromOffset(274, 50), pos = UDim2.fromOffset(824, 468), color = C.green, radius = 16, stroke = 5, shadow = 5 }, function()
		send("unlock")
	end)
	unlockFace, unlockLabel2 = uf, ul
	for _, l in ipairs({ bl, ul }) do
		l.TextColor3 = C.ink
		local st = l:FindFirstChildOfClass("UIStroke")
		if st then
			st.Enabled = false
		end
	end
	local note = T(face, "EQUIPPED players stand on your pitch and earn Cash. When the bag is full, the weakest spare player is sold automatically. Sell price is 30 seconds of that player's income.", 15, C.sub, 540, 532, 558, 44)
	note.TextWrapped = true
end

---------------------------------------------------------------- Collection (per SoTay.dc.html): 6 rarity rows x 4 positions
local function buildBook()
	local face = makePanel("book", "PLAYER COLLECTION", Vector2.new(1120, 620))
	bookSeenLabel = chip(panels.book, 290, 190, C.blue)
	bookGemLabel = chip(panels.book, 96, 186, Color3.fromHex("2FE0CF"), "gem")
	bookSeenLabel.TextSize, bookGemLabel.TextSize = 22, 22
	-- batch W1: 60 players grouped by CLUB (10 rows), one cell per rarity (6 columns), in a vertical scroller.
	-- Header row: the six rarities with their base odds; each club row starts with the club name in the club colours.
	for r, R in ipairs(Econ.Rarities) do
		local _, head = UIStyle.box(face, { size = UDim2.fromOffset(138, 34), pos = UDim2.fromOffset(222 + (r - 1) * 146, 40), color = R.color, radius = 12, stroke = 3 })
		T(head, RARITY_UPPER[r], 14, C.ink, 0, 0, 138, 18, Enum.TextXAlignment.Center)
		T(head, tostring(R.chance) .. "% · " .. UIStyle.money(R.income) .. "/s", 12, C.ink, 0, 16, 138, 16, Enum.TextXAlignment.Center)
	end
	local scroll = Instance.new("ScrollingFrame")
	scroll.BackgroundTransparency = 1
	scroll.BorderSizePixel = 0
	scroll.Position = UDim2.fromOffset(14, 84)
	scroll.Size = UDim2.fromOffset(1092, 488)
	scroll.ScrollBarThickness = 10
	scroll.ScrollingDirection = Enum.ScrollingDirection.Y
	scroll.CanvasSize = UDim2.fromOffset(0, #Econ.Clubs * 86 + 6)
	scroll.Parent = face
	for c, club in ipairs(Econ.Clubs) do
		local y = 4 + (c - 1) * 86
		local main, accent = Color3.fromHex(club.colors[1]), Color3.fromHex(club.colors[2])
		local _, lab = UIStyle.box(scroll, { size = UDim2.fromOffset(196, 78), pos = UDim2.fromOffset(8, y), color = main, radius = 16, stroke = 4 })
		local stripe = Instance.new("Frame")
		stripe.BorderSizePixel = 0
		stripe.BackgroundColor3 = accent
		stripe.Position = UDim2.new(0, 0, 1, -12)
		stripe.Size = UDim2.new(1, 0, 0, 12)
		stripe.Parent = lab
		local light = main.R * 0.299 + main.G * 0.587 + main.B * 0.114 > 0.6
		local title = T(lab, club.name, 17, if light then C.ink else C.white, 8, 6, 180, 40, Enum.TextXAlignment.Center)
		title.TextWrapped = true
		T(lab, ("Marks %d-%d"):format(c * 2 - 1, c * 2), 13, if light then C.ink else C.white, 8, 44, 180, 16, Enum.TextXAlignment.Center)
		for r, R in ipairs(Econ.Rarities) do
			local name = club.players[r]
			local holder, cell = UIStyle.box(scroll, { size = UDim2.fromOffset(138, 78), pos = UDim2.fromOffset(208 + (r - 1) * 146, y), color = C.panel2, radius = 14, stroke = 4 })
			local found = Instance.new("Frame")
			found.BackgroundTransparency = 1
			found.Size = UDim2.fromScale(1, 1)
			found.Parent = cell
			local bar = Instance.new("Frame") -- rarity colour bar on top, club accent underneath
			bar.BorderSizePixel = 0
			bar.BackgroundColor3 = R.color
			bar.Size = UDim2.new(1, 0, 0, 8)
			bar.Parent = found
			local nameLabel = T(found, name, 15, C.white, 6, 12, 126, 38, Enum.TextXAlignment.Center)
			nameLabel.TextWrapped = true
			T(found, RARITY_UPPER[r], 11, R.color, 6, 54, 126, 14, Enum.TextXAlignment.Center)
			local unknown = Instance.new("Frame")
			unknown.BackgroundTransparency = 1
			unknown.Size = UDim2.fromScale(1, 1)
			unknown.Parent = cell
			T(unknown, "?", 30, Color3.fromHex("8E9AC4"), 0, 6, 138, 36, Enum.TextXAlignment.Center)
			T(unknown, ("+%d Gems"):format(R.gems), 13, Color3.fromHex("2FE0CF"), 0, 48, 138, 16, Enum.TextXAlignment.Center)
			local bh, bf = UIStyle.box(holder, { size = UDim2.fromOffset(48, 24), pos = UDim2.new(1, 6, 0, -8), anchor = Vector2.new(1, 0), color = C.red, radius = 10, stroke = 3 })
			bh.ZIndex = 3
			T(bf, "NEW", 13, C.white, 0, 0, 48, 24, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
			bh.Visible = false
			bookFaces[name] = { face = cell, holder = holder, found = found, unknown = unknown, badge = bh, gems = R.gems }
		end
	end
	T(face, "Higher Luck makes rare tiers easier to find. Each club owns 2 marks: stop the ball in its zone to find its players. Income x1.25 for every mark passed.", 16, C.sub, 22, 582, 1076, 22, Enum.TextXAlignment.Center)
end

-- on open: the grid appears one by one; the Collection remembers the names already seen so next time only newly found players get "NEW"
onOpen.team = function()
	benchGrid:SetAttribute("Shown", nil)
	refreshNow() -- on open: build right away (including what was marked for rebuild while the panel was closed)
end
onOpen.book = function()
	local list = {}
	for _, name in ipairs({}) do
		local _ = name
	end
	for r = 1, #Econ.Rarities do
		for _, name in ipairs(Econ.Players[r]) do
			table.insert(list, bookFaces[name].holder)
		end
	end
	refreshNow()
	stagger(list)
	task.delay(1.5, function() -- seen: at the next open these names are no longer "NEW"
		for name, mask in pairs(state.book) do
			if mask > 0 then
				bookKnown[name] = true
			end
		end
		bookOpened = true
		if seenRemote then
			seenRemote:FireServer("seen")
		end
	end)
end

function TeamUI.init(playerGui: Instance, remotes: Instance)
	action = remotes:WaitForChild("TeamAction") :: RemoteFunction
	upgradeAction = remotes:WaitForChild("UpgradeAction") :: RemoteFunction
	coachInfoRemote = remotes:WaitForChild("CoachInfo") :: RemoteFunction
	local stateRemote = remotes:WaitForChild("TeamState") :: RemoteEvent
	seenRemote = stateRemote

	gui = Instance.new("ScreenGui")
	gui.Name = "KKETeam"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 5
	gui.Parent = playerGui
	gui = UILayout.root(gui, 650, 1150) :: any -- (batch G6: was 610; the Bag and Collection panels are 1119 x 620) root frame that scales with the screen (replaces UIStyle.autoScale): everything goes in this frame so /kk phone can build a fake frame

	-- dark backdrop shown while a panel is open (click the backdrop to close)
	local d = Instance.new("TextButton")
	d.Text = ""
	d.AutoButtonColor = false
	d.AnchorPoint = Vector2.new(0.5, 0.5)
	d.Position = UDim2.fromScale(0.5, 0.5)
	d.Size = UDim2.fromScale(3, 3)
	d.BackgroundColor3 = C.ink
	d.BackgroundTransparency = 1
	d.BorderSizePixel = 0
	d.Visible = false
	d.Parent = gui
	d.Activated:Connect(closeAll)
	dim = d :: any

	buildTeam()
	buildBook()
	buildShop()

	-- WELCOME BACK card (offline income): the money was already added on the server, the CLAIM button only closes the card
	do
		local W = 560
		local wf = makePanel("welcome", "WELCOME BACK", Vector2.new(W, 330), nil, { maxWidth = UILayout.Phone.Panel.welcomeMax })
		local amount = T(wf, "", 64, C.green, 0, 58, W, 80, Enum.TextXAlignment.Center)
		amount.Name = "WelcomeCash"
		local line = T(wf, "", 20, C.white, 0, 150, W, 28, Enum.TextXAlignment.Center)
		line.Name = "WelcomeLine"
		T(wf, ("%d%% of team income, up to %d h"):format(math.floor(Balance.OfflineRate * 100 + 0.5), math.floor(Balance.OfflineCapSec / 3600 + 0.5)), 16, C.sub, 0, 184, W, 22, Enum.TextXAlignment.Center)
		local _, _, bl = UIStyle.button(wf, "CLAIM", 26, { size = UDim2.fromOffset(240, 62), pos = UDim2.fromOffset((W - 240) / 2, 232), color = C.green, radius = 20, stroke = 6, shadow = 7 }, closeAll)
		bl.TextColor3 = C.ink
		local welcome = remotes:WaitForChild("Welcome") :: RemoteEvent
		welcome.OnClientEvent:Connect(function(data: any)
			if typeof(data) ~= "table" or typeof(data.cash) ~= "number" or typeof(data.away) ~= "number" then
				return
			end
			local h, m = math.floor(data.away / 3600), math.floor(data.away % 3600 / 60)
			local span = if h > 0 and m > 0 then ("%d h %d min"):format(h, m) elseif h > 0 then ("%d h"):format(h) else ("%d min"):format(math.max(m, 1))
			SFX.play("coins") -- welcome back card
			amount.Text = "+" .. UIStyle.money(data.cash)
			line.Text = "Your team earned this while you were away for " .. span
			task.spawn(function()
				local t0 = os.clock()
				while not dataReady() and os.clock() - t0 < 10 do
					task.wait(0.1)
				end
				if not panels.welcome.Visible then
					toggle("welcome")
				end
			end)
		end)
	end

	-- "Loading profile...": shown until the server has loaded the profile; until then no kicking and no panels
	local loading = UIStyle.text(gui, "Loading profile...", 30, C.white)
	loading.Name = "Loading"
	loading.AnchorPoint = Vector2.new(0.5, 0)
	loading.Position = UDim2.new(0.5, 0, 0, 190)
	loading.Size = UDim2.fromOffset(600, 40)
	loading.ZIndex = 20
	loading.Visible = not dataReady()
	localPlayer:GetAttributeChangedSignal("DataState"):Connect(function()
		loading.Visible = not dataReady()
	end)
	toast = UIStyle.text(gui, "", 24, C.goldLight)
	toast.AnchorPoint = Vector2.new(0.5, 0)
	toast.Position = UDim2.new(0.5, 0, 0, 236)
	toast.Size = UDim2.fromOffset(900, 32)
	toast.ZIndex = 20
	toast.Visible = false

	PowerBar.onButton("team", function()
		toggle("team")
	end)
	PowerBar.onButton("book", function()
		toggle("book")
	end)

	local ls = localPlayer:WaitForChild("leaderstats")
	local cash = ls:WaitForChild("Cash") :: NumberValue
	cash.Changed:Connect(refreshShop)
	localPlayer:GetAttributeChangedSignal("Gems"):Connect(refreshWallets)
	localPlayer:GetAttributeChangedSignal("Up_Train"):Connect(refresh)

	stateRemote.OnClientEvent:Connect(function(data: any)
		if typeof(data) == "table" and data.cards then
			state.cards = data.cards
			state.unlocked = data.unlocked
			state.slotCost = data.slotCost
			state.book = data.book or {}
			if typeof(data.seen) == "table" then -- names seen in earlier sessions (saved in the profile)
				for name in pairs(data.seen) do
					bookKnown[name] = true
					bookOpened = true
				end
			end
			refresh()
		end
	end)
	stateRemote:FireServer() -- request the initial state
	refresh()
end

-- open / close the Coach's upgrade panel (only called when standing on the UPGRADE pad or interacting with the Coach)
function TeamUI.showUpgrades(open: boolean)
	if panels.shop.Visible ~= open then
		toggle("shop")
	end
	refreshShop()
	if open then
		askCoach()
	end
end

-- lets other panels (Shop, Shrine) share the panel frame, dark backdrop and toast line
TeamUI.makePanel = makePanel
function TeamUI.revealSound(rarity: number)
	SFX.play(REVEAL_SOUND[rarity] or "rv_common")
end
TeamUI.revealNote = nil :: (() -> string?)? -- Tutorial: extra line under the player's name on the first Discovery screen
-- the BUY button of an upgrade row in the Dojo panel (the Tutorial highlights this button)
function TeamUI.shopBuyButton(key: string): GuiObject?
	local card = shopCards[key]
	return if card then card.buyHolder else nil
end
TeamUI.say = say
TeamUI.sellMode = false -- true while the player stands in the Sell stall ring
TeamUI.send = function(act: string, a: any?, b: any?)
	send(act, a, b)
end
function TeamUI.show(name: string, open: boolean)
	if panels[name] and panels[name].Visible ~= open then
		toggle(name)
	end
end
function TeamUI.isOpen(name: string): boolean
	return panels[name] ~= nil and panels[name].Visible
end

---------------------------------------------------------------- "player Discovery" scene
-- Two cinematic black bars slide in; the rarity tag drops down; the real camera looks at the 3D player standing where the ball stopped
-- (Epic and above get spinning 3D light rays behind); the name appears letter by letter; "+$X/s" counts up.
-- Every tier: a tap or key press skips at once, otherwise it closes itself after Balance.Reveal.Auto[rarity] seconds. recruit is the data sent by the server.
-- batch G2: opts.figure = the footballer already stands on the spot (client/RevealBricks built it and played the sound), opts.club = club name for the banner
function TeamUI.reveal(recruit: any, where: Vector3, opts: { figure: boolean?, club: string? }?)
	local hasFigure = opts ~= nil and opts.figure == true
	local R = TeamConfig.Rarities[recruit.rarity]
	local V = TeamConfig.Variants[recruit.variant]
	local camera = workspace.CurrentCamera
	local spot = Vector3.new(where.X, 0.25, where.Z + 6)
	local big = recruit.rarity >= 4 -- Epic and above: light rays, light shake, wait for a tap
	if not hasFigure then
		SFX.play(REVEAL_SOUND[recruit.rarity] or "rv_common") -- sound by rarity
	end
	PowerBar.setMode("hidden")

	-- temporary anchor block in KKEPlots: PlotView builds the 3D player standing on it
	local pad = Instance.new("Part")
	pad.Name = "RevealPad"
	pad.Anchored = true
	pad.CanCollide, pad.CanQuery = false, false
	pad.Transparency = 1
	pad.Size = Vector3.new(1, 0.1, 1)
	pad.Position = spot
	pad:SetAttribute("Slot", 1)
	pad:SetAttribute("NoLabel", true)
	if not hasFigure then
		pad:SetAttribute("Card", TeamConfig.encode(recruit.name, recruit.rarity, recruit.variant, recruit.income))
	end
	pad.Parent = workspace:WaitForChild("KKEPlots")
	-- 3D light rays spinning behind the player, coloured by rarity
	local rays: { BasePart } = {}
	if big and not UIMotion.reduced then
		for i = 1, 6 do
			local ray = (KKE:WaitForChild("Meshes"):WaitForChild("WindStreak") :: BasePart):Clone() -- the light ray is a mesh made in Blender
			ray.Anchored = true
			ray.CanCollide, ray.CanQuery, ray.CanTouch = false, false, false
			ray.CastShadow = false
			ray.Material = Enum.Material.Neon
			ray.Color = R.color
			ray.Transparency = 0.5
			ray.Size = Vector3.new(1.1, 14, 0.5)
			ray.Parent = pad
			rays[i] = ray
		end
	end

	local layer = Instance.new("TextButton") -- tap anywhere
	layer.Size = UDim2.fromScale(1, 1)
	layer.BackgroundTransparency = 1
	layer.Text = ""
	layer.Name = "Reveal"
	layer.ZIndex = 30
	layer.Parent = gui
	local top = Instance.new("Frame")
	top.Size = UDim2.new(3, 0, 0, 70)
	top.AnchorPoint = Vector2.new(0.5, 1)
	top.Position = UDim2.fromScale(0.5, 0)
	top.BackgroundColor3 = C.ink
	top.BorderSizePixel = 0
	top.Parent = layer
	local bottom = top:Clone()
	bottom.AnchorPoint = Vector2.new(0.5, 0)
	bottom.Position = UDim2.fromScale(0.5, 1)
	bottom.Parent = layer
	UIMotion.tween(top, "pos", TweenInfo.new(0.25), { Position = UDim2.new(0.5, 0, 0, 70) })
	UIMotion.tween(bottom, "pos", TweenInfo.new(0.25), { Position = UDim2.new(0.5, 0, 1, -70) })

	-- per PhatHien.dc.html: scene dimmed one step, rarity-coloured light column mid-screen, "NEW PLAYER!", "First discovery +N Gems" block on the left
	local shade = Instance.new("Frame")
	shade.Size = UDim2.fromScale(3, 3)
	shade.AnchorPoint = Vector2.new(0.5, 0.5)
	shade.Position = UDim2.fromScale(0.5, 0.5)
	shade.BackgroundColor3 = C.ink
	shade.BackgroundTransparency = 0.65
	shade.BorderSizePixel = 0
	shade.ZIndex = 0
	shade.Parent = layer
	for _, beam in ipairs({ { 240, R.color, 0.78 }, { 120, C.white, 0.8 } } :: { { any } }) do
		local b = Instance.new("Frame")
		b.AnchorPoint = Vector2.new(0.5, 0)
		b.Position = UDim2.new(0.5, 0, 0, 70)
		b.Size = UDim2.fromOffset(beam[1] :: number, 480)
		b.BackgroundColor3 = beam[2] :: Color3
		b.BackgroundTransparency = beam[3] :: number
		b.BorderSizePixel = 0
		b.ZIndex = 0
		b.Parent = layer
	end
	if recruit.isNew then
		local first = Instance.new("Frame")
		first.BackgroundTransparency = 1
		first.Position = UDim2.fromOffset(150, 330)
		first.Size = UDim2.fromOffset(300, 120)
		first.Rotation = -4
		first.Parent = layer
		local f1 = UIStyle.text(first, "First discovery", 24, C.white)
		f1.Size = UDim2.new(1, 0, 0, 30)
		local gemIcon = IconData.new(first, "gem", 44)
		gemIcon.Position = UDim2.fromOffset(26, 34)
		local f2 = UIStyle.text(first, ("+%d Gems"):format(recruit.gems), 46, Color3.fromHex("2FE0CF"))
		f2.Position = UDim2.fromOffset(70, 30)
		f2.Size = UDim2.fromOffset(230, 52)
		f2.TextXAlignment = Enum.TextXAlignment.Left
		local seen = localPlayer:GetAttribute("BookSeen")
		local f3 = UIStyle.text(first, ("Collection %d/60"):format(if typeof(seen) == "number" then seen else 0), 20, C.sub)
		f3.Position = UDim2.fromOffset(0, 86)
		f3.Size = UDim2.new(1, 0, 0, 24)
	end
	local head = UIStyle.text(layer, "N E W   P L A Y E R !", 26, C.white)
	head.Name = "RevealHead"
	head.AnchorPoint = Vector2.new(0.5, 0)
	head.Position = UDim2.new(0.5, 0, 0, 88)
	head.Size = UDim2.fromOffset(700, 32)
	local tagHolder, tagFace = UIStyle.box(layer, { size = UDim2.fromOffset(360, 54), pos = UDim2.new(0.5, 0, 0, 128), anchor = Vector2.new(0.5, 0), color = R.color, radius = 18, stroke = 5, shadow = 6 })
	local tag = UIStyle.text(tagFace, (RARITY_UPPER[recruit.rarity] or R.name) .. (if V then " · " .. string.upper(V.name) else ""), 30, C.white)
	tag.Size = UDim2.fromScale(1, 1)
	tagHolder.Visible = false
	if opts and opts.club and opts.club ~= "" then -- batch G2: the club of the footballer under the rarity tag
		local club = UIStyle.text(layer, string.upper(opts.club), 24, C.goldLight)
		club.Name = "RevealClub"
		club.AnchorPoint = Vector2.new(0.5, 0)
		club.Position = UDim2.new(0.5, 0, 0, 190)
		club.Size = UDim2.fromOffset(700, 30)
	end
	local title = UIStyle.text(layer, "", 64, C.white)
	title.Name = "RevealName"
	title.AnchorPoint = Vector2.new(0.5, 0.5)
	title.Position = UDim2.new(0.5, 0, 0, 574)
	title.Size = UDim2.fromOffset(1200, 76)
	local noteText = if TeamUI.revealNote then TeamUI.revealNote() else nil
	if noteText then -- Tutorial step B3 (first Discovery screen only): one line under the player's name
		local note = UIStyle.text(layer, noteText, 22, C.goldLight)
		note.Name = "RevealNote"
		note.AnchorPoint = Vector2.new(0.5, 0)
		note.Position = UDim2.new(0.5, 0, 0, 614)
		note.Size = UDim2.fromOffset(900, 28)
	end
	local income = UIStyle.text(bottom, "", 40, C.green)
	income.AnchorPoint = Vector2.new(0.5, 0)
	income.Position = UDim2.new(0.5, -300, 0, 12)
	income.Size = UDim2.fromOffset(300, 46)
	-- odds table for the 6 tiers at this kick's exact Luck (sent by the server), the tier that hit is highlighted
	if typeof(recruit.odds) == "table" then
		local _, oface = UIStyle.box(layer, { size = UDim2.fromOffset(272, 236), pos = UDim2.new(1, -(if UILayout.isPhone() then UILayout.metrics.safeRight / UILayout.metrics.b + 12 else 40), 0, 150), anchor = Vector2.new(1, 0), color = C.panel, radius = 18, stroke = 5, shadow = 7 }) -- phone: pulled inside the safe area
		local cap = UIStyle.text(oface, "Odds at Luck x" .. UIStyle.num(recruit.luck), 18, C.goldLight)
		cap.Position = UDim2.fromOffset(0, 6)
		cap.Size = UDim2.new(1, 0, 0, 22)
		for i, info in ipairs(TeamConfig.Rarities) do
			local hit = i == recruit.rarity
			local row = Instance.new("Frame")
			row.Position = UDim2.fromOffset(10, 30 + (i - 1) * 31)
			row.Size = UDim2.new(1, -20, 0, 28)
			row.BackgroundColor3 = if hit then Color3.fromHex("33427A") else C.panel
			if hit then
				UIStyle.stroke(row, 3, C.gold).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
			end
			local sw = Instance.new("Frame")
			sw.Position = UDim2.new(0, 8, 0.5, -9)
			sw.Size = UDim2.fromOffset(18, 18)
			sw.BackgroundColor3 = info.color
			sw.BorderSizePixel = 0
			sw.Parent = row
			UIStyle.corner(sw, 6)
			row.BorderSizePixel = 0
			row.Parent = oface
			UIStyle.corner(row, 8)
			local nm = UIStyle.text(row, info.name, 17, C.white)
			nm.Position = UDim2.fromOffset(34, 0)
			nm.Size = UDim2.new(0.6, 0, 1, 0)
			nm.TextXAlignment = Enum.TextXAlignment.Left
			local pct = (recruit.odds[i] or 0) * 100
			local pv = UIStyle.text(row, (if pct >= 10 then ("%.0f"):format(pct) elseif pct >= 1 then ("%.1f"):format(pct) else ("%.2f"):format(pct)) .. "%", 17, if hit then C.goldLight else C.sub)
			pv.AnchorPoint = Vector2.new(1, 0)
			pv.Position = UDim2.new(1, -10, 0, 0)
			pv.Size = UDim2.new(0.4, 0, 1, 0)
			pv.TextXAlignment = Enum.TextXAlignment.Right

		end
	end
	if (recruit.broke or 0) > 0 then
		local bonus = UIStyle.text(bottom, ("Marks passed: %d · income x%s"):format(recruit.broke, UIStyle.num(Econ.IncomeGrowth ^ recruit.broke)), 22, C.goldLight)
		bonus.AnchorPoint = Vector2.new(0.5, 0)
		bonus.Position = UDim2.new(0.5, 40, 0, 22)
		bonus.Size = UDim2.fromOffset(400, 28)
	end

	local hint = UIStyle.text(bottom, "tap to continue", 18, C.sub)
	hint.Name = "RevealHint"
	hint.AnchorPoint = Vector2.new(0.5, 0)
	hint.Position = UDim2.new(0.5, 360, 0, 24)
	hint.Size = UDim2.fromOffset(240, 24)
	if UILayout.isPhone() then -- short screen: the bottom bar hugs the bottom edge, push the text into the bar's top half so it stays inside the safe area
		for _, ch in ipairs(bottom:GetChildren()) do
			if ch:IsA("TextLabel") then
				ch.Position = UDim2.new(ch.Position.X.Scale, ch.Position.X.Offset, 0, 2)
				ch.Size = UDim2.fromOffset(ch.Size.X.Offset, 26)
			end
		end
	end

	-- CLOSING (numbers in Balance.Reveal): a tap or key press skips at once; otherwise it closes itself Auto[rarity] seconds after the screen appeared.
	local skipped = false
	layer.Activated:Connect(function()
		skipped = true
	end)
	local keyConn = UserInputService.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Keyboard or input.UserInputType == Enum.UserInputType.Gamepad1 then
			skipped = true
		end
	end)

	local prevType = camera.CameraType
	camera.CameraType = Enum.CameraType.Scriptable
	local from = camera.CFrame
	local to = CFrame.lookAt(spot + Vector3.new(4, 4.5, 10), spot + Vector3.new(0, 3, 0))
	local letters = {}
	for _, code in utf8.codes(recruit.name) do
		table.insert(letters, utf8.char(code))
	end
	local function spin(now: number)
		for i, ray in ipairs(rays) do
			ray.CFrame = CFrame.new(spot + Vector3.new(0, 3.2, -2.5)) * CFrame.Angles(0, 0, now * 0.9 + i * math.pi / 3) * CFrame.new(0, 7, 0)
		end
	end
	local TOTAL = Balance.Reveal.Auto[recruit.rarity] or 2.6
	if hasFigure then
		TOTAL = math.max(1.6, TOTAL * 0.7) -- the brick show has already taken 1.3 - 2.7 s
	end
	local nameEnd = TOTAL * Balance.Reveal.NameFrac * 0.92 -- the name finishes appearing within the first 60%
	local nameStart = math.min(0.3, nameEnd * 0.3)
	local camTime = math.min(0.8, nameEnd)
	local t = 0
	local tagShown, named = false, false
	while t < TOTAL and not skipped do
		t += RunService.RenderStepped:Wait()
		local a = math.clamp(t / camTime, 0, 1)
		a = a * a * (3 - 2 * a)
		camera.CFrame = from:Lerp(to, a)
		spin(t)
		if t > 0.25 and not tagShown then -- the rarity tag drops down and bounces
			tagShown = true
			tagHolder.Visible = true
			tagHolder.Position = UDim2.new(0.5, 0, 0, 60)
			UIMotion.tween(tagHolder, "pos", TweenInfo.new(0.35, Enum.EasingStyle.Bounce, Enum.EasingDirection.Out), { Position = UDim2.new(0.5, 0, 0, 128) })
		end
		if not named then
			local k = math.clamp((t - nameStart) / (nameEnd - nameStart), 0, 1)
			if k >= 1 then
				named = true
				title.Text = recruit.name
				UIMotion.pop(title, 1.25, 0.3)
				UIMotion.count(income, 0, recruit.income, function(n: number): string -- the player's BASE income
					return "+" .. UIStyle.money(n) .. "/s"
				end, math.min(0.5, TOTAL * 0.25))
				if big and not UIMotion.reduced then -- light shake when an Epic or better player appears
					local t1 = t
					task.spawn(function()
						while t - t1 < 0.35 and layer.Parent do
							camera.CFrame = to * CFrame.new((math.random() - 0.5) * 0.3, (math.random() - 0.5) * 0.3, 0)
							RunService.RenderStepped:Wait()
						end
					end)
				end
			else
				local shown = math.floor(k * #letters)
				local text = {}
				for i, ch in ipairs(letters) do
					text[i] = if i <= shown or ch == " " then ch else "_"
				end
				title.Text = table.concat(text, " ")
			end
		end
	end
	keyConn:Disconnect()
	layer:Destroy()
	pad:Destroy()
	camera.CameraType = if prevType == Enum.CameraType.Scriptable then Enum.CameraType.Custom else prevType
	PowerBar.setMode("main")
end

return TeamUI
