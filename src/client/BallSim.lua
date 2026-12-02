-- Plays one kick on the client (rule V3, batch V). The SERVER decides where the ball stops (KickSim.resolveKick);
-- this module only replays that result and never decides anything.
--
-- Along the lane: constant deceleration, v(d) = sqrt(v0^2 - 2 * Decel * d), so the ball stops exactly at the server distance.
-- Vertical: a gravity-style arc, then 2 to 4 bounces of decreasing height, then a roll. Very long kicks are fast-forwarded evenly (outcome.scale).
-- A kick that reaches The Wall slams into it in the air: the wall shakes, dust bursts, the ball rebounds a short way and drops.
--
-- Floating origin: the real distance d is a double; ball, camera and marks are drawn at z = d - Lane.originZ (always near the origin).
-- Camera (batch V step 5): the kick camera framing is HELD for CAM_HOLD seconds so the ball is seen leaving the frame,
-- only then does it blend to the chase camera behind the ball.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE.Econ)
local KickSim = require(KKE.KickSim)
local Lane = require(script.Parent.Lane)
local ShotPath = require(script.Parent.ShotPath)
local BallTrail = require(script.Parent.BallTrail)
local Stands = require(script.Parent.Stands)
local BallFlightVFX = require(script.Parent.BallFlightVFX)
local ItemKit = require(KKE.ItemKit)
local PowerFX = require(script.Parent.PowerFX)
local UIMotion = require(script.Parent.UIMotion)
local VfxKit = require(script.Parent.VfxKit)
local MapKit = require(KKE.MapKit)

local BallSim = {}
local distEvent = { z = 0, wall = 1, v = 0 }
-- CAMERA (batch AD1): on contact the camera pulls back behind the kicker (CAM_PULL seconds, FOV 70 -> 80), then it is "kicked away" with the ball:
-- it accelerates to the chase view (CAM_BLEND seconds, ease-in) and stays STRAIGHT behind the ball on the lane axis (no yaw, level horizon),
-- 12 to 16 studs back, 3.5 above, looking a little ahead of the ball; FOV up to 90 with speed.
local CAM_PULL = 0.2
local CAM_BLEND = 0.55
local DUST = Color3.fromHex("FFF8EA")
local DIRT = Color3.fromHex("8E4E25")

local function slowRate(): number
	local s = workspace:GetAttribute("KKE_Slow")
	return if typeof(s) == "number" then math.clamp(s, 0.1, 1) else 1
end

local function makeBall(pos: Vector3): (any, any)
	-- the ball is the Blender-made mesh of the ball tier the player has equipped
	local tier = game:GetService("Players").LocalPlayer:GetAttribute("Ball")
	local ball = ItemKit.clone(("Ball_%d"):format(if typeof(tier) == "number" then math.clamp(tier, 0, 6) else 0), nil)
	ball.Name = "KKEBall"
	local base = ball.Size
	ball.Anchored = true -- moved by script every frame
	ball.CanCollide, ball.CanQuery, ball.CanTouch = false, false, false
	ball.Position = pos
	ball.Parent = Lane.root
	local mesh = setmetatable({}, { -- squash / stretch: setting mesh.Scale changes the MeshPart's Size
		__newindex = function(_, key, value)
			if key == "Scale" and ball.Parent then
				ball.Size = base * value
			end
		end,
	})
	return ball, mesh
end

