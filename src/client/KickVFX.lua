--!strict
-- Client-side kick effects, SEPARATE from the animation: they only follow the kicking foot (RightFoot), ball position, contact frame and level.
-- Parameters follow blender/kick_vfx_v4_report.json. Hit-stop is only a client-side freeze of a few frames, it does not change the server result.
--   weak     (MISS timing): almost no effect
--   normal  (OK, GOOD):    2-frame hit-stop, white flash, 1 small shock ring, speed lines, ball squash 0.7
--   perfect (PERFECT):     7-frame hit-stop, ball squash 0.5 + spin in place, twisting air rings, slight background dim, then muzzle smoke,
--                          strong flash, 3 shock rings along the flight direction, flying dirt chunks, stronger camera shake
local VfxKit = require(script.Parent.VfxKit)
local PowerFX = require(script.Parent.PowerFX)

local KickVFX = {}
KickVFX.color = nil :: Color3? -- set by init.client on release (the meter colour); nil = white ring

local WHITE, BLUE, GOLD = Color3.new(1, 1, 1), Color3.fromRGB(143, 216, 255), Color3.fromRGB(255, 197, 49)
KickVFX.Params = {
	weak = { hitStop = 1 / 30, squash = 0.88, flash = 0.5, rings = 0, ringR = 0, lines = 0, charge = 6, shake = 0 },
	-- batch AD1: every real kick freezes 0.06 s on contact; the contact effect is compact (nothing between the camera and the kicker)
	normal = { hitStop = 0.06, squash = 0.7, flash = 1.0, rings = 1, ringR = 2.5, lines = 3, charge = 22, shake = 0.3 },
	-- batch J: GOOD has no freeze, shake is half of Perfect. PERFECT: 0.05 s freeze, ball squash 0.72, DOUBLE SHOCK RING offset by 0.06 s
	good = { hitStop = 0.06, squash = 0.8, flash = 1.2, rings = 1, ringR = 3.0, lines = 3, charge = 30, shake = 0.5 },
	perfect = { hitStop = 0.06, squash = 0.72, flash = 1.6, rings = 2, ringR = 3.6, lines = 3, charge = 55, shake = 1.0, dim = 0.22, smoke = 26, dirt = 5 },
}

function KickVFX.levelOf(tier: string): string
	return if tier == "PERFECT" then "perfect" elseif tier == "MISS" then "weak" elseif tier == "GOOD" then "good" else "normal"
end

