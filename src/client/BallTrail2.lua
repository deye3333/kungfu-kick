--!strict
-- BALL TRAIL, second kind (batch AF4, with Features.FlightV2): the trail is LAID ALONG THE REAL PATH of the ball. Every 1 / 30 s one
-- piece is fixed between the last two positions of the ball centre: it points along that piece of the path, STANDS STILL in the
-- world, thins and fades within L seconds. One more piece joins the newest fixed point to the ball on every frame. So a diving ball
-- drags a diving trail.
-- LOOK (batch AF5b): every piece is a ROUND TUBE (two cylinders, one inside the other), so it has thickness from every side:
--   * a white glowing core (42% of the width) inside a soft halo in the colour of the kick, mixed at most 35% into white;
--   * brightest next to the ball, fading to nothing towards the tail; the tail also thins with age;
--   * the width grows from 0 over the first 8 studs of the path (the first pieces are cut every 2 studs for that);
--   * no piece is wider on screen than 2.6% of the screen height: a piece close to the camera is narrowed, and fades out under 9 studs.
--   width W = 1.5 x (0.55 + 0.09 x level) studs (a secret shot: 1.5 to 1.8), times the speed (v / v0, 0.5 to 1); life L = 0.25 + 0.04 x level
--   no trail while rolling slower than 25 studs/s
-- All tubes come from a pool that is filled when the first ball is made: nothing is created during a flight.
-- Positions are kept in REAL lane coordinates (z along the lane) and drawn at z - originZ, so a move of the floating origin does not tear it.
local BallTrail2 = {}

local COUNT = 30 -- fixed pieces (a ring); piece COUNT + 1 is the live piece to the ball
local STEP = 1 / 30
local WHITE = Color3.new(1, 1, 1)
local TAPER = 8 -- studs of path over which the width grows from 0
local CUT = 2 -- length of the pieces inside the taper
local CORE = 0.42
local MAX_SCREEN = 0.026 -- widest piece on screen, as a part of the screen height
local NEAR = 9 -- pieces closer to the camera than this fade out
local FAR = CFrame.new(0, -500, 0)
local TURN = CFrame.Angles(0, math.pi / 2, 0) -- a cylinder lies along its X axis
BallTrail2.MinRoll = 25
BallTrail2.Tint = 0.35

local pool: { BasePart } = {}
local holder: Folder? = nil

local function tube(): BasePart
	local p = table.remove(pool)
	if p and p.Parent then
		return p
	end
	local f = holder
	if not f or not f.Parent then
		f = Instance.new("Folder")
		f.Name = "KKETrail"
		f.Parent = workspace
		holder = f
		table.clear(pool)
	end
	local c = Instance.new("Part")
	c.Shape = Enum.PartType.Cylinder
	c.Anchored, c.CanCollide, c.CanQuery, c.CanTouch, c.CastShadow, c.Massless = true, false, false, false, false, true
	c.Material = Enum.Material.Neon
	c.TopSurface, c.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	c.Transparency = 1
	c.CFrame = FAR
	c.Parent = f
	return c
end

