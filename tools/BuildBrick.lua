-- BuildBrick.lua (batch B1b): art style v2 "Brick" for the START AREA. Paste the whole file into the Studio Command Bar (Edit mode).
-- Idempotent: every run rebuilds the Brick templates from the asset below and applies the lighting preset of STYLE.
--   STYLE = "Brick"   -> templates + lighting preset "Brick"; the game builds the brick start area when Features.MapStyle == "Brick"
--   STYLE = "Cartoon" -> lighting preset "Cartoon" (the values before batch B1b). Also set Features.MapStyle = "Cartoon" in
--                        src\shared\Features.lua: the game then builds the old start area and the old training walls again.
-- Templates (never scale a brick mesh: a stud must stay 1 stud; turn pieces in 90 degree steps only):
--   ServerStorage.KKB                 KKB_<piece> models used by the server (server\BrickStart.lua, server\Plots.lua)
--   ReplicatedStorage.KK_Training     KKB_TrainWall1..13 (client\TrainingSpot.lua); pivot = pivot of the old KK2_TrainWall
--   ReplicatedStorage.KK_MapV2        KKB_UpgradePad, KKB_SellStall (client\TrainingSpot.lua)
-- Meshes: blender\brick\build_b1.py -> roblox_assets\brick\KKB_B1.fbx (pieces named KKB_<piece>__<group>, all at the same origin).
local STYLE = "Brick"
assert(game.PlaceId == 139201773593979, "wrong place: " .. tostring(game.PlaceId))
local ASSET = 134481137477606 -- KKB_B1.fbx rev b (batch B2: brighter red, target bullseye on the walls of tiers 5, 8, 9); rev a 136762977611549
local ASSET2 = 70814343380775 -- KKB_B2.fbx (blender\brick\build_b2.py -- export): the pieces of the kick lane + a Pedestal as origin reference
local SKY_DECAL = 121830712347884 -- ui_assets\brick\kkb_sky_flat2.png (flat 84, 190, 255; shows as about 62, 191, 230 in game). First try: 89415335957985 (67, 176, 240), too dark
local TEX = { stud = "rbxassetid://86702431349468", chk4 = "rbxassetid://74243139103391", normal = "rbxassetid://114108310014090", rough = "rbxassetid://115027790081037" }
local CLIENT = { UpgradePad = "KK_MapV2", SellStall = "KK_MapV2", -- TrainWall<n> -> KK_Training
	-- batch B2: the lane is drawn by the client (client\Stands.lua, ZoneScenery.lua, Lane.lua)
	LaneFloor2000 = "KK_MapV2", LaneBank2000 = "KK_MapV2", BankEdge40 = "KK_MapV2", Stand40 = "KK_MapV2", Crowd_A = "KK_MapV2", Crowd_B = "KK_MapV2",
	Crowd_C = "KK_MapV2", ZoneGate = "KK_MapV2", MarkPillar = "KK_MapV2", ZoneFlag = "KK_MapV2", CloudB16 = "KK_MapV2", CloudB30 = "KK_MapV2" }
local ALSO_CLIENT = { Lantern6 = true } -- server piece that the client lane uses too: a copy goes to ReplicatedStorage.KK_MapV2
local NO_SHADOW = { Cloud30 = true, SlotTile = true, KickPad = true, UpgradePad = true, CoachPad = true, LaneFloor2000 = true, LaneApron = true,
	CloudB16 = true, CloudB30 = true, Crowd_A = true, Crowd_B = true, Crowd_C = true, BankEdge40 = true, ZoneFlag = true }

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local PRESET = {
	Cartoon = {
		Brightness = 3, Ambient = Color3.fromRGB(80, 80, 110), OutdoorAmbient = Color3.fromRGB(120, 125, 160), EnvironmentDiffuseScale = 0.35,
		EnvironmentSpecularScale = 0.25, ShadowSoftness = 0.18,
		Grade = { Saturation = 0.18, Contrast = 0.08, Brightness = 0, TintColor = Color3.fromRGB(255, 250, 240) },
		Bloom = { Intensity = 0.45, Size = 24, Threshold = 1.5 },
		Atmosphere = { Density = 0.26, Offset = 0.1, Haze = 1, Glare = 0, Color = Color3.fromRGB(199, 225, 255), Decay = Color3.fromRGB(106, 150, 200) },
		Sky = false,
	},
	Brick = {
		Brightness = 2.4, Ambient = Color3.fromRGB(150, 152, 165), OutdoorAmbient = Color3.fromRGB(185, 190, 205), EnvironmentDiffuseScale = 0.2,
		EnvironmentSpecularScale = 0.1, ShadowSoftness = 0.45,
		Grade = { Saturation = 0.1, Contrast = 0, Brightness = 0, TintColor = Color3.new(1, 1, 1) }, -- tuned on concept\brick\b1_wide.png (tools\kkb_measure.py)
		Bloom = { Intensity = 0.4, Size = 24, Threshold = 1.6 },
		Atmosphere = { Density = 0.2, Offset = 0.1, Haze = 0, Glare = 0, Color = Color3.fromRGB(96, 188, 242), Decay = Color3.fromRGB(96, 188, 242) },
		Sky = true,
	},
}

