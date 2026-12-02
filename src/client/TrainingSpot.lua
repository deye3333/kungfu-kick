-- TRAINING SPOTS in the mini pitches (batch AA1), built on every client from replicated state only:
--   * workspace.KKEPlots.Plot<n> attributes Index / Owner (set by server/Plots)  -> which pitch belongs to whom
--   * Player attributes GymTier, Training, TrainT0 (set by server/Training)       -> wall + ball look, who is training, the rep clock
-- For every owned pitch: the tier's practice wall (Blender-made mesh from ReplicatedStorage.KK_Training), a dashed ring around the stance,
-- the yellow upgrade disc behind the player's back, the sell kiosk and its red ring (batch AC3) and floating labels. While a player trains, every client plays the wall-ball
-- drill on that player's character (client/TrainData: joints + ball path, 1 rep per second) from TrainT0, so nothing is sent per frame:
-- rep k lands on the server at TrainT0 + k seconds, and the drill is offset so that the foot meets the ball (a Hit frame) at that moment.
-- The server decides everything (ownership, distance, clock, XP); this module only draws.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE.Econ)
local MapKit = require(KKE.MapKit)
local TrainingTiers = require(KKE.TrainingTiers)
local TeamConfig = require(KKE.TeamConfig)
local Features = require(KKE.Features)
local Data = require(script.Parent.TrainData)
local UIStyle = require(script.Parent.UIStyle)
local NeonRings = require(script.Parent.NeonRings)
local SFX = require(script.Parent.SFX)
local TrainFeel = require(script.Parent.TrainFeel)

local TrainingSpot = {}

local player = Players.LocalPlayer
local S = TrainingTiers.Spot
local TRAIN_COLOR = Color3.fromHex("39B6FF")
local SELL_COLOR = Color3.fromHex("E5383B") -- red dashed ring of the sell spot
-- neon markers (client/NeonRings) of the local player's own pitch: training cyan, upgrade yellow, sell green. Other pitches show none.
local NEON_TRAIN, NEON_UPGRADE, NEON_SELL = Color3.fromHex("39D8FF"), Color3.fromHex("FFC531"), Color3.fromHex("4BE36A")
local neon: { [number]: { any } } = {}
local DISC_COLOR = Color3.fromHex("FFC531") -- yellow upgrade disc
local FPS, LOOP = Data.fps, Data.loop -- 30 fps, 120 frames
local LOOP_SECONDS = LOOP / FPS
local REP_SECONDS = Data.repFrames / FPS
local LEAD = Econ.Train.RepSeconds - Data.hitFrames[1] / FPS -- seconds from TrainT0 to animation time 0 (so Hit frame k lands on rep k)
local BLEND_IN, BLEND_OUT = 0.25, 0.2
local HEAR_DISTANCE = 70 -- other players' drills make sound only when the local character is this close

type Drill = { player: Player, map: { [string]: any }, t0: number, started: number, ball: MeshPart?, ballSize: Vector3, frame: number, hits: number, pending: number, squashUntil: number, stopAt: number?, last: { [string]: CFrame } }
type Spot = { index: number, cf: CFrame, owner: Player?, tier: number, folder: Folder, look: Instance?, label: TextLabel?, padLabel: TextLabel?, drill: Drill?, conns: { RBXScriptConnection } }

local root: Folder
local spots: { [number]: Spot } = {}
local fading: { Drill } = {}
-- called on a Hit frame of the LOCAL player's drill while the server still has them training (floating "+XP")
TrainingSpot.onHit = nil :: (() -> ())?

-- pre-built CFrame tracks: joint rotations, the Root joint also carries the hip offset
local tracks: { [string]: { CFrame } } = {}
for joint, q in pairs(Data.rot) do
	local list = table.create(Data.count)
	for i = 0, Data.count - 1 do
		local px, py, pz = 0, 0, 0
		if joint == "Root" then
			px, py, pz = Data.root[i * 3 + 1], Data.root[i * 3 + 2], Data.root[i * 3 + 3]
		end
		list[i + 1] = CFrame.new(px, py, pz, q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3], q[i * 4 + 4])
	end
	tracks[joint] = list
end
local isHit, isWall, isGround = {}, {}, {}
for _, f in ipairs(Data.hitFrames) do
	isHit[f] = true
end
for _, f in ipairs(Data.wallFrames) do
	isWall[f] = true
end
for _, f in ipairs(Data.groundFrames) do
	isGround[f] = true
end

local function attr(p: Player, name: string): number
	local v = p:GetAttribute(name)
	return if typeof(v) == "number" then v else 0
end

local function flat(part: BasePart)
	part.Anchored = true
	part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = false, false, false, false
end

