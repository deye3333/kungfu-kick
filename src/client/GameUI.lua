-- HUD and panels of ECONOMY V2 (batch E):
--   · Gems + belt, timing Streak, Chi bar next to the KICK button (when full the button becomes "SPECIAL MOVE" and glows)
--   · big banner (The Wall reached, eligible to belt up), guide marker and floating alert markers above the Dojo / Shop / Shrine
--   · panels that open by themselves when standing on an interaction spot: Coach's Dojo (TeamUI's upgrade panel), Shop, Belt Up Shrine
--   · result card after every kick
-- The client only displays and sends "what I want to buy"; price, conditions and distance are re-checked by the server.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE.Econ)
local MapKit = require(KKE.MapKit)
local ItemKit = require(KKE.ItemKit)
local IconData = require(script.Parent.IconData)
local UILayout = require(script.Parent.UILayout)
local SFX = require(script.Parent.SFX)
local UIStyle = require(script.Parent.UIStyle)
local UIMotion = require(script.Parent.UIMotion)
local PowerBar = require(script.Parent.PowerBar)
local TeamUI = require(script.Parent.TeamUI)

local C = UIStyle.C
local GameUI = {}

local player = Players.LocalPlayer
local gui: ScreenGui
local shopAction: RemoteFunction, rebirthAction: RemoteFunction
local busy = false
local guideSpot: string? = nil
local guidePoint: Vector3? = nil -- free guide point (tutorial step B7: Kick Spot); takes priority over guideSpot
local skipResult = false
local TIER_COLOR = { Color3.fromHex("C9D2EE"), C.green, C.blue, Color3.fromHex("8B6CFF"), C.gold, C.red, C.pink }
local Features = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("Features"))
local PANEL_OF = { coach = "shop", shop = "store", temple = "temple" }

local function attr(name: string): number
	local v = player:GetAttribute(name)
	return if typeof(v) == "number" then v else 0
end

local function cashNow(): number
	local ls = player:FindFirstChild("leaderstats")
	local c = ls and ls:FindFirstChild("Cash")
	return if c and c:IsA("NumberValue") then c.Value else 0
end

local function worldS(): number
	return Econ.S(attr("Belt") + 1)
end

---------------------------------------------------------------- banner
local bannerLabel: TextLabel
-- y: vertical position on the screen (0..1), default 0.3
function GameUI.banner(text: string, color: Color3?, seconds: number?, y: number?)
	bannerLabel.Text = text
	bannerLabel.Position = UDim2.fromScale(0.5, y or 0.3)
	bannerLabel.TextColor3 = color or C.goldLight
	bannerLabel.Visible = true
	UIMotion.pop(bannerLabel, 0.4, 0.35)
	task.delay(seconds or 2.5, function()
		if bannerLabel.Text == text then
			bannerLabel.Visible = false
		end
	end)
end

---------------------------------------------------------------- THE WALL bar (top centre of the screen, 2 tick lines at 66% and 33%, shown for 3 seconds each time the ball hits it)
local bossHolder: Frame? = nil
local bossFill: Frame, bossTitle: TextLabel
local bossToken = 0
function GameUI.bossBar(n: number, left: number)
	if not bossHolder then
		local holder, face = UIStyle.box(PowerBar.gui :: ScreenGui, { size = UDim2.fromOffset(620, 40), pos = UDim2.new(0.5, 0, 0, 292), anchor = Vector2.new(0.5, 0), color = C.ink, radius = 16, stroke = 6, shadow = 6 })
		holder.ZIndex = 30
		bossFill = Instance.new("Frame")
		bossFill.BorderSizePixel = 0
		bossFill.BackgroundColor3 = C.red
		bossFill.Size = UDim2.fromScale(1, 1)
		bossFill.Parent = face
		UIStyle.corner(bossFill, 16)
		for _, mark in ipairs({ 0.33, 0.66 }) do
			local line = Instance.new("Frame")
			line.BorderSizePixel = 0
			line.BackgroundColor3 = C.white
			line.AnchorPoint = Vector2.new(0.5, 0)
			line.Position = UDim2.fromScale(mark, 0)
			line.Size = UDim2.new(0, 4, 1, 0)
			line.ZIndex = 3
			line.Parent = face
		end
		bossTitle = UIStyle.text(holder, "", 30, C.goldLight)
		bossTitle.AnchorPoint = Vector2.new(0.5, 1)
		bossTitle.Position = UDim2.new(0.5, 0, 0, -6)
		bossTitle.Size = UDim2.fromOffset(620, 36)
		bossHolder = holder
	end
	local holder = bossHolder :: Frame
	left = math.clamp(left, 0, 1)
	bossTitle.Text = ("THE WALL %d · %d%%"):format(n, math.floor(left * 100 + 0.5))
	bossFill.BackgroundColor3 = if left < 0.33 then Color3.fromHex("FF7A2F") elseif left < 0.66 then C.gold else C.red
	UIMotion.tween(bossFill, "size", TweenInfo.new(0.25), { Size = UDim2.fromScale(left, 1) })
	holder.Visible = true
	UIMotion.pop(holder, 1.08, 0.2)
	bossToken += 1
	local token = bossToken
	task.delay(3, function()
		if token == bossToken then
			holder.Visible = false
		end
	end)
end

---------------------------------------------------------------- floating alert markers + guide (BillboardGui on an invisible anchor)
local markers: { [string]: { gui: BillboardGui, label: TextLabel, alert: boolean } } = {}
local guideArrow: BasePart? = nil -- 3D arrow (Blender mesh) bobbing above the guided point
local guideChevrons: { BasePart } = {} -- chevrons laid on the ground from the player to that point
local HIDE = CFrame.new(0, -800, 0)

local function updateGuideMeshes()
	local arrow = guideArrow
	if not arrow then
		return
	end
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local at = guidePoint or (if guideSpot then MapKit.Spots[guideSpot] else nil)
	if at and root and guidePoint and (Vector3.new(root.Position.X, 0, root.Position.Z) - Vector3.new(at.X, 0, at.Z)).Magnitude < 10 then
		at = nil -- close to the free point: hide the arrow
	end
	if not at or not root or busy then
		arrow.CFrame = HIDE
		for _, c in ipairs(guideChevrons) do
			c.CFrame = HIDE
		end
		return
	end
	local now = os.clock()
	arrow.CFrame = ItemKit.cf("Arrow_Guide", CFrame.new(at.X, MapKit.GroundY + 7 + math.sin(now * 1.6) * 0.55, at.Z) * CFrame.Angles(0, now * 0.9, 0), 1.5) -- batch AC13: slow bob
	local from = Vector3.new(root.Position.X, 0, root.Position.Z)
	local to = Vector3.new(at.X, 0, at.Z)
	local dist = (to - from).Magnitude
	local dir = if dist > 0.1 then (to - from).Unit else Vector3.zAxis
	local march = (now * 5) % 5 -- the chevrons "march" towards the target
	for i, c in ipairs(guideChevrons) do
		local d = 3 + (i - 1) * 5 + march
		if d < dist - 4 then
			local p = from + dir * d + Vector3.new(0, MapKit.GroundY + 0.22, 0) -- the plaza surface is 0.1 above the grass: place it clearly on top
			c.CFrame = ItemKit.cf("Arrow_Chevron", CFrame.lookAt(p, p - dir), 1.5) -- chevron tip (mesh +Z) points at the target
		else
			c.CFrame = HIDE
		end
	end
end

local function buildMarkers()
	local folder = Instance.new("Folder")
	folder.Name = "KKEMarkers"
	folder.Parent = workspace
	for key, at in pairs(MapKit.Spots) do
		local anchor = Instance.new("Part")
		anchor.Anchored = true
		anchor.CanCollide, anchor.CanQuery, anchor.CanTouch = false, false, false
		anchor.Transparency = 1
		anchor.Size = Vector3.one
		anchor.Position = at + Vector3.new(0, 15, 0)
		anchor.Parent = folder
		local bb = Instance.new("BillboardGui")
		bb.Size = UDim2.fromOffset(260, 64)
		bb.AlwaysOnTop = true
		bb.MaxDistance = 600
		bb.Enabled = false
		bb.Parent = anchor
		local label = UIStyle.text(bb, "", 26, C.goldLight)
		label.Size = UDim2.fromScale(1, 1)
		markers[key] = { gui = bb, label = label, alert = false }
	end
	local arrow = ItemKit.clone("Arrow_Guide", folder, 1.5)
	arrow.Material = Enum.Material.SmoothPlastic -- style v1: gold rounded arrow with an ink outline (was Neon)
	arrow.CFrame = HIDE
	guideArrow = arrow
	for i = 1, 10 do
		local c = ItemKit.clone("Arrow_Chevron", folder, 1.5)
		c.Material = Enum.Material.SmoothPlastic
		c.CFrame = HIDE
		guideChevrons[i] = c
	end
	RunService.RenderStepped:Connect(updateGuideMeshes)
end

local function refreshMarkers()
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	for key, m in pairs(markers) do
		local guiding = guideSpot == key
		m.gui.Enabled = (m.alert or guiding) and not busy
		if m.gui.Enabled then
			local dist = if root then (root.Position - MapKit.Spots[key]).Magnitude else 0
			if guiding then
				m.label.Text = ("%s\n%d m"):format(MapKit.SpotName[key], math.floor(dist + 0.5))
				m.label.TextColor3 = C.white
			else
				m.label.Text = "! " .. MapKit.SpotName[key]
				m.label.TextColor3 = C.goldLight
			end
		end
	end
end

-- guide to any coordinate, without a name label (nil = off). The arrow hides itself when the player gets within 10 studs.
function GameUI.guideAt(pos: Vector3?)
	guidePoint = pos
end

-- turn on the guide marker to a spot (nil = off)
function GameUI.guide(spot: string?)
	guideSpot = spot
	if spot then
		TeamUI.say("Go to " .. MapKit.SpotName[spot])
	end
	refreshMarkers()
end

---------------------------------------------------------------- HUD version 2 (per the Main.dc.html design, 1280 x 720 frame)
-- top left: belt chip + World; top centre: FARTHEST MARK a/20 + 20 progress pips + "Next" line; top right: Gems (below the Cash chip);
-- bottom right: timing Streak chip, vertical Chi bar, KICK button (Chi at 100: gold "SPECIAL MOVE" button); badges on the 3 buttons.
local TEAL = Color3.fromHex("2FE0CF")
local RARITY_UPPER = { "COMMON", "UNCOMMON", "RARE", "EPIC", "LEGENDARY", "MYTHIC" }
local VARIANT_UPPER = { "GOLD", "RAINBOW" }
local BELT_UPPER = { "WHITE", "YELLOW", "ORANGE", "GREEN", "BLUE", "BROWN", "RED", "BLACK" } -- kept as a table (string.upper could not convert accented letters)
local ORANGE = Color3.fromHex("FF9A3D")
local beltSwatch: ImageLabel, beltName: TextLabel, worldLabel: TextLabel
local bestLabel: TextLabel, nextLabel: TextLabel
-- "Next: ..." chip on the HUD (the tutorial highlights this line in its last message)
function GameUI.nextChip(): GuiObject?
	return if nextLabel then nextLabel.Parent :: GuiObject else nil
