--!strict
-- TIER EFFECTS (batch G3): what the equipped BALL tier and CHI tier add to a kick. Picture only, on this device only.
--   while the kick is charged: shards circle the placed ball, spiral bands turn around it (tier 4+), lightning flickers (tier 5+),
--     rings of blocks in the Chi colour turn on the ground under it (one ring per two Chi tiers)
--   in flight: the same pieces fly with the ball, laid along its path; a Chi ring stands around the ball
--   on the landing: shards burst out of the ground, block rings grow, lightning stands in the pit (tier 5+); bigger with every tier
-- Every tier has its own colour and its own mix (TierFX.Ball / TierFX.Chi). The meshes are made in Blender
-- (blender/tierfx/build_tierfx.py -> ReplicatedStorage.KK_TierFX, tools/BuildTierFX.lua). The pool is built once in init: nothing is
-- created while a kick plays. Tier 0 of both = nothing is shown.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local VfxKit = require(script.Parent.VfxKit)

local TierFX = {}
TierFX.ready = false
TierFX.state = "off" -- off / charge / fly

type BallSpec = { color: Color3, second: Color3, shards: number, spirals: number, bolts: number }
local function spec(a: string, b: string, shards: number, spirals: number, bolts: number): BallSpec
	return { color = Color3.fromHex(a), second = Color3.fromHex(b), shards = shards, spirals = spirals, bolts = bolts }
end
TierFX.Ball = { -- by ball tier 1..6: Cloud, Bronze, Jade, Fire, Thunder, Meteor
	spec("DDF3FF", "FFFFFF", 2, 0, 0),
	spec("E08A3C", "FFD08A", 4, 0, 0),
	spec("3DDC84", "C8FFE0", 6, 0, 0),
	spec("FF6A1F", "FFD23F", 4, 1, 0),
	spec("FFE14A", "8AD8FF", 4, 1, 3),
	spec("FF4D6D", "9B6BFF", 8, 2, 4),
} :: { BallSpec }
TierFX.Chi = { -- by Chi tier 1..6: Wind, Fire, Thunder, Tiger, Dragon, Divine
	Color3.fromHex("BFF4FF"), Color3.fromHex("FF7A2F"), Color3.fromHex("FFE14A"), Color3.fromHex("FFA51F"), Color3.fromHex("3DE0A0"), Color3.fromHex("FFF2B0"),
}

local FAR = CFrame.new(0, -5000, 0)
local N_SHARD, N_SPIRAL, N_BOLT, N_HALO = 8, 2, 4, 3
local B_SHARD, B_BOLT, B_HALO = 10, 3, 2
type Piece = { part: BasePart, base: Vector3 }
local shards: { Piece }, spirals: { Piece }, bolts: { Piece }, halos: { Piece } = {}, {}, {}, {}
local bShards: { Piece }, bBolts: { Piece }, bHalos: { Piece } = {}, {}, {}
local conn: RBXScriptConnection? = nil
local ballTier, chiTier = 0, 0
local centre = Vector3.zero
local since = 0
local ballPart: BasePart? = nil
local lastPos: Vector3? = nil
local dir = Vector3.zAxis
local speed = 0
local seek = 0
local boltAt = 0
local rng = Random.new(7)

local function put(p: Piece, cf: CFrame, scale: Vector3, color: Color3, transparency: number)
	p.part.Size = p.base * scale
	p.part.CFrame = cf
	p.part.Color = color
	p.part.Transparency = transparency
end
local function hideAll(list: { Piece })
	for _, p in ipairs(list) do
		p.part.CFrame = FAR
	end
end

local function tiers()
	local player = Players.LocalPlayer
	local b, c = player:GetAttribute("Ball"), player:GetAttribute("Aura")
	ballTier = if typeof(b) == "number" then math.clamp(math.floor(b), 0, 6) else 0
	chiTier = if typeof(c) == "number" then math.clamp(math.floor(c), 0, 6) else 0
end