-- dashed flat ring on the ground (ground marker made of thin flat segments)
local function dashedRing(centre: Vector3, radius: number, color: Color3, name: string, parent: Instance)
	local model = Instance.new("Model")
	model.Name = name
	local count = math.max(12, math.floor(radius * 4))
	for i = 1, count do
		local a = (i / count) * math.pi * 2
		local seg = Instance.new("Part")
		flat(seg)
		seg.Material = Enum.Material.Neon
		seg.Color = color
		seg.Size = Vector3.new(radius * 2 * math.pi / count * 0.55, 0.06, 0.4)
		seg.CFrame = CFrame.new(centre.X + math.cos(a) * radius, centre.Y + 0.05, centre.Z + math.sin(a) * radius) * CFrame.Angles(0, -a + math.pi / 2, 0)
		seg.Parent = model
	end
	model.Parent = parent
end

local function billboard(pos: Vector3, width: number, height: number, color: Color3, parent: Instance): TextLabel
	local anchor = Instance.new("Part")
	flat(anchor)
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = pos
	anchor.Parent = parent
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(width, height)
	bb.AlwaysOnTop = true
	bb.MaxDistance = 90
	bb.Parent = anchor
	local label = UIStyle.text(bb, "", 18, color)
	label.Size = UDim2.fromScale(1, 1)
	return label
end

local function templates(): Instance?
	return ReplicatedStorage:FindFirstChild("KK_Training")
end

local function wallCFrame(spot: Spot): CFrame
	-- the wall template's target face looks along its own -Z; turned to face the player
	return spot.cf * CFrame.new(0, 0, -(S.WallAhead + S.WallThick / 2)) * CFrame.Angles(0, math.pi, 0)
end

-- ART STYLE v2 "Brick" (batch B1b): Brick templates built by tools\BuildBrick.lua, used while Features.MapStyle == "Brick" (nil = use Cartoon)
local function brickWall(name: string): Instance?
	local folder = templates()
	return if Features.MapStyle == "Brick" and folder then folder:FindFirstChild("KKB_" .. name) else nil
end

local function brickKit(name: string): Instance?
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	return if Features.MapStyle == "Brick" and kit then kit:FindFirstChild("KKB_" .. name) else nil
end

-- rest pivot of the wall MODEL. Cartoon: wallCFrame. Brick: the wall stands on the ground (there is no paving) and on whole studs across,
-- at most half a stud from the spot; the collider and the ball contact plane stay where they are (batch B2: the bullseye face lies on it).
local function lookCFrame(spot: Spot): CFrame
	local cf = wallCFrame(spot)
	if brickWall("TrainWall1") then
		return cf.Rotation + (Vector3.new(math.round(cf.X), MapKit.GroundY, cf.Z) - cf.LookVector * 0.05)
	end
	return cf
end

local padPromptOn = false -- batch AD2: the local player stands on the own disc (set by client/Stations)

local function refreshLabels(spot: Spot)
	local owner = spot.owner
	if not owner then
		return
	end
	local tier = math.clamp(math.floor(attr(owner, "GymTier")), 1, Econ.Train.TierMax)
	local info = TrainingTiers.of(tier)
	if spot.label then
		local _ = info
		spot.label.Text = ("+%s XP"):format(UIStyle.num(Econ.trainRepXp(tier))) -- batch AD1: only the XP of the current tier
	end
	if spot.padLabel then
		if tier >= Econ.Train.TierMax then
			spot.padLabel.Text = if padPromptOn and owner == player then "MAX\n \n " else "MAX"
		else
			local price = math.ceil(Econ.trainTierPrice(tier) * Econ.S(attr(owner, "Belt") + 1))
			-- batch AD1: next tier, its XP, and the price (green when the owner can pay, red when not)
			local stats = owner:FindFirstChild("leaderstats")
			local cash = stats and stats:FindFirstChild("Cash")
			local can = cash ~= nil and cash:IsA("NumberValue") and cash.Value >= price
			if padPromptOn and owner == player then -- batch AD2: standing on the disc, the price line is the [F] button of client/WorldPrompt
				spot.padLabel.Text = ("TIER %d\n+%s XP\n "):format(tier + 1, UIStyle.num(Econ.trainRepXp(tier + 1)))
			else
				spot.padLabel.Text = ("TIER %d\n+%s XP\n<font color=\"%s\">%s</font>"):format(tier + 1, UIStyle.num(Econ.trainRepXp(tier + 1)), if can then "#5CFF7A" else "#FF4B4B", UIStyle.money(price))
			end
		end
	end
end