end
local pips: { Frame } = {}
local gemLabel: TextLabel, streakLabel: TextLabel, streakBonus: TextLabel, chiFill: Frame, chiLabel: TextLabel
local bookBadge: TextLabel, guideBadge: GuiObject, teamBadge: GuiObject
local special = false

local function plain(l: TextLabel): TextLabel -- ink-coloured text on a light background: no outline
	local st = l:FindFirstChildOfClass("UIStroke")
	if st then
		st.Enabled = false
	end
	return l
end

local function cheapestUpgrade(): number?
	local best: number? = nil
	for _, key in ipairs(Econ.UpgradeOrder) do
		local level = attr("Up_" .. key)
		if level < Econ.Upgrades[key].max then
			local cost = math.ceil(Econ.upgradeCost(key, level) * worldS())
			if not best or cost < best then
				best = cost
			end
		end
	end
	return best
end

local function shopAffordable(): boolean
	local cash, S = cashNow(), worldS()
	local ball, aura = Econ.Balls[attr("OwnBall") + 2], Econ.Auras[attr("OwnAura") + 2]
	return (ball ~= nil and cash >= ball.price * S) or (aura ~= nil and attr("Gems") >= aura.price)
end

-- colours of the 20 progress pips: passed green, milestone gold (not passed: dark gold), mark in progress orange, first-time pass white (result card)
local function pipColor(n: number, best: number, nextLeft: number, fresh: { [number]: boolean }?): Color3
	local boss = n % Econ.BossEvery == 0
	if fresh and fresh[n] then
		return C.white
	elseif n <= best then
		return if boss then C.gold else C.green
	elseif n == best + 1 and nextLeft < 1 then
		return ORANGE
	end
	return if boss then Color3.fromHex("8A6A1F") else Color3.fromHex("33427A")
end

local shortNext = false -- phone mode on a narrow screen: the "Next" chip shortens to "Next: Mark N"
local refreshHudRef: (() -> ())? = nil
local function pipRow(parent: Instance, y: number): { Frame }
	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.AnchorPoint = Vector2.new(0.5, 0)
	row.Position = UDim2.new(0.5, 0, 0, y)
	row.Size = UDim2.fromOffset(516, 26)
	row.Parent = parent
	local list = {}
	local x = 0
	for n = 1, math.min(Econ.WallCount, Econ.LastWall) do -- endless lane: the row shows the 20 marks around the farthest one
		local boss = n % Econ.BossEvery == 0
		local w, h = if boss then 28 else 20, if boss then 24 else 16
		local p = Instance.new("Frame")
		p.Position = UDim2.new(0, x, 0.5, -h / 2)
		p.Size = UDim2.fromOffset(w, h)
		p.BorderSizePixel = 0
		p.Parent = row
		UIStyle.corner(p, 6)
		UIStyle.stroke(p, 3).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		list[n] = p
		x += w + 5
	end
	return list
end

local function refreshHud()
	local belt = attr("Belt")
	IconData.apply(beltSwatch, IconData.Belts[belt + 1] or "belt_white")
	beltName.Text = (BELT_UPPER[belt + 1] or "?") .. " BELT"
	worldLabel.Text = "World " .. (belt + 1)
	gemLabel.Text = ("%s Gems"):format(UIStyle.num(attr("Gems")))
	local best, nextLeft = attr("Best"), attr("NextLeft")
	if player:GetAttribute("NextLeft") == nil then
		nextLeft = 1
	end
	-- batch EL1b step 3 (endless lane): no last mark. The pips show marks base + 1 .. base + 20, the chip names the next mark.
	local pipBase = if Econ.Endless then math.floor(math.min(best, Econ.WallCount - 1) / Econ.LastWall) * Econ.LastWall else 0
	bestLabel.Text = if Econ.Endless then ("Mark %d"):format(best) else ("%d/%d"):format(best, Econ.WallCount)
	for n, p in ipairs(pips) do
		p.BackgroundColor3 = pipColor(n, best - pipBase, nextLeft)
	end
	if Econ.Endless and best < Econ.WallCount then
		nextLabel.Text = if shortNext then ("Next: Mark %d"):format(best + 1) else ("BEST %s · NEXT: MARK %d  %s"):format(UIStyle.meters(attr("BestM")), best + 1, UIStyle.meters(Econ.markD(best + 1, attr("Belt") + 1)))
	elseif best >= Econ.WallCount then
		nextLabel.Text = if shortNext then "The Wall reached · go to Shrine" else "The Wall reached · go to the Belt Up Shrine"
	elseif shortNext then -- narrow screen (phone): shortened chip
		nextLabel.Text = ("Next: Mark %d"):format(best + 1, math.floor(nextLeft * 100 + 0.5))
	else
		nextLabel.Text = ("BEST %s · Next: Mark %d at %s · The Wall at %s"):format(UIStyle.meters(attr("BestM")), best + 1, UIStyle.meters(Econ.markD(best + 1, attr("Belt") + 1)), UIStyle.meters(Econ.markD(Econ.WallCount, attr("Belt") + 1)))
	end
	local streak = attr("Streak")
	streakLabel.Text = ("STREAK x%d"):format(streak)
	streakBonus.Text = ("+%d%% Cash"):format(math.floor(streak * Econ.StreakBonus * 100 + 0.5))
	local chi = attr("Chi")
	local full = chi >= Econ.ChiFull
	chiFill.Size = UDim2.fromScale(1, math.clamp(chi / Econ.ChiFull, 0, 1))
	chiFill.BackgroundColor3 = if full then C.goldLight else C.gold
	chiLabel.Text = if full then "CHI FULL" else ("CHI %d"):format(chi)
	if full ~= special then
		special = full
		PowerBar.special = full
		local text = PowerBar.kickText :: TextLabel
		text.Text = if full then "SPECIAL\nMOVE" else "KICK"
		text.TextSize = if full then 24 else 34
		text.TextColor3 = if full then C.ink else C.white
		local st = text:FindFirstChildOfClass("UIStroke")
		if st then
			st.Enabled = not full
		end
		(PowerBar.kickFace :: GuiObject).BackgroundColor3 = if full then C.gold else C.red;
		(PowerBar.barFace :: GuiObject).BackgroundColor3 = if full then C.gold else C.panel -- the power bar gets a gold frame when the Special Move is ready
		if full then
			UIMotion.pop(PowerBar.kickHolder, 1.3, 0.3)
		end
	end
	-- alerts: enough Cash for the cheapest upgrade / the next shop item / eligible to belt up
	local cheapest = cheapestUpgrade()
	local canUp = cheapest ~= nil and cashNow() >= cheapest
	local canShop = shopAffordable()
	markers.coach.alert = canUp
	markers.shop.alert = canShop
	if markers.temple then
		markers.temple.alert = player:GetAttribute("CanRebirth") == true
	end
	local plus = PowerBar.plusFace :: GuiObject
	plus:SetAttribute("Blink", canUp)
	bookBadge.Text = ("%d/60"):format(attr("BookSeen"))
	guideBadge.Visible = canUp or canShop
	teamBadge.Visible = attr("BenchCount") >= Econ.BenchSize
	if canUp and not guideSpot and attr("Up_Power") + attr("Up_Roll") + attr("Up_Luck") + attr("Up_Train") == 0 and not busy then
		guideSpot = "coach"
	elseif guideSpot == "coach" and not canUp then
		guideSpot = nil
	end
	refreshMarkers()
end
GameUI.canUpgrade = function(): boolean
	local cheapest = cheapestUpgrade()
	return cheapest ~= nil and cashNow() >= cheapest
end

local function badge(parent: Instance, text: string, color: Color3, textColor: Color3, pos: UDim2, anchor: Vector2, width: number): (GuiObject, TextLabel)
	local holder, face = UIStyle.box(parent, { size = UDim2.fromOffset(width, 28), pos = pos, anchor = anchor, color = color, radius = 11, stroke = 4 })
	holder.ZIndex = 4
	local l = UIStyle.text(face, text, 15, textColor)
	l.Size = UDim2.fromScale(1, 1)
	if textColor == C.ink then
		plain(l)
	end
	return holder, l
end

refreshHudRef = refreshHud