local function lighting(style: string)
	local p = PRESET[style]
	for _, k in ipairs({ "Brightness", "Ambient", "OutdoorAmbient", "EnvironmentDiffuseScale", "EnvironmentSpecularScale", "ShadowSoftness" }) do
		(Lighting :: any)[k] = p[k]
	end
	for name, key in pairs({ KK_Grade = "Grade", KK_Bloom = "Bloom", Atmosphere = "Atmosphere" }) do
		local o = Lighting:FindFirstChild(name)
		if o then
			for k, v in pairs(p[key]) do
				(o :: any)[k] = v
			end
		end
	end
	local old = Lighting:FindFirstChild("KKB_Sky")
	if old then
		old:Destroy()
	end
	if p.Sky then
		local decal = game:GetObjects("rbxassetid://" .. SKY_DECAL)[1]
		local tex = decal.Texture
		decal:Destroy()
		local sky = Instance.new("Sky")
		sky.Name = "KKB_Sky"
		for _, f in ipairs({ "SkyboxBk", "SkyboxDn", "SkyboxFt", "SkyboxLf", "SkyboxRt", "SkyboxUp" }) do
			(sky :: any)[f] = tex
		end
		sky.SunTextureId, sky.MoonTextureId = "", ""
		sky.StarCount, sky.CelestialBodiesShown = 0, false
		sky.Parent = Lighting
	end
	local clouds = workspace.Terrain:FindFirstChildOfClass("Clouds")
	if clouds then
		clouds.Enabled = style ~= "Brick"
	end
	Lighting:SetAttribute("KKStyle", style)
end

local function textPart(model: Model, name: string, w: number, h: number, cf: CFrame, text: string, color: Color3)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
	p.Transparency = 1
	p.Size = Vector3.new(w, h, 0.1)
	p.CFrame = cf
	p.Parent = model
	local g = Instance.new("SurfaceGui")
	g.Face = Enum.NormalId.Front
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 40
	g.LightInfluence = 0
	g.Parent = p
	local l = Instance.new("TextLabel")
	l.Size = UDim2.fromScale(0.94, 0.86)
	l.Position = UDim2.fromScale(0.03, 0.07)
	l.BackgroundTransparency = 1
	l.Font = Enum.Font.FredokaOne
	l.TextScaled = true
	l.TextColor3 = color
	l.TextStrokeColor3 = Color3.new(0, 0, 0)
	l.TextStrokeTransparency = 0
	l.Text = text
	l.Parent = g
end