-- pieces around point c; axis = the line the set is laid along (up while charging, the flight direction in the air); k = 0..1 size
local function draw(c: Vector3, axis: Vector3, t: number, k: number, flying: boolean)
	local bs = TierFX.Ball[ballTier]
	local u, v = VfxKit.perp(axis)
	local nShard = if bs then bs.shards else 0
	for i, p in ipairs(shards) do
		if i <= nShard and k > 0.02 then
			local a = t * (if flying then 9 else 3.2) + i / nShard * math.pi * 2
			local r = (if flying then 1.45 else 1.7) + 0.15 * math.sin(t * 5 + i)
			local back = if flying then -(0.4 + 0.5 * (i % 3)) else 0.25 * math.sin(t * 2.4 + i * 1.7)
			local pos = c + (u * math.cos(a) + v * math.sin(a)) * r + axis * back
			local s = k * (0.55 + 0.12 * (i % 3))
			put(p, VfxKit.alongY(pos, axis) * CFrame.Angles(0, t * 6 + i, 0), Vector3.new(s, s * (if flying then 1.5 else 1), s), if i % 2 == 0 then (bs :: BallSpec).second else (bs :: BallSpec).color, 0.05)
		else
			p.part.CFrame = FAR
		end
	end
	local nSpiral = if bs then bs.spirals else 0
	for i, p in ipairs(spirals) do
		if i <= nSpiral and k > 0.02 then
			local turn = t * (if flying then 14 else 6) * (if i == 1 then 1 else -1) + (i - 1) * math.pi
			local pos = if flying then c - axis * (1.4 + (i - 1) * 1.2) else c
			local w = k * (if flying then 0.95 + 0.25 * (i - 1) else 1.15 + 0.3 * (i - 1))
			put(p, VfxKit.alongY(pos, axis) * CFrame.Angles(0, turn, 0), Vector3.new(w, k * (if flying then 1.7 else 1.0), w), if i == 1 then (bs :: BallSpec).color else (bs :: BallSpec).second, 0.25)
		else
			p.part.CFrame = FAR
		end
	end
	local nBolt = if bs then bs.bolts else 0
	if nBolt > 0 and k > 0.3 and t >= boltAt then -- lightning jumps to a new place every 0.07 s and is dark every third beat
		boltAt = t + 0.07
		for i, p in ipairs(bolts) do
			if i <= nBolt and rng:NextNumber() > 0.3 then
				local a = rng:NextNumber(0, math.pi * 2)
				local out = (u * math.cos(a) + v * math.sin(a))
				local lean = (out + axis * rng:NextNumber(-0.8, 0.8)).Unit
				local len = rng:NextNumber(0.45, 0.8)
				put(p, VfxKit.alongY(c + out * 1.3 + lean * (len * 2), lean) * CFrame.Angles(0, a * 3, 0), Vector3.new(0.7, len, 0.7), if i % 2 == 0 then (bs :: BallSpec).second else Color3.new(1, 1, 1), 0)
			else
				p.part.CFrame = FAR
			end
		end
	elseif nBolt == 0 or k <= 0.3 then
		hideAll(bolts)
	end
	local nHalo = if chiTier > 0 then math.ceil(chiTier / 2) else 0
	local chi = TierFX.Chi[chiTier]
	for i, p in ipairs(halos) do
		if i <= nHalo and k > 0.02 then
			local pulse = 1 + 0.08 * math.sin(t * 7 + i * 2)
			if flying then -- rings stand across the path, around the ball and behind it
				local r = k * (0.85 + 0.3 * (i - 1)) * pulse
				put(p, VfxKit.alongY(c - axis * ((i - 1) * 1.1), axis) * CFrame.Angles(0, t * 5 * (if i % 2 == 0 then -1 else 1), 0), Vector3.new(r, 1.2, r), chi, 0.15 + 0.15 * (i - 1))
			else -- rings lie on the ground under the ball
				local r = k * (0.9 + 0.55 * (i - 1)) * pulse
				put(p, CFrame.new(c.X, c.Y - 0.6 + 0.04 * i, c.Z) * CFrame.Angles(0, t * 2.2 * (if i % 2 == 0 then -1 else 1), 0), Vector3.new(r, 1.4, r), chi, 0.1 + 0.2 * (i - 1))
			end
		else
			p.part.CFrame = FAR
		end
	end
end

local function hide()
	hideAll(shards)
	hideAll(spirals)
	hideAll(bolts)
	hideAll(halos)
end

