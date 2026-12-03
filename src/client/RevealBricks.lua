--!strict
-- BRICK REVEAL (batch G2, Features.RevealBricks): the footballer won by a kick is ASSEMBLED from bricks next to the landing pit.
-- Bricks burst out of the pit, circle a glowing core, lock into place from the feet up, a flash, and the footballer stands in a kungfu
-- stance. The show grows with the rarity (timing read from blender\reveal\reveal_bricks_v2.blend: Common 1.33 s from start to stance,
-- Legendary / Mythic 2.73 s with a light pillar, lightning, a darker picture, a rim of fire and a palm strike).
-- Client only: the server has already decided the footballer; this module plays the picture. Every part is built ONCE in init (pool),
-- nothing is created while it plays. A tap, click or key skips to the stance after SKIP_AFTER seconds.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local MapKit = require(KKE:WaitForChild("MapKit"))
local VfxKit = require(script.Parent.VfxKit)
local UIMotion = require(script.Parent.UIMotion)
local SFX = require(script.Parent.SFX)

local RevealBricks = {}

RevealBricks.Colors = {
	Color3.fromHex("E8ECF8"), Color3.fromHex("4BE36A"), Color3.fromHex("39B6FF"), Color3.fromHex("9B6BFF"), Color3.fromHex("FFC531"), Color3.fromHex("FF4D4D"),
}
RevealBricks.Stance = { 1.33, 1.6, 1.9, 2.2, 2.73, 2.73 } -- seconds from the start to the stance, by rarity
RevealBricks.Count = { 16, 22, 28, 34, 46, 46 } -- bricks in the air, by rarity
RevealBricks.SkipAfter = 0.6
RevealBricks.ready = false
RevealBricks.playing = false
RevealBricks.last = "" -- [DEV] read-out of the last show: rarity, seconds, skipped

local FAR = CFrame.new(0, -700, 0)
local MAX_BRICKS = 46
local BOLTS, EMBERS = 6, 14
local SKIN = Color3.fromRGB(235, 200, 160)
local WHITE = Color3.new(1, 1, 1)
local DOWN = CFrame.new(0, -1, 0)

-- brick slots of the figure in the frame of its hips (x, y), feet first. Slot 13 is the head.
local SLOTS: { { number } } = {
	{ -0.5, -1.5, 5 }, { 0.5, -1.5, 6 }, { -0.5, -0.5, 5 }, { 0.5, -0.5, 6 },
	{ -0.5, 0.5, 1 }, { 0.5, 0.5, 1 }, { -1.5, 0.5, 3 }, { 1.5, 0.5, 4 },
	{ -0.5, 1.5, 1 }, { 0.5, 1.5, 1 }, { -1.5, 1.5, 3 }, { 1.5, 1.5, 4 },
	{ 0, 2.6, 2 },
}

local folder: Folder? = nil
local bricks: { BasePart } = {}
local brickSize = Vector3.one
local core: BasePart
local pillar: BasePart
local bolts: { BasePart } = {}
local embers: { BasePart } = {}
local figure: { BasePart } = {} -- torso, head, left arm, right arm, left leg, right leg
local figureSize: { Vector3 } = {}
local dimFx: ColorCorrectionEffect? = nil

local function fxPart(name: string, parent: Instance): BasePart
	local src = ReplicatedStorage:WaitForChild("KK_ImpactFX"):WaitForChild(name) :: BasePart
	local p = src:Clone()
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	p.CastShadow = false
	p.CFrame = FAR
	p.Parent = parent
	return p
end

local function hide()
	for _, b in ipairs(bricks) do
		b.CFrame = FAR
	end
	for _, b in ipairs(bolts) do
		b.CFrame = FAR
	end
	for _, b in ipairs(embers) do
		b.CFrame = FAR
	end
	core.CFrame = FAR
	pillar.CFrame = FAR
end

