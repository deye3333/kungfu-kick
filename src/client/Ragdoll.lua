-- Hand-written ragdoll using Roblox's built-in physics joints (no plugin): the R15 rig's Motor6Ds become
-- BallSocketConstraints with their own limits per joint type (knees, elbows bend one way only; neck, waist are stiffer).
-- The ball's force is applied at the exact impact point: the limb that was hit gets the most, the farther a limb the less it gets,
-- so the body folds and rotates around the hit spot instead of flying as one block.
local TweenService = game:GetService("TweenService")
local Tuning = require(script.Parent.Tuning)

local Ragdoll = {}
local MAX_ACTIVE = 12
local active: { Model } = {}
local rng = Random.new()

-- cone = maximum deviation angle from the joint axis; lo/hi = bend limits around the character's horizontal axis (degrees).
-- The joint's twist axis is the RigAttachment's X (horizontal) axis: a positive angle brings the limb's lower end forward.
local LIMITS: { [string]: { cone: number, lo: number, hi: number } } = {
	Neck = { cone = 25, lo = -40, hi = 30 },
	Waist = { cone = 20, lo = -45, hi = 20 },
	Shoulder = { cone = 80, lo = -60, hi = 170 },
	Elbow = { cone = 8, lo = -5, hi = 135 },
	Wrist = { cone = 20, lo = -30, hi = 30 },
	Hip = { cone = 40, lo = -30, hi = 100 },
	Knee = { cone = 8, lo = -135, hi = 5 },
	Ankle = { cone = 15, lo = -25, hi = 30 },
}
local BODY = PhysicalProperties.new(1, 0.6, 0.15, 1, 1) -- body: grips the ground, almost no bounce

local function limitsFor(name: string)
	for key, l in pairs(LIMITS) do
		if name:find(key) then
			return l
		end
	end
	return nil
end

local function remove(model: Model)
	local i = table.find(active, model)
	if i then
		table.remove(active, i)
	end
	model:Destroy()
end

local function fadeOut(model: Model)
	if not model.Parent then
		return
	end
	local info = TweenInfo.new(0.6)
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") or p:IsA("Decal") then
			TweenService:Create(p, info, { Transparency = 1 }):Play()
		end
	end
	task.delay(0.65, remove, model)
end

-- hitPos: the ball's contact point; dir: ball direction (unit); speedScale: ball speed / reference speed
function Ragdoll.activate(model: Model, hitPart: BasePart?, hitPos: Vector3, dir: Vector3, speedScale: number, parent: Instance)
	if model:GetAttribute("Ragdolled") then
		return
	end
	model:SetAttribute("Ragdolled", true)
	local T = Tuning.values
	model.Parent = parent
	local aScale, tScale = T.JointAngle / 45, T.JointTwist / 30 -- 45 / 30 = reference limits

	for _, m in ipairs(model:GetDescendants()) do
		if m:IsA("AnimationConstraint") then
			-- new R15 rig: the pose-holding joints are AnimationConstraints, they must be disabled for the body to go limp
			m.Enabled = false
		elseif m:IsA("BallSocketConstraint") then
			-- the new rig ships with ragdoll joints using Roblox's standard limits (knees, elbows bend exactly one way)
			m.Enabled = true
			m.UpperAngle = math.clamp(m.UpperAngle * aScale, 0, 170)
			m.TwistLowerAngle = math.clamp(m.TwistLowerAngle * tScale, -175, 175)
			m.TwistUpperAngle = math.clamp(m.TwistUpperAngle * tScale, -175, 175)
			m.Restitution = 0
			m.MaxFrictionTorque = T.JointFriction
		elseif m:IsA("Motor6D") and m.Part0 and m.Part1 then
			-- old rig (Motor6D): build the joints ourselves from the LIMITS table
			local attName = m.Name .. "RigAttachment"
			local a0 = m.Part0:FindFirstChild(attName)
			local a1 = m.Part1:FindFirstChild(attName)
			if a0 and a1 then
				local l = limitsFor(m.Name) or { cone = 45, lo = -30, hi = 30 }
				local socket = Instance.new("BallSocketConstraint")
				socket.Attachment0 = a0
				socket.Attachment1 = a1
				socket.LimitsEnabled = true
				socket.UpperAngle = math.clamp(l.cone * aScale, 0, 170)
				socket.TwistLimitsEnabled = true
				socket.TwistLowerAngle = math.clamp(l.lo * tScale, -175, 0)
				socket.TwistUpperAngle = math.clamp(l.hi * tScale, 0, 175)
				socket.Restitution = 0
				socket.MaxFrictionTorque = T.JointFriction
				socket.Parent = m.Part1
				local nc = Instance.new("NoCollisionConstraint")
				nc.Part0 = m.Part0
				nc.Part1 = m.Part1
				nc.Parent = m.Part1
				m.Enabled = false
			end
		end
	end

	-- the ball's velocity passed to each limb, falling off with distance to the contact point; capped so nothing flies absurdly
	local scale = math.clamp(speedScale, 0.5, 2.2)
	local push = (dir + Vector3.yAxis * T.LaunchLift) * T.LaunchForce * scale
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") then
			p.CustomPhysicalProperties = BODY
			p.Anchored = false
			p.CanCollide = true
			local d = (p.Position - hitPos).Magnitude
			local share = if p == hitPart then 1.25 else 0.35 + 0.65 * math.exp(-d / 1.6)
			p.AssemblyLinearVelocity = push * share
			if p == hitPart or p.Name == "UpperTorso" then
				p.AssemblyAngularVelocity = Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(-0.3, 0.3), rng:NextNumber(-1, 1)) * T.Spin
			end
		end
	end

	table.insert(active, model)
	if #active > MAX_ACTIVE then
		remove(active[1])
	end
	task.delay(T.LieTime, fadeOut, model)
end

function Ragdoll.reset()
	table.clear(active)
end

return Ragdoll
