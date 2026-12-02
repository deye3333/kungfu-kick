-- The ball's tail trail in flight, done the same way as in Blender (ball_trail in build_kick_vfx_v4.py):
-- a ribbon of SEGMENTS (TrailSegment mesh exported from Blender) joining the ball's past positions, so it bends along the flight path by itself.
-- Segment count and width follow the intensity k of the real speed (BallFlightVFX.k); for "curl" flights and PERFECT kicks the ribbon twists around the flight axis.
-- No more default Roblox Trail / ParticleEmitter.
local Tuning = require(script.Parent.Tuning)
local VfxKit = require(script.Parent.VfxKit)
local BallFlightVFX = require(script.Parent.BallFlightVFX)

local BallTrail = {}

local IVORY = Color3.fromRGB(255, 250, 235) -- straight kick
local CYAN = Color3.fromRGB(57, 182, 255) -- curl towards +X (Blender's blue #39B6FF)
local ORANGE = Color3.fromRGB(255, 197, 49) -- curl towards -X (Blender's yellow #FFC531)
local SEGMENTS = 14
local TWIST = 0.55

-- curl: the kick's curl amount (0 = straight, sign = direction); perfect: a PERFECT kick.
-- Returns update(pos, speed, airborne, stage), called every frame (speed = the ball's REAL speed), and clear().
function BallTrail.attach(_ball: BasePart, radius: number, curl: number, perfect: boolean): ((Vector3, number, boolean, number?) -> (), () -> ())
	local T = Tuning.values
	if T.TrailOn < 0.5 then
		return function(_pos: Vector3, _speed: number, _airborne: boolean, _stage: number?) end, function() end
	end
	local color = if curl == 0 then IVORY elseif curl > 0 then CYAN else ORANGE
	local twist = if curl ~= 0 or perfect then TWIST * (if perfect then 1.3 else 1) else 0
	local segs = table.create(SEGMENTS)
	for i = 1, SEGMENTS do
		segs[i] = VfxKit.mesh("TrailSegment", if i <= 2 then Color3.new(1, 1, 1) else color, Enum.Material.Neon, 1)
	end
	local hist: { Vector3 } = {}
	local clock = 0
	local released = false

	local function hideFrom(i: number)
		for j = i, SEGMENTS do
			if segs[j].Transparency < 1 then
				segs[j].Transparency = 1
			end
		end
	end

	local function update(pos: Vector3, speed: number, _airborne: boolean, _stage: number?)
		if released then
			return
		end
		clock += 1
		table.insert(hist, 1, pos)
		if #hist > SEGMENTS + 1 then
			table.remove(hist)
		end
		local k = BallFlightVFX.k(speed)
		local n = math.min(math.round(SEGMENTS * k), #hist - 1)
		for i = 1, n do
			local p1, p0 = hist[i], hist[i + 1]
			local seg = p1 - p0
			local len = seg.Magnitude
			local part = segs[i]
			if len > 0.05 and len < 400 then
				local f = 1 - (i - 1) / SEGMENTS
				local a, b = VfxKit.perp(seg)
				local ph = clock * 0.9 - i * 0.8
				local centre = (p0 + p1) / 2 + (a * math.cos(ph) + b * math.sin(ph)) * twist * k * f * radius * 1.3
				local wide = radius * 1.7 * (0.4 + 0.6 * k) * f + 0.05
				part.Size = Vector3.new(wide, len * 1.04, wide * 0.32)
				part.CFrame = VfxKit.alongY(centre, seg) * CFrame.Angles(0, ph, 0)
				part.Transparency = 0.12 + 0.75 * (1 - f)
			elseif part.Transparency < 1 then
				part.Transparency = 1
			end
		end
		hideFrom(n + 1)
	end
	-- clear the trail being drawn (called when the floating origin moves the ball by a large distance)
	local function clear()
		table.clear(hist)
		hideFrom(1)
	end
	-- when the ball is destroyed, return the segments to the pool
	_ball.Destroying:Connect(function()
		released = true
		for _, p in ipairs(segs) do
			VfxKit.free(p)
		end
	end)
	return update, clear
end

return BallTrail