-- the figure is put away too (called by the caller when the Discovery screen has closed)
function RevealBricks.clear()
	if not RevealBricks.ready then
		return
	end
	hide()
	for _, p in ipairs(figure) do
		p.CFrame = FAR
	end
	if dimFx then
		dimFx.Enabled = false
	end
	RevealBricks.playing = false
end

function RevealBricks.init()
	if RevealBricks.ready or folder then
		return
	end
	local f = Instance.new("Folder")
	f.Name = "KKE_RevealBricks"
	f.Parent = workspace
	folder = f
	for i = 1, MAX_BRICKS do
		bricks[i] = fxPart("FXBrick1", f)
	end
	brickSize = bricks[1].Size
	core = fxPart("FXBrick1", f)
	core.Material = Enum.Material.Neon
	pillar = fxPart("FXPillar", f)
	pillar.Material = Enum.Material.Neon
	for i = 1, BOLTS do
		bolts[i] = fxPart("FXCrack", f)
		bolts[i].Material = Enum.Material.Neon
	end
	for i = 1, EMBERS do
		embers[i] = fxPart("FXChip", f)
		embers[i].Material = Enum.Material.Neon
	end
	for i, name in ipairs({ "PlayerTorso", "PlayerHead", "PlayerArmLeft", "PlayerArmRight", "PlayerLegLeft", "PlayerLegRight" }) do
		local p = MapKit.clone(name, f)
		p.Anchored = true
		p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
		figureSize[i] = p.Size
		p.CFrame = FAR
		figure[i] = p
	end
	-- the darker picture of the two top rarities: an effect under the CAMERA of this device (the Lighting of the place is not touched)
	local e = Instance.new("ColorCorrectionEffect")
	e.Name = "KKERevealDim"
	e.Enabled = false
	e.Parent = workspace.CurrentCamera
	dimFx = e
	RevealBricks.ready = true
	workspace:SetAttribute("KKE_RevealPool", #f:GetChildren())
end

-- club kit of the footballer, as client/PlotView paints the figures of the pitch
local function paint(name: string, variant: number)
	local V = Econ.Variants[variant]
	local gold = variant == 1
	local id = Econ.PlayerIdOf[name]
	local info = id and Econ.PlayerById[id]
	local club = info and Econ.Clubs[info.club]
	local primary = if club then Color3.fromHex(club.colors[1]) else WHITE
	local secondary = if club then Color3.fromHex(club.colors[2]) else WHITE
	local jersey = if gold and V then V.color else primary
	local skin = if gold and V then V.color else SKIN
	local mat = if gold then Enum.Material.Metal else Enum.Material.SmoothPlastic
	local tint = if gold then skin else WHITE
	local legTint = WHITE:Lerp(secondary, 0.6)
	local colors = { jersey, tint, if gold then jersey else WHITE, if gold then jersey else WHITE, if gold then tint else legTint, if gold then tint else legTint }
	for i, p in ipairs(figure) do
		p.Color = colors[i]
		p.Material = mat
		p.Transparency = 0
		p.Size = figureSize[i]
	end
	-- brick colour by body part: 1 torso, 2 head, 3 / 4 arms, 5 / 6 legs
	return { jersey, skin, skin, skin, secondary:Lerp(WHITE, 0.25), secondary:Lerp(WHITE, 0.25) }, if club then club.name else ""
end

-- the six blocks of the figure for a pose: drop = how far the hips are lowered, k = 0 (standing straight) .. 1 (full kungfu stance)
local function poseFigure(base: CFrame, k: number, lift: number, squash: number)
	local body = base * CFrame.new(0, 2 - 0.24 * k + lift, 0) * CFrame.Angles(0, 0.35 * k, 0)
	local sy = squash
	figure[1].CFrame = body * CFrame.new(0, 1 * sy, 0)
	figure[2].CFrame = body * CFrame.new(0, 2.6 * sy, 0)
	figure[3].CFrame = body * CFrame.new(-1.5, 2 * sy, 0) * CFrame.Angles(1.45 * k, 0, 0.15 * k) * DOWN -- left arm: the punch, straight ahead
	figure[4].CFrame = body * CFrame.new(1.5, 2 * sy, 0) * CFrame.Angles(-0.7 * k, 0, -0.3 * k) * DOWN -- right arm: drawn back
	figure[5].CFrame = body * CFrame.new(-0.5, 0, 0) * CFrame.Angles(0.5 * k, 0, -0.35 * k) * DOWN -- front leg
	figure[6].CFrame = body * CFrame.new(0.5, 0, 0) * CFrame.Angles(-0.45 * k, 0, 0.35 * k) * DOWN -- back leg
end

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- PLAYS the show and yields until the footballer stands (or the show was skipped). pit = where the ball landed, spot = where the
-- footballer stands (ground point), camTo = the camera frame the Discovery screen uses. Returns the club name for the name banner.
function RevealBricks.play(recruit: any, pit: Vector3, spot: Vector3, camTo: CFrame): string
	if not RevealBricks.ready then
		return ""
	end
	RevealBricks.clear()
	RevealBricks.playing = true
	local r = math.clamp(math.floor(tonumber(recruit.rarity) or 1), 1, 6)
	local color = RevealBricks.Colors[r]
	local reduced = UIMotion.reduced
	local T = RevealBricks.Stance[r]
	local grow = (T - 1.33) / 1.4 -- 0 Common .. 1 Legendary
	local tErupt = 0.07 + 0.33 * grow
	local tLock0 = 0.33 + 0.8 * grow
	local tFlash = T - 0.4
	local tLock1 = tFlash - 0.13
	local FLY = 0.2
	local n = RevealBricks.Count[r]
	local partColor, clubName = paint(tostring(recruit.name), math.floor(tonumber(recruit.variant) or 0))
	local base = CFrame.new(spot.X, spot.Y, spot.Z) * CFrame.Angles(0, math.pi, 0)
	local hips = base * CFrame.new(0, 2, 0)
	local coreAt = spot + Vector3.new(0, 4.2, 0)
	local camera = workspace.CurrentCamera
	local camFrom = camera.CFrame
	camera.CameraType = Enum.CameraType.Scriptable
	local camTime = math.min(0.7, T * 0.45)
	-- brick states
	local seed = Random.new(os.clock() * 1000 % 100000)
	local a0, rad, hgt, spinAxis = table.create(n), table.create(n), table.create(n), table.create(n)
	for i = 1, n do
		a0[i] = seed:NextNumber(0, math.pi * 2)
		rad[i] = seed:NextNumber(1.8, 3.2) * (1 + 0.25 * grow)
		hgt[i] = seed:NextNumber(-1.6, 1.6)
		spinAxis[i] = seed:NextUnitVector()
		local b = bricks[i]
		local slot = SLOTS[i]
		b.Color = if slot then partColor[slot[3]] else color:Lerp(WHITE, 0.1)
		b.Material = Enum.Material.SmoothPlastic
		b.Transparency = 0
		b.Size = brickSize
	end
	core.Color = color
	core.Transparency = 0
	pillar.Color = color
	for _, b in ipairs(bolts) do
		b.Color = WHITE:Lerp(color, 0.35)
	end
	for _, b in ipairs(embers) do
		b.Color = color
	end
	local dark = r >= 5 and not reduced
	if dark and dimFx then
		dimFx.Brightness, dimFx.Contrast, dimFx.TintColor = 0, 0, WHITE
		dimFx.Enabled = true
	end
	VfxKit.ring(pit + Vector3.new(0, 0.3, 0), Vector3.yAxis, 0.8, 5 + r, 0.45, color, 0.3)
	local skipped, flashed, stood, palm = false, false, false, false
	-- batch U4: sounds of pack_fx, each played on the frame of its event: the burst out of the pit, a click for every brick that reaches
	-- its place (pitch rising from the feet to the head), the flash (lower and louder for a higher rarity). [DEV] counts in RevealBricks.last
	local burst, locked, clicks = false, table.create(#SLOTS, false), 0
	local function flashSound()
		SFX.play("brick_flash", { rate = 1.15 - 0.05 * r, gain = 0.6 + 0.08 * r })
	end
	local input = UserInputService.InputBegan:Connect(function(io: InputObject)
		local ty = io.UserInputType
		if ty == Enum.UserInputType.MouseButton1 or ty == Enum.UserInputType.Touch or ty == Enum.UserInputType.Keyboard or ty == Enum.UserInputType.Gamepad1 then
			skipped = true
		end
	end)
	local t = 0
	local wasSkipped = false
	local started = os.clock()
	local function orbit(i: number, now: number): CFrame
		local a = a0[i] + now * (5.5 + 2 * grow) * (if i % 2 == 0 then 1 else -0.8)
		local p = coreAt + Vector3.new(math.cos(a) * rad[i], hgt[i] + math.sin(now * 3 + i) * 0.4, math.sin(a) * rad[i])
		return CFrame.new(p) * CFrame.fromAxisAngle(spinAxis[i], now * 7 + i)
	end
	while t < T do
		local dt = RunService.RenderStepped:Wait()
		local slow = workspace:GetAttribute("KKE_Slow")
		if typeof(slow) == "number" then
			dt *= math.clamp(slow, 0.1, 1)
		end
		t += dt
		if skipped and t >= RevealBricks.SkipAfter and not wasSkipped then
			wasSkipped = true
			t = math.max(t, T) -- straight to the stance
		end
		-- camera: from the kick camera to the Discovery frame; the two top rarities start lower and closer and pull back
		local ca = smooth(t / camTime)
		local cam = camFrom:Lerp(camTo, ca)
		if r >= 5 and not reduced then
			cam = cam * CFrame.new(0, -0.6 * (1 - smooth(t / T)), -2.2 * (1 - smooth(t / T)))
			if t > tFlash and t < tFlash + 0.3 then
				cam = cam * CFrame.new((seed:NextNumber() - 0.5) * 0.5, (seed:NextNumber() - 0.5) * 0.5, 0)
			end
		end
		camera.CFrame = cam
		if t < tFlash then
			-- the core: a spinning neon cube that swells until the flash
			local cs = (0.7 + 0.5 * grow) * (0.4 + 1.1 * smooth((t - tErupt) / math.max(tFlash - tErupt, 0.1))) * (1 + 0.08 * math.sin(t * 30))
			core.Size = brickSize * cs
			core.CFrame = if t >= tErupt then CFrame.new(coreAt) * CFrame.Angles(t * 5, t * 7, t * 3) else FAR
			if not burst and t >= tErupt then
				burst = true
				SFX.play("brick_burst")
			end
			for i = 1, n do
				local b = bricks[i]
				local slot = SLOTS[i]
				local leave = if slot then tLock0 + (i - 1) / (#SLOTS - 1) * math.max(tLock1 - tLock0 - FLY, 0.01) else math.huge
				local out = tErupt + (i - 1) / n * 0.18
				if t < out then
					b.CFrame = FAR
				elseif t < out + 0.28 then -- out of the pit, up to the orbit
					local u = (t - out) / 0.28
					local to = orbit(i, t)
					local p = pit:Lerp(to.Position, 1 - (1 - u) ^ 2) + Vector3.new(0, math.sin(u * math.pi) * 2.5, 0)
					b.CFrame = CFrame.new(p) * to.Rotation
				elseif t < leave then
					b.CFrame = orbit(i, t)
				elseif slot then -- from the orbit into its place in the figure, then locked
					local u = math.clamp((t - leave) / FLY, 0, 1)
					local target = hips * CFrame.new(slot[1], slot[2], 0)
					if u < 1 then
						b.CFrame = orbit(i, leave):Lerp(target, u * u)
						b.Material = Enum.Material.SmoothPlastic
					else
						b.CFrame = target
						if not locked[i] then
							locked[i] = true
							if SFX.play("brick_lock", { rate = 0.9 + 0.5 * (i - 1) / math.max(#SLOTS - 1, 1) }) then
								clicks += 1
							end
						end
						local glow = t - leave - FLY < 0.09
						b.Material = if glow then Enum.Material.Neon else Enum.Material.SmoothPlastic
						b.Color = if glow then color else partColor[slot[3]]
					end
				end
			end
			if r >= 3 and not reduced and t >= tErupt then -- light pillar through the core
				local u = smooth((t - tErupt) / 0.35)
				local w = (1.2 + 0.5 * r) * u * (1 + 0.1 * math.sin(t * 40))
				local tall = 30 + 10 * r
				pillar.Size = Vector3.new(w, tall, w)
				pillar.CFrame = CFrame.new(spot + Vector3.new(0, tall / 2, 0))
				pillar.Transparency = 0.55 + 0.15 * math.sin(t * 25)
			end
			if r >= 5 and not reduced and t >= tErupt then -- lightning: jagged neon pieces that jump to a new place every few frames
				local tick = math.floor(t * 18)
				for i, b in ipairs(bolts) do
					local s = Random.new(tick * 31 + i * 7)
					local a = s:NextNumber(0, math.pi * 2)
					local d = s:NextNumber(3, 9)
					local len = s:NextNumber(7, 13)
					b.Size = Vector3.new(len, 0.5, 0.9)
					b.CFrame = CFrame.new(spot + Vector3.new(math.cos(a) * d, len / 2 + s:NextNumber(0, 6), math.sin(a) * d)) * CFrame.Angles(0, a, math.pi / 2 + s:NextNumber(-0.4, 0.4))
					b.Transparency = if s:NextNumber() < 0.55 then 0.1 else 1
				end
			end
			if dark and dimFx then
				local u = smooth((t - tErupt) / 0.3)
				dimFx.Brightness = -0.22 * u
				dimFx.Contrast = 0.25 * u
				dimFx.TintColor = WHITE:Lerp(Color3.fromRGB(150, 160, 215), u)
			end
		elseif not flashed then
			flashed = true
			hide()
			flashSound()
			VfxKit.flash(spot + Vector3.new(0, 3, 0), 10 + 3 * r, 0.36, color:Lerp(WHITE, 0.6))
			VfxKit.ring(spot + Vector3.new(0, 0.3, 0), Vector3.yAxis, 1, 7 + 2 * r, 0.5, color, 0.35)
			if r >= 3 then
				VfxKit.ring(spot + Vector3.new(0, 3, 0), camTo.LookVector, 0.6, 5 + r, 0.4, WHITE, 0.22)
			end
			-- the bricks that did not go into the figure are thrown outwards
			if not reduced then
				for i = #SLOTS + 1, n do
					local b = bricks[i]
					local from = orbit(i, tFlash)
					local dir = (from.Position - coreAt).Unit
					local life, age = 0.55, 0
					VfxKit.run(function(step: number)
						age += step
						local u = age / life
						b.CFrame = CFrame.new(from.Position + dir * (22 * u) + Vector3.new(0, 6 * u - 14 * u * u, 0)) * CFrame.fromAxisAngle(spinAxis[i], age * 12)
						b.Transparency = u * u
						if u >= 1 or not RevealBricks.playing then
							b.CFrame = FAR
							return true
						end
						return false
					end)
				end
			end
		end
		if t >= tFlash then -- the footballer: drops from a small hop into the stance, with a squash on landing
			local u = math.clamp((t - tFlash) / math.max(T - tFlash, 0.05), 0, 1)
			local lift = (1 - u) * (1 - u) * 1.1
			local k = smooth(u * 1.4)
			poseFigure(base, k, lift, 1)
			if dark and dimFx then
				dimFx.Brightness = -0.22 * (1 - u)
				dimFx.Contrast = 0.25 * (1 - u)
				dimFx.TintColor = Color3.fromRGB(150, 160, 215):Lerp(WHITE, u)
			end
		end
	end
	input:Disconnect()
	-- the stance: always reached, skipped or not
	if not flashed then
		hide()
		flashSound()
		VfxKit.flash(spot + Vector3.new(0, 3, 0), 10 + 3 * r, 0.3, color:Lerp(WHITE, 0.6))
	end
	poseFigure(base, 1, 0, 1)
	camera.CFrame = camTo
	if dimFx then
		dimFx.Enabled = false
	end
	if not stood then
		stood = true
		VfxKit.puffRing(spot + Vector3.new(0, 0.4, 0), Vector3.yAxis, 1.2, if reduced then 5 else 8 + r, 1.1 + 0.15 * r, 0.7, Color3.fromHex("FFF8EA"))
		VfxKit.ring(spot + Vector3.new(0, 0.35, 0), Vector3.yAxis, 1, 4 + 1.5 * r, 0.5, color, 0.24)
		VfxKit.stars(spot + Vector3.new(0, 3, 0), 3 + r * 2, 12 + 2 * r, 0.7 + 0.08 * r, 0.9, color:Lerp(WHITE, 0.3))
	end
	-- landing squash of the figure (0.18 s) while the Discovery screen comes up
	if not reduced then
		local age = 0
		VfxKit.run(function(step: number)
			age += step
			local u = math.min(age / 0.18, 1)
			local s = 1 - 0.14 * math.sin(u * math.pi)
			if RevealBricks.playing then
				poseFigure(base, 1, 0, s)
			end
			return u >= 1 or not RevealBricks.playing
		end)
	end
	if r >= 5 and not reduced and not palm then -- palm strike: a shock ring that runs ahead of the fist; and a rim of fire around the feet
		palm = true
		local ahead = base.LookVector
		local fist = spot + Vector3.new(0, 3.8, 0) + ahead * 1.6
		local age = 0
		VfxKit.ring(function()
			return fist + ahead * (age * 26)
		end, ahead, 0.5, 3.6, 0.45, color:Lerp(WHITE, 0.5), 0.3)
		VfxKit.run(function(step: number)
			age += step
			local alive = age < 1.3 and RevealBricks.playing
			for i, b in ipairs(embers) do
				local a = i / EMBERS * math.pi * 2 + age * 2.2
				local up = (age * 3.2 + i * 0.37) % 1
				b.Size = Vector3.one * (0.55 * (1 - up) + 0.12)
				b.CFrame = if alive then CFrame.new(spot + Vector3.new(math.cos(a) * 2.6, 0.3 + up * 4.2, math.sin(a) * 2.6)) * CFrame.Angles(age * 5, i, age * 3) else FAR
				b.Transparency = up * 0.8
			end
			return not alive
		end)
	end
	RevealBricks.last = ("rarity %d, %d bricks, %.2f s%s, %d lock clicks"):format(r, n, os.clock() - started, if wasSkipped then ", skipped" else "", clicks)
	workspace:SetAttribute("KKE_RevealLast", RevealBricks.last)
	return clubName
end

-- [DEV] /kk reveal <rarity>: the show alone, in front of the camera of this device, with a made-up footballer of that rarity
function RevealBricks.demo(rarity: number)
	if not RevealBricks.ready or RevealBricks.playing then
		return
	end
	local char = Players.LocalPlayer.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	local camera = workspace.CurrentCamera
	local prevType = camera.CameraType
	local ground = root.Position.Y - 3
	local pit = Vector3.new(root.Position.X, ground, root.Position.Z + 14)
	local spot = Vector3.new(pit.X, ground + 0.25, pit.Z + 6)
	local name = Econ.Clubs[1].players[math.clamp(rarity, 1, 6)]
	RevealBricks.play({ rarity = rarity, name = name, variant = 0 }, pit, spot, CFrame.lookAt(spot + Vector3.new(4, 4.5, 10), spot + Vector3.new(0, 3, 0)))
	task.wait(1.6)
	RevealBricks.clear()
	camera.CameraType = if prevType == Enum.CameraType.Scriptable then Enum.CameraType.Custom else prevType
end

return RevealBricks