-- VERTICAL PROFILE of the forward leg: list of arcs { d0, d1, apex } over the distance; between the last arc and the end the ball rolls.
-- A wall kick ends in the middle of its last arc, so the ball meets The Wall in the air.
function BallSim.arcs(total: number, hitsWall: boolean): { { d0: number, d1: number, apex: number } }
	local count = if total < 150 then 2 elseif total < 800 then 3 else 4 -- bounces after the first arc
	local apex = math.clamp(total * 0.07, 1.6, if hitsWall then 20 else 14)
	local first = 0.5
	local rest = 0.38
	local arcs = { { d0 = 0, d1 = total * first, apex = apex } }
	local weights, sum = {}, 0
	for i = 1, count do
		weights[i] = 0.5 ^ (i - 1)
		sum += weights[i]
	end
	local at = total * first
	for i = 1, count do
		local len = total * rest * weights[i] / sum
		apex *= 0.42
		table.insert(arcs, { d0 = at, d1 = at + len, apex = math.max(apex, 0.35) })
		at += len
	end
	if hitsWall then -- stretch the profile so the ball is at the top of its last arc when it reaches The Wall
		local last = arcs[#arcs]
		local mid = (last.d0 + last.d1) / 2
		local k = total / mid
		for _, a in ipairs(arcs) do
			a.d0 *= k
			a.d1 *= k
		end
		last.apex = math.max(last.apex, 5)
	end
	return arcs
end

local function heightAt(arcs: { { d0: number, d1: number, apex: number } }, d: number): number
	for _, a in ipairs(arcs) do
		if d >= a.d0 and d < a.d1 then
			local u = (d - a.d0) / (a.d1 - a.d0)
			return a.apex * 4 * u * (1 - u)
		end
	end
	return 0
end

-- outcome: the table from KickSim.resolveKick. plan: horizontal path (ShotPath) plus camera / VFX hints.
-- onEvent(kind, data): "speed" { scale } | "mark" { n, first } | "bounce" { n } | "theWall" { first } | "dist" { z, wall, v }
function BallSim.run(startPos: Vector3, outcome: any, plan: any, onEvent: (string, any) -> ())
	local F = Balance.Flight
	local camera = workspace.CurrentCamera
	local ball, ballMesh = makeBall(startPos)
	local trailUpdate, trailClear = BallTrail.attach(ball, F.BallRadius, plan.curl, plan.perfect == true)
	local flightUpdate, flightDestroy = BallFlightVFX.attach(ballMesh, F.BallRadius)
	local power = if plan.power ~= nil then PowerFX.attach(plan.power) else nil -- Special Move: the 3D power meshes follow the ball
	local groundY = 0.2 + F.BallRadius
	local decel = Econ.Decel
	local scale = outcome.scale
	onEvent("speed", { scale = scale })

	-- the kick spot is at d = 0 but the ball starts a little off it (startPos.Z): bend the first stretch linearly so mark 1 stays where it is
	local first = KickSim.wallZ(1)
	local function toZ(d: number): number
		if d >= first then
			return d
		end
		return startPos.Z + d * (first - startPos.Z) / first
	end

	local firstMark = {}
	for _, n in ipairs(outcome.firsts or {}) do
		firstMark[n] = true
	end
	local legIndex = 1
	local leg = outcome.legs[1]
	local total = leg.d1
	local arcs = BallSim.arcs(total, leg.result == "wall")
	local arcIndex = 1
	local d = leg.d0
	local passed = 0 -- marks passed so far in this kick
	local function speedAt(): number
		return math.sqrt(math.max(leg.v0 * leg.v0 - 2 * decel * math.abs(d - leg.d0), 0))
	end
	local v = speedAt()
	local seg = ShotPath.segment(plan, startPos.X, startPos.Z, math.max(total, startPos.Z + 50))
	local x, y = startPos.X, startPos.Y
	local impactY, reboundLen = 0, 1
	local spinAngle = 0
	local elapsed, shake = 0, plan.shake or 0 -- plan.shake: camera shake on the contact frame (stronger on Perfect)
	local prevPos = startPos
	local flyDir = Vector3.zAxis
	local peakY = 0

	camera.CameraType = Enum.CameraType.Scriptable
	local camStartCF = camera.CFrame
	local camStart = camStartCF.Position
	local camPos = camStart
	local camBack = 13
	local camSide = Vector3.new(startPos.X, startPos.Y + 3.5, 0)
	local baseFov = 70 -- batch AD3: always the default. Reading the current value here caught the +12 of a Special Move in mid-tween and kept the view wide.
	local pullAt = Vector3.new(startPos.X, 5.2, startPos.Z - 16) -- 15 studs behind the kicker (who stands about 1 stud behind the ball), 5 up
	local pullCF = CFrame.lookAt(pullAt, Vector3.new(startPos.X, 2.2, startPos.Z + 12))
	if shake < 0.25 then
		shake = 0.25 -- a light shake on every contact
	end
	local renderPos = startPos
	local done = false
	-- BLOB SHADOW (batch AD3): a dark disc (the Blender-made pad disc) on the lane right under the ball, so its height always reads, also on
	-- devices without real shadows: 1.6 ball diameters wide on the ground, shrinking to 0.7 and fading from 0.5 to 0.75 by 60 studs up.
	local blob = MapKit.clone("PlayerPad", Lane.root)
	blob.Name = "KKEBallShadow"
	blob.Anchored = true
	blob.CanCollide, blob.CanQuery, blob.CanTouch, blob.CastShadow = false, false, false, false
	blob.Material = Enum.Material.SmoothPlastic
	blob.Color = Color3.fromHex("14112B")
	blob.Transparency = 0.5
	local blobThick = blob.Size.Y
	ball.CastShadow = true

	while ball.Parent and not done do
		local rdt = RunService.RenderStepped:Wait() * slowRate() -- /kk slow: slows the show down to inspect effects
		elapsed += rdt
		local dt = rdt * scale
		v = speedAt()
		if leg.result == "wall" and leg.dir > 0 then
			v = math.max(v, leg.v0 * 0.6) -- batch AD1: the ball slams into The Wall at speed, it never crawls up to it (display only)
		end
		local stepD = math.max(v, 1.5) * dt
		if stepD >= math.abs(leg.d1 - d) then
			d = leg.d1
			if leg.result == "wall" then -- THE WALL: slam, shake, dust, short rebound
				impactY = y
				local at = Vector3.new(x, y, d - Lane.originZ)
				Lane.update(d)
				Lane.wallImpact(at, math.clamp(v / 200, 0.2, 1.6))
				if power and VfxKit.live() < VfxKit.Cap then
					power.wallBreak(at, Vector3.zAxis)
				end
				shake = 1.3
				Stands.cheer()
				onEvent("theWall", { first = firstMark[Econ.WallCount] == true })
				if not UIMotion.reduced then -- hit-stop: the ball squashes flat against the wall for a few frames
					local t0 = os.clock()
					while os.clock() - t0 < 0.12 and ball.Parent do
						local u = (os.clock() - t0) / 0.12
						local sq = 1 - 0.45 * math.sin(math.clamp(u, 0, 1) * math.pi)
						ballMesh.Scale = Vector3.new(1 + (1 - sq) * 0.5, 1 + (1 - sq) * 0.5, sq)
						RunService.RenderStepped:Wait()
					end
					ballMesh.Scale = Vector3.one
				end
			end
			legIndex += 1
			leg = outcome.legs[legIndex]
			if not leg then
				done = true
				break
			end
			reboundLen = math.max(math.abs(leg.d1 - leg.d0), 0.1)
		else
			d += stepD * leg.dir
		end

		local z = toZ(d)
		if leg.dir > 0 then
			x = ShotPath.x(seg, z)
			y = groundY + heightAt(arcs, d)
			while arcs[arcIndex] and d >= arcs[arcIndex].d1 do -- touched the ground at the end of an arc
				arcIndex += 1
				onEvent("bounce", { n = arcIndex - 1 })
				-- batch AD1: every touchdown throws a ring of round dust and a few clods, sized by the ball speed; the camera shakes a little
				local k = math.clamp(v * scale / 140, 0.45, 1.5)
				local ground = Vector3.new(x, groundY - F.BallRadius + 0.2, z - Lane.originZ)
				if VfxKit.live() < VfxKit.Cap then
					VfxKit.blobRing(ground, Vector3.yAxis, 0.5 * k, 9 * k, 1.1 * k, 0.55, DUST)
					for _ = 1, 3 do
						local s = (0.18 + math.random() * 0.2) * k
						local clod = VfxKit.mesh("DirtChunk", DIRT, Enum.Material.SmoothPlastic, 0)
						clod.Size = Vector3.new(s, s * 1.4, s)
						VfxKit.debris(clod, nil, ground, Vector3.new(math.random() - 0.5, 1.2 + math.random(), math.random() - 0.2).Unit * (7 + 6 * k), Vector3.new(math.random(), math.random(), math.random()) * 10, 0.8, ground.Y)
					end
				end
				shake = math.max(shake, 0.25 * k)
			end
			while passed < Econ.WallCount and d >= KickSim.wallZ(passed + 1) do -- passed a distance mark
				passed += 1
				if passed < Econ.WallCount then
					onEvent("mark", { n = passed, first = firstMark[passed] == true })
				end
			end
		else -- rebound off The Wall: drop from the impact height with one small hop
			local u = math.clamp(math.abs(d - leg.d0) / reboundLen, 0, 1)
			y = groundY + (impactY - groundY) * (1 - u) * (1 - u) + 1.2 * math.sin(u * math.pi) * (1 - u)
		end

		if Lane.rebase(z) then
			trailClear()
		end
		Lane.update(z)
		renderPos = Vector3.new(x, y, z - Lane.originZ)
		peakY = math.max(peakY, y)
		Stands.focus(renderPos.Z)
		spinAngle += v * dt / F.BallRadius * leg.dir
		local step = renderPos - prevPos
		if step.Magnitude > 1e-3 and step.Magnitude < 400 then
			flyDir = step.Unit
		end
		prevPos = renderPos
		local stretching = plan.perfect and elapsed < 0.3
		-- the ball spins about its sideways axis in step with the distance travelled (not while it is stretched on a Perfect launch)
		ball.CFrame = CFrame.lookAt(renderPos, renderPos + flyDir) * (if stretching then CFrame.new() else CFrame.Angles(-(spinAngle % (2 * math.pi)), 0, 0))
		trailUpdate(renderPos, v * scale, y > groundY + 0.35, passed + 1)
		do
			local up = math.clamp((y - groundY) / 60, 0, 1)
			local wide = F.BallRadius * 2 * (1.6 - 0.9 * up)
			blob.Size = Vector3.new(wide, blobThick, wide)
			blob.Transparency = 0.5 + 0.25 * up
			blob.CFrame = CFrame.new(renderPos.X, groundY - F.BallRadius + 0.09, renderPos.Z)
		end
		flightUpdate(renderPos, flyDir, v * scale, rdt)
		if stretching then -- Perfect: the ball stretches x1.3 along the flight for 0.12 s, back to 1 before 0.3 s
			ball.Size *= Vector3.new(1, 1, if elapsed < 0.12 then 1.3 else 1 + 0.3 * (1 - (elapsed - 0.12) / 0.18))
		end
		if power then
			power.update(renderPos, flyDir, v * scale, rdt)
		end

		-- CAMERA: hold the kick framing, then blend to the chase camera (behind and above the ball, looking down the lane)
		shake = math.max(shake - rdt * 2.5, 0)
		local wobble = if UIMotion.reduced then Vector3.zero else Vector3.new(math.noise(elapsed * 30, 0) * shake, math.noise(0, elapsed * 30) * shake, 0) * 2
		local hs = v * scale
		camBack += (12 + math.min(hs * 0.012, 4) - camBack) * math.clamp(rdt * 4, 0, 1)
		-- straight behind the ball: same x as the ball (eased), 3.5 above it (eased, so it dips as the ball falls), no sideways offset
		local wantSide = Vector3.new(x, y + 3.5, 0)
		camSide = camSide:Lerp(wantSide, math.clamp(rdt * 7, 0, 1))
		local chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - camBack)
		local chaseCF = CFrame.lookAt(chasePos, Vector3.new(chasePos.X, y + 0.6, renderPos.Z + 9)) -- looks along the lane axis only: level horizon
		local wantFov = 70
		if elapsed < CAM_PULL then
			local a = elapsed / CAM_PULL
			a = a * a * (3 - 2 * a)
			camPos = camStart:Lerp(pullCF.Position, a)
			camera.CFrame = camStartCF:Lerp(pullCF, a) + wobble
			wantFov = 70 + 10 * a
		else
			local blend = math.clamp((elapsed - CAM_PULL) / CAM_BLEND, 0, 1)
			blend = blend * blend -- ease-in: the camera is kicked away after the ball
			camPos = pullCF.Position:Lerp(chasePos, blend)
			camera.CFrame = pullCF:Lerp(chaseCF, blend) + wobble
			wantFov = 80 + 10 * math.clamp(hs / 260, 0, 1) - 8 * math.clamp((elapsed - 2.5) / 1.5, 0, 1) * (1 - math.clamp(hs / 260, 0, 1))
		end
		if not UIMotion.reduced then
			camera.FieldOfView += (wantFov - camera.FieldOfView) * math.clamp(rdt * 8, 0, 1)
		end
		distEvent.z, distEvent.wall, distEvent.v = z, passed + 1, v -- ONE table reused every frame; the receiver reads it at once
		onEvent("dist", distEvent)
	end

	flightDestroy()
	if power then
		power.finish()
	end
	-- batch AD1: the last stop gets the biggest dust ring; the field of view goes back
	if VfxKit.live() < VfxKit.Cap and outcome.legs[#outcome.legs].result ~= "wall" then
		VfxKit.blobRing(Vector3.new(renderPos.X, groundY - F.BallRadius + 0.2, renderPos.Z), Vector3.yAxis, 0.8, 12, 1.5, 0.7, DUST)
	end
	game:GetService("TweenService"):Create(camera, TweenInfo.new(0.5), { FieldOfView = baseFov }):Play()
	task.delay(1.2, function()
		camera.CameraType = Enum.CameraType.Custom
		if ball.Parent then
			ball:Destroy()
		end
		blob:Destroy()
	end)
	workspace:SetAttribute("KKE_LastMaxY", math.floor(peakY * 10) / 10) -- highest point of the ball in the last kick (dev check)
	workspace:SetAttribute("KKE_LastStopD", math.floor(d * 10) / 10) -- where the ball stopped (dev check: must equal the server distance)
	return { endPos = renderPos, time = elapsed, wallHit = nil }
end

return BallSim
