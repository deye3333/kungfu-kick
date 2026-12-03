--!strict
-- GROUND IMPACT BY STRENGTH (batch AF2). Client only, visuals only: listens to BallSim.Contact and never decides anything.
-- Level of the FIRST ground contact, 1 to 5: by the distance marks the kick reaches (< 3: 1, 3 to 6: 2, 7 to 11: 3, 12 and more: 4),
-- +1 Perfect, +1 Chi special, -1 Miss; a secret shot (secretTier > 0) is always 5. Every later bounce is one level lower (never below 1).
--   1 Puff   dust cubes, a thin ring                      2 Thud   1x1 bricks pop, dust ring, 4 cracks, a very light shake
--   3 Crack  2x2 floor bricks pop / tilt / settle, chips, 8 glowing cracks, shock ring, dust column, dark dirt disc, hit-stop 2 frames
--   4 Crater two rings of bricks thrown up that stay as rubble, shock dome, a wave of bricks, FOV +4, hit-stop 0.06 s
--   5 Meteor level 4 x 1.5, brick pillars along the ball direction, energy column, white flash, FOV +8, hit-stop 0.1 s
-- Rolling: a trail of small dust cubes. Stop: a small puff. The real floor is never cut: bricks come out of / sink into it, and from level 3
-- a dark dirt disc lies on it.
-- TECH: one pool of anchored MeshParts cloned ONCE from ReplicatedStorage.KK_ImpactFX (tools\BuildImpactFX.lua; meshes from
-- blender\brick\build_fx_impact.py), parked far away; motion is code, one RenderStepped loop, one workspace:BulkMoveTo per frame; no physics
-- and no Instance.new during a kick. A pool that runs dry reuses its oldest piece. Stud pieces are never scaled.
-- Floating origin: every piece keeps its REAL lane z and is drawn at z - Lane.originZ.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE.Econ)
local KickSim = require(KKE.KickSim)
local ZoneData = require(KKE.ZoneData)
local BrickLane = require(script.Parent.BrickLane)
local Lane = require(script.Parent.Lane)
local BallSim = require(script.Parent.BallSim)
local KickProbe = require(script.Parent.KickProbe)
local UIMotion = require(script.Parent.UIMotion)

local ImpactFX = {}
-- the chase camera stays at the landing spot for a moment on the stronger levels (seconds per level); false = off
ImpactFX.Linger = { 0, 0.1, 0.16, 0.24, 0.35 } :: { number } | false

local FAR = CFrame.new(0, -600, 0)
local G = 60 -- gravity of thrown pieces (studs/s^2): snappy
local COUNT = { Brick1 = 56, Brick2 = 56, Pillar = 10, Chip = 60, Crack = 12, Ring = 4, Dome = 2, Column = 2, Dust = 24, Dirt = 3 }
local BALL, GROW, PILLAR = 1, 2, 3
local NEON, PLASTIC = Enum.Material.Neon, Enum.Material.SmoothPlastic
-- lane tones of the Brick style (laneA / laneB), earth, dust; multiplied by the light tint of the zone (ZoneData.Zones[n].ground).
-- batch B2: the Brick lane floor has ONE tone pair in every zone (it is not tinted), so on the Brick lane the bricks keep the plain tones
local LANE = { Color3.fromHex("72DD56"), Color3.fromHex("65CE4A") }
local EARTH = { Color3.fromHex("A0603A"), Color3.fromHex("8E5230") }
local PIT = Color3.fromHex("4A2C1C")
local PIT_DEEP = Color3.fromHex("1E120C") -- batch NB2: the bottom of the pit, right under the ball
local DUST = Color3.fromHex("FFF8EA")
local WHITE = Color3.new(1, 1, 1)
-- CARRY: the chase camera passes the landing spot in about 0.1 s, so dust, chips and thrown bricks keep a share of the ball's speed and fly
-- along the lane with it (cx, cz = that velocity, set by ImpactFX.play)
local cx, cz = 0, 0
-- same colours as client/BallTrail: straight / curl right / curl left
local TRAIL = { Color3.fromRGB(255, 250, 235), Color3.fromRGB(57, 182, 255), Color3.fromRGB(255, 197, 49) }

local pools: { [string]: { items: { any }, i: number } } = {}
local active: { any } = {}
local total, busy = 0, 0
local ready = false
local conn: RBXScriptConnection? = nil
local lastOrigin = 0
local forced: number? = nil
local kickLevel = 1
local kickSeen = -1
local impacts = 0
local worstCpu, worstFrame = 0, 0
local rollClock = 0
local onLevel: ((number, number) -> ())? = nil
local moveParts: { BasePart } = {}
local moveCFs: { CFrame } = {}
local rng = Random.new()

local function rnd(a: number, b: number): number
	return a + (b - a) * rng:NextNumber()
end

local function tint(c: Color3, t: Color3): Color3
	return Color3.new(c.R * t.R, c.G * t.G, c.B * t.B)