-- wall (and the ball of a running drill) for the owner's current tier
local function buildLook(spot: Spot)
	local owner = spot.owner
	if not owner then
		return
	end
	local tier = math.clamp(math.floor(attr(owner, "GymTier")), 1, Econ.Train.TierMax)
	refreshLabels(spot)
	if tier == spot.tier and spot.look then
		return
	end
	spot.tier = tier
	if spot.look then
		spot.look:Destroy()
		spot.look = nil
	end
	local info = TrainingTiers.of(tier)
	local folder = templates()
	local tpl = brickWall(info.wall) or (folder and folder:FindFirstChild("KK2_" .. info.wall))
	if tpl and tpl:IsA("Model") then
		local m = tpl:Clone()
		m.Name = "TrainingWall"
		m:PivotTo(lookCFrame(spot))
		local block = Instance.new("Part") -- invisible collision so nobody walks through the wall
		block.Name = "Collide"
		block.Anchored = true
		block.Transparency = 1
		block.CanQuery, block.CanTouch, block.CastShadow = false, false, false
		block.Size = Vector3.new(6.9, 6.8, S.WallThick + 0.5)
		block.CFrame = wallCFrame(spot) * CFrame.new(0, 3.4, 0)
		block.Parent = m
		m.Parent = spot.folder
		spot.look = m
	end
	local drill = spot.drill
	if drill then -- the ball changes with the tier, even in the middle of a drill
		if drill.ball then
			drill.ball:Destroy()
		end
		drill.ball = nil
	end
end

local function clearSpot(spot: Spot)
	for _, c in ipairs(spot.conns) do
		c:Disconnect()
	end
	table.clear(spot.conns)
	if spot.drill then
		if spot.drill.ball then
			spot.drill.ball:Destroy()
		end
		spot.drill = nil
	end
	for _, marker in ipairs(neon[spot.index] or {}) do
		marker:destroy()
	end
	neon[spot.index] = {}
	spot.folder:ClearAllChildren()
	spot.owner, spot.tier, spot.look, spot.label, spot.padLabel = nil, 0, nil, nil, nil
end

local function jointsOf(character: Model): { [string]: any }
	local map = {}
	for _, m in ipairs(character:GetDescendants()) do
		if (m:IsA("Motor6D") or m:IsA("AnimationConstraint")) and tracks[m.Name] then
			map[m.Name] = m
		end
	end
	return map
end

local function stopDrill(spot: Spot)
	local drill = spot.drill
	if not drill then
		return
	end
	spot.drill = nil
	TrainFeel.settle(spot.look, lookCFrame(spot)) -- batch AE1: the wall is back on its rest pivot at once
	if drill.ball then
		drill.ball:Destroy()
		drill.ball = nil
	end
	drill.stopAt = os.clock()
	table.insert(fading, drill) -- the pose eases back to the character's own animation
end

local function startDrill(spot: Spot)
	local owner = spot.owner
	local character = owner and owner.Character
	if not owner or not character or spot.drill then
		return
	end
	local t0 = owner:GetAttribute("TrainT0")
	spot.drill = {
		player = owner,
		map = jointsOf(character),
		t0 = if typeof(t0) == "number" then t0 else workspace:GetServerTimeNow(),
		started = os.clock(),
		ball = nil,
		ballSize = Vector3.one * 1.5,
		frame = -1,
		hits = 0,
		pending = 0,
		squashUntil = 0,
		stopAt = nil,
		last = {},
	}
end

local function sync(spot: Spot)
	local owner = spot.owner
	if owner and owner:GetAttribute("Training") == true then
		startDrill(spot)
	else
		stopDrill(spot)
	end
end

