--!strict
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
-- Returns update(pos, speed, airborne, stage, spin), called every frame (speed = the ball's REAL speed), and clear().
-- Batch AF1: a pair of thin ribbons twists around the path and turns with the ball's spin angle (spin, radians); none when spin is not given.
-- batch AF3s: tint = colour of a secret shot (replaces the swerve colour)
function BallTrail.attach(_ball: BasePart, radius: number, curl: number, perfect: boolean, tint: Color3?): ((Vector3, number, boolean, number?, number?) -> (), () -> ())
	local T = Tuning.values
	if T.TrailOn < 0.5 then
		return function(_pos: Vector3, _speed: number, _airborne: boolean, _stage: number?, _spin: number?) end, function() end
	end
	-- batch AF3v: a secret shot's Neon ribbon at the full tier colour blooms to white when the camera sits in it, so the body of the ribbon
	-- is drawn at 55% of the tier colour (far less bloom). Known gap: the orange of tier 2 still shows as yellow (Neon clips red and green) and the two head segments in the tier colour itself instead of white
	-- batch GS2: an orange tint (secret tier 2) is drawn from a deeper orange, at 45% for the body, or Neon shows it as yellow
	if tint and tint.R > 0.9 and tint.B < 0.25 and tint.G > tint.R * 0.5 and tint.G < tint.R * 0.75 then
		tint = Color3.fromRGB(255, 96, 16)
	end
	local dim = if tint and tint.G < 0.4 then 0.45 else 0.55
	local color = if tint then Color3.new(tint.R * dim, tint.G * dim, tint.B * dim) else (if curl == 0 then IVORY elseif curl > 0 then CYAN else ORANGE)
	local twist = if curl ~= 0 or perfect then TWIST * (if perfect then 1.3 else 1) else 0
	local segs = table.create(SEGMENTS)
	for i = 1, SEGMENTS do
		segs[i] = VfxKit.mesh("TrailSegment", if i <= 2 then (tint or Color3.new(1, 1, 1)) else color, Enum.Material.Neon, 1)
	end
	local R = Tuning.Flight
	local ribCount: number = R.RibbonCount
	local ribColor = if tint then tint elseif perfect then Color3.new(1, 1, 1) else color:Lerp(Color3.new(1, 1, 1), 0.45)
	local ribs = table.create(ribCount * 2)
	for i = 1, ribCount * 2 do
		ribs[i] = VfxKit.mesh("TrailSegment", ribColor, Enum.Material.Neon, 1)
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

	local function hideRibs(i: number)
		for j = i, ribCount do
			for r = 0, 1 do
				local part = ribs[j + r * ribCount]
				if part.Transparency < 1 then
					part.Transparency = 1
				end
			end
		end
	end

	-- the two ribbons: a double helix around the past positions, phase = spin angle, so they turn exactly as fast as the ball
	local function ribbons(k: number, spin: number?, airborne: boolean)
		local n = if spin and airborne then math.max(math.min(ribCount, #hist - 2), 0) else 0
		if n > 0 and spin then
			local rad = radius * R.RibbonRadius * (0.6 + 0.4 * k)
			for r = 0, 1 do
				local prev: Vector3? = nil
				for i = 1, n + 1 do
					local dir = hist[i] - hist[i + 1]
					local point: Vector3? = nil
					if dir.Magnitude > 0.05 and dir.Magnitude < 400 then
						local a, b = VfxKit.perp(dir)
						local ph = spin * R.RibbonTurn - i * 0.7 + r * math.pi
						local f = 1 - (i - 1) / (ribCount + 1)
						point = hist[i] + (a * math.cos(ph) + b * math.sin(ph)) * rad * (0.55 + 0.45 * f)
					end
					if i > 1 then
						local part = ribs[i - 1 + r * ribCount]
						if prev and point then
							local seg = prev - point
							local f = 1 - (i - 2) / ribCount
							local wide = radius * R.RibbonWidth * (0.5 + 0.5 * f) + 0.03
							part.Size = Vector3.new(wide, seg.Magnitude * 1.05, wide * 0.3)
							part.CFrame = VfxKit.alongY((prev + point) / 2, seg)
							part.Transparency = 0.1 + 0.8 * (1 - f)
						elseif part.Transparency < 1 then
							part.Transparency = 1
						end
					end
					prev = point
				end
			end
		end
		hideRibs(n + 1)
	end

	local function update(pos: Vector3, speed: number, airborne: boolean, _stage: number?, spin: number?)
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
		ribbons(k, spin, airborne)
	end
	-- clear the trail being drawn (called when the floating origin moves the ball by a large distance)
	local function clear()
		table.clear(hist)
		hideFrom(1)
		hideRibs(1)
	end
	-- when the ball is destroyed, return the segments to the pool
	_ball.Destroying:Connect(function()
		released = true
		for _, p in ipairs(segs) do
			VfxKit.free(p)
		end
		for _, p in ipairs(ribs) do
			VfxKit.free(p)
		end
	end)
	return update, clear
end

return BallTrail