local function templates(): string
	local pack = game:GetObjects("rbxassetid://" .. ASSET)[1]
	local parts: { MeshPart } = {}
	for _, d in ipairs(pack:GetDescendants()) do
		if d:IsA("MeshPart") and d.Name:match("^KKB_") then
			table.insert(parts, d)
		end
	end
	-- every piece was exported at the same origin: find it from a mesh whose centre is known (Pedestal: (0, 1, 0)) and check the axes
	-- with two others (Blender +X = Roblox -X: the flag cloth hangs towards Roblox -X; KickPad 34 x 0.25 x 6)
	local function find(n: string): MeshPart
		for _, p in ipairs(parts) do
			if p.Name == n then
				return p
			end
		end
		error("mesh missing: " .. n)
	end
	local ped = find("KKB_Pedestal__stud")
	assert((ped.Size - Vector3.new(2, 2, 2)).Magnitude < 0.02, "pedestal size " .. tostring(ped.Size))
	local origin = ped.CFrame * CFrame.new(0, -1, 0)
	local flag = origin:PointToObjectSpace(find("KKB_Flag_gold__stud").Position)
	assert(math.abs(flag.X + 1.5) < 0.05 and math.abs(flag.Y - 4.5) < 0.05, "axes: flag centre " .. tostring(flag))
	local pad = find("KKB_KickPad__stud")
	assert((pad.Size - Vector3.new(34, 0.25, 6)).Magnitude < 0.05, "axes: kick pad size " .. tostring(pad.Size))
	-- second pack (lane pieces): its own origin from its own Pedestal
	local pack2 = game:GetObjects("rbxassetid://" .. ASSET2)[1]
	local second: { [MeshPart]: boolean } = {}
	local ped2: MeshPart? = nil
	for _, d in ipairs(pack2:GetDescendants()) do
		if d:IsA("MeshPart") and d.Name:match("^KKB_") then
			if d.Name == "KKB_Pedestal__stud" then
				ped2 = d
			else
				table.insert(parts, d)
				second[d] = true
			end
		end
	end
	assert(ped2 and (ped2.Size - Vector3.new(2, 2, 2)).Magnitude < 0.02, "pack 2: pedestal")
	local origin2 = (ped2 :: MeshPart).CFrame * CFrame.new(0, -1, 0)
	local floor = find("KKB_LaneFloor2000__chk4")
	assert((floor.Size - Vector3.new(120, 2, 2000)).Magnitude < 0.5, "pack 2: lane floor size " .. tostring(floor.Size))

	local models: { [string]: Model } = {}
	local count = 0
	for _, src in ipairs(parts) do
		local piece, group = src.Name:match("^KKB_(.-)__(.+)$")
		if piece then
			local m = models[piece]
			if not m then
				m = Instance.new("Model")
				m.Name = "KKB_" .. piece
				models[piece] = m
			end
			local p = src:Clone()
			for _, ch in ipairs(p:GetChildren()) do
				ch:Destroy()
			end
			p.Anchored = true
			p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
			p.CastShadow = not NO_SHADOW[piece]
			p.Material = Enum.Material.SmoothPlastic
			p.Color = Color3.new(1, 1, 1)
			pcall(function()
				p.RenderFidelity = Enum.RenderFidelity.Precise
				p.CollisionFidelity = Enum.CollisionFidelity.Box
			end)
			p.CFrame = (if second[src] then origin2 else origin):ToObjectSpace(src.CFrame)
			p:SetAttribute("Group", group)
			local neon = group:match("^neon_(%x%x%x%x%x%x)$")
			if neon then
				p.Material = Enum.Material.Neon
				p.Color = Color3.fromHex(neon)
			else
				local sa = Instance.new("SurfaceAppearance")
				sa.AlphaMode = Enum.AlphaMode.Overlay
				sa.ColorMap = if group == "chk4" then TEX.chk4 else TEX.stud
				sa.NormalMap = TEX.normal
				sa.RoughnessMap = TEX.rough
				sa.Parent = p
			end
			p.Parent = m
			count += 1
		end
	end
	pack:Destroy()
	pack2:Destroy()

	local server = ServerStorage:FindFirstChild("KKB")
	if server then
		server:Destroy()
	end
	server = Instance.new("Folder")
	server.Name = "KKB"
	server:SetAttribute("AssetId", tostring(ASSET))
	local n = 0
	for piece, m in pairs(models) do
		m.WorldPivot = CFrame.new()
		local wall = piece:match("^TrainWall%d+$")
		if wall then
			-- same pivot as the old wall template: target face along the pivot's -Z; the wall body lands on the stud row of the front fence
			m.WorldPivot = CFrame.new(0, 0, -0.15)
		elseif piece == "Shop" then
			textPart(m, "SignText", 21, 3.6, CFrame.new(0, 12.5, -11.06), "EQUIPMENT", Color3.fromHex("FFE14A"))
		elseif piece == "Dojo" then
			textPart(m, "SignText", 17, 3.6, CFrame.new(0, 10.5, -9.06), "COACH DOJO", Color3.new(1, 1, 1))
		elseif piece == "SellStall" then
			textPart(m, "SignText", 5.4, 1.4, CFrame.new(0, 8, 2.04), "SELL", Color3.new(1, 1, 1))
		end
		local home = if wall then "KK_Training" else CLIENT[piece]
		local folder: Instance = if home then ReplicatedStorage:WaitForChild(home) else server
		local old = folder:FindFirstChild(m.Name)
		if old then
			old:Destroy()
		end
		m.Parent = folder
		if ALSO_CLIENT[piece] then
			local kit = ReplicatedStorage:WaitForChild("KK_MapV2")
			local was = kit:FindFirstChild(m.Name)
			if was then
				was:Destroy()
			end
			m:Clone().Parent = kit
		end
		n += 1
	end
	server.Parent = ServerStorage
	return ("%d pieces, %d meshes"):format(n, count)
end

local report = if STYLE == "Brick" then templates() else "templates untouched"
lighting(STYLE)
print("BuildBrick:", STYLE, report)
return STYLE .. ": " .. report