local function step(dt: number)
	since += dt
	if TierFX.state == "charge" then
		draw(centre, Vector3.yAxis, since, math.clamp(since / 0.6, 0, 1), false)
	elseif TierFX.state == "fly" then
		local ball = ballPart
		if not ball or ball.Parent == nil then
			ballPart = nil
			seek -= dt
			if seek <= 0 then
				seek = 0.1
				local found = workspace:FindFirstChild("KKEBall", true)
				if found and found:IsA("BasePart") then
					ballPart = found
					lastPos = nil
				end
			end
			if since > 1.5 and not ballPart then
				hide()
			end
			return
		end
		local pos = ball.Position
		local last = lastPos
		if last and dt > 0 then
			local d = pos - last
			if d.Magnitude > 60 then -- the floating origin moved the scene: not a real step of the ball
				d = Vector3.zero
			elseif d.Magnitude > 0.02 then
				dir = dir:Lerp(d.Unit, 0.35).Unit
			end
			speed += (d.Magnitude / dt - speed) * 0.2
		end
		lastPos = pos
		draw(pos, dir, since, math.clamp((speed - 15) / 40, 0, 1), true)
	end
end

local function start(state: string)
	TierFX.state = state
	since = 0
	boltAt = 0
	if not conn then
		conn = RunService.RenderStepped:Connect(step)
	end
end

-- the kick is being charged: the pieces gather around the placed ball (its centre)
function TierFX.charge(ballCentre: Vector3)
	if not TierFX.ready then
		return
	end
	tiers()
	workspace:SetAttribute("KKE_TierFX", ("charge ball %d chi %d"):format(ballTier, chiTier))
	if ballTier == 0 and chiTier == 0 then
		return
	end
	centre = ballCentre
	start("charge")
end

-- the foot has hit the ball: from now on the pieces fly with the ball of BallSim
function TierFX.fly(direction: Vector3)
	if not TierFX.ready or (ballTier == 0 and chiTier == 0) then
		return
	end
	ballPart, lastPos, seek, speed = nil, nil, 0, 60
	dir = if direction.Magnitude > 0.1 then direction.Unit else Vector3.zAxis
	workspace:SetAttribute("KKE_TierFX", ("fly ball %d chi %d"):format(ballTier, chiTier))
	start("fly")
end

function TierFX.stop()
	if conn then
		conn:Disconnect()
		conn = nil
	end
	TierFX.state = "off"
	if TierFX.ready then
		hide()
	end
end