end

local function release(it: any)
	it.on = false
	busy -= 1
	it.part.Transparency = it.rest0
end

local function take(kind: string): any
	local pool = pools[kind]
	pool.i = pool.i % #pool.items + 1
	local it = pool.items[pool.i]
	if not it.on then -- a busy piece is simply reused (the pool ran dry): it stays in the active list
		it.on = true
		busy += 1
		table.insert(active, it)
	end
	it.t, it.delay, it.landed, it.still = 0, 0, false, false
	return it
end

-- a brick or chip thrown from (x, y, z): flies under gravity, lands when it falls back to `rest`, lies there until `life`, then sinks away
local function throw(kind: string, x: number, y: number, z: number, vx: number, vy: number, vz: number, rest: number, delay: number, life: number, color: Color3, tilt: number)
	local it = take(kind)
	it.mode = BALL
	it.x0, it.y0, it.z0, it.vx, it.vy, it.vz = x, y, z, vx, vy, vz
	it.rest, it.delay, it.life = rest, delay, life
	local yaw = CFrame.Angles(0, math.rad(90 * rng:NextInteger(0, 3)), 0)
	it.yaw = yaw
	it.axis = Vector3.new(rnd(-1, 1), rnd(-0.3, 0.3), rnd(-1, 1)).Unit
	it.spin = rnd(2, 7) * (if tilt > 0 then 1 else 0)
	it.restCF = yaw * CFrame.Angles(rnd(-tilt, tilt), 0, rnd(-tilt, tilt))
	it.part.Color = color
	it.part.Transparency = 0
	return it
end

-- a scalable piece: size s0 -> s1 in growT (ease out), opacity a0 until fadeAt then fading out until life
local function grow(kind: string, x: number, y: number, z: number, s0: Vector3, s1: Vector3, growT: number, a0: number, fadeAt: number, life: number, color: Color3, material: Enum.Material)
	local it = take(kind)
	it.mode = GROW
	it.x0, it.y0, it.z0, it.vx, it.vy, it.vz = x, y, z, 0, 0, 0
	it.s0, it.s1, it.growT, it.a0, it.fadeAt, it.life = s0, s1, growT, a0, fadeAt, life
	it.rot, it.base, it.ox, it.oz, it.r0 = CFrame.identity, true, 0, 0, 0
	it.part.Color = color
	it.part.Material = material
	it.part.Size = s0
	it.part.Transparency = 1
	return it
end

local function dust(x: number, y: number, z: number, vx: number, vy: number, vz: number, s0: number, s1: number, life: number, color: Color3)
	local it = grow("Dust", x, y, z, Vector3.one * s0, Vector3.one * s1, life, 0.25, life * 0.3, life, color, PLASTIC)
	it.vx, it.vy, it.vz, it.base = vx, vy, vz, false
	it.rot = CFrame.Angles(rnd(0, 3), rnd(0, 3), 0)
end

local function ringOfDust(n: number, x: number, floor: number, z: number, reach: number, size: number, color: Color3)
	for i = 1, n do
		local a = (i + rnd(-0.3, 0.3)) / n * math.pi * 2
		dust(x + math.cos(a) * 0.6, floor + size * 0.4, z + math.sin(a) * 0.6, math.cos(a) * reach * 3 + cx * 1.2, rnd(1, 4), math.sin(a) * reach * 3 + cz * 1.2, size * 0.6, size * 1.5, rnd(0.4, 0.6), color)
	end
end

local fx, fz = 0, 1 -- flat direction of the ball
local function cracks(n: number, x: number, floor: number, z: number, len: number, wide: number, high: number, glow: number, color: Color3, gap: number?)
	local turn = rnd(0, 6)
	for i = 1, n do
		local a = turn + (i + rnd(-0.25, 0.25)) / n * math.pi * 2
		-- batch NB2 (gap given): the cracks start outside the ball and none runs towards the camera, so the ball is never covered
		if gap and -(math.cos(a) * fx + math.sin(a) * fz) > 0.55 then
			continue
		end
		local l = len * rnd(0.75, 1.1) * (1 + 0.6 * math.max(math.cos(a) * fx + math.sin(a) * fz, 0)) -- longer ahead of the ball
		local it = grow("Crack", x, floor + 0.08, z, Vector3.new(wide, high, 0.3), Vector3.new(wide, high, l), 0.12, 0, math.max(glow - 0.45, 0.1), glow, color, NEON)
		it.ox, it.oz, it.r0 = math.cos(a), math.sin(a), gap or 0.5
		it.rot = CFrame.lookAt(Vector3.zero, Vector3.new(-it.ox, 0, -it.oz)) -- the ridge runs along the mesh +Z, wide end first
	end
end

