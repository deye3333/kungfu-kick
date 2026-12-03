--!strict
-- The ball's IN-FLIGHT effects, separate from the animation and from the kick's tier: they depend only on the ball's REAL instantaneous SPEED.
-- k = clamp((v - V_MIN) / (V_MAX - V_MIN), 0, 1). As the ball slows down the effects fade out by themselves. Direction follows the real velocity.
-- Per the table in blender/kick_vfx_v4_report.json: wind streaks = round(10 x k) lines, wind cone when k > 0.55,
-- periodic wind rings when k > 0.7, ball stretch 1 + 0.4 x k. (The tail trail is still handled by BallTrail.)
--
-- NOTE on the speed scale: the Blender version uses k = 0 at 10 studs/s and k = 1 from 110 studs/s, but in game an OK kick at level 0
-- already leaves the foot at ~228 studs/s, so on that scale every kick would be k = 1 for almost the whole flight. So the game's own scale is used here
-- (V_MIN, V_MAX below) so that a weak kick really has fewer effects than a strong one. To change it, edit these 2 numbers.
local VfxKit = require(script.Parent.VfxKit)

local BallFlightVFX = {}

BallFlightVFX.V_MIN = 50 -- batch E: LOG scale from 50 to 2000 studs/s (the displayed speed, fast-forward already applied)
BallFlightVFX.V_MAX = 2000
local STREAKS = 10
local CONE_AT, RING_AT, RING_EVERY = 0.55, 0.7, 5 / 30
local WHITE, BLUE = Color3.new(1, 1, 1), Color3.fromRGB(191, 232, 255)

function BallFlightVFX.k(v: number): number
	return math.clamp(math.log(math.max(v, 1) / BallFlightVFX.V_MIN) / math.log(BallFlightVFX.V_MAX / BallFlightVFX.V_MIN), 0, 1)
end

-- mesh: the ball's sphere SpecialMesh (to stretch along the flight direction). Returns update(pos, dir, v, dt) and destroy().
function BallFlightVFX.attach(mesh: SpecialMesh?, radius: number)
	local streaks = table.create(STREAKS)
	local seeds = table.create(STREAKS)
	for i = 1, STREAKS do
		streaks[i] = VfxKit.mesh("WindStreak", if i % 2 == 0 then BLUE else WHITE, Enum.Material.Neon, 1) -- 4-sided cone mesh made in Blender
		seeds[i] = { ang = math.random() * math.pi * 2, rad = (0.45 + math.random() * 0.5) * radius * 1.6 }
	end
	local cone = VfxKit.mesh("WindCone", BLUE, Enum.Material.Neon, 1) -- wind cone mesh made in Blender
	local clock, ringT = 0, 0
	local alive = true

	local function update(pos: Vector3, dir: Vector3, v: number, dt: number)
		if not alive then
			return 0
		end
		clock += dt
		local k = BallFlightVFX.k(v)
		local d = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.zAxis
		local a, b = VfxKit.perp(d)
		-- wind streaks around the ball, parallel to the velocity
		local n = math.round(STREAKS * k)
		for i = 1, STREAKS do
			local p = streaks[i]
			if i <= n then
				local s = seeds[i]
				local ang = s.ang + clock * 21
				local len = math.max(8 * k * (0.6 + 0.4 * math.sin(clock * 39 + i)), 0.4)
				local centre = pos + (a * math.cos(ang) + b * math.sin(ang)) * s.rad - d * (len * 0.5 + radius)
				p.Size = Vector3.new(0.13, len, 0.13)
				p.CFrame = VfxKit.alongY(centre, d)
				p.Transparency = 0.15
			elseif p.Transparency < 1 then
				p.Transparency = 1
			end
		end
		-- wind cone behind the ball: 6 bars converging to a point behind, only when the ball is fast enough
		if k > CONE_AT then
			local kk = (k - CONE_AT) / (1 - CONE_AT)
			local len = 2.5 + 8 * kk
			local wide = radius * (2.0 + 1.0 * kk)
			cone.Size = Vector3.new(wide, len, wide)
			cone.CFrame = VfxKit.alongY(pos - d * (radius * 0.3 + len / 2), -d) -- cone apex points behind the ball
			cone.Transparency = 0.72 - 0.2 * kk
		elseif cone.Transparency < 1 then
			cone.Transparency = 1
		end
		-- wind rings burst periodically along the flight path when the ball is very fast
		ringT += dt
		if k > RING_AT and ringT >= RING_EVERY then
			ringT = 0
			VfxKit.ring(pos - d * radius, d, radius * 1.1, radius * (3 + 2.5 * k), 0.28, BLUE, 0.1, 10)
		end
		-- the ball stretches along the flight direction
		if mesh then
			mesh.Scale = Vector3.new(1, 1, 1 + 0.4 * k)
		end
		return k
	end

	local function destroy()
		if not alive then
			return
		end
		alive = false
		for _, p in ipairs(streaks) do
			VfxKit.free(p)
		end
		VfxKit.free(cone)
	end
	return update, destroy
end

return BallFlightVFX