local function setOwner(spot: Spot, owner: Player?)
	if spot.owner == owner then
		return
	end
	clearSpot(spot)
	if not owner then
		return
	end
	spot.owner = owner
	local ground = spot.cf.Position
	local ringY = MapKit.GroundY + NeonRings.up(S.Up, 0) -- batch B2: Brick has no paving, the rings lie on the bare ground
	neon[spot.index] = neon[spot.index] or {}
	if owner == player then -- the neon ring IS the trigger area (radius S.Radius)
		table.insert(neon[spot.index], NeonRings.circle(Vector3.new(ground.X, ringY, ground.Z), S.Radius, NEON_TRAIN))
	end
	spot.label = billboard((wallCFrame(spot) * CFrame.new(0, 8.6, 0)).Position, 320, 48, TRAIN_COLOR, spot.folder)
	if owner == player then -- the upgrade pad is only useful to the owner
		local pad = (spot.cf * CFrame.new(0, 0, S.PadBack)).Position
		-- yellow round disc on the ground (the Blender-made pad disc, widened); stepping on it buys the next tier (client/Stations)
		local brickPad = brickKit("UpgradePad")
		local ringUp = 0
		if brickPad and brickPad:IsA("Model") then -- Brick: a round brick pad on whole studs; the neon ring lies on top of it
			local disc = brickPad:Clone()
			disc.Name = "UpgradeDisc"
			disc:PivotTo(CFrame.new(math.round(pad.X), MapKit.GroundY, math.round(pad.Z)))
			disc.Parent = spot.folder
			ringUp = 0.4 -- the brick pad is 0.4 thick
		else
			local disc = MapKit.place("PlayerPad", CFrame.new(pad) * CFrame.new(0, 0.08, 0), spot.folder, DISC_COLOR)
			disc.Name = "UpgradeDisc"
			flat(disc)
			local k = S.PadRadius * 2 / math.max(disc.Size.X, disc.Size.Z)
			disc.Size = Vector3.new(disc.Size.X * k, disc.Size.Y, disc.Size.Z * k)
		end
		table.insert(neon[spot.index], NeonRings.circle(Vector3.new(pad.X, ringY + ringUp, pad.Z), S.PadRadius, NEON_UPGRADE))
		spot.padLabel = billboard(pad + Vector3.new(0, 4.6, 0), 300, 96, Color3.new(1, 1, 1), spot.folder)
		spot.padLabel.RichText = true
	end
	-- SELL SPOT: the kiosk shows on every owned pitch; the red ring and its label only on the local player's own pitch
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local kioskTpl = kit and kit:FindFirstChild("KK2_SellKiosk")
	local kioskAt = TrainingTiers.kioskCFrame(spot.index)
	local stallTpl = brickKit("SellStall")
	if stallTpl and stallTpl:IsA("Model") and kioskAt then
		-- Brick: the stall stands on whole studs, built into the fence row (batch B2: 2 studs further back, clear of the sell ring), counter towards
		-- the ring; an invisible block stops walking through it
		local at = CFrame.new(math.round(kioskAt.X), MapKit.GroundY, math.round(kioskAt.Z) - 1) * CFrame.Angles(0, math.pi, 0)
		local stall = stallTpl:Clone()
		stall.Name = "SellKiosk"
		stall:PivotTo(at)
		local block = Instance.new("Part")
		block.Name = "Collide"
		block.Anchored = true
		block.Transparency = 1
		block.CanQuery, block.CanTouch, block.CastShadow = false, false, false
		block.Size = Vector3.new(6, 5, 4)
		block.CFrame = at * CFrame.new(0, 2.5, 0)
		block.Parent = stall
		stall.Parent = spot.folder
	elseif kioskTpl and kioskTpl:IsA("Model") and kioskAt then
		local kiosk = kioskTpl:Clone()
		kiosk.Name = "SellKiosk"
		kiosk:ScaleTo(TrainingTiers.Sell.KioskScale)
		kiosk:PivotTo(kioskAt)
		kiosk.Parent = spot.folder
	end
	local sellAt = TrainingTiers.sellPosition(spot.index)
	if owner == player and sellAt then
		table.insert(neon[spot.index], NeonRings.circle(Vector3.new(sellAt.X, ringY, sellAt.Z), TrainingTiers.Sell.Radius, NEON_SELL))
		local sellLabel = billboard(sellAt + Vector3.new(0, 5.6, 0), 200, 30, NEON_SELL, spot.folder)
		sellLabel.Text = "SELL"
	end
	buildLook(spot)
	table.insert(spot.conns, owner:GetAttributeChangedSignal("GymTier"):Connect(function()
		buildLook(spot)
	end))
	table.insert(spot.conns, owner:GetAttributeChangedSignal("Belt"):Connect(function()
		refreshLabels(spot)
	end))
	if owner == player then -- the price colour follows the owner's Cash (checked twice a second, only on the own pitch)
		local alive = true
		table.insert(spot.conns, owner:GetAttributeChangedSignal("GymTier"):Connect(function()
			refreshLabels(spot)
		end))
		task.spawn(function()
			while alive and spot.owner == owner do
				refreshLabels(spot)
				task.wait(0.5)
			end
		end)
		table.insert(spot.conns, owner.AncestryChanged:Connect(function()
			alive = owner.Parent ~= nil
		end))
	end
	table.insert(spot.conns, owner:GetAttributeChangedSignal("Training"):Connect(function()
		sync(spot)
	end))
	-- x2 tap bonus: a purple Highlight covers the trainer while x2 reps are left (every client sees it)
	local function bonusLook()
		local char = owner.Character
		local old = char and char:FindFirstChild("TrainBonusGlow")
		if attr(owner, "TrainBonus") > 0 and char then
			if not old then
				local glow = Instance.new("Highlight")
				glow.Name = "TrainBonusGlow"
				glow.FillColor = Color3.fromHex("B45CFF")
				glow.FillTransparency = 0.55
				glow.OutlineColor = Color3.fromHex("E0B8FF")
				glow.DepthMode = Enum.HighlightDepthMode.Occluded
				glow.Parent = char
			end
		elseif old then
			old:Destroy()
		end
	end
	table.insert(spot.conns, owner:GetAttributeChangedSignal("TrainBonus"):Connect(bonusLook))
	table.insert(spot.conns, owner:GetAttributeChangedSignal("TrainT0"):Connect(function()
		local drill = spot.drill
		local t0 = owner:GetAttribute("TrainT0")
		if drill and typeof(t0) == "number" then
			drill.t0 = t0
		end
	end))
	table.insert(spot.conns, owner.CharacterAdded:Connect(function()
		stopDrill(spot)
		task.defer(sync, spot)
	end))
	sync(spot)