-- level 0..5 (strength of the kick); secretTier 1..4 or nil; color: tone of the kick; v0: launch speed (studs/s)
-- Returns update(x, y, zReal, originZ, speed, airborne, dt) and clear()
function BallTrail2.attach(ball: BasePart, level: number, secretTier: number?, color: Color3, v0: number): ((number, number, number, number, number, boolean, number) -> (), () -> ())
	level = math.clamp(level, 0, 5)
	local W = if secretTier and secretTier > 0 then 1.5 + 0.1 * (math.clamp(secretTier, 1, 4) - 1) else 1.5 * (0.55 + 0.09 * level)
	local L = 0.25 + 0.04 * level
	local N = COUNT + 1
	local halo: { BasePart }, core: { BasePart } = table.create(N), table.create(N)
	local tone = WHITE:Lerp(color, BallTrail2.Tint)
	for i = 1, N do
		halo[i], core[i] = tube(), tube()
		halo[i].Color, core[i].Color = tone, WHITE
	end
	local ax, ay, az = table.create(N, 0), table.create(N, 0), table.create(N, 0)
	local bx, by, bz = table.create(N, 0), table.create(N, 0), table.create(N, 0)
	local born, wide, glow = table.create(N, -1e9), table.create(N, 0), table.create(N, 0)
	local nextSlot = 1
	local clock, acc = 0, 0
	local lastX, lastY, lastZ = 0, 0, 0
	local laid = 0 -- studs of path laid so far
	local has = false
	local released = false
	local camPos, camK = Vector3.zero, 1

	local function hide(i: number)
		if halo[i].Transparency < 1 then
			halo[i].Transparency = 1
			core[i].Transparency = 1
			halo[i].CFrame = FAR
			core[i].CFrame = FAR
		end
	end

	-- w: width in studs; fade 0 (at the ball) .. 1 (gone); dim: 0 (fast) .. 0.4 (slow)
	local function place(i: number, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, w: number, fade: number, dim: number)
		local a = Vector3.new(x0, y0, z0)
		local seg = Vector3.new(x1 - x0, y1 - y0, z1 - z0)
		local len = seg.Magnitude
		if len < 0.05 or len > 600 or fade >= 0.98 or w < 0.02 then
			hide(i)
			return
		end
		-- the point of this piece nearest to the camera decides how wide it may be on screen
		local t = math.clamp((camPos - a):Dot(seg) / (len * len), 0, 1)
		local dist = (a + seg * t - camPos).Magnitude
		w = math.min(w, MAX_SCREEN * camK * dist)
		local near = math.clamp(dist / NEAR, 0, 1)
		local vis = (1 - fade) * near * near
		if vis <= 0.02 or w < 0.02 then
			hide(i)
			return
		end
		local mid = a + seg / 2
		local cf = CFrame.lookAt(mid, mid + seg) * TURN
		local h, c = halo[i], core[i]
		h.Size = Vector3.new(len * 1.04, w, w)
		h.CFrame = cf
		h.Transparency = 1 - 0.42 * vis * (1 - dim)
		c.Size = Vector3.new(len * 1.02, w * CORE, w * CORE)
		c.CFrame = cf
		c.Transparency = 1 - (0.92 - dim) * vis
	end

	local function lay(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, w: number, dim: number, s0: number, len: number)
		local i = nextSlot
		nextSlot = nextSlot % COUNT + 1
		ax[i], ay[i], az[i] = x0, y0, z0
		bx[i], by[i], bz[i] = x1, y1, z1
		born[i], glow[i] = clock, dim
		wide[i] = w * math.clamp((s0 + len / 2) / TAPER, 0, 1)
	end

	local function update(x: number, y: number, zr: number, originZ: number, speed: number, airborne: boolean, dt: number)
		if released then
			return
		end
		clock += dt
		local on = airborne or speed >= BallTrail2.MinRoll
		local k = math.clamp(speed / math.max(v0, 1), 0, 1)
		local w = W * math.clamp(k, 0.5, 1)
		local dim = 0.4 * (1 - k) -- brighter when faster
		if not has then
			lastX, lastY, lastZ = x, y, zr
			has = true
		end
		local camera = workspace.CurrentCamera
		camPos = camera.CFrame.Position
		camK = 2 * math.tan(math.rad(camera.FieldOfView) / 2)
		acc += dt
		local dx, dy, dz = x - lastX, y - lastY, zr - lastZ
		local len = math.sqrt(dx * dx + dy * dy + dz * dz)
		if acc >= STEP or (laid < TAPER and len >= CUT) then
			acc = 0
			if on and len > 0.05 then
				-- inside the taper the piece is cut every CUT studs, so the width can grow in steps
				local done = 0
				while laid + done < TAPER and len - done > CUT * 1.5 do
					local f0, f1 = done / len, (done + CUT) / len
					lay(lastX + dx * f0, lastY + dy * f0, lastZ + dz * f0, lastX + dx * f1, lastY + dy * f1, lastZ + dz * f1, w, dim, laid + done, CUT)
					done += CUT
				end
				local f0 = done / len
				lay(lastX + dx * f0, lastY + dy * f0, lastZ + dz * f0, x, y, zr, w, dim, laid + done, len - done)
				laid += len
			end
			lastX, lastY, lastZ = x, y, zr
			len = 0
		end
		for i = 1, COUNT do
			local age = (clock - born[i]) / L
			if age >= 1 then
				hide(i)
			else
				place(i, ax[i], ay[i], az[i] - originZ, bx[i], by[i], bz[i] - originZ, wide[i] * (1 - 0.8 * age), age, glow[i])
			end
		end
		if on and len > 0.05 then -- the piece next to the ball, redrawn on every frame
			place(N, lastX, lastY, lastZ - originZ, x, y, zr - originZ, w * math.clamp((laid + len / 2) / TAPER, 0, 1), 0, dim)
		else
			hide(N)
		end
	end

	local function clear()
		for i = 1, N do
			born[i] = -1e9
			hide(i)
		end
		has = false
	end

	ball.Destroying:Connect(function()
		released = true
		for i = 1, N do
			hide(i)
			halo[i].Transparency, core[i].Transparency = 1, 1
			halo[i].CFrame, core[i].CFrame = FAR, FAR
			table.insert(pool, halo[i])
			table.insert(pool, core[i])
		end
	end)
	return update, clear
end

return BallTrail2
