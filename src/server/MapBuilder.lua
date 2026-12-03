--!strict
-- Builds the STATIC part of the map around the Kick Spot from modules made in Blender (via MapKit): ground, plaza, Kick Spot,
-- Coach Dojo, Boots & Ball Shop, Belt Up Shrine, decorations. The six pitches are built by Plots (also from Blender modules).
-- From d = 120 onward (stands, spectators, trees, flags, lane ground following the ball) the client builds it in the Stands module.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local MapKit = require(KKE.MapKit)
local ItemKit = require(KKE.ItemKit)
local MapV2 = require(KKE.MapV2)
local Features = require(KKE.Features)
local BrickStart = require(script.Parent.BrickStart)

local MapBuilder = {}

-- true: the plaza uses the version 2 buildings (MapV2); false or KK_MapV2 template missing: build with the version 1 modules as before
MapBuilder.UseV2 = true

function MapBuilder.build()
	local old = workspace:FindFirstChild("KKEMap")
	if old then
		old:Destroy()
	end
	local map = Instance.new("Folder")
	map.Name = "KKEMap"
	local v2 = MapBuilder.UseV2 and MapV2.ready()
	-- batch B1b: art style v2 "Brick": the static scenery of the start area comes from server/BrickStart; texts, the Coach, the price tags and
	-- every interaction spot stay where they are
	local brick = v2 and BrickStart.on()
	-- ground: 300 x 40 tiles (120-wide striped grass lane + stone path + outer grass), from d = -140 to 120
	for d = -120, 20, 40 do -- batch AD1: the lane floor from d = 40 on is the long LaneFloor piece drawn by client/Stands (no gaps)
		if not brick then
			MapKit.place("GrassLane", MapKit.at(0, d), map)
		elseif d == 0 then -- Brick: only the first 20 studs of the lane need this tile; it lies a little lower under the brick ground behind the kick line
			local tile = MapKit.place("GrassLane", MapKit.at(0, d, 0, -0.08), map)
			if MapV2.brickLane() then -- batch B2: Brick lane: the tile is only the invisible walking surface, the look is the Brick floor (client/Stands)
				tile.Transparency = 1
				tile.CastShadow = false
			end
		end
	end
	-- batch AC3: the old square Plaza module is replaced by the paved walkways of the new start area (MapV2 piece "StartPlaza")
	-- KICK ZONE (batch AB): the tiled strip across the start of the lane is a MapV2 piece ("KickZone" in MapV2.Layout); the round KickStage disc is gone.

	-- Coach Dojo: a small backdrop building at the left edge (batch AC6); the Coach himself stands alone by the kick zone
	local hall = if v2 then MapKit.at(-118, -2, -90, 0.1) else MapKit.at(-40, -30, -90, 0.04)
	if not v2 then
		MapKit.place("CoachDojo", hall, map)
	end
	local _ = brick or MapKit.sign(hall, if v2 then CFrame.new(0, 9.4 * 0.55, -9.9 * 0.55) else CFrame.new(0, 8.2, -8.6), if v2 then Vector2.new(6.3, 1.1) else Vector2.new(11.4, 2.0), Enum.NormalId.Front, "COACH DOJO", map, if v2 then Color3.fromHex("FFC531") else Color3.fromHex("1B2440")) -- dark blue text on the yellow sign
	-- the Coach is split into 3 meshes (legs, body, head) so the client can turn the head toward the player; the body keeps the name "Coach" and carries the ProximityPrompt
	local coachAt = MapKit.at(-62.5, -4, -90, 0.14) -- batch AC6: the Coach stands alone on the paving left of the kick zone, facing the UPGRADE pad
	local coach = ItemKit.place("Coach_Body", coachAt, map)
	coach.Name = "Coach"
	local coachLegs = ItemKit.place("Coach_Legs", coachAt, map)
	local coachHead = ItemKit.place("Coach_Head", coachAt * CFrame.new(0, 4.0, 0), map)
	for _, p in ipairs({ coach, coachLegs, coachHead }) do
		p:SetAttribute("Origin", coachAt)
	end
	local prompt = Instance.new("ProximityPrompt") -- pressing E at the Coach also opens the upgrade panel (the client opens it, the server checks distance on purchase)
	prompt.Name = "KKECoach"
	prompt.ActionText = "Upgrade"
	prompt.ObjectText = "Coach"
	prompt.MaxActivationDistance = 14
	prompt.RequiresLineOfSight = false
	prompt.Parent = coach
	local tagGui = Instance.new("BillboardGui") -- name tag above the Coach
	tagGui.Name = "CoachTag"
	tagGui.Size = UDim2.fromOffset(220, 54)
	tagGui.StudsOffset = Vector3.new(0, 3.2, 0)
	tagGui.AlwaysOnTop = true
	tagGui.MaxDistance = 140
	tagGui.Parent = coachHead
	local tagText = Instance.new("TextLabel")
	tagText.Size = UDim2.fromScale(1, 1)
	tagText.BackgroundTransparency = 1
	tagText.Font = Enum.Font.GothamBlack
	tagText.TextScaled = true
	tagText.TextColor3 = Color3.fromHex("4BE36A")
	tagText.TextStrokeTransparency = 0
	tagText.Text = "COACH\nUpgrades"
	tagText.Parent = tagGui
	local pad = MapKit.at(-56.5, -4, 0, 0.16)
	if not brick then -- Brick: the pad is the CoachPad piece of BrickStart.Layout
		MapKit.place("UpgradePad", pad, map)
	end
	local padLabel = MapKit.sign(pad, CFrame.new(0, 3.2, 0) * CFrame.Angles(0, math.rad(-90), 0), Vector2.new(6, 1.4), Enum.NormalId.Front, "UPGRADE", map, Color3.fromHex("4BE36A"))
	padLabel.TextStrokeTransparency = 0

	-- Boots & Ball Shop (right of the kick zone)
	local shop = if v2 then MapKit.at(98, -4, 90, 8.6) else MapKit.at(40, -30, 90, 0.04)
	if not v2 then
		MapKit.place("BootsBallShop", shop, map)
	end
	-- batch AD1: the text EQUIPMENT on the big 3D sign (MapV2 piece EquipSign at the same origin, scale 1.15, on the shop roof): cream letters with an ink outline on dark wood
	if not brick then -- Brick: the text is part of the Shop template
	local shopSign = MapKit.sign(shop, if v2 then CFrame.new(0, 7.0 * 1.15, -0.8 * 1.15) else CFrame.new(0, 8.2, -8.6), if v2 then Vector2.new(18.2 * 1.15, 3.6 * 1.15) else Vector2.new(11.4, 2.0), Enum.NormalId.Front, "EQUIPMENT", map, Color3.fromHex("FFF8EA"))
	shopSign.Font = Enum.Font.LuckiestGuy
	shopSign.TextStrokeColor3 = Color3.fromHex("14112B")
	shopSign.TextStrokeTransparency = 0
	end

	-- in front of the shop: 2 display pedestals (ball, Chi; batch SH1: the boots pedestal and its price tag are gone, the two left sit
	-- symmetric about the shop door) + hanging price tags; the displayed item is built by the client from each player's next tier (ShopDisplay)
	for i, key in ipairs({ "ball", "aura" }) do
		local at = MapKit.at(86, -8 + (i - 1) * 8, 0, 0.14) -- batch AD1: spread out in front of the bigger shop
		local stand = if brick then BrickStart.part("Pedestal", BrickStart.at(86, -8 + (i - 1) * 8, 0, BrickStart.PedestalUp), map) else nil
		if not stand then
			stand = ItemKit.place("Shop_Pedestal", at, map)
		end
		(stand :: any).Name = "Pedestal_" .. key
		local tag = ItemKit.place("Shop_Tag", MapKit.at(86, -8 + (i - 1) * 8 + 2.4, 90, 1.6), map)
		tag.Name = "Tag_" .. key
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.CanvasSize = Vector2.new(320, 160)
		gui.LightInfluence = 0
		gui.Parent = tag
		local label = Instance.new("TextLabel")
		label.Name = "Label"
		label.Size = UDim2.new(1, -20, 0.5, 0)
		label.Position = UDim2.fromOffset(10, 76)
		label.BackgroundTransparency = 1
		label.Font = Enum.Font.GothamBold
		label.TextScaled = true
		label.TextColor3 = Color3.fromHex("1B2440")
		label.Text = ""
		label.Parent = gui
	end

	-- Belt Up Shrine: small, on the left flank of the kick zone, facing the lane
	local gate = if v2 then MapKit.at(-86, 8, -90, 0.1) else MapKit.at(0, -62, 180, 0.04)
	if not v2 then
		MapKit.place("BeltShrine", gate, map)
	end
	if Features.Rebirth then -- batch AD1: no shrine sign while Belt Up is parked
		MapKit.sign(gate, CFrame.new(0, if v2 then 12 * 0.55 else 8.6, if v2 then -14.3 * 0.55 else -0.55), if v2 then Vector2.new(7.2, 0.6) else Vector2.new(13, 0.9), Enum.NormalId.Front, "BELT UP SHRINE", map)
	end

	-- lanterns, banners, trees around the plaza (outside the lane edge)
	if v2 then -- version 2: lanterns, flags, trees around the plaza are in the MapV2.Layout table; only the version 1 trees on the lane side (positive d) are kept
		MapV2.build(map, if brick then BrickStart.KeepCartoon else nil)
		if brick then
			BrickStart.build(map)
		end
		-- (batch AC4: the version 1 trees beside the lane are gone; the lane banks and the club zone scenery stand there now)
		map.Parent = workspace
		return map
	end
	for _, side in ipairs({ 1, -1 }) do
		for _, d in ipairs({ -66, -34, -4 }) do
			MapKit.place("Lantern", MapKit.at(side * 58, d, if side == 1 then 0 else 180), map)
		end
		MapKit.place("Banner", MapKit.at(side * 20, -66), map)
		MapKit.place("Tree", MapKit.at(side * 56, -72), map)
		for _, d in ipairs({ -110, 94, 112 }) do
			MapKit.place("Tree", MapKit.at(side * 126, d), map)
		end
	end
	map.Parent = workspace
	return map
end

return MapBuilder