end

local function audible(spot: Spot, drill: Drill): number
	if drill.player == player then
		return 1
	end
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not hrp or not hrp:IsA("BasePart") then
		return 0
	end
	local d = (hrp.Position - spot.cf.Position).Magnitude
	return if d < HEAR_DISTANCE then 0.5 * (1 - d / HEAR_DISTANCE) else 0
end

local function ballOf(spot: Spot, drill: Drill): MeshPart?
	if drill.ball then
		return drill.ball
	end
	local folder = templates()
	local tpl = folder and folder:FindFirstChild("KK2_" .. TrainingTiers.of(math.max(spot.tier, 1)).ballMesh)
	if not tpl or not tpl:IsA("MeshPart") then
		return nil
	end
	local b = tpl:Clone()
	flat(b)
	b.CastShadow = true
	b.Name = "TrainingBall"
	b.Parent = spot.folder
	drill.ball = b
	drill.ballSize = tpl.Size
	return b
end

-- batch AD1: the ball flies from the foot to the wall at CONSTANT speed (the exported path eased in front of the wall): on a copy of the path,
-- every sample between a hit frame and its wall frame is put on the straight line between the two, evenly spaced.
do
	local fixed = table.clone(Data.ball)
	for k, h in ipairs(Data.hitFrames) do
		local w = Data.wallFrames[k]
		if w and w > h then
			for f = h, w do
				local u = (f - h) / (w - h)
				for axis = 1, 3 do
					local p0, p1 = Data.ball[h * 3 + axis], Data.ball[w * 3 + axis]
					fixed[f * 3 + axis] = p0 + (p1 - p0) * u
				end
			end
		end
	end
	Data.ballEven = fixed
end

local function sample(list: { number }, i: number, a: number, k: number): number
	local v0 = list[i * 3 + k]
	return v0 + (list[(i + 1) * 3 + k] - v0) * a
end