-- speed lines: a few bright bars shoot along the ball direction then fade
local W3 = if VfxKit.Style3 then 3 else 1 -- style v1: the wind streaks are chunky curved meshes, three times as thick
local function speedLines(pos: Vector3, dir: Vector3, count: number, length: number)
	local a, b = VfxKit.perp(dir)
	for i = 1, count do
		local ang = i / count * math.pi * 2
		local off = (a * math.cos(ang) + b * math.sin(ang)) * (0.5 + math.random() * 0.6)
		local p = VfxKit.mesh("WindStreak", if i % 2 == 0 then BLUE else WHITE, Enum.Material.Neon, 0) -- 4-sided cone mesh made in Blender
		p.Size = Vector3.new(0.12 * W3, length, 0.12 * W3)
		local t, life = 0, 0.22 + math.random() * 0.08
		VfxKit.run(function(dt)
			t += dt
			local u = math.min(t / life, 1)
			local centre = pos + off + dir * (1 + u * length * 1.6)
			p.CFrame = VfxKit.alongY(centre, dir)
			p.Transparency = u
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- Start tracking one kick. Returns a table: step(u) called every frame during the run-up (u = t / strike),
-- impact(ballPos, dir) when the foot touches the ball (returns hitStop, squash), release(ballPos, dir) when the hit-stop ends, stop().
-- aura: equipped Chi tier (0 = none): the wind swirling around the foot and the shin streaks are tinted with that Chi colour.
function KickVFX.begin(character: Model, tier: string, aura: number?)
	local level = KickVFX.levelOf(tier)
	local BLUE, WHITE = PowerFX.colors(aura or 0) -- primary / secondary Chi colour (no Chi: white)
	if (aura or 0) == 0 then
		BLUE, WHITE = Color3.new(1, 1, 1), Color3.fromRGB(205, 228, 255)
	end
	local P = KickVFX.Params[level]
	local foot = character:FindFirstChild("RightFoot") :: BasePart?
	local shin = character:FindFirstChild("RightLowerLeg") :: BasePart?
	-- Charge wind around the foot and shin streaks: Blender cone MESHES (like charge_wind / foot_streaks in build_kick_vfx_v4.py),
	-- the wind wisps follow the foot and stretch against the foot's travel direction; no Roblox particles or Trails any more.
	local windCount = if level == "perfect" then 12 elseif level == "weak" then 2 else 6
	local streakCount = if level == "perfect" then 5 elseif level == "weak" then 0 else 3
	local wind, streaks = table.create(windCount), table.create(streakCount)
	for i = 1, windCount do
		wind[i] = VfxKit.mesh("WindStreak", if i % 4 == 0 and level == "perfect" then GOLD else BLUE, Enum.Material.Neon, 1)
	end
	for i = 1, streakCount do
		streaks[i] = VfxKit.mesh("WindStreak", if i % 2 == 0 then BLUE else WHITE, Enum.Material.Neon, 1)
	end
	local lastFoot: Vector3? = nil
	local footVel = Vector3.zAxis
	local clock = 0
	local stopped = false
	local ringed = false
	local fx = {}

	local function hideCharge()
		for _, p in ipairs(wind) do
			p.Transparency = 1
		end
		for _, p in ipairs(streaks) do
			p.Transparency = 1
		end
	end

	function fx.step(u: number)
		if stopped or not foot then
			return
		end
		local w = math.clamp((u - 0.55) / 0.35, 0, 1) -- charge builds up during the run, without stopping
		clock += 1
		local pos = foot.Position
		if lastFoot then
			local step = pos - lastFoot
			if step.Magnitude > 0.02 then
				footVel = step.Unit
			end
		end
		lastFoot = pos
		local a, b = VfxKit.perp(footVel)
		local size = if level == "perfect" then 0.11 else 0.08
		for i, p in ipairs(wind) do -- wind wisps swirl around the foot, tails trailing against the foot's travel direction
			if w > 0.02 then
				local ang = clock * 0.5 + i * 2.4
				local rad = (0.35 + 0.25 * math.sin(clock * 0.3 + i)) * (1.3 - 0.5 * w)
				local len = 0.5 + 0.9 * w
				local centre = pos + (a * math.cos(ang) + b * math.sin(ang)) * rad - footVel * (len * 0.5 + 0.1 * i % 0.5)
				p.Size = Vector3.new(size, len, size)
				p.CFrame = VfxKit.alongY(centre, footVel)
				p.Transparency = 0.9 - 0.75 * w
			else
				p.Transparency = 1
			end
		end
		if shin then -- short streaks along the shin during the swing
			local on = u > 0.7
			for i, p in ipairs(streaks) do
				if on then
					local len = 1.2 + 0.5 * i
					local at = shin.Position + (a * math.cos(i * 2.1) + b * math.sin(i * 2.1)) * 0.3 - footVel * len * 0.5
					p.Size = Vector3.new(0.09 * W3, len, 0.09 * W3)
					p.CFrame = VfxKit.alongY(at, footVel)
					p.Transparency = 0.25
				else
					p.Transparency = 1
				end
			end
		end
		if foot and not ringed and u > 0.78 and level ~= "weak" then -- thin air ring around the foot
			ringed = true
			VfxKit.ring(function()
				return foot.Position
			end, Vector3.yAxis, 0.3, if level == "perfect" then 1.9 else 1.1, 0.32, BLUE, 0.07, 12)
		end
	end

	function fx.impact(ballPos: Vector3, dir: Vector3): (number, number)
		hideCharge()
		VfxKit.flash(ballPos - dir * 0.6, P.flash, 0.1)
		if level == "perfect" then
			VfxKit.dim(P.dim, P.hitStop)
			for i = 1, 2 do -- twisting air rings around the ball during the squash
				VfxKit.ring(ballPos, (dir + Vector3.new(0, 0.5 * (i - 1.5), 0)).Unit, 1.1 + 0.25 * i, 1.5 + 0.3 * i, P.hitStop, if i == 1 then GOLD else BLUE, 0.07, 12)
			end
		end
		return P.hitStop, P.squash
	end

	function fx.release(ballPos: Vector3, dir: Vector3)
		local ringColor = KickVFX.color or WHITE -- batch AD1: the shock ring carries the colour of the power level reached on the meter
		for i = 1, P.rings do -- shock rings lined up along the flight direction
			task.delay((i - 1) * 0.06, function()
				VfxKit.ring(ballPos + dir * (i - 1) * 2.2, dir, 0.4, P.ringR * (1 - 0.18 * (i - 1)), 0.3, if i == 1 then ringColor else ringColor:Lerp(WHITE, 0.5), 0.14)
			end)
		end
		if P.lines > 0 then
			speedLines(ballPos, dir, P.lines, if level == "perfect" then 6.5 else 3.8)
		end
		if level ~= "weak" then -- batch AD1: 6 to 8 SMALL dust puffs (at most 1.2 studs) fanning out low over the ground on the far side of the ball
			local a, _b = VfxKit.perp(dir)
			local n = if level == "perfect" then 8 else 6
			local feet = Vector3.new(ballPos.X, ballPos.Y - 0.55, ballPos.Z)
			for i = 1, n do
				local ang = math.rad(-70 + 140 * (i - 1) / (n - 1))
				local way = (dir * math.cos(ang) + a * math.sin(ang) + Vector3.new(0, 0.18, 0)).Unit
				VfxKit.blobs(feet + way * 0.6, way, 1, 9 + math.random() * 5, 0.55 + math.random() * 0.25, 0.45, Color3.fromHex("FFF8EA"), 6)
			end
		end
		if level == "perfect" then
			VfxKit.flash(ballPos, P.flash * 1.2, 0.14, Color3.fromRGB(255, 246, 216))
			VfxKit.stars(ballPos, 6, 16, 0.8, 0.8) -- style v1: golden stars pop out of a Perfect kick
			for _ = 1, P.dirt do -- flying dirt / grass chunks
				local s = 0.12 + math.random() * 0.2
				local p = VfxKit.mesh("DirtChunk", Color3.fromRGB(110, 127, 78), Enum.Material.Grass, 0) -- dirt chunk mesh made in Blender
				p.Size = Vector3.new(s, s * 1.6, s)
				local vel = (dir * 0.6 + Vector3.new(math.random() - 0.5, 0.6 + math.random() * 0.8, math.random() - 0.5)).Unit * (10 + math.random() * 12)
				VfxKit.debris(p, nil, ballPos - Vector3.new(0, 0.5, 0), vel, Vector3.new(math.random(), math.random(), math.random()) * 12, 1.1, 0.2)
			end
		end
	end

	function fx.stop()
		if stopped then
			return
		end
		stopped = true
		for _, p in ipairs(wind) do
			VfxKit.free(p)
		end
		for _, p in ipairs(streaks) do
			VfxKit.free(p)
		end
	end

	fx.shake = P.shake
	return fx
end

return KickVFX