local function buildHud()
	local hud = PowerBar.gui :: ScreenGui
	local mainOnly: { GuiObject } = {}
	local mainKick: { GuiObject } = {}
	-- top left: belt chip
	local beltHolder, beltFace = UIStyle.box(hud, { size = UDim2.fromOffset(236, 54), pos = UDim2.fromOffset(24, 14), color = C.panel, radius = 18, stroke = 5, shadow = 6 })
	beltSwatch = IconData.new(beltFace, "belt_white", 60) -- knotted belt (icon rendered in Blender), changes with the belt being worn
	beltSwatch.Position = UDim2.new(0, 10, 0.5, -30)
	beltName = UIStyle.text(beltFace, "", 21, C.white)
	beltName.Position = UDim2.fromOffset(80, 3)
	beltName.Size = UDim2.new(1, -88, 0, 26)
	beltName.TextXAlignment = Enum.TextXAlignment.Left
	worldLabel = UIStyle.text(beltFace, "", 16, C.sub)
	worldLabel.Position = UDim2.fromOffset(80, 28)
	worldLabel.Size = UDim2.new(1, -88, 0, 20)
	worldLabel.TextXAlignment = Enum.TextXAlignment.Left
	if Features.Rebirth then
		table.insert(mainOnly, beltHolder)
	else
		beltHolder.Visible = false -- batch AD1: Belt Up is parked
	end
	-- top centre: progress over the 20 marks
	local prog = Instance.new("Frame")
	prog.BackgroundTransparency = 1
	prog.AnchorPoint = Vector2.new(0.5, 0)
	prog.Position = UDim2.new(0.5, 0, 0, 10)
	prog.Size = UDim2.fromOffset(600, 104)
	prog.Parent = hud
	local cap = UIStyle.text(prog, "FARTHEST MARK", 18, C.sub)
	cap.AnchorPoint = Vector2.new(1, 0)
	cap.Position = UDim2.new(0.5, 36, 0, 6)
	cap.Size = UDim2.fromOffset(220, 26)
	cap.TextXAlignment = Enum.TextXAlignment.Right
	bestLabel = UIStyle.text(prog, "0/20", 30, C.white)
	bestLabel.Position = UDim2.new(0.5, 46, 0, 0)
	bestLabel.Size = UDim2.fromOffset(120, 34)
	bestLabel.TextXAlignment = Enum.TextXAlignment.Left
	pips = pipRow(prog, 38)
	local _, nextFace = UIStyle.box(prog, { size = UDim2.fromOffset(440, 30), pos = UDim2.new(0.5, 0, 0, 70), anchor = Vector2.new(0.5, 0), color = C.panel, radius = 14, stroke = 4 })
	nextLabel = UIStyle.text(nextFace, "", 17, C.white)
	nextLabel.Size = UDim2.fromScale(1, 1)
	prog.Visible = false -- batch AD1: the FARTHEST MARK cluster is gone from the HUD (the labels stay alive for the code that writes them)
	-- top right: Gems (right below PowerBar's Cash chip)
	local gemHolder, gemFace = UIStyle.box(hud, { size = UDim2.fromOffset(190, 42), pos = UDim2.new(1, -24, 0, 84), anchor = Vector2.new(1, 0), color = C.panel, radius = 16, stroke = 5, shadow = 5 })
	gemLabel = UIStyle.text(gemFace, "", 24, TEAL)
	gemLabel.Position = UDim2.fromOffset(40, 0)
	gemLabel.Size = UDim2.new(1, -46, 1, 0)
	IconData.new(gemFace, "gem", 34).Position = UDim2.new(0, 8, 0.5, -17)
	table.insert(mainOnly, gemHolder)
	-- bottom right: timing Streak chip, vertical Chi bar (bottom left is left free for the thumbstick on phones)
	local streakHolder, streakFace = UIStyle.box(hud, { size = UDim2.fromOffset(276, 40), pos = UDim2.new(1, -30, 1, -190), anchor = Vector2.new(1, 1), color = C.panel, radius = 16, stroke = 5, shadow = 5 })
	streakLabel = UIStyle.text(streakFace, "", 22, ORANGE)
	streakLabel.Position = UDim2.fromOffset(14, 0)
	streakLabel.Size = UDim2.new(0.5, 0, 1, 0)
	streakLabel.TextXAlignment = Enum.TextXAlignment.Left
	streakBonus = UIStyle.text(streakFace, "", 16, C.greenLight)
	streakBonus.AnchorPoint = Vector2.new(1, 0)
	streakBonus.Position = UDim2.new(1, -12, 0, 0)
	streakBonus.Size = UDim2.new(0.5, 0, 1, 0)
	streakBonus.TextXAlignment = Enum.TextXAlignment.Right
	table.insert(mainKick, streakHolder)
	local chiWrap = Instance.new("Frame")
	chiWrap.BackgroundTransparency = 1
	chiWrap.AnchorPoint = Vector2.new(1, 1)
	chiWrap.Position = UDim2.new(1, -168, 1, -26)
	chiWrap.Size = UDim2.fromOffset(84, 146)
	chiWrap.Parent = hud
	chiLabel = UIStyle.text(chiWrap, "", 17, C.goldLight)
	chiLabel.Position = UDim2.fromOffset(20, 0)
	chiLabel.Size = UDim2.new(1, -20, 0, 22)
	IconData.new(chiWrap, "chi", 26).Position = UDim2.fromOffset(-4, -3) -- Chi icon (three-tongued chi flame) next to the Chi bar label
	local _, track = UIStyle.box(chiWrap, { size = UDim2.fromOffset(36, 118), pos = UDim2.new(0.5, 0, 0, 26), anchor = Vector2.new(0.5, 0), color = if UIStyle.Theme == "Cartoon" then C.barBack else C.panel, radius = 18, stroke = 5, shadow = 5 })
	local clip = Instance.new("CanvasGroup")
	clip.BackgroundTransparency = 1
	clip.Size = UDim2.fromScale(1, 1)
	clip.Parent = track
	UIStyle.corner(clip, 14)
	chiFill = Instance.new("Frame")
	chiFill.AnchorPoint = Vector2.new(0, 1)
	chiFill.Position = UDim2.fromScale(0, 1)
	chiFill.Size = UDim2.fromScale(1, 0)
	chiFill.BackgroundColor3 = C.gold
	chiFill.BorderSizePixel = 0
	chiFill.Parent = clip
	for i = 1, 4 do
		local tick = Instance.new("Frame")
		tick.Position = UDim2.fromScale(0, i * 0.2)
		tick.Size = UDim2.new(1, 0, 0, 3)
		tick.BackgroundColor3 = C.ink
		tick.BackgroundTransparency = 0.5
		tick.BorderSizePixel = 0
		tick.Parent = clip
	end
	table.insert(mainKick, chiWrap)
	-- LOW-SCREEN LAYOUT (UILayout, per MainPhone.dc.html): desktop stays as is, phone is re-placed using the real px of the design
	do
		local PH = UILayout.Phone
		local function kickTop(L: any): number
			return PowerBar.kickBottom(L) - PH.Kick.size * L.k
		end
		UILayout.cluster(beltHolder, { f = function()
			return PH.Belt.height / 54
		end, at = function(L)
			return Vector2.zero, L.M, PH.Belt.top * L.k
		end })
		UILayout.cluster(gemHolder, { f = function()
			return PH.Gems.height / 42
		end, at = function(L)
			return Vector2.new(1, 0), L.W - L.M, PH.Gems.top * L.k
		end })
		-- progress block: centred in the free area of the top bar (between the left cluster and the Cash chip); shrinks when short of room, pips no smaller than 8 px
		local function span(L: any): (number, number)
			local x0 = math.max(L.M + 84 * L.k, L.topFree0)
			local x1 = math.min(L.W - L.M - 196 * L.k, L.topFree1)
			return x0 + 6, x1 - 6
		end
		UILayout.cluster(prog, { f = function(L)
			local x0, x1 = span(L)
			local w = math.clamp((x1 - x0) / L.k, PH.Progress.width * PH.Progress.minPip / PH.Progress.pip, PH.Progress.width)
			return w / 600
		end, at = function(L)
			local x0, x1 = span(L)
			return Vector2.new(0.5, 0), (x0 + x1) / 2, PH.Progress.top * L.k
		end, apply = function(mode: string, L: any)
			local x0, x1 = span(L)
			local short = mode == "phone" and (x1 - x0) / L.k < PH.Progress.width - 20
			if short ~= shortNext then
				shortNext = short
				if refreshHudRef then
					refreshHudRef()
				end
			end
		end })
		UILayout.cluster(streakHolder, { f = function()
			return PH.Streak.height / 40
		end, at = function(L)
			return Vector2.new(1, 1), L.W - L.M, kickTop(L) - PH.Streak.gap * L.k
		end })
		local chiF = PH.Kick.size / 146 -- the whole Chi cluster (label + bar) is as tall as the KICK button so it does not touch the Streak chip above
		UILayout.cluster(chiWrap, { f = function()
			return chiF
		end, at = function(L)
			-- right edge of the bar (36 wide, centred in the 84 frame) is Chi.gap px from the KICK button
			return Vector2.new(1, 1), L.W - L.M - (PH.Kick.size + PH.Chi.gap) * L.k + 24 * chiF * L.k, PowerBar.kickBottom(L)
		end })
	end	-- badges on the 3 buttons
	local tiles = PowerBar.tiles
	local _, bl = badge(tiles.book, "0/60", C.blue, C.ink, UDim2.new(1, 8, 0, -8), Vector2.new(1, 0), 64)
	bookBadge = bl
	guideBadge = badge(tiles.guide, "CAN BUY",C.green, C.ink, UDim2.new(1, 20, 0, -8), Vector2.new(1, 0), 84)
	teamBadge = badge(tiles.team, "BENCH FULL", C.red, C.white, UDim2.new(0.5, 0, 0, 132), Vector2.new(0.5, 0), 104)
	bannerLabel = UIStyle.text(hud, "", 58, C.goldLight)
	bannerLabel.AnchorPoint = Vector2.new(0.5, 0.5)
	bannerLabel.Position = UDim2.fromScale(0.5, 0.3)
	bannerLabel.Size = UDim2.fromOffset(1200, 140)
	bannerLabel.TextWrapped = true
	bannerLabel.ZIndex = 40
	bannerLabel.Visible = false
	local setMode = PowerBar.setMode -- HUD v2 parts show / hide per screen mode
	PowerBar.setMode = function(mode: string)
		setMode(mode)
		for _, o in ipairs(mainOnly) do
			o.Visible = mode == "main" and not PowerBar.focused() -- batch AC9: also hidden while standing in the kick zone
		end
		for _, o in ipairs(mainKick) do
			o.Visible = mode == "main" or mode == "kick"
		end
	end
	-- blink the "+" button when there is enough Cash to upgrade
	local blinking = false -- only write the colour while blinking; when blinking stops, restore the base colour exactly once
	local plusFace = PowerBar.plusFace :: GuiObject
	local blinkOn = plusFace:GetAttribute("Blink") == true
	plusFace:GetAttributeChangedSignal("Blink"):Connect(function()
		blinkOn = plusFace:GetAttribute("Blink") == true
	end)
	RunService.Heartbeat:Connect(function()
		if blinkOn and not UIMotion.reduced then
			blinking = true
			plusFace.BackgroundColor3 = C.blue:Lerp(C.goldLight, 0.5 + 0.5 * math.sin(os.clock() * 7))
		elseif blinking then
			blinking = false
			plusFace.BackgroundColor3 = C.blue
		end
	end)
end
---------------------------------------------------------------- Shop (per Shop.dc.html; batch SH1: boots are gone): 2 tabs, 7-tier ladder with 4 states, detail box for the selected item
local T = TeamUI.T
local TABS = {
	{ key = "ball", title = "BALL · Power & Cash", short = "Ball", list = Econ.Balls, own = "OwnBall", use = "Ball", multName = "Ball mult", stat = "Cash / kick", gems = false, lost = "Ball is lost on Belt Up.",
		desc = { "hand-stitched brown leather", "six-ring woven rattan", "cast bronze, raised bands", "faceted jade, gold rings", "black coal, fire cracks", "storm cloud, lightning", "meteorite, crystals" } },
	{ key = "aura", title = "CHI · Luck", short = "Chi", list = Econ.Auras, own = "OwnAura", use = "Aura", multName = "Chi mult", stat = "Luck", gems = true, lost = "Chi is kept on Belt Up.",
		desc = { "no Chi yet", "wind ribbons swirling round the feet", "ring of fire round the body", "lightning round the body", "tiger head behind the back", "dragon coiled round the body", "halo and golden lotus" } },
}
-- SHOP PANEL (batch W2): one horizontally scrolling row of large cards per tab. Each card shows the item name, its multiplier line,
-- the item's 3D model (Blender-made meshes) spinning slowly in a ViewportFrame, a "Tier n" strip and ONE button:
-- EQUIP (owned), EQUIPPED (current, green border), the price (next tier, buyable) or a locked price. Rules and prices are unchanged.
local tab = 1
local tabFaces: { { face: GuiObject, label: TextLabel } } = {}
local storeCards: { any } = {}
local storeHint: TextLabel
local storeScroll: ScrollingFrame
local CARD_W, CARD_H, CARD_GAP = 236, 430, 14

local function priceOf(info: any, tier: number): number
	local item = info.list[tier + 1]
	return if info.gems then item.price else math.ceil(item.price * worldS())
end
local function priceText(info: any, tier: number): string
	return if info.gems then "{gem} " .. UIStyle.num(priceOf(info, tier)) else UIStyle.money(priceOf(info, tier))
end

-- mesh names of an item (ball; Chi: every mesh of that Chi tier, none for tier 0)
local function itemMeshes(key: string, tier: number): { string }
	if key == "ball" then
		return { ("Ball_%d"):format(tier) }
	elseif tier >= 1 then
		return ItemKit.group("aura_" .. tier)
	end
	return {}
end

-- (re)build the 3D model inside a card's ViewportFrame and frame it with the card's camera
local function fillViewport(card: any, key: string, tier: number)
	local stamp = key .. tier
	if card.stamp == stamp then
		return
	end
	card.stamp = stamp
	if card.model then
		card.model:Destroy()
	end
	local model = Instance.new("Model")
	local lo, hi = Vector3.new(1e9, 1e9, 1e9), Vector3.new(-1e9, -1e9, -1e9)
	for _, name in ipairs(itemMeshes(key, tier)) do
		if ItemKit.has(name) then
			local p = ItemKit.clone(name, model, 1)
			p.Anchored = true
			p.CFrame = ItemKit.cf(name, CFrame.new(), 1)
			local half = p.Size / 2
			lo = lo:Min(p.Position - half)
			hi = hi:Max(p.Position + half)
		end
	end
	card.model = model
	card.empty.Visible = #model:GetChildren() == 0
	if #model:GetChildren() == 0 then
		return
	end
	local centre, size = (lo + hi) / 2, hi - lo
	model.WorldPivot = CFrame.new(centre)
	model.Parent = card.viewport
	local radius = math.max(size.X, size.Y, size.Z) * 0.5
	local dist = radius / math.tan(math.rad(card.camera.FieldOfView / 2)) * 1.25
	card.camera.CFrame = CFrame.lookAt(centre + Vector3.new(-dist * 0.62, radius * 0.7, -dist * 0.78), centre) -- front three-quarter view (items face -Z)
	card.centre = centre
end

local function refreshStore()
	if not TeamUI.isOpen("store") then
		return
	end
	local info = TABS[tab]
	for i, t in ipairs(tabFaces) do
		t.face.BackgroundColor3 = if i == tab then C.gold else C.panel2
		t.label.TextColor3 = if i == tab then C.ink else C.white -- batch G3: the tab that is not selected reads clearly (was the dim sub colour)
	end
	local own, use = attr(info.own), attr(info.use)
	local have = if info.gems then attr("Gems") else cashNow()
	for i, card in ipairs(storeCards) do
		local tier = i - 1
		local item = info.list[i]
		local buyable = tier == own + 1 and have >= priceOf(info, tier)
		card.tier = tier
		card.name.Text = item.name
		card.mult.Text = if info.key == "ball" then ("Power x%.2f · Cash x%.2f"):format(item.power, item.mult) else ("x%.2f %s"):format(item.mult, info.stat)
		card.strip.Text = ("Tier %d"):format(i)
		fillViewport(card, info.key, tier)
		local text, color, textColor
		if tier == use then
			text, color, textColor = "EQUIPPED", C.blue, C.ink
		elseif tier <= own then
			text, color, textColor = "EQUIP", C.green, C.ink
		elseif buyable then
			text, color, textColor = priceText(info, tier), C.green, C.ink
		else
			text, color, textColor = priceText(info, tier), Color3.fromHex("141B33"), Color3.fromHex("8E9AC4") -- locked: dark button, readable grey price
		end
		card.ring.Color = if tier == use then C.green else C.ink -- the equipped card gets a green border
		card.ring.Thickness = if tier == use then 7 else 5
		card.buttonFace.BackgroundColor3 = color
		card.buttonLabel.TextColor3 = textColor
		IconData.inline(card.buttonLabel, text) -- Gem price: the Gem icon sits inline in the text
	end
	-- hint line: the next item of the other tab and how much is still missing
	local other = TABS[if tab == 2 then 1 else 2]
	local nextTier = attr(other.own) + 1
	if other.list[nextTier + 1] then
		local need = priceOf(other, nextTier) - (if other.gems then attr("Gems") else cashNow())
		local price = if other.gems then UIStyle.num(priceOf(other, nextTier)) .. " Gems" else UIStyle.money(priceOf(other, nextTier))
		storeHint.Text = ("Next %s: %s %s%s"):format(other.short, other.list[nextTier + 1].name, price, if need > 0 then ", need " .. (if other.gems then UIStyle.num(need) else UIStyle.money(need)) .. " more" else ", can afford")
	else
		storeHint.Text = other.short .. ": top tier owned"
	end
end

local function buildStore()
	local face = TeamUI.makePanel("store", "SHOP", Vector2.new(1040, 600), "both")
	local x = 26
	for i, info in ipairs(TABS) do
		local w = if info.key == "ball" then 250 else 220
		local _, f, l = UIStyle.button(face, info.title, 20, { size = UDim2.fromOffset(w, 48), pos = UDim2.fromOffset(x, 50), color = C.panel2, radius = 16, stroke = 5, shadow = 4 }, function()
			tab = i
			storeScroll.CanvasPosition = Vector2.zero
			refreshStore()
		end)
		plain(l)
		tabFaces[i] = { face = f, label = l }
		x += w + 10
	end
	storeHint = T(face, "", 16, C.sub, 740, 62, 274, 24, Enum.TextXAlignment.Right)
	storeHint.TextTruncate = Enum.TextTruncate.AtEnd
	storeScroll = Instance.new("ScrollingFrame")
	storeScroll.BackgroundTransparency = 1
	storeScroll.BorderSizePixel = 0
	storeScroll.Position = UDim2.fromOffset(18, 112)
	storeScroll.Size = UDim2.fromOffset(1004, CARD_H + 44)
	storeScroll.ScrollingDirection = Enum.ScrollingDirection.X
	storeScroll.ScrollBarThickness = 10
	storeScroll.CanvasSize = UDim2.fromOffset(7 * (CARD_W + CARD_GAP) + 12, 0)
	storeScroll.Parent = face
	for i = 1, 7 do
		local holder, card = UIStyle.box(storeScroll, { size = UDim2.fromOffset(CARD_W, CARD_H), pos = UDim2.fromOffset(10 + (i - 1) * (CARD_W + CARD_GAP), 10), color = C.panel2, radius = 22, stroke = 5 })
		local ring = card:FindFirstChildOfClass("UIStroke") or holder:FindFirstChildOfClass("UIStroke") or UIStyle.stroke(card, 5)
		local _, sf = UIStyle.box(card, { size = UDim2.fromOffset(96, 28), pos = UDim2.fromOffset(12, 12), color = Color3.fromHex("141B33"), radius = 10, stroke = 3 })
		local strip = T(sf, "", 15, C.goldLight, 0, 0, 96, 28, Enum.TextXAlignment.Center)
		strip.Size = UDim2.fromScale(1, 1)
		local name = T(card, "", 22, C.white, 8, 48, CARD_W - 16, 28, Enum.TextXAlignment.Center)
		name.TextTruncate = Enum.TextTruncate.AtEnd
		local mult = T(card, "", 17, C.goldLight, 8, 78, CARD_W - 16, 22, Enum.TextXAlignment.Center)
		local _, vf = UIStyle.box(card, { size = UDim2.fromOffset(CARD_W - 28, 216), pos = UDim2.fromOffset(14, 108), color = Color3.fromHex("141B33"), radius = 18, stroke = 4 })
		local viewport = Instance.new("ViewportFrame")
		viewport.BackgroundTransparency = 1
		viewport.Size = UDim2.fromScale(1, 1)
		viewport.Ambient = Color3.fromRGB(190, 190, 200)
		viewport.LightColor = Color3.fromRGB(255, 244, 224)
		viewport.LightDirection = Vector3.new(-1, -1.4, -1)
		viewport.Parent = vf
		local cam = Instance.new("Camera")
		cam.FieldOfView = 40
		cam.Parent = viewport
		viewport.CurrentCamera = cam
		local empty = T(vf, "no Chi yet", 16, Color3.fromHex("8E9AC4"), 0, 0, CARD_W - 28, 216, Enum.TextXAlignment.Center)
		empty.Size = UDim2.fromScale(1, 1)
		empty.Visible = false
		local entry: any = { holder = holder, ring = ring, name = name, mult = mult, strip = strip, viewport = viewport, camera = cam, empty = empty, tier = i - 1 }
		local bh, bf, bl = UIStyle.button(card, "", 22, { size = UDim2.fromOffset(CARD_W - 28, 62), pos = UDim2.fromOffset(14, 344), color = C.green, radius = 16, stroke = 5, shadow = 5 }, function()
			task.spawn(function()
				local called, ok, msg = pcall(shopAction.InvokeServer, shopAction, TABS[tab].key, entry.tier)
				if not called then
					return -- the server call failed (server error or player leaving): change nothing
				end
				if ok then
					UIMotion.flash(card, C.white, C.panel2)
					-- batch U4: a new tier bought and an owned tier put on have their own sounds (pack_fx); the old one while it is not loaded
					local bought = typeof(msg) == "string" and msg:sub(1, 6) == "Bought"
					local own = if bought then "tier_buy" else "tier_equip"
					SFX.play(if SFX.loaded(own) then own else "equip")
					workspace:SetAttribute("KKE_ShopSound", own) -- [DEV] read-out
				else
					UIMotion.shake(entry.buttonHolder)
					if typeof(msg) == "string" and msg:find("Not enough") then
						SFX.play("deny")
					end
				end
				if typeof(msg) == "string" then
					TeamUI.say(msg)
				end
				refreshStore()
			end)
		end)
		plain(bl)
		entry.buttonHolder, entry.buttonFace, entry.buttonLabel = bh, bf, bl
		storeCards[i] = entry
	end
	-- slow spin of every card's model while the Shop is open
	RunService.RenderStepped:Connect(function(dt: number)
		if not TeamUI.isOpen("store") or UIMotion.reduced then
			return
		end
		for _, card in ipairs(storeCards) do
			local model = card.model
			if model and model.Parent then
				model:PivotTo(model:GetPivot() * CFrame.Angles(0, dt * 0.9, 0))
			end
		end
	end)
end
---------------------------------------------------------------- Belt Up Shrine (per LenDai.dc.html): rack of 8 belts, condition, 3 columns Lose / Keep / Gain (numbers sent by the server), 1-second hold button
local rebirthInfo: RemoteFunction
local beltCells: { any } = {}
local condLabel: TextLabel, condBadge: GuiObject, runLabel: TextLabel
local cols: { Frame } = {}
local templeFace: GuiObject, templeLabel: TextLabel
local templeCan = false
local BELT_KNOT = { "C9C4B4", "E0A400", "E07A1F", "2FB44E", "1F8FD6", "7A5030", "B8262A", "3A3F52" }

local function fillColumn(col: Frame, items: { { string } })
	col:ClearAllChildren()
	local y = 8
	for _, it in ipairs(items) do
		local dot = Instance.new("Frame")
		dot.Position = UDim2.fromOffset(14, y + 6)
		dot.Size = UDim2.fromOffset(12, 12)
		dot.BackgroundColor3 = col:GetAttribute("Dot") or C.white
		dot.BorderSizePixel = 0
		dot.Parent = col
		UIStyle.corner(dot, 4)
		local l = T(col, it[1], 17, C.white, 36, y, 280, 23)
		l.TextTruncate = Enum.TextTruncate.AtEnd
		y += 25
		if it[2] then
			T(col, it[2], 15, C.sub, 36, y - 2, 280, 18).TextTruncate = Enum.TextTruncate.AtEnd
			y += 18
		end
		y += 5
	end
end

local function refreshTemple()
	if not TeamUI.isOpen("temple") then
		return
	end
	task.spawn(function()
		local called, info = pcall(rebirthInfo.InvokeServer, rebirthInfo) -- real numbers computed by the server; the client does not recompute
		if not called or typeof(info) ~= "table" then
			return
		end
		templeCan = info.can == true
		for i, cell in ipairs(beltCells) do
			local b = i - 1
			local dimmed = not (b == info.belt or b == info.belt + 1) -- belts not yet due (and belts already passed) are dimmed to 45%
			cell.wrap.GroupTransparency = if dimmed then 0.55 else 0
			cell.img.ImageTransparency = if dimmed then 0.55 else 0
			local nm = cell.wrap:FindFirstChild("BeltName")
			if nm and nm:IsA("TextLabel") then
				nm.TextTransparency = if dimmed then 0.55 else 0
			end
			cell.tag.Text = if b == info.belt then "WEARING" elseif b == info.belt + 1 then "NEXT" else "";
			(cell.tag.Parent :: GuiObject).Visible = cell.tag.Text ~= "";
			(cell.tag.Parent :: GuiObject).BackgroundColor3 = if b == info.belt then Color3.fromHex("F4F1E8") else C.gold
		end
		condLabel.Text = if info.last then "You have the top belt" elseif info.can then "Reached The Wall" else ("Farthest Mark %d/20 · reach The Wall (Mark 20)"):format(info.best)
		condLabel.TextColor3 = if info.can then C.white else Color3.fromHex("FF9A8F")
		condBadge.Visible = info.can == true
		runLabel.Text = ("This run: %d min · earned %s"):format(info.runMinutes, UIStyle.money(info.runCash))
		local L, K, G = info.lose, info.keep, info.gain
		fillColumn(cols[1], {
			{ "Cash " .. UIStyle.money(L.cash) },
			{ ("Kick Power Lv %d, Technique Lv %d"):format(L.pw, L.roll) },
			{ ("Luck Lv %d, Training Lv %d"):format(L.lk, L.hl) },
			{ L.ball },
			{ ("Progress %d/20 marks"):format(L.best) },
			{ "Timing Streak and Chi" },
		})
		fillColumn(cols[2], {
			{ ("All players (%d) and %d pitch slots"):format(K.players, K.slots) },
			{ ("Team income %s/s"):format(UIStyle.money(K.teamBase)), ("Now %s/s with Training x%s"):format(UIStyle.money(K.teamNow), UIStyle.num(K.train)) },
			{ ("Collection %d/60"):format(K.book) },
			{ if K.aura == "None" then "Chi: none" else K.aura },
			{ ("%s Gems and %d Martial Points"):format(UIStyle.num(K.gems), K.martial) },
		})
		if info.last then
			fillColumn(cols[3], { { "No higher belt left" } })
		else
			fillColumn(cols[3], {
				{ (Econ.Belts[G.belt + 1] or "?") .. " Belt" },
				{ ("+%d Gems, +%d Martial Points"):format(G.gems, G.martial) },
				{ ("World %d: rewards and prices x100"):format(G.world) },
				{ "+25% Cash per kick" },
				{ "+0.5 base Luck", ("World %d marks are 1.3x farther"):format(G.world) },
			})
		end
		templeFace.BackgroundColor3 = if info.can then C.gold else C.locked
		templeLabel.Text = if info.last then "TOP BELT REACHED" elseif info.can then "HOLD FOR " .. (BELT_UPPER[G.belt + 1] or "") .. " BELT" else "NOT ELIGIBLE YET"
	end)
end

local function buildTemple()
	rebirthInfo = (KKE:WaitForChild("Remotes"):WaitForChild("RebirthInfo")) :: RemoteFunction
	local face, footer = TeamUI.makePanel("temple", "BELT UP SHRINE", Vector2.new(1040, 600), nil, { footer = 96 }) -- footer 96: the hold button is pinned outside the scroll area (phone)
	local foot = footer :: GuiObject
	for i = 1, 8 do
		local wrap = Instance.new("CanvasGroup")
		wrap.BackgroundTransparency = 1
		wrap.Position = UDim2.fromOffset(26 + (i - 1) * 125, 44)
		wrap.Size = UDim2.fromOffset(112, 88)
		wrap.Parent = face
		local _, tg = UIStyle.box(wrap, { size = UDim2.fromOffset(96, 22), pos = UDim2.new(0.5, 0, 0, 2), anchor = Vector2.new(0.5, 0), color = C.gold, radius = 9, stroke = 0 })
		local tag = T(tg, "", 14, C.ink, 0, 0, 96, 22, Enum.TextXAlignment.Center)
		tag.Size = UDim2.fromScale(1, 1)
		local beltImg = IconData.new(wrap, IconData.Belts[i], 64) -- knotted belt (icon rendered in Blender)
		beltImg.AnchorPoint = Vector2.new(0.5, 0)
		beltImg.Position = UDim2.new(0.5, 0, 0, 14)
		beltCells[i] = nil
		local beltNameLabel = T(wrap, Econ.Belts[i], 16, C.white, 0, 66, 112, 20, Enum.TextXAlignment.Center)
		beltNameLabel.Name = "BeltName"
		beltCells[i] = { wrap = wrap, tag = tag, img = beltImg }
	end
	local _, cond = UIStyle.box(face, { size = UDim2.fromOffset(988, 40), pos = UDim2.fromOffset(26, 136), color = C.panel2, radius = 16, stroke = 4 })
	condLabel = T(cond, "", 20, C.white, 14, 0, 440, 40)
	local cbh, cbf = UIStyle.box(cond, { size = UDim2.fromOffset(150, 26), pos = UDim2.fromOffset(250, 7), color = C.green, radius = 10, stroke = 3 })
	T(cbf, "ELIGIBLE", 15, C.ink, 0, 0, 150, 26, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
	condBadge = cbh
	runLabel = T(cond, "", 17, C.sub, 560, 0, 414, 40, Enum.TextXAlignment.Right)
	local heads = { { "LOSE", C.red, C.white }, { "KEEP", C.blue, C.ink }, { "GAIN", C.gold, C.ink } }
	for i, h in ipairs(heads) do
		local _, cf = UIStyle.box(face, { size = UDim2.fromOffset(321, 312), pos = UDim2.fromOffset(26 + (i - 1) * 333, 188), color = C.panel2, radius = 20, stroke = 5 })
		local head = Instance.new("Frame")
		head.Size = UDim2.new(1, 0, 0, 36)
		head.BackgroundColor3 = h[2] :: Color3
		head.BorderSizePixel = 0
		head.Parent = cf
		UIStyle.corner(head, 16)
		T(head, h[1] :: string, 22, h[3] :: Color3, 14, 0, 200, 36)
		local body = Instance.new("Frame")
		body.BackgroundTransparency = 1
		body.Position = UDim2.fromOffset(0, 38)
		body.Size = UDim2.new(1, 0, 1, -38)
		body:SetAttribute("Dot", h[2])
		body.Parent = cf
		cols[i] = body
	end
	-- the gold button must be HELD for 1 second to confirm (orange bar fills up); the server still checks conditions and distance as before
	local holding = 0
	local drum: Sound? = nil
	local _, bface, label = UIStyle.button(foot, "", 26, { size = UDim2.fromOffset(560, 66), pos = UDim2.fromOffset(26, 8), color = C.gold, radius = 20, stroke = 6, shadow = 7 }, function() end)
	plain(label).TextColor3 = C.ink
	label.ZIndex = 3
	local holdBar = Instance.new("Frame")
	holdBar.Size = UDim2.fromScale(0, 1)
	holdBar.BackgroundColor3 = ORANGE
	holdBar.BorderSizePixel = 0
	holdBar.Parent = bface
	UIStyle.corner(holdBar, 18)
	local note = T(foot, "Hold the button for 1 second to confirm. Belting up cannot be undone.", 16, C.sub, 604, 16, 410, 50)
	note.TextWrapped = true;
	(bface :: TextButton).InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			holding += 1
			holdBar.Size = UDim2.fromScale(0, 1)
			SFX.stop(drum, 0.05) -- released early: the drum fades out in 50 ms
			drum = nil
		end
	end);
	(bface :: TextButton).InputBegan:Connect(function(input)
		if input.UserInputType ~= Enum.UserInputType.MouseButton1 and input.UserInputType ~= Enum.UserInputType.Touch then
			return
		end
		if not templeCan then
			TeamUI.say("Reach The Wall (Mark 20) first.")
			return
		end
		holding += 1
		local token = holding
		drum = SFX.play("drumroll") -- drum roll when the hold starts
		task.spawn(function()
			local t0 = os.clock()
			while holding == token and os.clock() - t0 < 1 do
				holdBar.Size = UDim2.fromScale((os.clock() - t0) / 1, 1)
				task.wait()
			end
			holdBar.Size = UDim2.fromScale(0, 1)
			if holding ~= token then
				return
			end
			holding += 1
			drum = nil -- held the full 1 second: let the gong at the end of the drum roll ring out
			local called, ok, msg = pcall(rebirthAction.InvokeServer, rebirthAction)
			if not called then
				ok, msg = false, nil -- the server call failed: shake the button, say nothing
			end
			if ok then
				SFX.play("rebirth")
				require(script.Parent.VfxKit).celebrate("belt") -- style v1 Belt Up burst (batch AC11)
				SFX.play("cheer_big", { delay = 0.25 })
				TeamUI.show("temple", false)
				GameUI.banner(tostring(msg), C.goldLight, 3.5)
			else
				UIMotion.shake(bface.Parent :: GuiObject)
				if typeof(msg) == "string" then
					TeamUI.say(msg)
				end
			end
		end)
	end)
	templeFace, templeLabel = bface, label
end

---------------------------------------------------------------- kick result card (per KetQua.dc.html): main card 680 x 580 + right column 300
-- res = the KickSim.resolveKick result sent by the server (lines = each cash line, multipliers already applied). Closes by itself after 5 seconds; a tap or pressing KICK closes it at once.
function GameUI.skip()
	skipResult = true
end

-- SOUNDS of the result card: tick while the number counts up (at least 50 ms apart, at most 20 per card), record, first-time mark (0.35 s after the record), Gems
local function resultSounds(res: any, gems: number): (number) -> string
	local ticks, lastTick = 0, 0
	if #res.firsts > 0 then
		SFX.play("record")
		SFX.play("first_break", { delay = 0.35 })
	end
	if gems > 0 then
		SFX.play("gem", { delay = if #res.firsts > 0 then 0.8 else 0.2 })
	end
	return function(n: number): string
		local now = os.clock()
		if ticks < 20 and now - lastTick >= 0.05 then
			ticks += 1
			lastTick = now
			SFX.play("count_tick")
		end
		return "+" .. UIStyle.money(n)
	end
end

-- COMPACT RESULT CARD for low screens (per KetQuaPhone.dc.html): one column 440 design px wide, without the 20-pip progress row and the right column.
-- Rows without data are dropped, the card gets shorter and is centred vertically in the safe area. Coordinates are design px, multiplied by UILayout's k.
local function resultPhone(res: any, w: number, tier: string, extra: any)
	local L = UILayout.metrics
	local PH = UILayout.Phone
	local layer = Instance.new("TextButton")
	layer.Name = "ResultPhone"
	layer.Text = ""
	layer.AutoButtonColor = false
	layer.Size = UDim2.fromScale(1, 1)
	layer.BackgroundColor3 = C.ink
	layer.BackgroundTransparency = 0.4
	layer.BorderSizePixel = 0
	layer.ZIndex = 24
	layer.Parent = gui
	layer.Activated:Connect(GameUI.skip)
	local u = L.k / L.b
	local space = Instance.new("Frame") -- 1 unit in this frame = 1 design px x k
	space.Name = "L_Result"
	space.BackgroundTransparency = 1
	space.Size = UDim2.fromScale(1 / u, 1 / u)
	space.Parent = layer
	local sc = Instance.new("UIScale")
	sc.Name = "LScale"
	sc.Scale = u
	sc.Parent = space
	local W = PH.Result.width
	local cardHolder, card = UIStyle.box(space, { size = UDim2.fromOffset(W, PH.Result.height), color = C.panel, radius = 18, stroke = 4, shadow = 6 })
	local function text(parent: Instance, s: string, size: number, color: Color3, x: number, y: number, wd: number, h: number, align: Enum.TextXAlignment?): TextLabel
		local l = plain(UIStyle.text(parent, s, size, color))
		l.Position = UDim2.fromOffset(x, y)
		l.Size = UDim2.fromOffset(wd, h)
		l.TextXAlignment = align or Enum.TextXAlignment.Left
		l.TextTruncate = Enum.TextTruncate.AtEnd
		return l
	end
	local title = if res.special then "SPECIAL MOVE · " .. tier else tier
	local _, tag = UIStyle.box(cardHolder, { size = UDim2.fromOffset((utf8.len(title) or 10) * 9 + 26, 24), pos = UDim2.fromOffset(14, -16), color = C.gold, radius = 10, stroke = 3, shadow = 3 })
	text(tag, title, 13, C.ink, 0, 0, 10, 10, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
	local y = 18
	local dist = UIStyle.text(card, UIStyle.meters(res.d), 30, C.white)
	dist.Position = UDim2.fromOffset(14, y)
	dist.Size = UDim2.fromOffset(200, 36)
	dist.TextXAlignment = Enum.TextXAlignment.Left
	if #res.firsts > 0 then
		local _, rf = UIStyle.box(card, { size = UDim2.fromOffset(176, 22), pos = UDim2.new(1, -14, 0, y + 7), anchor = Vector2.new(1, 0), color = C.gold, radius = 9, stroke = 3 })
		text(rf, "NEW RECORD · MARK " .. res.firsts[#res.firsts], 11, C.ink, 0, 0, 10, 10, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
	end
	y += 36 + 5
	local wallSum, firstSum, brokeN = 0, 0, 0
	for _, line in ipairs(res.lines or {}) do
		wallSum += line.cash
		firstSum += line.firstCash
		if line.broke then
			brokeN += 1
		end
	end
	local rows = {
		{ if brokeN > 0 then ("Passed %d marks"):format(brokeN) elseif res.hitWall then ("Hit Mark %d (%d%% left)"):format(res.hitWall.n, math.floor(res.hitWall.left * 100 + 0.5)) else "Marks passed", wallSum },
		{ if #res.firsts > 0 then ("Record bonus (%d marks)"):format(#res.firsts) else "Record bonus", firstSum },
		{ "Distance " .. UIStyle.meters(res.d), res.distCash or 0 },
	}
	for _, r in ipairs(rows) do
		text(card, r[1] :: string, 12, C.sub, 14, y, 290, 22)
		text(card, UIStyle.money(r[2] :: number), 14, C.white, W - 14 - 110, y, 110, 22, Enum.TextXAlignment.Right)
		local line = Instance.new("Frame")
		line.Position = UDim2.fromOffset(14, y + 20)
		line.Size = UDim2.fromOffset(W - 28, 2)
		line.BackgroundColor3 = C.panel2
		line.BorderSizePixel = 0
		line.Parent = card
		y += 22
	end
	y += 5
	local chips = { { Econ.Balls[attr("Ball") + 1].name .. " x" .. UIStyle.num(res.ballMult), C.white }, { ("Streak x%d · x%s"):format(res.streak, UIStyle.num(res.streakMult)), ORANGE } }
	if w > 1 then
		table.insert(chips, { ("World %d x%s"):format(w, UIStyle.num(Econ.cashW(w))), C.white })
	end
	local cx = 14
	for _, ch in ipairs(chips) do
		local wd = math.min((utf8.len(ch[1] :: string) or 10) * 6 + 18, 170)
		local _, cf = UIStyle.box(card, { size = UDim2.fromOffset(wd, 20), pos = UDim2.fromOffset(cx, y), color = C.panel2, radius = 8, stroke = 2 })
		text(cf, ch[1] :: string, 11, ch[2] :: Color3, 0, 0, 10, 10, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
		cx += wd + 6
	end
	y += 20 + 5
	local _, tf = UIStyle.box(card, { size = UDim2.fromOffset(W - 28, 40), pos = UDim2.fromOffset(14, y), color = Color3.fromHex("141B33"), radius = 12, stroke = 3 })
	text(tf, "THIS KICK TOTAL", 12, C.sub, 12, 0, 150, 40)
	local total = text(tf, "", 24, C.green, W - 28 - 12 - 220, 0, 220, 40, Enum.TextXAlignment.Right)
	UIMotion.count(total, 0, res.cash, resultSounds(res, ((extra and extra.gems) or 0) + (if extra and extra.recruit then (extra.recruit.gems or 0) else 0)), 0.4)
	y += 40 + 5
	-- short rows: Gems, new player, team income before and after, auto-sell (rows without data are dropped)
	local recruit = extra and extra.recruit
	local gemsWall = (extra and extra.gems) or 0
	local gemsNew = if recruit then (recruit.gems or 0) else 0
	if gemsWall + gemsNew > 0 then
		IconData.new(card, "gem", 14).Position = UDim2.fromOffset(14, y + 1)
		text(card, ("+%d Gems"):format(gemsWall + gemsNew), 12, TEAL, 32, y, 76, 16)
		local why = {}
		if gemsWall > 0 then
			table.insert(why, ("%d new marks"):format(#res.firsts))
		end
		if gemsNew > 0 then
			table.insert(why, "1 new player")
		end
		text(card, table.concat(why, " and "), 10, C.sub, 110, y, 300, 16)
		y += 16 + 2
	end
	if recruit then
		local R = Econ.Rarities[recruit.rarity]
		local V = Econ.Variants[recruit.variant]
		local sw = Instance.new("Frame")
		sw.Position = UDim2.fromOffset(14, y + 1)
		sw.Size = UDim2.fromOffset(13, 16)
		sw.BackgroundColor3 = R.color
		sw.BorderSizePixel = 0
		sw.Parent = card
		UIStyle.corner(sw, 4)
		text(card, recruit.name, 12, C.white, 33, y, 150, 18)
		local rar = (RARITY_UPPER[recruit.rarity] or R.name) .. (if V then " · " .. VARIANT_UPPER[recruit.variant] else "")
		local rw = math.min((utf8.len(rar) or 8) * 6 + 14, 120)
		local _, rf = UIStyle.box(card, { size = UDim2.fromOffset(rw, 15), pos = UDim2.fromOffset(186, y + 1), color = R.color, radius = 6, stroke = 2 })
		text(rf, rar, 10, C.ink, 0, 0, 10, 10, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
		text(card, "+" .. UIStyle.money(recruit.income) .. "/s", 12, C.green, 186 + rw + 6, y, 70, 18)
		local where = if recruit.sold and recruit.sold.self then "SOLD" elseif recruit.placed then "ON PITCH" else "TO BENCH"
		local _, wf = UIStyle.box(card, { size = UDim2.fromOffset(76, 15), pos = UDim2.new(1, -14, 0, y + 1), anchor = Vector2.new(1, 0), color = C.green, radius = 6, stroke = 2 })
		text(wf, where, 10, C.ink, 0, 0, 10, 10, Enum.TextXAlignment.Center).Size = UDim2.fromScale(1, 1)
		y += 18 + 2
		local before, after = (extra and extra.incomeBefore) or attr("CashPerSec"), attr("CashPerSec")
		text(card, if after > before + 1e-6 then ("Team income: %s/s up to %s/s"):format(UIStyle.money(before), UIStyle.money(after)) else ("Team income: %s/s"):format(UIStyle.money(after)), 11, C.sub, 14, y, W - 28, 14)
		y += 14 + 2
		if recruit.sold then
			text(card, ("Bench full %d/%d: auto-sold %s +%s"):format(Econ.BenchSize, Econ.BenchSize, recruit.sold.name, UIStyle.money(recruit.sold.pay)), 10, C.sub, 14, y, W - 28, 14)
			y += 14 + 2
		end
	end
	y += 3
	-- 5-second auto-close bar + button to the Dojo (only when there is enough Cash for at least one upgrade)
	local cheapest = cheapestUpgrade()
	local guideOn = cheapest ~= nil and cashNow() + res.cash >= cheapest
	local barW = if guideOn then W - 28 - 160 else W - 28
	local _, bar = UIStyle.box(card, { size = UDim2.fromOffset(barW, 8), pos = UDim2.fromOffset(14, y + 4), color = Color3.fromHex("141B33"), radius = 5, stroke = 2 })
	local fill = Instance.new("Frame")
	fill.Size = UDim2.fromScale(1, 1)
	fill.BackgroundColor3 = C.gold
	fill.BorderSizePixel = 0
	fill.Parent = bar
	UIStyle.corner(fill, 5)
	text(card, "Tap to continue. Closes in 5 seconds.", 10, C.sub, 14, y + 17, barW, 13)
	if guideOn then
		local _, _, gl = UIStyle.button(card, "GO TO DOJO", 13, { size = UDim2.fromOffset(150, 34), pos = UDim2.fromOffset(W - 14 - 150, y), color = C.gold, radius = 10, stroke = 3, shadow = 3 }, function()
			GameUI.guide("coach")
			GameUI.skip()
		end)
		plain(gl).TextColor3 = C.ink
	end
	y += 34 + 10
	-- card height follows its content, centred in the safe area (16 px left above for the gold title tag)
	cardHolder.Size = UDim2.fromOffset(W, y)
	local k = L.k
	local freeH = (L.H - L.B) / k
	cardHolder.Position = UDim2.fromOffset(((L.safeLeft + L.W - L.safeRight) / 2) / k - W / 2, math.max(18, (freeH - y) / 2 + 8))
	UIMotion.pop(cardHolder, 0.85, 0.18)
	local t0 = os.clock()
	local shown = -1
	while os.clock() - t0 < 5 and not skipResult do
		local step = math.floor((1 - (os.clock() - t0) / 5) * 100)
		if step ~= shown then
			shown = step
			fill.Size = UDim2.fromScale(step / 100, 1)
		end
		task.wait()
	end
	layer:Destroy()
end

function GameUI.result(res: any, w: number, tier: string, extra: any)
	skipResult = false
	if UILayout.isPhone() then
		resultPhone(res, w, tier, extra)
		return
	end	local layer = Instance.new("TextButton")
	layer.Text = ""
	layer.AutoButtonColor = false
	layer.Size = UDim2.fromScale(1, 1)
	layer.BackgroundColor3 = C.ink
	layer.BackgroundTransparency = 0.4
	layer.BorderSizePixel = 0
	layer.ZIndex = 24
	layer.Parent = gui
	layer.Activated:Connect(GameUI.skip)
	local cardHolder, card = UIStyle.box(layer, { size = UDim2.fromOffset(680, 580), pos = UDim2.new(0.5, -500, 0, 76), color = C.panel, radius = 30, stroke = 6, shadow = 10 })
	local _, tag = UIStyle.box(cardHolder, { size = UDim2.fromOffset(if res.special then 440 else 240, 48), pos = UDim2.fromOffset(34, -30), color = C.gold, radius = 20, stroke = 6, shadow = 6 })
	plain(UIStyle.text(tag, if res.special then "SPECIAL MOVE · " .. tier else tier, 28, C.ink)).Size = UDim2.fromScale(1, 1)
	local dist = UIStyle.text(card, UIStyle.meters(res.d), 72, C.white)
	dist.Position = UDim2.fromOffset(26, 30)
	dist.Size = UDim2.fromOffset(400, 80)
	dist.TextXAlignment = Enum.TextXAlignment.Left
	local fresh: { [number]: boolean } = {}
	for _, n in ipairs(res.firsts) do
		fresh[n] = true
	end
	if #res.firsts > 0 then -- record badge
		local rh, rf = UIStyle.box(card, { size = UDim2.fromOffset(190, 62), pos = UDim2.new(1, -30, 0, 38), anchor = Vector2.new(1, 0), color = C.red, radius = 16, stroke = 5, shadow = 5 })
		rh.Rotation = -4
		local a = UIStyle.text(rf, "NEW RECORD", 16, C.white)
		a.Size = UDim2.new(1, 0, 0, 22)
		a.Position = UDim2.fromOffset(0, 4)
		local b = UIStyle.text(rf, "MARK " .. res.firsts[#res.firsts], 26, C.white)
		b.Size = UDim2.new(1, 0, 0, 30)
		b.Position = UDim2.fromOffset(0, 26)
	end
	local best = attr("Best")
	local row = pipRow(card, 122)
	for n, p in ipairs(row) do
		p.BackgroundColor3 = pipColor(n, math.max(best, res.firsts[#res.firsts] or 0), 1, fresh)
	end
	local note = UIStyle.text(card, if #res.firsts > 0 then "White pips are marks passed for the first time." else ("Farthest Mark: %d/20."):format(best), 16, C.sub)
	note.Position = UDim2.fromOffset(26, 152)
	note.Size = UDim2.new(1, -52, 0, 20)
	note.TextXAlignment = Enum.TextXAlignment.Left
	-- 3 cash rows (Ball, Streak and world multipliers already applied): marks passed, record bonus, distance
	local wallSum, firstSum, brokeN = 0, 0, 0
	for _, line in ipairs(res.lines or {}) do
		wallSum += line.cash
		firstSum += line.firstCash
		if line.broke then
			brokeN += 1
		end
	end
	local rows = {
		{ if brokeN > 0 then ("Passed %d marks"):format(brokeN) else "Marks passed", if res.hitWall then ("Mark %d, %d%% left"):format(res.hitWall.n, math.floor(res.hitWall.left * 100 + 0.5)) else "", wallSum, Color3.fromHex("C8553D") },
		{ "Record bonus", if #res.firsts > 0 then ("%d marks, 2x extra reward"):format(#res.firsts) else "no new mark yet", firstSum, C.white },
		{ "Distance " .. UIStyle.meters(res.d), "$1 per 5 m", res.distCash or 0, C.blue },
	}
	for i, r in ipairs(rows) do
		local _, rf = UIStyle.box(card, { size = UDim2.new(1, -52, 0, 40), pos = UDim2.fromOffset(26, 182 + (i - 1) * 46), color = C.panel2, radius = 14, stroke = 4 })
		local sw = Instance.new("Frame")
		sw.Position = UDim2.new(0, 12, 0.5, -10)
		sw.Size = UDim2.fromOffset(20, 20)
		sw.BackgroundColor3 = r[4] :: Color3
		sw.BorderSizePixel = 0
		sw.Parent = rf
		UIStyle.corner(sw, 6)
		local l = UIStyle.text(rf, r[1] :: string, 20, C.white)
		l.Position = UDim2.fromOffset(42, 0)
		l.Size = UDim2.fromOffset(230, 40)
		l.TextXAlignment = Enum.TextXAlignment.Left
		local n2 = UIStyle.text(rf, r[2] :: string, 15, C.sub)
		n2.Position = UDim2.fromOffset(270, 0)
		n2.Size = UDim2.fromOffset(220, 40)
		n2.TextXAlignment = Enum.TextXAlignment.Left
		n2.TextTruncate = Enum.TextTruncate.AtEnd
		local v = UIStyle.text(rf, UIStyle.money(r[3] :: number), 24, C.green)
		v.AnchorPoint = Vector2.new(1, 0)
		v.Position = UDim2.new(1, -12, 0, 0)
		v.Size = UDim2.fromOffset(130, 40)
		v.TextXAlignment = Enum.TextXAlignment.Right
	end
	-- 2 multipliers (already counted in the rows above) + total
	local chips = { { Econ.Balls[attr("Ball") + 1].name, res.ballMult }, { ("Streak x%d"):format(res.streak), res.streakMult } }
	if w > 1 then
		table.insert(chips, { "World " .. w, Econ.cashW(w) })
	end
	for i, ch in ipairs(chips) do
		local _, cf = UIStyle.box(card, { size = UDim2.fromOffset(250, 32), pos = UDim2.fromOffset(26, 330 + (i - 1) * 38), color = Color3.fromHex("141B33"), radius = 12, stroke = 4 })
		local l = UIStyle.text(cf, ch[1] :: string, 17, C.white)
		l.Position = UDim2.fromOffset(12, 0)
		l.Size = UDim2.new(1, -90, 1, 0)
		l.TextXAlignment = Enum.TextXAlignment.Left
		local v = UIStyle.text(cf, "x" .. UIStyle.num(ch[2] :: number), 19, C.goldLight)
		v.AnchorPoint = Vector2.new(1, 0)
		v.Position = UDim2.new(1, -10, 0, 0)
		v.Size = UDim2.fromOffset(80, 32)
		v.TextXAlignment = Enum.TextXAlignment.Right
	end
	local tcap = UIStyle.text(card, "THIS KICK TOTAL", 16, C.sub)
	tcap.AnchorPoint = Vector2.new(1, 0)
	tcap.Position = UDim2.new(1, -26, 0, 330)
	tcap.Size = UDim2.fromOffset(300, 20)
	tcap.TextXAlignment = Enum.TextXAlignment.Right
	local total = UIStyle.text(card, "", 64, C.green)
	total.AnchorPoint = Vector2.new(1, 0)
	total.Position = UDim2.new(1, -26, 0, 350)
	total.Size = UDim2.fromOffset(380, 76)
	total.TextXAlignment = Enum.TextXAlignment.Right
	UIMotion.count(total, 0, res.cash, resultSounds(res, ((extra and extra.gems) or 0) + (if extra and extra.recruit then (extra.recruit.gems or 0) else 0)), 0.4)
	-- auto-close bar + guide button (only shown when there is enough Cash for at least one upgrade, this kick's Cash included)
	local _, bar = UIStyle.box(card, { size = UDim2.fromOffset(330, 14), pos = UDim2.new(0, 26, 1, -70), color = Color3.fromHex("141B33"), radius = 8, stroke = 3 })
	local fill = Instance.new("Frame")
	fill.Size = UDim2.fromScale(1, 1)
	fill.BackgroundColor3 = Color3.fromHex("8E9AC4")
	fill.BorderSizePixel = 0
	fill.Parent = bar
	UIStyle.corner(fill, 8)
	local hint = UIStyle.text(card, "Tap to continue. Closes in 5 seconds.", 16, C.sub)
	hint.Position = UDim2.new(0, 26, 1, -48)
	hint.Size = UDim2.fromOffset(340, 22)
	hint.TextXAlignment = Enum.TextXAlignment.Left
	local cheapest = cheapestUpgrade()
	if cheapest and cashNow() + res.cash >= cheapest then
		local _, _, gl = UIStyle.button(card, "GUIDE ME TO THE DOJO", 18, { size = UDim2.fromOffset(280, 54), pos = UDim2.new(1, -26, 1, -82), anchor = Vector2.new(1, 0), color = C.blue, radius = 16, stroke = 5, shadow = 5 }, function()
			GameUI.guide("coach")
			GameUI.skip()
		end)
		plain(gl).TextColor3 = C.ink
	end
	-- right column: Gems, new player, auto-sell when the bench is full
	local y = 76
	local recruit = extra and extra.recruit
	local gemsWall = (extra and extra.gems) or 0
	local gemsNew = if recruit then (recruit.gems or 0) else 0
	if gemsWall + gemsNew > 0 then
		local _, gf = UIStyle.box(layer, { size = UDim2.fromOffset(300, 126), pos = UDim2.new(0.5, 200, 0, y), color = C.panel, radius = 24, stroke = 6, shadow = 8 })
		IconData.new(gf, "gem", 40).Position = UDim2.fromOffset(12, 8)
		local a = UIStyle.text(gf, ("+%d Gems"):format(gemsWall + gemsNew), 34, TEAL)
		a.Position = UDim2.fromOffset(58, 8)
		a.Size = UDim2.new(1, -32, 0, 42)
		a.TextXAlignment = Enum.TextXAlignment.Left
		local lines = {}
		if gemsWall > 0 then
			table.insert(lines, ("First time past %d marks: +%d"):format(#res.firsts, gemsWall))
		end
		if gemsNew > 0 then
			table.insert(lines, ("First %s player found: +%d"):format(Econ.Rarities[recruit.rarity].name, gemsNew))
		end
		local b = UIStyle.text(gf, table.concat(lines, "\n"), 16, C.sub)
		b.Position = UDim2.fromOffset(16, 54)
		b.Size = UDim2.new(1, -32, 0, 60)
		b.TextXAlignment = Enum.TextXAlignment.Left
		b.TextYAlignment = Enum.TextYAlignment.Top
		y += 146
	end
	if recruit then
		local R = Econ.Rarities[recruit.rarity]
		local _, rf = UIStyle.box(layer, { size = UDim2.fromOffset(300, 176), pos = UDim2.new(0.5, 200, 0, y), color = C.panel, radius = 24, stroke = 6, shadow = 8 })
		local a = UIStyle.text(rf, "NEW PLAYER!", 16, C.sub)
		a.Position = UDim2.fromOffset(16, 8)
		a.Size = UDim2.new(1, -32, 0, 20)
		a.TextXAlignment = Enum.TextXAlignment.Left
		local pf = TeamUI.portrait(rf, 56, if recruit.variant > 0 then C.gold else R.color, R.color, recruit.name) -- portrait by position on a rarity-coloured background
		pf.Position = UDim2.new(1, -72, 0, 30)
		local nm = UIStyle.text(rf, recruit.name, 21, C.white)
		nm.Position = UDim2.fromOffset(16, 30)
		nm.Size = UDim2.new(1, -96, 0, 28)
		nm.TextTruncate = Enum.TextTruncate.AtEnd
		nm.TextXAlignment = Enum.TextXAlignment.Left
		local V = Econ.Variants[recruit.variant]
		local _, tf = UIStyle.box(rf, { size = UDim2.fromOffset(190, 26), pos = UDim2.fromOffset(16, 62), color = R.color, radius = 9, stroke = 3 })
		plain(UIStyle.text(tf, (RARITY_UPPER[recruit.rarity] or R.name) .. (if V then " · " .. VARIANT_UPPER[recruit.variant] else ""), 14, C.ink)).Size = UDim2.fromScale(1, 1)
		local inc = UIStyle.text(rf, "+" .. UIStyle.money(recruit.income) .. "/s", 28, C.green)
		inc.Position = UDim2.fromOffset(16, 94)
		inc.Size = UDim2.fromOffset(170, 34)
		inc.TextXAlignment = Enum.TextXAlignment.Left
		local where = UIStyle.text(rf, if recruit.sold and recruit.sold.self then "SOLD" elseif recruit.placed then "ON PITCH" else "TO BENCH", 15, C.goldLight)
		where.AnchorPoint = Vector2.new(1, 0)
		where.Position = UDim2.new(1, -16, 0, 100)
		where.Size = UDim2.fromOffset(110, 24)
		where.TextXAlignment = Enum.TextXAlignment.Right
		local before, after = (extra and extra.incomeBefore) or attr("CashPerSec"), attr("CashPerSec")
		local team = UIStyle.text(rf, if after > before + 1e-6 then ("Team income: %s/s up to %s/s"):format(UIStyle.money(before), UIStyle.money(after)) else ("Team income: %s/s"):format(UIStyle.money(after)), 16, C.sub)
		team.Position = UDim2.fromOffset(16, 136)
		team.Size = UDim2.new(1, -32, 0, 24)
		team.TextXAlignment = Enum.TextXAlignment.Left
		y += 196
		if recruit.sold then
			local _, sf = UIStyle.box(layer, { size = UDim2.fromOffset(300, 110), pos = UDim2.new(0.5, 200, 0, y), color = C.panel, radius = 24, stroke = 6, shadow = 8 })
			local s1 = UIStyle.text(sf, ("BENCH FULL %d/%d"):format(Econ.BenchSize, Econ.BenchSize), 16, ORANGE)
			s1.Position = UDim2.fromOffset(16, 8)
			s1.Size = UDim2.new(1, -32, 0, 20)
			s1.TextXAlignment = Enum.TextXAlignment.Left
			local s2 = UIStyle.text(sf, "Auto-sold " .. recruit.sold.name, 17, C.white)
			s2.Position = UDim2.fromOffset(16, 32)
			s2.Size = UDim2.new(1, -32, 0, 24)
			s2.TextXAlignment = Enum.TextXAlignment.Left
			s2.TextTruncate = Enum.TextTruncate.AtEnd
			local s3 = UIStyle.text(sf, "+" .. UIStyle.money(recruit.sold.pay), 26, C.green)
			s3.Position = UDim2.fromOffset(16, 60)
			s3.Size = UDim2.new(1, -32, 0, 32)
			s3.TextXAlignment = Enum.TextXAlignment.Left
		end
	end
	UIMotion.pop(cardHolder, 0.85, 0.18)
	local t0 = os.clock()
	while os.clock() - t0 < 5 and not skipResult do
		fill.Size = UDim2.fromScale(1 - (os.clock() - t0) / 5, 1)
		task.wait()
	end
	layer:Destroy()
end
---------------------------------------------------------------- interaction spots: stepping in opens the panel, walking out closes it
local inside: string? = nil

local function openSpot(spot: string, open: boolean)
	if spot == "coach" then
		TeamUI.showUpgrades(open)
	else
		TeamUI.show(PANEL_OF[spot], open)
		refreshStore()
		refreshTemple()
	end
	if open and guideSpot == spot then
		guideSpot = nil
	end
end

-- while kicking, panels do not open (and an open panel is closed)
function GameUI.setBusy(b: boolean)
	busy = b
	if b and inside then
		openSpot(inside, false)
		inside = nil
	end
	refreshMarkers()
end

function GameUI.init(playerGui: Instance, remotes: Instance)
	shopAction = remotes:WaitForChild("ShopAction") :: RemoteFunction
	rebirthAction = remotes:WaitForChild("RebirthAction") :: RemoteFunction
	gui = Instance.new("ScreenGui")
	gui.Name = "KKEGame"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 6
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling -- child cards always draw above their own dark backdrop
	gui.Parent = playerGui
	gui = UILayout.root(gui, 680, 1040) :: any -- (batch G6: the result card needs 1040 x 680 design units) root frame scales with the screen (replaces UIStyle.autoScale): everything goes into this frame so /kk phone can build a fake frame
	buildMarkers()
	buildHud()
	buildStore()
	buildTemple()

	for _, name in ipairs({ "Gems", "Belt", "Streak", "Chi", "CanRebirth", "Martial", "Best", "BestM", "NextLeft", "BookSeen", "BenchCount", "Ball", "Aura", "OwnBall", "OwnAura", "Up_Power", "Up_Roll", "Up_Luck", "Up_Train" }) do
		player:GetAttributeChangedSignal(name):Connect(function()
			refreshHud()
			refreshStore()
			refreshTemple()
		end)
	end
	local cash = player:WaitForChild("leaderstats"):WaitForChild("Cash") :: NumberValue
	cash.Changed:Connect(function()
		refreshHud()
		refreshStore()
	end)
	refreshHud()

	-- the "+" button next to Kick Power no longer opens a panel: it reminds and guides to the Dojo. "Guide" button: cycles Dojo, Shop, Shrine, off.
	PowerBar.onButton("upgrade", function()
		GameUI.guide("coach")
	end)
	local ORDER = if Features.Rebirth then { "coach", "shop", "temple" } else { "coach", "shop" }
	PowerBar.onButton("shop", function()
		local i = table.find(ORDER, guideSpot or "") or 0
		GameUI.guide(ORDER[i + 1])
	end)

	task.spawn(function()
		local map = workspace:WaitForChild("KKEMap", 30)
		local coach = map and map:WaitForChild("Coach", 30)
		local prompt = coach and coach:WaitForChild("KKECoach", 10)
		if prompt and prompt:IsA("ProximityPrompt") then
			prompt.Triggered:Connect(function()
				if not busy then
					TeamUI.showUpgrades(true)
				end
			end)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(0.15)
			local char = player.Character
			local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
			local now: string? = nil
			if root and not busy then
				for key, at in pairs(MapKit.Spots) do
					local d = root.Position - at
					if Vector3.new(d.X, 0, d.Z).Magnitude <= MapKit.SpotOpen then
						now = key
					end
				end
			end
			if now ~= inside then
				if inside then
					openSpot(inside, false)
				end
				inside = now
				if now then
					openSpot(now, true)
				end
			end
			if guideSpot or busy == false then
				refreshMarkers()
			end
		end
	end)
end

return GameUI
