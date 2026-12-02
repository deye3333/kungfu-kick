-- The character's kick pose. Motion captured from video (blender/kick_mocap.blend) and exported as samples
-- in KickData (Data.fps samples/second): rotation of each joint, hip offset, run-up distance.
-- Every time mark and ball position is read from KickData; callers must not assume hard-coded numbers.
-- This module only plays that data back onto the joints' Transform (Motor6D or AnimationConstraint).
-- Only the poses and motion timing are taken from the reference clip.
local RunService = game:GetService("RunService")
local Data = require(script.Parent.KickData)

local KickAnim = {}

KickAnim.strikeTime = Data.strikeTime -- seconds: when the foot touches the ball and the ball starts flying
KickAnim.duration = Data.duration
KickAnim.slowWindow = 0.08 -- final stretch before ball contact shown in slow motion
KickAnim.slowRate = 0.25
KickAnim.immediate = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE").Features).KickSync == true
KickAnim.ballAhead = Data.ballAhead -- how many studs in front of the stance the ball is placed
KickAnim.ballSide = Data.ballSide -- positive = offset toward the right foot, negative = offset left

-- THREE KICK POSES by timing (exported from 3 takes of blender/kick_vfx_v4.blend with export_v4_lua.py): same start position, same
-- run-up angle, same ball placement and same ball-contact mark, so switching pose never makes the character or ball jump; only the body differs.
--   normal (OK, Good) · perfect (Perfect: stronger body twist and follow-through) · weak (Miss: light wind-up, small swing)
local VARIANTS = { normal = Data, perfect = require(script.Parent.KickData_Perfect), weak = require(script.Parent.KickData_Weak) }
for name, d in pairs(VARIANTS) do -- any pose whose marks differ from the standard pose is dropped and the standard pose is used (avoids jumps)
	if d.count ~= Data.count or math.abs(d.strikeTime - Data.strikeTime) > 1e-3 or math.abs(d.ballAhead - Data.ballAhead) > 0.02 or math.abs(d.ballSide - Data.ballSide) > 0.02 then
		warn("[KKE] kick pose " .. name .. " has marks that differ from the standard pose, using the standard pose for now")
		VARIANTS[name] = Data
	end
end
local active = Data -- pose in use for the current kick

-- pre-build the CFrame for every joint, every sample, every pose
local tracksOf: { [any]: { [string]: { CFrame } } } = {}
for _, d in pairs(VARIANTS) do
	if not tracksOf[d] then
		local set = {}
		for joint, q in pairs(d.rot) do
			local list = table.create(d.count)
			for i = 0, d.count - 1 do
				-- Only the hip height lives in the Root joint. The sideways offset is applied by the caller moving HumanoidRootPart
				-- (KickAnim.side) so that the character ends the motion in the right place, without snapping back.
				local px, py = 0, 0
				if joint == "Root" then
					py = d.rootPos[i * 2 + 2]
				end
				list[i + 1] = CFrame.new(px, py, 0, q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3], q[i * 4 + 4])
			end
			set[joint] = list
		end
		tracksOf[d] = set
	end
end
local tracks = tracksOf[Data] -- joint names (the same in every pose)

-- pick the pose by timing result: call before KickAnim.drive of each kick
function KickAnim.use(tier: string)
	active = if tier == "PERFECT" then VARIANTS.perfect elseif tier == "MISS" then VARIANTS.weak else VARIANTS.normal
end

-- sample index (1..count) and fractional part at time t
local function locate(t: number): (number, number)
	local f = math.clamp(t * Data.fps, 0, Data.count - 1)
	local i = math.min(math.floor(f), Data.count - 2)
	return i + 1, f - i
end

local function joints(character: Model): { [string]: any }
	local map = {}
	for _, m in ipairs(character:GetDescendants()) do
		if (m:IsA("Motor6D") or m:IsA("AnimationConstraint")) and tracks[m.Name] then
			map[m.Name] = m
		end
	end
	return map
end

-- distance the character has run up (studs) at time t
function KickAnim.travel(t: number): number
	local i, a = locate(t)
	return active.travel[i] + (active.travel[i + 1] - active.travel[i]) * a
end

-- sideways offset of the character (studs, positive = to the character's right) at time t
function KickAnim.side(t: number): number
	local i, a = locate(t)
	local x0, x1 = active.rootPos[i * 2 - 1], active.rootPos[i * 2 + 1]
	return x0 + (x1 - x0) * a
end

-- Attach the motion to the character. Returns setTime(t) so the caller controls time itself (slow motion,
-- stretching) and stop() to release. Transform is set on Stepped to override the default animation.
-- Once a real animation exists: replace with an AnimationTrack (TimePosition / AdjustSpeed) using the same strikeTime mark.
function KickAnim.drive(character: Model): ((number) -> (), () -> ())
	local map = joints(character)
	local t = 0
	local set = tracksOf[active] -- pose chosen with KickAnim.use for this kick
	local function apply()
		local i, a = locate(t)
		for name, m in pairs(map) do
			local track = set[name]
			m.Transform = track[i]:Lerp(track[i + 1], a)
		end
	end
	local conn = RunService.Stepped:Connect(apply)
	return function(now: number)
		t = now
		if KickAnim.immediate then -- batch AF5: the pose is written in the render step of its own frame (Stepped alone shows it one frame late)
			apply()
		end
	end, function()
		conn:Disconnect()
	end
end

return KickAnim