-- n bricks standing in the floor on a circle of radius r, thrown `high` studs up; out = how far they stick out of the floor when they lie still
local function brickRing(kind: string, n: number, x: number, floor: number, z: number, r: number, high: number, push: number, out: number, delay: number, life: number, tones: { Color3 }, tilt: number, carry: number)
	local h = if kind == "Chip" then 0.5 else 1
	local turn = rnd(0, 6)
	for i = 1, n do
		local a = turn + i / n * math.pi * 2
		local bx, bz = math.round(x + math.cos(a) * r), math.round(z + math.sin(a) * r)
		local up = math.sqrt(2 * G * high * rnd(0.7, 1.15))
		throw(kind, bx, floor - h / 2 - 0.03, bz, math.cos(a) * push + cx * carry, up, math.sin(a) * push + cz * carry, floor - h / 2 + out, delay + rnd(0, 0.04), life, tones[rng:NextInteger(1, #tones)], tilt)
	end
end

local function chips(n: number, x: number, floor: number, z: number, speed: number, life: number, tones: { Color3 })
	for _ = 1, n do
		local a = rnd(0, math.pi * 2)
		local s = speed * rnd(0.35, 1)
		local c = rnd(0.25, 0.8)
		throw("Chip", x + math.cos(a) * 0.8, floor + 0.3, z + math.sin(a) * 0.8, math.cos(a) * s + cx * c, rnd(0.6, 1.3) * speed * 1.4, math.sin(a) * s + cz * c, floor + 0.2, 0, life, tones[rng:NextInteger(1, #tones)], 0.9)
	end
end

-- ---- batch NB1 (Features.NoBounce): the ball lands ONCE and stays, the camera stays with it. Nothing is carried along the lane, the
-- pit is dragged out BEHIND the landing spot, the debris fans out AHEAD, the dust stays flat and hollow so the ball is never hidden.

local ensureLoop: () -> ()

-- the glow colour of the cracks comes from this ONE function (a later batch colours it by the rarity of the player won)
ImpactFX.rarityTone = nil :: Color3? -- batch G2: set by the kick flow while a kick with a footballer to reveal is in the air
function ImpactFX.crackColor(_info: any, timingTone: Color3): Color3
	return ImpactFX.rarityTone or timingTone
end

-- a flat ring of dust, hollow in the middle (it starts r0 studs away from the ball and runs outwards along the ground)
local function dustRing(n: number, x: number, floor: number, z: number, r0: number, reach: number, size: number, color: Color3)
	for i = 1, n do
		local a = (i + rnd(-0.3, 0.3)) / n * math.pi * 2
		if -(math.cos(a) * fx + math.sin(a) * fz) > 0.55 then -- nothing between the ball and the camera behind it
			continue
		end
		dust(x + math.cos(a) * r0, floor + size * 0.3, z + math.sin(a) * r0, math.cos(a) * reach * 3, rnd(0.2, 0.8), math.sin(a) * reach * 3, size * 0.5, size * 1.3, rnd(0.4, 0.6), color)
	end
end

-- chips thrown as a fan AHEAD of the ball (about 55 degrees to each side of its direction)
local function fan(n: number, x: number, floor: number, z: number, speed: number, life: number, tones: { Color3 })
	local ahead = math.atan2(fz, fx)
	for _ = 1, n do
		local a = ahead + rnd(-0.95, 0.95)
		local sp = speed * rnd(0.4, 1)
		throw("Chip", x + math.cos(a) * 1.3, floor + 0.3, z + math.sin(a) * 1.3, math.cos(a) * sp, rnd(0.5, 1.1) * speed * 1.1, math.sin(a) * sp, floor + 0.2, 0, life, tones[rng:NextInteger(1, #tones)], 0.9)
	end
end

-- the pit: a dark disc under the ball, dragged `len` studs back along the way the ball came
local function trench(x: number, floor: number, z: number, wide: number, len: number, life: number)
	local it = grow("Dirt", x, floor + 0.012, z, Vector3.new(wide * 0.6, 0.1, wide * 0.6), Vector3.new(wide, 0.1, math.max(len, wide)), 0.07, 0, life - 0.6, life, PIT, PLASTIC)
	it.ox, it.oz, it.r0 = -fx, -fz, -wide * 0.5
	it.rot = CFrame.lookAt(Vector3.zero, Vector3.new(fx, 0, fz))
	-- batch NB2: the dark bottom of the pit, centred under the ball, so the ball stands out against it
	grow("Dirt", x, floor + 0.02, z, Vector3.new(wide * 0.5, 0.1, wide * 0.5), Vector3.new(wide * 0.82, 0.1, wide * 0.82), 0.05, 0, life - 0.6, life, PIT_DEEP, PLASTIC)
end

-- a ring of floor bricks that jump up, tilt and settle; the part of the ring BEHIND the ball (towards the camera) stays shut
local function crackRing(kind: string, n: number, x: number, floor: number, z: number, r: number, high: number, out: number, delay: number, life: number, tones: { Color3 }, tilt: number)
	local turn = rnd(0, 6)
	for i = 1, n do
		local a = turn + i / n * math.pi * 2
		local ca, sa = math.cos(a), math.sin(a)
		if -(ca * fx + sa * fz) < 0.7 then
			local up = math.sqrt(2 * G * high * rnd(0.7, 1.15))
			throw(kind, math.round(x + ca * r), floor - 0.53, math.round(z + sa * r), ca * 1.2, up, sa * 1.2, floor - 0.5 + out, delay + rnd(0, 0.04), life, tones[rng:NextInteger(1, #tones)], tilt)
		end
	end
end

-- the landing of a NoBounce kick. level 1..5 = FlightModel impact level (vertical landing speed); speed = horizontal landing speed
local function land(level: number, x: number, floor: number, z: number, dir: Vector3, glow: Color3, zone: number, speed: number)
	fx, fz = dir.X, dir.Z
	cx, cz = 0, 0
	local zoneTint = if BrickLane.on() then WHITE else (ZoneData.Zones[math.clamp(zone, 1, #ZoneData.Zones)] or ZoneData.Zones[1]).ground
	local lane = { tint(LANE[1], zoneTint), tint(LANE[2], zoneTint) }
	local mixed = { lane[1], lane[2], EARTH[1], EARTH[2] }
	local dustTone = tint(DUST, zoneTint)
	local k = 1 + 0.15 * (level - 1)
	local stay = 4
	-- batch NB2b: the drag of the pit is short (it read as a flat brown patch), and from level 2 a rim of earth bricks stands around it
	trench(x, floor, z, 3.2 * k, math.clamp(speed / 45, 0, 3.2 * k * 1.9) * (0.5 + 0.1 * level), stay + 1)
	if level >= 2 then
		crackRing("Brick1", 7 + level, x, floor, z, 1.9 * k, 0.9, 0.32, 0, stay, EARTH, 0.7)
	end
	dustRing(6 + 2 * level, x, floor, z, 1.6 * k, 1.2 + 0.7 * level, 0.4 + 0.12 * level, dustTone)
	grow("Ring", x, floor + 0.05, z, Vector3.new(2, 0.1, 2), Vector3.new(5 + 4 * level, 0.1, 5 + 4 * level), 0.3, 0.3, 0.12, 0.38, if level >= 3 then glow else dustTone, if level >= 3 then NEON else PLASTIC)
	if level >= 2 then
		fan(4 + 6 * level, x, floor, z, 7 + 2.5 * level, 0.8 + 0.15 * level, mixed)
		cracks(if level >= 5 then 12 elseif level >= 3 then 8 else 4, x, floor, z, 1.5 + 1.3 * level, 0.4 + 0.12 * level, 0.2 + 0.07 * level, 0.6 + 0.3 * level, glow, 2.1)
	end
	if level == 2 then
		crackRing("Brick1", 8, x, floor, z, 2.5, 1.6, 0.25, 0, 1.6, lane, 0.5)
	elseif level >= 3 then
		-- floor bricks around the pit jump up, tilt and settle: one ring at level 3, two at level 4, three (out to 14 studs) at level 5
		crackRing("Brick2", 10, x, floor, z, 4.5, 2.2, 0.4, 0, stay, lane, 0.35)
		if level >= 4 then
			crackRing("Brick2", 14, x, floor, z, 9, 3, 0.55, 0.05, stay, mixed, 0.5)
			-- batch NB2: the dome is only a thin shell that is gone in 0.25 s; the light of the landing is a bright ring that runs out
			-- over the floor (the ball is never covered)
			grow("Dome", x, floor, z, Vector3.new(10, 5, 10), Vector3.new(30 * k, 15 * k, 30 * k), 0.22, 0.95, 0.04, 0.25, glow, NEON)
			grow("Ring", x, floor + 0.08, z, Vector3.new(4, 0.25, 4), Vector3.new(34 * k, 0.25, 34 * k), 0.25, 0.1, 0.08, 0.3, glow, NEON)
			-- the tall dust only on the strong landings, and only after the ball has been seen flat in its pit
			local col = grow("Column", x, floor, z, Vector3.new(3, 0.5, 3), Vector3.new(6, 9 * k, 6), 0.5, 0.6, 0.15, 0.7, dustTone, PLASTIC)
			col.delay = 0.14
		end
		if level >= 5 then
			crackRing("Brick2", 18, x, floor, z, 14, 3.6, 0.6, 0.1, stay, lane, 0.6)
			-- energy column; batch NB2: it stands 7 studs AHEAD of the ball (it used to stand on the ball and hide it)
			local beam = grow("Column", x + dir.X * 7, floor, z + dir.Z * 7, Vector3.new(4, 60, 4), Vector3.new(0.5, 60, 0.5), 0.9, 0.2, 0.5, 1, glow, NEON)
			beam.delay = 0.25
			local side = Vector3.new(dir.Z, 0, -dir.X)
			for i = 1, COUNT.Pillar do -- brick pillars rise one after another ahead of the ball, then topple
				local at = Vector3.new(x, 0, z) + dir * (3 * i + 4) + side * (if i % 2 == 0 then 4 else -4)
				local it = take("Pillar")
				it.mode = PILLAR
				it.x0, it.y0, it.z0 = math.round(at.X), floor, math.round(at.Z)
				it.delay, it.life = 0.04 * i, 0.9 + 0.03 * i
				it.yaw = CFrame.Angles(0, math.rad(90 * rng:NextInteger(0, 3)), 0)
				it.lean = rnd(0.5, 0.8) * (if i % 2 == 0 then 1 else -1)
				it.part.Color = lane[1 + i % 2]
				it.part.Transparency = 0
			end
		end
	end
	if not UIMotion.reduced then
		BallSim.impulse(({ 0.15, 0.3, 0.5, 0.8, 1.3 })[level], 0, 0, 0) -- the hit-stop and the camera of the landing are BallSim's
	end
	ensureLoop()
end

local function clearAll()
	for i = #active, 1, -1 do
		local it = active[i]
		if it.on then
			release(it)
		end
		it.part.CFrame = FAR
		active[i] = nil
	end
end

local function update(dt: number)
	local oz = Lane.originZ
	local shifted = oz ~= lastOrigin
	lastOrigin = oz
	local n = 0
	for i = #active, 1, -1 do
		local it = active[i]
		local cf: CFrame? = nil
		local done = not it.on
		if not done then
			it.t += dt
			local t = math.max(it.t - it.delay, 0)
			if it.mode == BALL then
				if not it.landed then
					local y = it.y0 + it.vy * t - 0.5 * G * t * t
					if t > 0.05 and it.vy - G * t < 0 and y <= it.rest then
						it.landed = true
						it.tl = t
						it.xl, it.zl = it.x0 + it.vx * t, it.z0 + it.vz * t
						it.landRot = it.yaw * CFrame.fromAxisAngle(it.axis, it.spin * t)
						it.life = math.max(it.life, t + 0.1)
					else
						cf = CFrame.new(it.x0 + it.vx * t, y, it.z0 + it.vz * t - oz) * it.yaw * CFrame.fromAxisAngle(it.axis, it.spin * t)
					end
				end
				if it.landed then
					local since = t - it.tl
					local sink = math.max(t - it.life, 0)
					if sink > 0.6 then
						done = true
					elseif since > 0.15 and sink == 0 and it.still and not shifted then
						cf = nil -- lying still: nothing to move
					else
						it.still = since > 0.15 and sink == 0
						cf = CFrame.new(it.xl, it.rest - sink * 3, it.zl - oz) * it.landRot:Lerp(it.restCF, math.clamp(since / 0.12, 0, 1))
					end
				end
			elseif it.mode == GROW then
				if it.t < it.delay then
					cf = nil
				elseif t >= it.life then
					done = true
				else
					local u = 1 - math.clamp(t / it.growT, 0, 1)
					local size = it.s0:Lerp(it.s1, 1 - u * u * u)
					local k = (1 - math.exp(-3 * t)) / 3
					local part = it.part
					part.Size = size
					part.Transparency = if t < it.fadeAt then it.a0 else it.a0 + (1 - it.a0) * (t - it.fadeAt) / math.max(it.life - it.fadeAt, 1e-3)
					local out = it.r0 + size.Z / 2
					cf = CFrame.new(it.x0 + it.vx * k + it.ox * out, it.y0 + it.vy * k + (if it.base then size.Y / 2 else 0), it.z0 + it.vz * k + it.oz * out - oz) * it.rot
				end
			else -- PILLAR: shoots out of the floor, stands, then topples and sinks
				local y, lean = it.y0 - 2.05, 0
				if t < 0.14 then
					local u = t / 0.14 - 1
					y += 3.85 * (1 + 2.2 * u * u * u + 1.2 * u * u)
				elseif t < it.life then
					y += 3.85
				else
					local u = (t - it.life) / 0.7
					y += 3.85 - 5.5 * u * u
					lean = it.lean * u * u
					done = u >= 1
				end
				cf = CFrame.new(it.x0, y, it.z0 - oz) * it.yaw * CFrame.Angles(lean, 0, lean * 0.4)
			end
		end
		if done then
			if it.on then
				release(it)
			end
			cf = FAR
			active[i] = active[#active]
			active[#active] = nil
		end
		if cf then
			n += 1
			moveParts[n], moveCFs[n] = it.part, cf
		end
	end
	for i = n + 1, #moveParts do
		moveParts[i], moveCFs[i] = nil, nil
	end
	if n > 0 then
		workspace:BulkMoveTo(moveParts, moveCFs, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

function ensureLoop()
	if conn then
		return
	end
	conn = RunService.RenderStepped:Connect(function(dt: number)
		local live = BallSim.Live
		if live.kick ~= kickSeen then -- a new kick: the lane was rebuilt, the pieces of the last kick go back to the pool
			kickSeen = live.kick
			clearAll()
		end
		if workspace:GetAttribute("KKE_Pause") == true then -- [DEV] the show is frozen for a picture: the pieces wait too
			return
		end
		local slow = workspace:GetAttribute("KKE_Slow")
		local sdt = (if typeof(slow) == "number" then dt * math.clamp(slow, 0.1, 1) else dt) * BallSim.landRate -- batch NB2: slow motion of a strong landing
		local t0 = os.clock()
		-- rolling: a trail of small dust cubes behind the ball
		if live.active and live.ground and live.speed > 14 and sdt > 0 then
			rollClock += sdt
			if rollClock > 0.07 then
				rollClock = 0
				dust(live.x + rnd(-0.4, 0.4), live.floor + 0.25, live.zr - 0.5, rnd(-1.5, 1.5), rnd(1, 3), -2, 0.3, 0.8, 0.35, DUST)
			end
		end
		update(sdt)
		worstCpu = math.max(worstCpu, (os.clock() - t0) * 1000)
		worstFrame = math.max(worstFrame, dt * 1000)
		if #active == 0 and not live.active and conn then
			conn:Disconnect()
			conn = nil
			workspace:SetAttribute("KKE_ImpactBusy", busy)
			workspace:SetAttribute("KKE_ImpactCpuMs", math.floor(worstCpu * 100) / 100)
			workspace:SetAttribute("KKE_ImpactFrameMs", math.floor(worstFrame * 10) / 10)
		end
	end)
end

local function levelOf(info: any): number
	if typeof(info.secretTier) == "number" and info.secretTier > 0 then
		return 5
	end
	local marks = 0
	while marks < Econ.WallCount and KickSim.wallZ(marks + 1) <= info.serverDistance do
		marks += 1
	end
	local level = if marks < 3 then 1 elseif marks < 7 then 2 elseif marks < 12 then 3 else 4
	if info.timing == "PERFECT" then
		level += 1
	elseif info.timing == "MISS" then
		level -= 1
	end
	if info.special then
		level += 1
	end
	return math.clamp(level, 1, 5)
end

-- plays the impact of `level` at lane position (x, floor, real z); dir = flat direction of the ball
function ImpactFX.play(level: number, x: number, floor: number, z: number, dir: Vector3, trail: Color3, zone: number, speed: number?)
	if not ready then
		return
	end
	local carry = math.min(speed or 0, 200)
	fx, fz = dir.X, dir.Z
	cx, cz = fx * carry, fz * carry
	local zoneTint = if BrickLane.on() then WHITE else (ZoneData.Zones[math.clamp(zone, 1, #ZoneData.Zones)] or ZoneData.Zones[1]).ground
	local lane = { tint(LANE[1], zoneTint), tint(LANE[2], zoneTint) }
	local mixed = { lane[1], lane[2], EARTH[1], EARTH[2] }
	local dustTone = tint(DUST, zoneTint)
	local shake, fov, stop = 0, 0, 0
	if level <= 1 then
		ringOfDust(6, x, floor, z, 1.6, 0.5, dustTone)
		grow("Ring", x, floor + 0.05, z, Vector3.new(1, 0.08, 1), Vector3.new(6, 0.08, 6), 0.3, 0.3, 0.12, 0.35, dustTone, PLASTIC)
	elseif level == 2 then
		brickRing("Brick1", 8, x, floor, z, 2, 3, 2.5, 0.25, 0, 1.4, lane, 0.5, 0.4)
		ringOfDust(8, x, floor, z, 3.2, 0.7, dustTone)
		grow("Ring", x, floor + 0.05, z, Vector3.new(1, 0.12, 1), Vector3.new(8, 0.12, 8), 0.3, 0.3, 0.12, 0.38, dustTone, PLASTIC)
		cracks(4, x, floor, z, 2.5, 0.5, 0.25, 0.8, trail)
		shake = 0.18
	elseif level == 3 then
		grow("Dirt", x, floor + 0.01, z, Vector3.new(1, 0.1, 1), Vector3.new(7, 0.1, 7), 0.08, 0, 3, 3.6, PIT, PLASTIC)
		brickRing("Brick2", 10, x, floor, z, 3, 2.4, 1.2, 0.4, 0, 3, lane, 0.3, 0.08)
		chips(14, x, floor, z, 11, 0.9, mixed)
		cracks(8, x, floor, z, 5, 0.8, 0.45, 1.2, trail)
		grow("Ring", x, floor + 0.1, z, Vector3.new(2, 0.2, 2), Vector3.new(20, 0.2, 20), 0.35, 0.2, 0.15, 0.4, trail, NEON)
		grow("Column", x, floor, z, Vector3.new(2, 0.5, 2), Vector3.new(4.5, 8, 4.5), 0.5, 0.45, 0.15, 0.7, dustTone, PLASTIC)
		ringOfDust(6, x, floor, z, 3.5, 0.9, dustTone)
		shake, stop = 0.4, 2 / 60
	else
		local k = if level >= 5 then 1.5 else 1
		local hold = 4
		grow("Dirt", x, floor + 0.01, z, Vector3.new(1, 0.1, 1), Vector3.new(14 * k, 0.1, 14 * k), 0.08, 0, hold + 0.5, hold + 1.1, PIT, PLASTIC)
		brickRing("Brick2", math.round(10 * k), x, floor, z, 5 * k, 3.5, 3, 0.85, 0, hold, mixed, 0.5, 0.12)
		brickRing("Brick2", math.round(14 * k), x, floor, z, 9 * k, 5.5, 4, 0.9, 0.05, hold, lane, 0.6, 0.2)
		for ring = 1, 3 do -- the wave: bricks jump out of the floor and drop back into it, further out a moment later
			local r = (9 + ring * 11 / 3) * k
			brickRing("Brick1", math.round(8 * k), x, floor, z, r, 1.2 + 0.3 * k, 0, 0, (r - 9 * k) / 45, 0, lane, 0.25, 0)
		end
		chips(math.round(30 * k * k * 0.9), x, floor, z, 14 * k, if level >= 5 then 1.5 else 1, mixed)
		cracks(if level >= 5 then 12 else 8, x, floor, z, 7 * k, 0.9 * k, 0.5 * k, if level >= 5 then 2 else 1.5, trail)
		grow("Ring", x, floor + 0.1, z, Vector3.new(2, 0.25, 2), Vector3.new(28 * k, 0.25, 28 * k), 0.35, 0.2, 0.15, 0.42, trail, NEON)
		grow("Dome", x, floor, z, Vector3.new(4, 2, 4), Vector3.new(32 * k, 16 * k, 32 * k), 0.4, 0.82, 0.1, 0.48, trail, NEON)
		ringOfDust(10, x, floor, z, 5 * k, 1.2 * k, dustTone)
		shake, fov, stop = 0.8, 4, 0.06
		if level >= 5 then
			grow("Column", x, floor, z, Vector3.new(2, 1, 2), Vector3.new(7, 10, 7), 0.5, 0.45, 0.2, 0.8, dustTone, PLASTIC)
			grow("Column", x, floor, z, Vector3.new(6, 60, 6), Vector3.new(0.6, 60, 0.6), 0.9, 0.15, 0.5, 1, trail, NEON) -- energy column
			grow("Dome", x, floor, z, Vector3.new(3, 1.5, 3), Vector3.new(22, 11, 22), 0.12, 0.35, 0.05, 0.2, WHITE, NEON) -- white flash
			-- brick pillars rise one after another along the ball direction (30 studs), then topple
			local side = Vector3.new(dir.Z, 0, -dir.X)
			for i = 1, COUNT.Pillar do
				local at = Vector3.new(x, 0, z) + dir * (3 * i + 1) + side * (if i % 2 == 0 then 3.5 else -3.5)
				local it = take("Pillar")
				it.mode = PILLAR
				it.x0, it.y0, it.z0 = math.round(at.X), floor, math.round(at.Z)
				it.delay, it.life = 0.04 * i, 0.9 + 0.03 * i
				it.yaw = CFrame.Angles(0, math.rad(90 * rng:NextInteger(0, 3)), 0)
				it.lean = rnd(0.5, 0.8) * (if i % 2 == 0 then 1 else -1)
				it.part.Color = lane[1 + i % 2]
				it.part.Transparency = 0
			end
			shake, fov, stop = 1.4, 8, 0.1
		end
	end
	if not UIMotion.reduced then
		local linger = ImpactFX.Linger
		KickProbe.event("landFx")
		BallSim.impulse(shake, fov, stop, if linger then (linger :: { number })[math.clamp(level, 1, 5)] else 0) -- during the hit-stop the ball and the camera stand still while the effect keeps moving
	end
	ensureLoop()
end

local function onContact(info: any)
	if not ready then
		return
	end
	local floor = info.position.Y
	local z = info.position.Z + Lane.originZ
	local x = info.position.X
	if info.kind == "stop" then
		if info.noBounce then -- batch NB1: the landing itself was the stop (no puff over the ball)
			return
		end
		cx, cz = 0, 0
		ringOfDust(5, x, floor, z, 1.2, 0.45, DUST)
		ensureLoop()
		return
	elseif info.kind ~= "ground" then
		return
	end
	if info.index <= 1 then
		kickLevel = forced or (if info.noBounce and info.impactLevel then info.impactLevel else levelOf(info))
		forced = nil
	end
	local level = math.max(kickLevel - math.max(info.index - 1, 0), 1)
	local curl = info.curl or 0
	local dir = if typeof(info.direction) == "Vector3" then info.direction else Vector3.zAxis
	local zone = ZoneData.zoneAt(info.distance, info.world or 1)
	if BallSim.Live.kick ~= kickSeen then
		kickSeen = BallSim.Live.kick
		clearAll()
	end
	worstCpu, worstFrame = 0, 0
	local t0 = os.clock()
	local tone = TRAIL[if curl > 0 then 2 elseif curl < 0 then 3 else 1]
	if info.noBounce then -- batch NB1: level by the real landing speed
		land(level, x, floor, z, dir, ImpactFX.crackColor(info, tone), zone, info.horizontalSpeed or 0)
	else
		ImpactFX.play(level, x, floor, z, dir, tone, zone, info.horizontalSpeed)
	end
	impacts += 1
	workspace:SetAttribute("KKE_LastImpact", ("%d L%d #%d spawn=%.2fms busy=%d/%d"):format(impacts, level, info.index, (os.clock() - t0) * 1000, busy, total))
	workspace:SetAttribute("KKE_ImpactBusy", busy)
	workspace:SetAttribute("KKE_ImpactClock", os.clock())
	if onLevel then
		onLevel(level, info.index)
	end
end

-- dev (/kk impact n): the next kick's first ground contact plays this level
function ImpactFX.force(level: number)
	forced = math.clamp(math.floor(level), 1, 5)
end

-- dev (/kk impact test): 20 impacts in a row (levels 5 to 1, four times) in front of the kick line, one every 0.25 s, so they overlap and the
-- pools run dry; then waits for the pool to be whole again. Result in workspace attribute KKE_ImpactTest.
function ImpactFX.selfTest()
	if not ready then
		workspace:SetAttribute("KKE_ImpactTest", "FAIL: pool not ready")
		return
	end
	task.spawn(function()
		workspace:SetAttribute("KKE_ImpactTest", "running")
		worstCpu, worstFrame = 0, 0
		local peak, spawnMs = 0, 0
		for i = 1, 20 do
			local t0 = os.clock()
			ImpactFX.play(5 - (i - 1) % 5, (i % 3 - 1) * 8, 0.2, Lane.originZ + 40 + (i % 4) * 12, Vector3.zAxis, TRAIL[i % 3 + 1], 1 + i % 10, 120)
			if onLevel then -- with its sound, as on a real ground contact
				onLevel(5 - (i - 1) % 5, 1)
			end
			spawnMs = math.max(spawnMs, (os.clock() - t0) * 1000)
			peak = math.max(peak, busy)
			task.wait(0.25)
		end
		local t0 = os.clock()
		while #active > 0 and os.clock() - t0 < 12 do
			task.wait(0.1)
		end
		local far = 0
		for _, pool in pairs(pools) do
			for _, it in ipairs(pool.items) do
				if it.part.Position.Y < -500 and not it.on then
					far += 1
				end
			end
		end
		workspace:SetAttribute("KKE_ImpactTest", ("%s: 20 impacts, peak busy %d/%d, after: busy %d, parked %d/%d, worst spawn %.2f ms, worst update %.2f ms, worst frame %.1f ms"):format(
			if busy == 0 and far == total then "PASS" else "FAIL", peak, total, busy, far, total, spawnMs, worstCpu, worstFrame))
	end)
end

function ImpactFX.stats(): (number, number)
	return busy, total
end

-- builds the pool once (a few pieces per frame) and starts listening. played(level, index) is called for every ground impact (sound).
function ImpactFX.init(played: ((number, number) -> ())?)
	onLevel = played
	task.spawn(function()
		local templates = ReplicatedStorage:WaitForChild("KK_ImpactFX", 10)
		if not templates then
			return -- no templates in this place: BallSim keeps its old touchdown dust
		end
		local folder = Instance.new("Folder")
		folder.Name = "KKE_ImpactFX"
		folder.Parent = workspace
		local made = 0
		for kind, count in pairs(COUNT) do
			local tpl = templates:FindFirstChild("FX" .. kind)
			if not tpl or not tpl:IsA("BasePart") then
				warn("ImpactFX: template missing: FX" .. kind)
				return
			end
			local list = {}
			local hide = if kind == "Brick1" or kind == "Brick2" or kind == "Pillar" or kind == "Chip" then 0 else 1
			for _ = 1, count do
				local p = tpl:Clone()
				p.Anchored = true
				p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
				p.Transparency = hide
				p.CFrame = FAR
				p.Parent = folder
				table.insert(list, { part = p, on = false, rest0 = hide, t = 0, delay = 0 })
				made += 1
				if made % 30 == 0 then
					task.wait()
				end
			end
			pools[kind] = { items = list, i = 0 }
		end
		total = made
		ready = true
		workspace:SetAttribute("KKE_ImpactBusy", 0)
		workspace:SetAttribute("KKE_ImpactPool", total)
		BallSim.Contact:Connect(onContact)
	end)
end

return ImpactFX