local function stepDrill(spot: Spot, drill: Drill, now: number)
	local animT = now - drill.t0 - LEAD -- negative before the first rep: the player stands ready while the ball comes off the wall
	local loopT = animT % LOOP_SECONDS
	local f = loopT * FPS
	local i = math.min(math.floor(f), LOOP - 1)
	local a = f - i
	-- joints
	local w = math.clamp((os.clock() - drill.started) / BLEND_IN, 0, 1)
	local pi, pa = i, a
	if animT < 0 then
		pi, pa = 0, 0 -- ready pose
	end
	for name, m in pairs(drill.map) do
		local track = tracks[name]
		local cf = track[pi + 1]:Lerp(track[pi + 2], pa)
		if w < 1 then
			cf = CFrame.new():Lerp(cf, w)
		end
		drill.last[name] = cf
		m.Transform = cf
	end
	-- ball: follows the loop; before the first rep it only shows once it leaves the wall on its way to the first kick
	local firstWall = (Data.wallFrames[#Data.wallFrames] - LOOP) / FPS
	local ball = ballOf(spot, drill)
	if ball then
		if animT < firstWall then
			ball.Transparency = 1
		else
			ball.Transparency = 0
			local pos = Vector3.new(sample(Data.ballEven, i, a, 1), sample(Data.ballEven, i, a, 2), sample(Data.ballEven, i, a, 3))
			local sq = Data.ballSquash[i + 1] + (Data.ballSquash[i + 2] - Data.ballSquash[i + 1]) * a
			local hard = os.clock() < drill.squashUntil -- batch AE1: 2 to 3 frames flat against the wall (0.7 along, 1.15 across)
			if hard then
				sq = math.min(sq, 0.7)
			end
			if sq < 0.995 then -- flattened against the wall
				local wide = if hard then 1.15 else 1 + (1 - sq) * 0.5
				ball.Size = Vector3.new(drill.ballSize.X * wide, drill.ballSize.Y * wide, drill.ballSize.Z * sq)
				ball.CFrame = spot.cf * CFrame.new(pos)
			else
				local spin = Data.ballSpin[i + 1] + (Data.ballSpin[i + 2] - Data.ballSpin[i + 1]) * a
				ball.Size = drill.ballSize
				ball.CFrame = spot.cf * CFrame.new(pos) * CFrame.Angles(-spin, 0, 0)
			end
		end
	end
	-- frame events (each frame index fires once)
	if i ~= drill.frame then
		local from = drill.frame
		drill.frame = i
		local steps = if from < 0 then 1 else math.min((i - from) % LOOP, 4)
		for s = steps - 1, 0, -1 do
			local fr = (i - s) % LOOP
			local vol = audible(spot, drill)
			if isHit[fr] and animT >= 0 then
				drill.hits += 1
				if drill.player:GetAttribute("Training") == true then
					drill.pending = math.min(drill.pending + 1, 2)
				end
				if vol > 0 then
					SFX.play("kick_ok", { gain = 0.45 * vol, rate = 1.05 + 0.08 * ((drill.hits % 4) - 1.5) })
				end
				if drill.player == player and TrainingSpot.onHit and player:GetAttribute("Training") == true then
					TrainingSpot.onHit()
				end
			elseif isWall[fr] and animT >= firstWall then
				if vol > 0 then
					SFX.play("ball_land", { gain = 0.5 * vol, rate = 1.25 })
				end
				local wf = math.min(fr, LOOP - 1)
				local at = spot.cf * Vector3.new(Data.ball[wf * 3 + 1], Data.ball[wf * 3 + 2], -(S.WallAhead - 0.1))
				-- batch AE1: the wall gives, a ring opens on its face, chunks pop out; the local player's "+XP" and growth burst land on the same beat
				local bonus = attr(drill.player, "TrainBonus") > 0
				local normal = -spot.cf.LookVector
				drill.squashUntil = os.clock() + 0.085
				if vol > 0 then
					TrainFeel.wallHit(spot.look, lookCFrame(spot), at, normal, TrainingTiers.of(math.max(spot.tier, 1)).color, bonus)
				end
				if drill.pending > 0 then
					drill.pending -= 1
					if drill.player == player then
						local xp = Econ.trainRepXp(math.max(spot.tier, 1)) * (if bonus then 2 else 1)
						TrainFeel.xpPop(at + Vector3.new(0, 2.6, 0) - normal * 0.3, ("+%s XP"):format(UIStyle.num(xp)), bonus)
						TrainFeel.growth(spot.cf.Position, bonus)
					end
				end
			elseif isGround[fr] and animT >= firstWall and vol > 0 then
				SFX.play("step", { gain = 0.3 * vol, rate = 1.3 })
			end
		end
	end
end

-- OWNER BOARD and CAPACITY SIGN of every pitch (batch AC7), built once per pitch from replicated state:
--   board: head shot, display name and the team's Cash per second of the owner (Player attribute CashPerSec, written by the server);
--          "FREE PITCH" while nobody owns the pitch. Refreshed when the owner or the income changes, at most once a second.
--   sign:  Blender mesh KK2_PitchSign on the front fence: "n/11" players on the pitch (pads carrying a Card attribute), an orange MAX band at 11.
local headshots: { [number]: string } = {}
local function headshot(userId: number, image: ImageLabel)
	local cached = headshots[userId]
	if cached then
		image.Image = cached
		return
	end
	task.spawn(function()
		local ok, url = pcall(function()
			return Players:GetUserThumbnailAsync(userId, Enum.ThumbnailType.HeadShot, Enum.ThumbnailSize.Size150x150)
		end)
		if ok and typeof(url) == "string" then
			headshots[userId] = url
			if image.Parent then
				image.Image = url
			end
		end
	end)
end

local function buildFixed(index: number, plot: Model)
	local at = TrainingTiers.boardPosition(index)
	if not at then
		return
	end
	local holder = Instance.new("Folder")
	holder.Name = "Pitch" .. index
	holder.Parent = root
	local anchor = Instance.new("Part")
	flat(anchor)
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = at
	anchor.Parent = holder
	local bb = Instance.new("BillboardGui")
	bb.Name = "OwnerBoard"
	bb.Size = UDim2.fromScale(17, 5.4) -- studs
	bb.MaxDistance = 300
	bb.LightInfluence = 0
	bb.Enabled = plot:FindFirstChild("KKB_Pitch") == nil -- batch B2: the Brick pitch shows owner and income on its own gate board (server/Plots); no floating board
	bb.Parent = anchor
	if UIStyle.Theme == "Cartoon" then -- batch AC13: cream plate with an ink outline behind the owner board
		local plate = Instance.new("Frame")
		plate.Name = "Plate"
		plate.BackgroundColor3 = UIStyle.C.panel
		plate.BorderSizePixel = 0
		plate.Size = UDim2.fromScale(1, 1)
		plate.ZIndex = 0
		plate.Parent = bb
		local pr = Instance.new("UICorner")
		pr.CornerRadius = UDim.new(0.28, 0)
		pr.Parent = plate
		local ps = UIStyle.stroke(plate, 4)
		ps.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	end
	local face = Instance.new("ImageLabel")
	face.BackgroundColor3 = UIStyle.C.panel2
	face.BorderSizePixel = 0
	face.SizeConstraint = Enum.SizeConstraint.RelativeYY
	face.Size = UDim2.fromScale(0.92, 0.92)
	face.Position = UDim2.fromScale(0.02, 0.04)
	face.Parent = bb
	local round = Instance.new("UICorner")
	round.CornerRadius = UDim.new(1, 0)
	round.Parent = face
	local name = UIStyle.text(bb, "FREE PITCH", 40, Color3.new(1, 1, 1))
	name.Position = UDim2.fromScale(0.32, 0.04)
	name.Size = UDim2.fromScale(0.67, 0.48)
	name.TextScaled = true
	name.TextXAlignment = Enum.TextXAlignment.Left
	local income = UIStyle.text(bb, "", 40, Color3.fromHex("4BE36A"))
	income.Position = UDim2.fromScale(0.32, 0.52)
	income.Size = UDim2.fromScale(0.67, 0.44)
	income.TextScaled = true
	income.TextXAlignment = Enum.TextXAlignment.Left
	local ownerConn: RBXScriptConnection? = nil
	local lastDraw, pending = 0, false
	local function draw()
		lastDraw, pending = os.clock(), false
		local id = plot:GetAttribute("Owner")
		local owner = if typeof(id) == "number" then Players:GetPlayerByUserId(id) else nil
		if owner then
			face.Visible = true
			headshot(owner.UserId, face)
			name.Text = owner.DisplayName
			name.Position = UDim2.fromScale(0.32, 0.04)
			income.Text = UIStyle.money(attr(owner, "CashPerSec")) .. "/s"
		else
			face.Visible = false
			name.Text = "FREE PITCH"
			name.Position = UDim2.fromScale(0.16, 0.26)
			income.Text = ""
		end
	end
	local function later() -- at most one redraw a second
		if pending then
			return
		end
		pending = true
		task.delay(math.max(1 - (os.clock() - lastDraw), 0), draw)
	end
	local function ownerChanged()
		if ownerConn then
			ownerConn:Disconnect()
			ownerConn = nil
		end
		local id = plot:GetAttribute("Owner")
		local owner = if typeof(id) == "number" then Players:GetPlayerByUserId(id) else nil
		if owner then
			ownerConn = owner:GetAttributeChangedSignal("CashPerSec"):Connect(later)
		end
		draw()
	end
	plot:GetAttributeChangedSignal("Owner"):Connect(ownerChanged)
	Players.PlayerAdded:Connect(function()
		task.defer(ownerChanged)
	end)
	ownerChanged()
	-- capacity sign
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local tpl = kit and kit:FindFirstChild("KK2_PitchSign")
	local signAt = TrainingTiers.signCFrame(index)
	if tpl and tpl:IsA("Model") and signAt then
		local sign: Model
		local brickPitch = plot:FindFirstChild("KKB_Pitch")
		if brickPitch and brickPitch:IsA("Model") then
			-- Brick: the text lies on the dark board over the gate of the Brick pitch (an invisible carrier Part just in front of it)
			sign = Instance.new("Model")
			local board = Instance.new("Part")
			board.Name = "Board"
			flat(board)
			board.Transparency = 1
			board.Size = Vector3.new(5.4, 2.4, 0.1)
			board.CFrame = brickPitch:GetPivot() * CFrame.new(0, 10.5, -19.96)
			board:SetAttribute("Group", "sign")
			board.Parent = sign
		else
			sign = tpl:Clone()
			sign:PivotTo(signAt)
		end
		sign.Name = "PitchSign"
		sign.Parent = holder
		local labels: { TextLabel } = {}
		local bands: { TextLabel } = {}
		for _, p in ipairs(sign:GetChildren()) do
			if p:IsA("BasePart") and p:GetAttribute("Group") == "sign" then
				for _, faceId in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do
					local gui = Instance.new("SurfaceGui")
					gui.Face = faceId
					gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
					gui.PixelsPerStud = 60
					gui.LightInfluence = 0
					gui.Parent = p
					local label = UIStyle.text(gui, "0/11", 60, Color3.new(1, 1, 1))
					label.Size = UDim2.fromScale(0.94, 0.9)
					label.Position = UDim2.fromScale(0.03, 0.05)
					label.TextScaled = true
					table.insert(labels, label)
					local band = UIStyle.text(gui, "MAX", 40, Color3.new(1, 1, 1))
					band.BackgroundTransparency = 0
					band.BackgroundColor3 = Color3.fromHex("FF8A2A")
					band.Size = UDim2.fromScale(1, 0.34)
					band.Position = UDim2.fromScale(0, 0.66)
					band.TextScaled = true
					band.Visible = false
					table.insert(bands, band)
				end
			end
		end
		local function count()
			local n = 0
			for _, pad in ipairs(plot:GetChildren()) do
				if pad:GetAttribute("Slot") ~= nil and pad:GetAttribute("Card") ~= nil then
					n += 1
				end
			end
			for _, label in ipairs(labels) do
				label.Text = ("%d/%d"):format(n, #TeamConfig.Pads)
				label.Size = if n >= #TeamConfig.Pads then UDim2.fromScale(0.94, 0.62) else UDim2.fromScale(0.94, 0.9)
			end
			for _, band in ipairs(bands) do
				band.Visible = n >= #TeamConfig.Pads
			end
		end
		local function hook(pad: Instance)
			if pad:GetAttribute("Slot") ~= nil then
				pad:GetAttributeChangedSignal("Card"):Connect(count)
			end
		end
		plot.ChildAdded:Connect(function(pad)
			task.defer(function()
				hook(pad)
				count()
			end)
		end)
		for _, pad in ipairs(plot:GetChildren()) do
			hook(pad)
		end
		count()
	end
end

-- the spot of the local player's own pitch (nil until the server has assigned a pitch)
-- batch AD2: client/Stations tells when its [F] prompt is showing on the local player's disc
function TrainingSpot.setPadPrompt(on: boolean)
	if padPromptOn == on then
		return
	end
	padPromptOn = on
	for _, spot in pairs(spots) do
		if spot.owner == player then
			refreshLabels(spot)
		end
	end
end

function TrainingSpot.mine(): (CFrame?, number?)
	for index, spot in pairs(spots) do
		if spot.owner == player then
			return spot.cf, index
		end
	end
	return nil, nil
end

-- world point the tutorial arrow leads to
function TrainingSpot.point(): Vector3?
	local cf = TrainingSpot.mine()
	return if cf then cf.Position else nil
end

function TrainingSpot.init()
	root = Instance.new("Folder")
	root.Name = "KKETraining"
	root.Parent = workspace
	local function watch(model: Instance)
		if not model:IsA("Model") then
			return
		end
		local index = model:GetAttribute("Index")
		local cf = if typeof(index) == "number" then TrainingTiers.spotCFrame(index) else nil
		if not cf or spots[index] then
			return
		end
		local folder = Instance.new("Folder")
		folder.Name = "Spot" .. index
		folder.Parent = root
		local spot: Spot = { index = index, cf = cf, owner = nil, tier = 0, folder = folder, look = nil, label = nil, padLabel = nil, drill = nil, conns = {} }
		spots[index] = spot
		buildFixed(index, model :: Model)
		local function owner()
			local id = model:GetAttribute("Owner")
			setOwner(spot, if typeof(id) == "number" then Players:GetPlayerByUserId(id) else nil)
		end
		model:GetAttributeChangedSignal("Owner"):Connect(owner)
		owner()
	end
	task.spawn(function()
		local plots = workspace:WaitForChild("KKEPlots")
		plots.ChildAdded:Connect(watch)
		for _, m in ipairs(plots:GetChildren()) do
			watch(m)
		end
	end)
	Players.PlayerAdded:Connect(function() -- the Owner attribute can arrive before the Player object
		for _, m in ipairs(workspace:WaitForChild("KKEPlots"):GetChildren()) do
			local index = m:GetAttribute("Index")
			local spot = typeof(index) == "number" and spots[index]
			local id = m:GetAttribute("Owner")
			if spot and not spot.owner and typeof(id) == "number" then
				setOwner(spot, Players:GetPlayerByUserId(id))
			end
		end
	end)
	Players.PlayerRemoving:Connect(function(p: Player)
		for _, spot in pairs(spots) do
			if spot.owner == p then
				setOwner(spot, nil)
			end
		end
	end)
	-- joints are written on Stepped so they override the character's own animation
	RunService.Stepped:Connect(function()
		local now = workspace:GetServerTimeNow()
		for _, spot in pairs(spots) do
			local drill = spot.drill
			if drill then
				if not drill.player.Character or not next(drill.map) then
					drill.map = if drill.player.Character then jointsOf(drill.player.Character) else {}
				end
				stepDrill(spot, drill, now)
			end
		end
		for n = #fading, 1, -1 do
			local drill = fading[n]
			local u = (os.clock() - (drill.stopAt or 0)) / BLEND_OUT
			if u >= 1 then
				table.remove(fading, n)
			else
				for name, m in pairs(drill.map) do
					local cf = drill.last[name]
					if cf and m.Parent then
						m.Transform = cf:Lerp(m.Transform, u)
					end
				end
			end
		end
	end)
end

return TrainingSpot
