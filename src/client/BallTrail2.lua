--!strict
-- BALL TRAIL, second kind (batch AF4, with Features.FlightV2): the trail is LAID ALONG THE REAL PATH of the ball. Every 1 / 30 s one
-- segment (TrailSegment mesh) is fixed between the last two positions of the ball centre: it points along that piece of the path, STANDS
-- STILL in the world, thins to 12% and fades within L seconds (as the Lao_Duoi blocks of the secret cutscene). One more segment joins the
-- newest fixed point to the ball on every frame. So a diving ball drags a diving trail.
--   width W = 0.35 + 0.12 * level (a secret shot: 0.7 to 1.0), times the speed (v / v0, 0.5 to 1); life L = 0.25 + 0.04 * level
--   two tones in turn: the colour of the kick and white; brighter when faster; no trail while rolling slower than 25 studs/s
-- All 24 segments are taken from the pool when the ball is made: nothing is created during the flight.
-- Positions are kept in REAL lane coordinates (z along the lane) and drawn at z - originZ, so a move of the floating origin does not tear it.
local VfxKit = require(script.Parent.VfxKit)

local BallTrail2 = {}

local COUNT = 24
local STEP = 1 / 30
local WHITE = Color3.new(1, 1, 1)
-- batch U2: the timing of the kick (1 Miss, 2 OK, 3 Good, 4 Perfect) no longer picks the colour: it scales the width and dims the trail
local TONE_WIDE = { 0.7, 0.85, 1, 1.25 }
local TONE_DIM = { 0.3, 0.15, 0.05, 0 } -- added transparency
BallTrail2.MinRoll = 25
BallTrail2.Wide = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE").Features).KickSync == true

-- level 0..5 (strength of the kick); secretTier 1..4 or nil; color: tone of the kick; v0: launch speed (studs/s)
-- Returns update(x, y, zReal, originZ, speed, airborne, dt) and clear()
BallTrail2.last = "" -- [DEV] width and dimming of the last trail
function BallTrail2.attach(ball: BasePart, level: number, secretTier: number?, color: Color3, v0: number, tone: number?): ((number, number, number, number, number, boolean, number, number?) -> (), () -> ())
	level = math.clamp(level, 0, 5)
	local W = if secretTier and secretTier > 0 then 0.7 + 0.1 * (math.clamp(secretTier, 1, 4) - 1) else 0.35 + 0.12 * level
	if BallTrail2.Wide then -- batch AF5: 1.5 x (0.55 + 0.09 x level) studs (0.8 to 1.5; a secret shot 1.5 to 1.8) against a ball of 1.5
		W = if secretTier and secretTier > 0 then 1.5 + 0.1 * (math.clamp(secretTier, 1, 4) - 1) else 1.5 * (0.55 + 0.09 * level)
	end
	local ti = math.clamp(math.floor(tone or 3), 1, 4)
	local dim = TONE_DIM[ti]
	W *= TONE_WIDE[ti]
	BallTrail2.last = ("width %.2f, dim %.2f"):format(W, dim)
	local L = 0.25 + 0.04 * level
	local parts: { BasePart } = table.create(COUNT)
	for i = 1, COUNT do
		parts[i] = VfxKit.mesh("TrailSegment", if i % 2 == 0 then WHITE else color, Enum.Material.Neon, 1)
	end
	-- fixed segments: a ring of COUNT - 1 slots; slot COUNT is the live segment to the ball
	local ax, ay, az = table.create(COUNT, 0), table.create(COUNT, 0), table.create(COUNT, 0)
	local bx, by, bz = table.create(COUNT, 0), table.create(COUNT, 0), table.create(COUNT, 0)
	local born, wide, glow = table.create(COUNT, -1e9), table.create(COUNT, 0), table.create(COUNT, 0)
	local nextSlot = 1
	local clock, acc = 0, 0
	local lastX, lastY, lastZ = 0, 0, 0
	local has = false
	local released = false

	local function place(part: BasePart, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, w: number, tr: number)
		local seg = Vector3.new(x1 - x0, y1 - y0, z1 - z0)
		local len = seg.Magnitude
		if len < 0.05 or len > 600 or tr >= 0.98 then
			if part.Transparency < 1 then
				part.Transparency = 1
			end
			return
		end
		part.Size = Vector3.new(w, len * 1.1, w * 0.7)
		part.CFrame = VfxKit.alongY(Vector3.new((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), seg)
		part.Transparency = tr
	end

	-- vis (batch NB2): 1 = the whole trail as it is, 0 = hidden; the trail thins and fades with it (the last 0.25 s before a landing)
	local function update(x: number, y: number, zr: number, originZ: number, speed: number, airborne: boolean, dt: number, vis: number?)
		if released then
			return
		end
		local show = math.clamp(vis or 1, 0, 1)
		local thin = 0.4 + 0.6 * show
		clock += dt
		local on = airborne or speed >= BallTrail2.MinRoll
		local k = math.clamp(speed / math.max(v0, 1), 0, 1)
		local w = W * math.clamp(k, 0.5, 1)
		local tr0 = math.min(0.05 + dim + 0.4 * (1 - k), 0.9) -- brighter when faster
		if not has then
			lastX, lastY, lastZ = x, y, zr
			has = true
		end
		acc += dt
		if acc >= STEP then
			acc = 0
			if on then
				local i = nextSlot
				nextSlot = nextSlot % (COUNT - 1) + 1
				ax[i], ay[i], az[i] = lastX, lastY, lastZ
				bx[i], by[i], bz[i] = x, y, zr
				born[i], wide[i], glow[i] = clock, w, tr0
			end
			lastX, lastY, lastZ = x, y, zr
		end
		for i = 1, COUNT - 1 do
			local age = (clock - born[i]) / L
			local part = parts[i]
			if age >= 1 then
				if part.Transparency < 1 then
					part.Transparency = 1
				end
			else
				local f = 1 - age
				place(part, ax[i], ay[i], az[i] - originZ, bx[i], by[i], bz[i] - originZ, wide[i] * (0.12 + 0.88 * f) * thin, 1 - (1 - glow[i]) * (1 - age * age) * show)
			end
		end
		if on then -- the piece next to the ball, redrawn on every frame
			place(parts[COUNT], lastX, lastY, lastZ - originZ, x, y, zr - originZ, w * thin, 1 - (1 - tr0) * show)
		elseif parts[COUNT].Transparency < 1 then
			parts[COUNT].Transparency = 1
		end
	end

	local function clear()
		for i = 1, COUNT do
			born[i] = -1e9
			if parts[i].Transparency < 1 then
				parts[i].Transparency = 1
			end
		end
		has = false
	end

	ball.Destroying:Connect(function()
		released = true
		for _, p in ipairs(parts) do
			VfxKit.free(p)
		end
	end)
	return update, clear
end

return BallTrail2