-- the one landing of the kick (level 1..5 of the ground impact): the burst of the tier at the ball, on the ground
function TierFX.land(level: number)
	if not TierFX.ready or (ballTier == 0 and chiTier == 0) then
		return
	end
	local ball = ballPart
	if not ball or ball.Parent == nil then
		return
	end
	local ground = Vector3.new(ball.Position.X, ball.Position.Y - ball.Size.Y / 2 + 0.1, ball.Position.Z)
	local bs = TierFX.Ball[ballTier]
	local chi = TierFX.Chi[chiTier]
	local grow = 0.6 + 0.15 * ballTier + 0.08 * math.clamp(level, 1, 5) -- size of the burst by tier and by impact level
	local nS = if bs then math.min(B_SHARD, 2 + ballTier + (if level >= 3 then 2 else 0)) else 0
	local nB = if bs and bs.bolts > 0 then B_BOLT else 0
	local vel: { Vector3 } = table.create(B_SHARD, Vector3.zero)
	local at: { Vector3 } = table.create(B_SHARD, ground)
	for i = 1, nS do
		local a = i / nS * math.pi * 2 + rng:NextNumber(-0.3, 0.3)
		vel[i] = Vector3.new(math.cos(a), 0, math.sin(a)) * (9 + 5 * grow) * rng:NextNumber(0.7, 1.2) + Vector3.yAxis * (16 + 10 * grow) * rng:NextNumber(0.7, 1.1)
		at[i] = ground
	end
	local boltCF: { CFrame } = {}
	for i = 1, nB do
		local a = rng:NextNumber(0, math.pi * 2)
		local len = 1.2 + 0.5 * grow
		boltCF[i] = CFrame.new(ground + Vector3.new(math.cos(a), 0, math.sin(a)) * (1.5 + i) + Vector3.yAxis * (2.1 * len)) * CFrame.Angles(0, a, rng:NextNumber(-0.25, 0.25))
	end
	workspace:SetAttribute("KKE_TierFX", ("land ball %d chi %d level %d: %d shards, %d bolts, %d rings"):format(ballTier, chiTier, level, nS, nB, (if bs then 1 else 0) + (if chi then 1 else 0)))
	if bs and ballTier >= 3 then
		VfxKit.stars(ground + Vector3.yAxis * 1.5, 3 + ballTier, 14 + 3 * ballTier, 0.7 + 0.1 * ballTier, 0.5, bs.second)
	end
	local LIFE = 0.75
	local t = 0
	VfxKit.run(function(dt: number): boolean
		t += dt
		local a = math.clamp(t / LIFE, 0, 1)
		for i = 1, nS do
			vel[i] -= Vector3.yAxis * 70 * dt
			at[i] += vel[i] * dt
			local s = (0.7 + 0.12 * ballTier) * (1 - a * a)
			put(bShards[i], VfxKit.alongY(at[i], if vel[i].Magnitude > 0.1 then vel[i].Unit else Vector3.yAxis) * CFrame.Angles(0, t * 12 + i, 0), Vector3.new(s, s * 1.3, s), if i % 2 == 0 then (bs :: BallSpec).second else (bs :: BallSpec).color, 0)
		end
		for i = 1, nB do -- lightning stands in the pit for 0.3 s, flickering
			if t < 0.3 and math.floor(t / 0.05 + i) % 3 ~= 0 then
				local len = 1.2 + 0.5 * grow
				put(bBolts[i], boltCF[i], Vector3.new(1.1, len, 1.1), if i % 2 == 0 then (bs :: BallSpec).second else Color3.new(1, 1, 1), 0)
			else
				bBolts[i].part.CFrame = FAR
			end
		end
		local e = 1 - (1 - a) ^ 3
		if bs then
			local r = 1 + (3 + 2.2 * ballTier) * grow * e
			put(bHalos[1], CFrame.new(ground + Vector3.yAxis * 0.15) * CFrame.Angles(0, t * 3, 0), Vector3.new(r, 1.5 + 2 * (1 - a), r), bs.color, a)
		end
		if chi then
			local r = 1 + (2 + 1.6 * chiTier) * e
			put(bHalos[2], CFrame.new(ground + Vector3.yAxis * 0.3) * CFrame.Angles(0, -t * 4, 0), Vector3.new(r, 1.2 + 3 * (1 - a), r), chi, a)
		end
		if t >= LIFE then
			hideAll(bShards)
			hideAll(bBolts)
			hideAll(bHalos)
			return false
		end
		return true
	end)
end

function TierFX.init()
	if TierFX.ready then
		return
	end
	local src = ReplicatedStorage:WaitForChild("KK_TierFX", 10)
	if not src then
		return -- templates missing (tools/BuildTierFX.lua not run): the game plays without the tier effects
	end
	local folder = Instance.new("Folder")
	folder.Name = "KKE_TierFX"
	local function fill(list: { Piece }, name: string, count: number)
		local tpl = src:FindFirstChild(name)
		if not tpl or not tpl:IsA("BasePart") then
			return false
		end
		for _ = 1, count do
			local p = tpl:Clone()
			p.Anchored = true
			p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
			p.Material = Enum.Material.Neon
			p.CFrame = FAR
			p.Parent = folder
			table.insert(list, { part = p, base = tpl.Size })
		end
		return true
	end
	local ok = fill(shards, "TFX_Shard", N_SHARD) and fill(spirals, "TFX_Spiral", N_SPIRAL) and fill(bolts, "TFX_Bolt", N_BOLT) and fill(halos, "TFX_Halo", N_HALO)
		and fill(bShards, "TFX_Shard", B_SHARD) and fill(bBolts, "TFX_Bolt", B_BOLT) and fill(bHalos, "TFX_Halo", B_HALO)
	if not ok then
		folder:Destroy()
		return
	end
	folder.Parent = workspace
	TierFX.ready = true
	workspace:SetAttribute("KKE_TierFXPool", #folder:GetChildren())
end

return TierFX
