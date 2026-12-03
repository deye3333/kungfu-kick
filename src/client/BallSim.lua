--!strict
-- Plays one kick on the client (rule V3, batch V). The SERVER decides where the ball stops (KickSim.resolveKick);
-- this module only replays that result and never decides anything.
--
-- Along the lane: constant deceleration, v(d) = sqrt(v0^2 - 2 * Decel * d), so the ball stops exactly at the server distance.
-- Vertical: a gravity-style arc, then 2 to 4 bounces of decreasing height, then a roll. Very long kicks are fast-forwarded evenly (outcome.scale).
-- Batch AF1: the SHAPE of the flight (height, dive, swerve, bounce kicks) comes from client/FlightPath; the first flight is flown at a constant
-- horizontal speed (same duration as before), the ball spins about a tilted axis and the chase camera follows height and swerve with a lag.
-- BallSim.Contact fires once per ground contact, wall hit and stop (hooks for impact effects).
-- A kick that reaches The Wall slams into it in the air: the wall shakes, dust bursts, the ball rebounds a short way and drops.
--
-- Floating origin: the real distance d is a double; ball, camera and marks are drawn at z = d - Lane.originZ (always near the origin).
-- Camera (batch V step 5): the kick camera framing is HELD for CAM_HOLD seconds so the ball is seen leaving the frame,
-- only then does it blend to the chase camera behind the ball.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE.Econ)
local KickSim = require(KKE.KickSim)
local LaneRuler = require(KKE.LaneRuler)
local Lane = require(script.Parent.Lane)
local FlightPath = require(script.Parent.FlightPath)
local Tuning = require(script.Parent.Tuning)
local ZoneData = require(KKE.ZoneData)
local BallTrail = require(script.Parent.BallTrail)
local BallTrail2 = require(script.Parent.BallTrail2)
local TierFX = require(script.Parent.TierFX)
local ImpactFrames = require(script.Parent.ImpactFrames)
local FlightModel = require(KKE.FlightModel)
local Features = require(KKE.Features)
local Stands = require(script.Parent.Stands)
local BallFlightVFX = require(script.Parent.BallFlightVFX)
local ItemKit = require(KKE.ItemKit)
local PowerFX = require(script.Parent.PowerFX)
local UIMotion = require(script.Parent.UIMotion)
local VfxKit = require(script.Parent.VfxKit)
local Strobe = require(script.Parent.Strobe)
local FrameClock = require(script.Parent.FrameClock)
local KickProbe = require(script.Parent.KickProbe)

-- batch AF5 (Features.KickSync): every smoothing of the kick camera follows dt (1 - e^(-k dt)); before, a fixed share per frame
local SYNC = Features.KickSync == true
-- batch NB1 (Features.NoBounce): the ball flies one arc, lands at the server distance and stands still there; the show stays on the
-- landing for the plan's landingHold seconds (squash along the impact direction, the ball sinks into its pit, the camera pushes in)
local NB = FlightModel.NoBounce == true
local function ease(k: number, dt: number): number
	return if SYNC then 1 - math.exp(-k * dt) else math.clamp(dt * k, 0, 1)
end

local BallSim = {}
BallSim.landRate = 1 -- batch NB2: picture seconds per real second of the landing pieces (0.35 in the slow motion of a strong landing)
BallSim.pictureRate = 1 -- batch K: picture seconds per real second right now (below 1 in the slow motion off the foot)

-- CONTACT SIGNAL (batch AF1): BallSim.Contact:Connect(function(info) ... end) -> { Disconnect }. Fired on the client, facts only:
--   kind "ground" | "wall" | "stop"; position (Vector3, where it is drawn); distance (studs along the lane); index (1 = first landing);
--   verticalSpeed, horizontalSpeed (studs/s as shown, at contact); serverDistance (the kick's distance from the server); marks (passed so far);
--   timing ("MISS" | "OK" | "GOOD" | "PERFECT"); special (Chi special); secretTier (1-4 on a secret shot, from the server's result; nil otherwise)
local listeners: { (any) -> () } = {}
BallSim.Contact = {}
function BallSim.Contact:Connect(fn: (any) -> ())
	table.insert(listeners, fn)
	return {
		Disconnect = function()
			local i = table.find(listeners, fn)
			if i then
				table.remove(listeners, i)
			end
		end,
	}
end
local function fireContact(info: any)
	-- dev check: the last contact as text (running count, kind, index, distance, vertical and horizontal speed)
	local seen = tonumber(string.match(tostring(workspace:GetAttribute("KKE_LastContact") or ""), "^%d+")) or 0
	workspace:SetAttribute(
		"KKE_LastContact",
		("%d %s#%d d=%.0f vy=%.0f vh=%.0f marks=%d %s"):format(seen + 1, info.kind, info.index, info.distance, info.verticalSpeed, info.horizontalSpeed, info.marks, info.timing)
	)
	KickProbe.event(if info.kind == "ground" then "contact" else info.kind)
	for _, fn in ipairs(table.clone(listeners)) do
		task.spawn(fn, info)
	end
end
local distEvent = { z = 0, wall = 1, v = 0, real = 0 } -- real (batch EL1b): the real distance of the ball, for the screen
-- batch AF2 (client/ImpactFX): LIVE STATE of the ball, one table reused every frame: kick (counts the kicks), active, x / floor (as drawn),
-- zr (real lane z; drawn at zr - Lane.originZ), ground (rolling or touching the ground), speed (studs/s as shown).
BallSim.Live = { kick = 0, active = false, x = 0, zr = 0, floor = 0.2, ground = false, speed = 0 }
-- batch GS1 (client/GateSmash): called on every frame of a flight with the DRAWN ball: x, y, real lane z, speed as shown, kick counter,
-- trail tint of the kick (nil = the plain trail). Picture only.
BallSim.onStep = nil :: ((number, number, number, number, number, Color3?) -> ())?
-- CAMERA IMPULSE from an effect: shake (same unit as the kick shake; The Wall = 1.3), extra field of view in degrees (fades out),
-- hit-stop in seconds (ball and camera stand still), linger in seconds (the chase camera stays where it is while the ball flies on, then
-- catches up: the landing spot stays in view). The kick loop takes them on its next frame; the strongest of a frame wins.
local camKick = { shake = 0, fov = 0, stop = 0, linger = 0 }
-- batch LV1: ends the show of the kick in flight on its next frame (LEAVE, or the flight ran 3 s over its time). Picture only: the
-- result is the server's.
local aborted = false
function BallSim.abort()
	aborted = true
end
function BallSim.impulse(shake: number, fov: number, stop: number, linger: number?)
	camKick.linger = math.max(camKick.linger, linger or 0)
	camKick.shake = math.max(camKick.shake, shake)
	camKick.fov = math.max(camKick.fov, fov)
	camKick.stop = math.max(camKick.stop, stop)
end
-- CAMERA (batch AD1): on contact the camera pulls back behind the kicker (CAM_PULL seconds, FOV 70 -> 80), then it is "kicked away" with the ball:
-- it accelerates to the chase view (CAM_BLEND seconds, ease-in) and stays STRAIGHT behind the ball on the lane axis (no yaw, level horizon),
-- 12 to 16 studs back, 3.5 above, looking a little ahead of the ball; FOV up to 90 with speed.
local CAM_PULL = 0.2
local JOIN = 0.15
local CAM_BLEND = 0.55
local DUST = Color3.fromHex("FFF8EA")
-- batch U2: the trail has the colour of the BALL TIER the player has equipped (TierFX.Ball; the plain Leather Ball is cream). The timing
-- (Miss, OK, Good, Perfect) only makes it thinner or thicker and dimmer or brighter (BallTrail2). A Chi special is gold, a secret shot has
-- its tier colour, as before.
local LEATHER = Color3.fromRGB(255, 250, 235)
local DIRT = Color3.fromHex("8E4E25")

local function slowRate(): number
	local s = workspace:GetAttribute("KKE_Slow")
	return if typeof(s) == "number" then math.clamp(s, 0.1, 1) else 1
end

local function makeBall(pos: Vector3): (any, any, Vector3)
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
	return ball, mesh, base
end

-- outcome: the table from KickSim.resolveKick. plan: horizontal path (ShotPath) plus camera / VFX hints.
-- onEvent(kind, data): "speed" { scale } | "mark" { n, first } | "bounce" { n } | "theWall" { first } | "dist" { z, wall, v }
function BallSim.run(startPos: Vector3, outcome: any, plan: any, onEvent: (string, any) -> ())
	local F = Balance.Flight
	local camera = workspace.CurrentCamera
	local ball, ballMesh, ballBase = makeBall(startPos)
	if KickProbe.on then -- [DEV] batch AF5
		KickProbe.setBall(ball, ballBase)
		KickProbe.event("release")
		if not plan.shakeShown then
			KickProbe.event("shake")
		end
	end
	-- batch AF4: with Features.FlightV2 and a result that carries the model's show time, the ball flies shared/FlightModel
	local V2 = Features.FlightV2 and typeof(outcome.flight) == "table"
	local trailUpdate, trailClear
	local trail2: ((number, number, number, number, number, boolean, number, number?) -> ())? = nil
	local trailVis = 1 -- batch NB2: the trail fades in the last 0.25 s before the landing
	if V2 then
		trailUpdate = function(_pos: Vector3, _speed: number, _airborne: boolean, _stage: number?, _spin: number?) end
		trailClear = function() end -- the new trail keeps real lane coordinates: a move of the floating origin does not tear it
	else
		trailUpdate, trailClear = BallTrail.attach(ball, F.BallRadius, plan.curl, plan.perfect == true, plan.trailTint)
	end
	local flightUpdate, flightDestroy = BallFlightVFX.attach(if V2 then nil else ballMesh, F.BallRadius)
	local power = if plan.power ~= nil then PowerFX.attach(plan.power) else nil -- Special Move: the 3D power meshes follow the ball
	local groundY = 0.2 + F.BallRadius
	local decel = Econ.Decel
	local scale = if V2 then 1 else outcome.scale -- the model is shown in real time
	onEvent("speed", { scale = scale })

	-- the kick spot is at d = 0 but the ball starts a little off it (startPos.Z): bend the first stretch linearly so mark 1 stays where it is
	-- batch EL1b (shared/LaneRuler): inside this function every distance `d` is a position ON THE LANE. The legs of the server (real
	-- distances) are converted once, here; a rebound keeps its length in studs. Numbers for the screen go back through LaneRuler.real.
	local world = KickSim.world or 1
	local RL = LaneRuler.on and V2
	local function L(dd: number): number
		return if RL then LaneRuler.lane(dd, world) else dd
	end
	local function markAt(n: number): number
		return L(KickSim.wallZ(n))
	end
	local legs = outcome.legs
	if RL then
		legs = table.create(#outcome.legs)
		for i, g in ipairs(outcome.legs) do
			local c = table.clone(g)
			c.d0 = L(g.d0)
			c.d1 = if g.dir < 0 then c.d0 - (g.d0 - g.d1) else L(g.d1)
			legs[i] = c
		end
	end
	-- real distance of lane position dd on leg g (for the screen). A rebound off The Wall counts stud for stud back from the wall.
	local function realOf(dd: number, g: any): number
		if not RL then
			return dd
		end
		if g and g.dir < 0 then
			return LaneRuler.real(g.d0, world) - (g.d0 - dd)
		end
		return LaneRuler.real(dd, world)
	end
	local first = markAt(1)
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
	local leg = legs[1]
	local total = leg.d1
	local FT = Tuning.Flight
	local ri = math.clamp(math.floor(tonumber(outcome.ri) or 2), 1, 4)
	local quality = if outcome.special then 5 else ri
	local curl = tonumber(plan.curl) or 0
	local spinSide = if curl < 0 then -1 elseif curl > 0 then 1 elseif (tonumber(plan.seed) or 0) % 2 == 0 then 1 else -1
	-- AIM LINE: straight from the ball to the aim point (as before); the swerve is added on top of it and returns to it at the first landing
	local aimX0, aimX1 = startPos.X, tonumber(plan.targetX) or startPos.X
	local aimZ1 = math.max(total, startPos.Z + 50)
	local function aimX(z: number): number
		return aimX0 + (aimX1 - aimX0) * math.clamp((z - startPos.Z) / (aimZ1 - startPos.Z), 0, 1)
	end
	local laneX = tonumber(plan.laneX) or 0
	local room = Balance.Wall.Width / 2 - FT.LaneMargin - math.max(spinSide * (aimX0 - laneX), spinSide * (aimX1 - laneX))
	local gates = {}
	for zone = 1, #ZoneData.Zones do
		gates[zone] = ZoneData.gateD(zone, tonumber(plan.world) or 1)
	end
	local path = FlightPath.new(total, leg.result == "wall", quality, spinSide, tonumber(plan.seed) or 0, room, gates, Lane.WallHeight)
	local fm: FlightModel.Plan? = nil
	local fmT, tf = 0, 0
	local lands: { { d: number, u: number, w: number } } = {}
	local level = 0 -- strength of the kick, 0 to 5 (as the impact levels: by marks reached, +1 Perfect, +1 Chi, -1 Miss; a secret shot is 5)
	local secret = if typeof(outcome.secretTier) == "number" and outcome.secretTier > 0 then outcome.secretTier else nil
	local spinCF, spinRate, launchSpin = CFrame.new(), 0, 0
	local landAt = -1
	-- batch AF4: the landing squash follows the vertical speed of the touchdown (s = |w| / 120, none under 12 studs/s, none while rolling)
	local landS, landHold = 0, 0
	local squashLog: { { w: number, s: number, y: number } } = {}
	if V2 then
		local roomBack = Balance.Wall.Width / 2 - FT.LaneMargin - math.max(-spinSide * (aimX0 - laneX), -spinSide * (aimX1 - laneX))
		local q = math.clamp(math.floor(tonumber(outcome.flight.q) or quality), 1, 5)
		local plan2
		local style = FlightModel.style(outcome.flight.style) -- batch AF6: the style the server used for this kick (unknown = the default)
		fmT, plan2 = FlightModel.show(total, if RL and outcome.reach then L(outcome.reach) else outcome.reach, leg.result == "wall", q, tonumber(outcome.flight.seed), { side = spinSide, roomSide = room, roomBack = roomBack }, style)
		fm = plan2
		path = { r1 = math.min(plan2.r1, total) } :: any
		for _, h in ipairs(plan2.hops) do
			local at = (h.x0 + h.len) * plan2.kx
			if at < total and not NB then
				table.insert(lands, { d = at, u = h.uT * plan2.kx, w = math.abs(h.wT) })
			end
		end
		local marks = tonumber(outcome.marks) or 0
		level = if marks < 3 then 1 elseif marks < 7 then 2 elseif marks < 12 then 3 else 4
		level += (if ri == 4 then 1 else 0) + (if outcome.special then 1 else 0) - (if ri == 1 then 1 else 0)
		level = if secret then 5 else math.clamp(level, 0, 5)
		local ballTier = game:GetService("Players").LocalPlayer:GetAttribute("Ball")
		local spec = if typeof(ballTier) == "number" then TierFX.Ball[ballTier] else nil
		local tint: Color3 = plan.trailTint or (if outcome.special then Color3.fromRGB(255, 197, 49) elseif spec then spec.color else LEATHER)
		trail2 = BallTrail2.attach(ball, level, secret, tint, plan2.v0, ri)
		workspace:SetAttribute("KKE_TrailLast", ("ball %s, colour %s, timing %d, %s"):format(tostring(ballTier), tint:ToHex(), ri, BallTrail2.last)) -- [DEV] read-out
		launchSpin = 8 + 32 * math.clamp(math.log(math.max(plan2.v0, 150) / 150) / math.log(20), 0, 1)
		spinRate = -launchSpin
		if KickProbe.recording then
			local m = KickProbe.meta
			m.v0, m.angle, m.r1, m.firstT, m.apex, m.showT = math.round(plan2.v0 * 10) / 10, math.round(plan2.angle * 10) / 10, math.round(plan2.r1 * 10) / 10, math.round(plan2.hops[1].T * 100) / 100, math.round(plan2.apex * 10) / 10, math.round(fmT * 100) / 100
			m.delay = math.round((tonumber(outcome.flight.delay) or 0) * 1000) / 1000
			m.level = level
		end
		workspace:SetAttribute("KKE_LastModel", ("v0 %.1f angle %.2f first %.1f in %.2f apex %.1f total %.2f show %.3f hops %d swerve %.1f level %d style %s"):format(
			plan2.v0, plan2.angle, plan2.r1, plan2.hops[1].T, plan2.apex, plan2.total, fmT, #plan2.hops, plan2.swerve * plan2.side, level, style))
	end
	local arcIndex = 1
	local d = leg.d0
	local passed = 0 -- marks passed so far in this kick
	local function speedAt(): number
		return math.sqrt(math.max(leg.v0 * leg.v0 - 2 * decel * math.abs(d - leg.d0), 0))
	end
	local v = speedAt()
	local x, y = startPos.X, startPos.Y
	-- first flight at a CONSTANT horizontal speed, in the time the decelerating ball needed for it (so the whole kick lasts as long as before)
	local flightTime = (leg.v0 - math.sqrt(math.max(leg.v0 * leg.v0 - 2 * decel * path.r1, 0))) / decel
	flightTime = math.max(flightTime, FT.MinFirstFlight * outcome.scale)
	local flightSpeed = path.r1 / math.max(flightTime, 1e-3)
	local spinTilt = FT.SpinTilt
	local maxSwing, maxAbsX, firstFlightT, apexT = 0, 0, 0, 0
	local flatDir = Vector3.zAxis
	local nbLanded = false -- batch NB1: the ball has landed and stands still (its "ground" and "stop" contacts were fired together)
	local function contact(kind: string, index: number, vertical: number, horizontal: number)
		fireContact({
			noBounce = nbLanded, -- batch NB1: the landing is the end of the kick
			impactLevel = if nbLanded and fm then fm.impactLevel else nil,
			kind = kind,
			position = Vector3.new(x, if kind == "wall" then y else groundY - F.BallRadius, toZ(d) - Lane.originZ),
			distance = d,
			index = index,
			verticalSpeed = vertical,
			horizontalSpeed = horizontal,
			serverDistance = outcome.d,
			marks = passed,
			timing = Econ.RhythmName[ri],
			special = outcome.special == true,
			secretTier = if typeof(outcome.secretTier) == "number" and outcome.secretTier > 0 then outcome.secretTier else nil, -- batch AF3s: from the server's result
			curl = plan.curl or 0, -- batch AF2: trail colour side, world, flat direction of the ball
			world = plan.world or 1,
			direction = flatDir,
		})
	end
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
	-- batch U3: plan.joinFrom = where another show (the secret shot cutscene) left the ball: the drawn ball starts there and joins the
	-- real path within JOIN seconds. Picture only. [DEV] workspace KKE_Join: gap to the hand-over point on the first frame, then the next step.
	local joinOff: Vector3? = if typeof(plan.joinFrom) == "Vector3" then plan.joinFrom - startPos else nil
	local joinFrames, joinLast = 0, plan.joinFrom
	local done = false
	-- batch AF4 camera: the kick framing is held for min(0.5 s, 35% of the first hop), never so long that the chase view has less than
	-- 0.25 s of flight before the first landing; the change to the chase view takes 0.25 s. A kick shorter than 140 studs is not chased:
	-- the camera stays behind the kick spot, turns with the ball and narrows its field of view until the ball stands still.
	local camPull, camHold, camBlend = CAM_PULL, CAM_PULL, CAM_BLEND
	local shortCam = false
	local shaped = false
	if fm then
		local t1 = fm.hops[1].T
		camHold = math.clamp(math.min(0.5, 0.35 * t1, t1 - 0.5), 0.08, 0.5)
		camPull = math.min(CAM_PULL, camHold)
		camBlend = 0.25
		shortCam = if NB then t1 < 1.0 else total < 140 -- batch NB1: a flight shorter than 1 s is not chased
	end
	Strobe.begin()
	local live = BallSim.Live
	live.kick += 1
	live.active, live.ground, live.floor = true, false, groundY - F.BallRadius
	camKick.shake, camKick.fov, camKick.stop, camKick.linger = 0, 0, 0, 0
	local fovKick, lingerT, camLag = 0, 0, 0
	aborted = false
	-- batch AF4: the dark disc under the ball (batch AD3) is gone: the only shadow is the real one the ball casts. Nothing that travels
	-- with the ball (trail, strobe ghosts, wind cone, rings, aura) casts a shadow.
	ball.CastShadow = true
	local probe = workspace:GetAttribute("KKE_Probe") == true -- [DEV] measurements: ball position (x, y, real lane z) every frame
	-- batch AF5 (Features.LaunchSlowMo): slow motion off the foot. The ball, its stretch, the trail and the effects read the PICTURE time
	-- (sdt per frame, from FlightModel.launchTau); the camera reads the real time (rdt, realT).
	local newCam = fm ~= nil and Features.LaunchSlowMo == true
	local launchV0 = if newCam and fm then fm.v0 else nil
	local launchU, realT = 0, 0
	local launchHalf = 0.5 * FlightModel.Launch.H
	-- batch K (Features.ContactBeat): the camera stays at the close-up for HoldClose real seconds after the ball has left the foot
	-- (it only turns, half way with the ball, so the ball AND the kicker's finish pose are in the picture), then swings behind the ball
	-- and is there BlendEnd seconds after the release
	local beat = newCam and FlightModel.Contact.On
	local holdClose, blendEnd = FlightModel.Contact.HoldClose, math.min(FlightModel.Contact.BlendEnd, FlightModel.Launch.H - 0.02)
	local holdPos: Vector3?, holdOff: Vector3? = nil, nil
	local showFrame = 0
	BallSim.pictureRate = if beat and launchV0 then FlightModel.launchS0(launchV0) else 1
	if beat then
		launchHalf = holdClose + 0.5 * (blendEnd - holdClose)
	end
	local burst = false
	local lastLandS = 0
	local camLookY = startPos.Y + 0.6
	local firstFrame = SYNC and fm ~= nil
	-- where the close-up looked, measured from the ball: the swing starts from exactly that view (no snap onto the ball)
	local lookOffset = camStart + camStartCF.LookVector * (startPos - camStart):Dot(camStartCF.LookVector) - startPos

	while ball.Parent and not done and not aborted do
		-- batch AF5: with Features.KickSync the first frame is drawn at once (stretched ball on the foot, in the frame the hit-stop ends);
		-- before, one frame showed a round ball standing at the start
		local rdt = if firstFrame then 0 else FrameClock.wait() * slowRate() -- /kk slow: slows the show down to inspect effects
		firstFrame = false
		while workspace:GetAttribute("KKE_Pause") == true and ball.Parent and not aborted do -- [DEV] freeze the show (pictures); the camera is free meanwhile
			FrameClock.wait()
		end
		if camKick.stop > 0 then -- batch AF2: hit-stop asked by the impact effect of the last frame
			local hold, got = camKick.stop, 0
			camKick.stop = 0
			while got < hold and ball.Parent do
				got += FrameClock.wait()
			end
		end
		local sdt = rdt
		if launchV0 and launchU < FlightModel.Launch.H then
			local u1 = launchU + rdt
			sdt = FlightModel.launchTau(launchV0, u1) - FlightModel.launchTau(launchV0, launchU)
			launchU = u1
			-- batch K: the kicker's follow-through runs at the same picture rate (init.client reads this), so he does not run past the
			-- slow ball and hide it
			BallSim.pictureRate = if beat and rdt > 0 then math.clamp(sdt / rdt, 0.01, 1) else 1
		else
			BallSim.pictureRate = 1
		end
		realT += rdt
		elapsed += sdt
		local dt = rdt * scale
		v = speedAt()
		local flying = leg.dir > 0 and d < path.r1
		local arrive = false
		local fh, fw = 0, 0
		if fm and leg.dir > 0 then -- batch AF4: position and speed straight from the model at this time
			tf += sdt
			local fd, h, fu, w = FlightModel.at(fm, tf)
			fh, fw, v = h, w, fu
			arrive = tf >= fmT or fd >= leg.d1
			if NB then
				trailVis = math.clamp((fmT - tf) / 0.25, 0, 1)
			end
			if not arrive then
				d = fd
			end
			if flying then
				firstFlightT += sdt
			end
		else
			if flying then
				v = flightSpeed
				firstFlightT += rdt
			end
			if leg.result == "wall" and leg.dir > 0 then
				v = math.max(v, leg.v0 * 0.6) -- batch AD1: the ball slams into The Wall at speed, it never crawls up to it (display only)
			end
			local stepD = math.max(v, 1.5) * dt
			arrive = stepD >= math.abs(leg.d1 - d)
			if not arrive then
				d += stepD * leg.dir
			end
		end
		if arrive then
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
				contact("wall", arcIndex, 0, v * scale)
				if not UIMotion.reduced then -- hit-stop: the ball squashes flat against the wall for a few frames
					local got = 0
					while got < 0.12 and ball.Parent do
						local sq = 1 - 0.45 * math.sin(math.clamp(got / 0.12, 0, 1) * math.pi)
						ballMesh.Scale = Vector3.new(1 + (1 - sq) * 0.5, 1 + (1 - sq) * 0.5, sq)
						got += FrameClock.wait()
					end
					ballMesh.Scale = Vector3.one
				end
			elseif NB and fm and leg.dir > 0 then
				-- batch NB1: THE LANDING. The ball is at the server distance and never moves on. One "ground" and one "stop" contact in this
				-- frame; then the show holds for landingHold real seconds.
				local z1 = toZ(d)
				x = aimX(z1) + FlightModel.side(fm, d)
				y = groundY
				if Lane.rebase(z1) then
					trailClear()
				end
				Lane.update(z1)
				local oz = Lane.originZ
				local base = Vector3.new(x, groundY, z1 - oz)
				renderPos = base
				while passed < Econ.WallCount and d >= markAt(passed + 1) do
					passed += 1
					if passed < Econ.WallCount then
						onEvent("mark", { n = passed, first = firstMark[passed] == true })
					end
				end
				distEvent.z, distEvent.wall, distEvent.v = z1, passed + 1, 0
				distEvent.real = realOf(d, leg)
				onEvent("dist", distEvent)
				local uT, wT, lvl = fm.impactU, fm.impactW, fm.impactLevel
				local hold = math.clamp(tonumber(outcome.flight.hold) or fm.landingHold, 0, 1.5)
				live.x, live.zr, live.speed, live.ground = x, z1, 0, false
				nbLanded = true
				lastLandS = 1
				-- batch NB2: slow motion of the PICTURE at a strong landing (0.35 x for 0.18 s at level 3, 0.24 at 4, 0.30 at 5, real time).
				-- Client only: the hold lasts the same real time as the server counts.
				local slowT = if lvl >= 3 and not UIMotion.reduced then 0.18 + 0.06 * (lvl - 3) else 0
				local LAND_SLOW = 0.35
				BallSim.landRate = if slowT > 0 then LAND_SLOW else 1
				onEvent("land", { level = lvl })
				contact("ground", 1, wT, uT)
				contact("stop", 1, 0, 0)
				local s = math.clamp(wT / 120, 0, 1)
				local low = 1 - 0.32 * s ^ 0.8 * (0.8 + 0.1 * lvl) -- deepest squash along the impact direction
				local rest = 0.92
				local stopT = if UIMotion.reduced then 0 else (lvl + 1) / 60 -- hit-stop: 2 frames at level 1, 6 at level 5
				local sinkD = F.BallRadius * (0.25 + 0.025 * (lvl - 1)) -- 25% to 35% of the radius into the pit
				local dirI = (flatDir * math.max(uT, 1e-3) - Vector3.yAxis * wT).Unit
				table.insert(squashLog, { w = wT, s = s, y = low })
				shake = math.max(shake, 0.2 + 0.22 * lvl)
				local pushFov = 55
				local reach = ballBase.Y / (0.075 * 2 * math.tan(math.rad(pushFov) / 2)) -- the ball is about 7.5% of the screen height from here
				-- low and a little to the side: NOT on the line the ball came down (the trail would run straight into the lens)
				local camGoal = base - flatDir * (0.93 * reach) + Vector3.new(flatDir.Z, 0, -flatDir.X) * (0.3 * reach * spinSide) + Vector3.new(0, 0.2 * reach, 0)
				local lookGoal = base - flatDir * 0.6
				local rot = camera.CFrame.Rotation
				camPos = camera.CFrame.Position
				-- batch NB2, levels 4 and 5: the anime beat. One white frame and one dark frame with rays (client/ImpactFrames), and the camera
				-- is knocked back for a moment before it pushes in.
				local joltT = 0
				if lvl >= 4 and not UIMotion.reduced then
					joltT = 0.07
					if Features.ImpactFrames then
						local sp = camera:WorldToViewportPoint(base)
						ImpactFrames.play(Vector2.new(sp.X, sp.Y), lvl, plan.trailTint or (if outcome.special then Color3.fromRGB(255, 197, 49) else Color3.fromRGB(110, 220, 255)))
					end
				end
				local joltGoal = camPos + (camPos - base).Unit * (1.5 + lvl * 0.5) + Vector3.new(0, 0.6, 0)
				local stopP = if slowT > 0 then stopT * LAND_SLOW else stopT
				local t, tp = 0, 0
				while t < hold and ball.Parent and not aborted do
					local dtr = FrameClock.wait() * slowRate()
					while workspace:GetAttribute("KKE_Pause") == true and ball.Parent and not aborted do
						FrameClock.wait()
					end
					dtr = math.min(dtr, hold - t + 1e-4)
					local rate = if t < slowT then LAND_SLOW else 1
					BallSim.landRate = rate
					t += dtr
					tp += dtr * rate -- picture time of the ball's squash and sink
					realT += dtr
					elapsed += dtr
					local a: number
					if tp < 0.03 then
						a = 1 + (low - 1) * (tp / 0.03)
					elseif tp < 0.03 + stopP then
						a = low
					elseif tp < 0.13 + stopP then
						local u = (tp - 0.03 - stopP) / 0.10
						u = u * u * (3 - 2 * u)
						a = low + (rest - low) * u
					else
						a = rest
					end
					local at = base - Vector3.yAxis * (sinkD * math.min(tp / 0.08, 1))
					local wide = 1 / math.sqrt(a)
					ball.CFrame = CFrame.lookAt(at, at + dirI)
					ballMesh.Scale = Vector3.new(wide, wide, a)
					if trail2 then
						trail2(x, groundY, z1, oz, 0, false, dtr, 0) -- batch NB2: no trail at a ball that stands still
					end
					flightUpdate(base, flyDir, 0, dtr)
					if power then
						power.finish() -- batch NB2b: the shapes of a Special Move shrink away in 0.3 s at the landing (a cone used to stick out of the resting ball)
					end
					if camKick.shake > 0 or camKick.fov > 0 or camKick.stop > 0 then
						shake = math.max(shake, camKick.shake)
						camKick.shake, camKick.fov, camKick.stop, camKick.linger = 0, 0, 0, 0
					end
					shake = math.max(shake - dtr * 2.5, 0)
					local wobble = if UIMotion.reduced then Vector3.zero else Vector3.new(math.noise(realT * 30, 0) * shake, math.noise(0, realT * 30) * shake, 0) * 2
					-- the camera drops and pushes in on the pit; at the end of the hold the pit and the ball fill the picture
					camPos = if t < joltT then camPos:Lerp(joltGoal, ease(30, dtr)) else camPos:Lerp(camGoal, ease(7, dtr))
					rot = rot:Lerp(CFrame.lookAt(camPos, lookGoal).Rotation, ease(12, dtr))
					camera.CFrame = CFrame.new(camPos) * rot + wobble
					if not UIMotion.reduced then
						camera.FieldOfView += (pushFov - camera.FieldOfView) * ease(6, dtr)
					end
					showFrame += 1
					local pauseLand = workspace:GetAttribute("KKE_PauseLand") -- [DEV] freeze n frames (counted at 60 fps) after the landing
					if typeof(pauseLand) == "number" and t * 60 >= pauseLand - 0.5 then
						workspace:SetAttribute("KKE_PauseLand", nil)
						workspace:SetAttribute("KKE_Pause", true)
					end
				end
				BallSim.landRate = 1
				baseFov = pushFov -- the view stays on the pit while the result card comes in
			end
			legIndex += 1
			leg = legs[legIndex]
			if not leg then
				done = true
				break
			end
			reboundLen = math.max(math.abs(leg.d1 - leg.d0), 0.1)
		end

		local z = toZ(d)
		if fm and leg.dir > 0 then
			local swerve = FlightModel.side(fm, d)
			x = aimX(z) + swerve
			y = groundY + fh
			if d < path.r1 then
				maxSwing = math.max(maxSwing, math.abs(swerve))
				if y >= peakY then
					apexT = firstFlightT
				end
			end
			maxAbsX = math.max(maxAbsX, math.abs(x - laneX))
			while lands[arcIndex] and d >= lands[arcIndex].d do -- touched the ground at the end of a hop
				local land = lands[arcIndex]
				arcIndex += 1
				if land.w >= 12 then
					landAt = elapsed
					landS = math.clamp(land.w / 120, 0, 1)
					landHold = 0.02 + 0.05 * landS
				else
					landAt, landS = -1, 0 -- a soft touch: round ball (also cuts what is left of the squash before it)
				end
				lastLandS = landS
				table.insert(squashLog, { w = land.w, s = landS, y = 1 })
				onEvent("bounce", { n = arcIndex - 1 })
				contact("ground", arcIndex - 1, land.w, land.u)
			end
			while passed < Econ.WallCount and d >= markAt(passed + 1) do -- passed a distance mark
				passed += 1
				if passed < Econ.WallCount then
					onEvent("mark", { n = passed, first = firstMark[passed] == true })
				end
			end
		elseif leg.dir > 0 then
			local swerve = FlightPath.side(path, d)
			x = aimX(z) + swerve
			y = groundY + FlightPath.height(path, d)
			if d < path.r1 then
				maxSwing = math.max(maxSwing, math.abs(swerve))
				if y >= peakY then
					apexT = firstFlightT
				end
			end
			maxAbsX = math.max(maxAbsX, math.abs(x - laneX))
			while path.arcs[arcIndex] and d >= path.arcs[arcIndex].d1 do -- touched the ground at the end of an arc
				arcIndex += 1
				onEvent("bounce", { n = arcIndex - 1 })
				contact("ground", arcIndex - 1, -FlightPath.landSlope(path, arcIndex - 1) * v * scale, v * scale)
				-- batch AD1: every touchdown throws a ring of round dust and a few clods, sized by the ball speed; the camera shakes a little
				-- batch AF2: client/ImpactFX listens to the contact and plays the impact by strength; this dust is only the fallback without it
				local k = math.clamp(v * scale / 140, 0.45, 1.5)
				local ground = Vector3.new(x, groundY - F.BallRadius + 0.2, z - Lane.originZ)
				if #listeners == 0 and VfxKit.live() < VfxKit.Cap then
					VfxKit.blobRing(ground, Vector3.yAxis, 0.5 * k, 9 * k, 1.1 * k, 0.55, DUST)
					for _ = 1, 3 do
						local s = (0.18 + math.random() * 0.2) * k
						local clod = VfxKit.mesh("DirtChunk", DIRT, Enum.Material.SmoothPlastic, 0)
						clod.Size = Vector3.new(s, s * 1.4, s)
						VfxKit.debris(clod, nil, ground, Vector3.new(math.random() - 0.5, 1.2 + math.random(), math.random() - 0.2).Unit * (7 + 6 * k), Vector3.new(math.random(), math.random(), math.random()) * 10, 0.8, ground.Y)
					end
				end
				if #listeners == 0 then
					shake = math.max(shake, 0.25 * k)
				end
			end
			while passed < Econ.WallCount and d >= markAt(passed + 1) do -- passed a distance mark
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
		if joinOff then
			local jk = 1 - math.clamp(elapsed / JOIN, 0, 1)
			renderPos += joinOff * (jk * jk * (3 - 2 * jk))
			joinFrames += 1
			if joinFrames <= 2 and typeof(joinLast) == "Vector3" then
				workspace:SetAttribute("KKE_Join", (if joinFrames == 1 then ("offset %.2f studs; frame 1 moved %.2f"):format(joinOff.Magnitude, (renderPos - joinLast).Magnitude) else tostring(workspace:GetAttribute("KKE_Join")) .. (", frame 2 moved %.2f"):format((renderPos - joinLast).Magnitude)))
				joinLast = renderPos
			end
			if jk <= 0 then
				joinOff = nil
			end
		end
		peakY = math.max(peakY, y)
		Stands.focus(renderPos.Z)
		-- SPIN the player can read: a steady rate about a tilted axis in the air, rolling with the speed (capped) on the ground
		local air = leg.dir < 0 or y > groundY + 0.05
		if fm then
			-- batch AF4 spin: backspin in the air off the foot (axis tilted to the swerve side), then the ball takes the spin of the ground:
			-- on the ground it turns exactly with its rolling speed (shown up to 40 rad/s, above that the eye sees no difference)
			local want = if not air then math.min(v / F.BallRadius, 40) * leg.dir elseif arcIndex == 1 and leg.dir > 0 then -launchSpin else spinRate
			spinRate += (want - spinRate) * ease(14, sdt)
			spinTilt += ((if air and arcIndex == 1 then FT.SpinTilt else 0) - spinTilt) * ease(6, sdt)
			spinCF = (CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinRate * sdt) * spinCF):Orthonormalize()
			spinAngle += spinRate * sdt
		else
			spinAngle += (if flying then FT.SpinRate * (0.75 + 0.25 * FT.SwingQ[quality]) else math.min(v * scale / F.BallRadius, FT.RollSpinMax) * leg.dir) * rdt
			spinTilt += ((if flying then FT.SpinTilt else 0.15) - spinTilt) * math.clamp(rdt * 4, 0, 1)
		end
		local step = renderPos - prevPos
		if step.Magnitude > 1e-3 and step.Magnitude < 400 then
			flyDir = step.Unit
		end
		prevPos = renderPos
		if math.abs(flyDir.X) + math.abs(flyDir.Z) > 0.05 then
			flatDir = Vector3.new(flyDir.X, 0, flyDir.Z).Unit
		end
		live.x, live.zr, live.speed = x, z, v * scale
		if BallSim.onStep then
			BallSim.onStep(x, y, z, v * scale, live.kick, plan.trailTint)
		end
		live.ground = leg.dir > 0 and y <= groundY + 0.05
		local stretching = not fm and plan.perfect and elapsed < 0.3
		if fm then
			-- batch AF4 shape: off the foot the ball is stretched along its velocity for 0.2 s; every landing squashes it flat for 0.08 s
			if elapsed < 0.2 and level > 0 then
				local f = 1 - elapsed / 0.2
				ball.CFrame = CFrame.lookAt(renderPos, renderPos + flyDir)
				ballMesh.Scale = Vector3.new(1 - 0.03 * level * f, 1 - 0.03 * level * f, 1 + 0.14 * level * f)
				shaped = true
			elseif landAt >= 0 and elapsed - landAt < 0.03 + landHold + 0.14 then
				-- down in 0.03 s to 1 - 0.32 s^0.8, held 0.02 + 0.05 s, back in 0.06 s overshooting to 1 + 0.10 s, round again 0.08 s later.
				-- The sides bulge 1 / sqrt(scaleY) (same volume). While flat the ball sits on the lane (its bottom on the ground), then it
				-- joins the flight path again as it springs back.
				local ts = elapsed - landAt
				if ts >= 0.03 and workspace:GetAttribute("KKE_PauseAt") == #squashLog then -- [DEV] freeze the show on the flattest frame of landing n
					ts = 0.03
					workspace:SetAttribute("KKE_PauseAt", nil)
					workspace:SetAttribute("KKE_Pause", true)
					workspace:SetAttribute("KKE_FrameNow", showFrame) -- [DEV] so a later frame can be asked for with KKE_PauseFrame
				end
				local low, high = 1 - 0.32 * landS ^ 0.8, 1 + 0.10 * landS
				local sy, pin: number
				if ts < 0.03 then
					sy, pin = 1 + (low - 1) * (ts / 0.03), 1
				elseif ts < 0.03 + landHold then
					sy, pin = low, 1
				elseif ts < 0.09 + landHold then
					local u = (ts - 0.03 - landHold) / 0.06
					u = u * u * (3 - 2 * u)
					sy, pin = low + (high - low) * u, 1 - u
				else
					sy, pin = high + (1 - high) * ((ts - 0.09 - landHold) / 0.08), 0
				end
				local wide = 1 / math.sqrt(sy)
				local restY = groundY - F.BallRadius * (1 - sy) -- centre of the flattened ball standing on the lane
				ball.CFrame = CFrame.new(renderPos.X, restY * pin + renderPos.Y * (1 - pin), renderPos.Z)
				ballMesh.Scale = Vector3.new(wide, sy, wide)
				local log = squashLog[#squashLog]
				if log then
					log.y = math.min(log.y, sy)
				end
				shaped = true
			else
				if shaped then
					ballMesh.Scale = Vector3.one
					shaped = false
				end
				ball.CFrame = CFrame.new(renderPos) * spinCF
			end
			if trail2 then
				trail2(x, y, z, Lane.originZ, math.sqrt(v * v + fw * fw), air, sdt, trailVis)
			end
			if Strobe.on then
				Strobe.step(x, y, z, sdt)
			end
		else
			-- topspin tilted towards the swerve side (not while the ball is stretched on a Perfect launch)
			ball.CFrame = if stretching
				then CFrame.lookAt(renderPos, renderPos + flyDir)
				else CFrame.new(renderPos) * CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinAngle % (2 * math.pi))
			trailUpdate(renderPos, v * scale, y > groundY + 0.35, passed + 1, spinAngle)
		end
		if probe then
			workspace:SetAttribute("KKE_P", Vector3.new(x, y, z))
		end
		flightUpdate(renderPos, flyDir, v * scale, sdt)
		if stretching then -- Perfect: the ball stretches x1.3 along the flight for 0.12 s, back to 1 before 0.3 s
			ball.Size *= Vector3.new(1, 1, if elapsed < 0.12 then 1.3 else 1 + 0.3 * (1 - (elapsed - 0.12) / 0.18))
		end
		if power then
			power.update(renderPos, flyDir, v * scale, sdt)
		end

		-- CAMERA. Before batch AF5: hold the kick framing, then blend to the chase camera (behind and above the ball, looking down the
		-- lane). With Features.LaunchSlowMo: no hold; in the first half of the slow motion the camera swings from the close-up to the chase
		-- view (the kicker's finish pose stays in the picture: the camera is not past him yet), then it chases at 14 to 60 studs by speed.
		if camKick.shake > 0 or camKick.fov > 0 then
			-- batch AF5: the shake of a landing follows the impact speed, as the squash does (s of the touchdown)
			shake = math.max(shake, camKick.shake * (if SYNC and fm then math.clamp(lastLandS * 1.25, 0.15, 1) else 1))
			fovKick = math.max(fovKick, camKick.fov)
			camKick.shake, camKick.fov = 0, 0
		end
		fovKick *= math.exp(-rdt * 3)
		shake = math.max(shake - rdt * 2.5, 0)
		local wobble = if UIMotion.reduced then Vector3.zero else Vector3.new(math.noise(realT * 30, 0) * shake, math.noise(0, realT * 30) * shake, 0) * 2
		local hs = v * scale * (if rdt > 0 then sdt / rdt else 1) -- speed as shown (slow motion off the foot included)
		if newCam then
			camBack += (math.clamp(14 + 0.02 * hs, 14, 60) - camBack) * ease(4, rdt)
		else
			camBack += (12 + math.min(hs * 0.012, 4) - camBack) * ease(4, rdt)
		end
		if camKick.linger > 0 then
			lingerT = math.max(lingerT, camKick.linger)
			camKick.linger = 0
		end
		if lingerT > 0 then -- batch AF2: the camera stays behind for a moment (at most 45 studs), then catches up
			lingerT -= rdt
			camLag = math.min(camLag + hs * rdt, 45)
		else
			camLag *= math.exp(-rdt * 3.5)
		end
		-- batch AF1: yaw stays on the lane axis. The camera follows the ball sideways with a short lag (the swerve shows as the ball drifting
		-- off-centre) and in height with a lag (the lane falls away in the climb; in the dive the camera stays above the ball for a moment,
		-- so the landing spot is seen before the hit). Higher above the ball at altitude: pitch about 8 degrees near the ground, 14 up high.
		local C = FT.Cam
		local wantY = y + C.Up + C.UpHigh * math.clamp((y - groundY) / C.AltFull, 0, 1)
		local camY = camSide.Y + (wantY - camSide.Y) * ease(if wantY > camSide.Y then C.RiseRate else C.FallRate, rdt)
		camY = math.max(math.clamp(camY, wantY - C.MaxBelow, wantY + C.MaxAbove), groundY + 2)
		local camX = camSide.X + (x - camSide.X) * ease(1 / C.SideLag, rdt)
		camSide = Vector3.new(math.clamp(camX, x - C.MaxSide, x + C.MaxSide), camY, 0)
		local back = camBack + camLag
		if newCam then
			-- never so far that the ball is smaller than 1.2% of the screen height
			if realT < launchHalf and renderPos.Z - back > startPos.Z - 7 then -- not past the kicker yet: his finish pose stays in view
				back = renderPos.Z - (startPos.Z - 7)
				camBack = back - camLag
			end
			local far = 0.88 * ballBase.Y / (0.012 * 2 * math.tan(math.rad(math.min(camera.FieldOfView + 4, 100)) / 2))
			local farRoom = far * far - (camSide.Y - y) ^ 2 - (camSide.X - x) ^ 2
			back = math.min(back, math.sqrt(math.max(farRoom, 196)))
		end
		local chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - back)
		local lookAtY = y + 0.6
		if newCam then -- batch AF5: the pitch follows the ball with a short lag, so a bounce does not kink the view (at most 5 studs off)
			camLookY += (lookAtY - camLookY) * ease(10, rdt)
			camLookY = math.clamp(camLookY, lookAtY - 5, lookAtY + 5)
			lookAtY = camLookY
		end
		local chaseCF = CFrame.lookAt(chasePos, Vector3.new(chasePos.X, lookAtY, renderPos.Z + 9)) -- looks along the lane axis only: level horizon
		local shortFov = 70
		if shortCam then
			chasePos = Vector3.new(startPos.X, 7, startPos.Z - 15)
			chaseCF = CFrame.lookAt(chasePos, renderPos + Vector3.new(0, 0.6, 0))
			shortFov = math.clamp(math.deg(2 * math.atan(20 / math.max((renderPos - chasePos).Magnitude, 1))), 24, 70)
		end
		local wantFov = 70
		local camPhase = "chase"
		if beat and realT < holdClose then
			local u = realT / holdClose
			camPos = camStart - camStartCF.LookVector * (1.5 * u * u)
			local look = startPos + lookOffset + (renderPos - startPos) * 0.45
			camera.CFrame = CFrame.lookAt(camPos, look) + wobble
			holdPos, holdOff = camPos, look - renderPos
			wantFov = 70 + 4 * u
			camPhase = "kickcam"
		elseif beat and holdPos and holdOff and realT < blendEnd then
			local a = (realT - holdClose) / (blendEnd - holdClose)
			a = a * a * (3 - 2 * a)
			local chaseLook = if shortCam then renderPos + Vector3.new(0, 0.6, 0) else Vector3.new(chasePos.X, lookAtY, renderPos.Z + 9)
			camPos = holdPos:Lerp(chasePos, a)
			camera.CFrame = CFrame.lookAt(camPos, (renderPos + holdOff * (1 - a) * (1 - a)):Lerp(chaseLook, a * a * a)) + wobble
			wantFov = if shortCam then 74 + (shortFov - 74) * a else 74 + (70 + 18 * math.clamp(hs / 500, 0, 1) - 74) * a
			camPhase = "blend"
		elseif newCam then
			local a = if beat then 1 else math.clamp(realT / launchHalf, 0, 1)
			a = a * a * (3 - 2 * a)
			if a < 1 then
				-- the camera travels to its place behind the ball and looks AT the ball all the way (the ball never leaves the picture)
				local chaseLook = if shortCam then renderPos + Vector3.new(0, 0.6, 0) else Vector3.new(chasePos.X, lookAtY, renderPos.Z + 9)
				camPos = camStart:Lerp(chasePos, a)
				camera.CFrame = CFrame.lookAt(camPos, (renderPos + lookOffset * (1 - a)):Lerp(chaseLook, a * a * a)) + wobble
				camPhase = "blend"
			else
				camPos = chasePos
				camera.CFrame = chaseCF + wobble
				if not burst then -- the ball bursts away: a light kick of the field of view
					burst = true
					fovKick = math.max(fovKick, if plan.perfect then 9 else 6)
				end
			end
			wantFov = if shortCam then 70 + (shortFov - 70) * a else 70 + 18 * math.clamp(hs / 500, 0, 1)
		elseif elapsed < camHold then
			local a = math.clamp(elapsed / camPull, 0, 1)
			a = a * a * (3 - 2 * a)
			camPos = camStart:Lerp(pullCF.Position, a)
			camera.CFrame = camStartCF:Lerp(pullCF, a) + wobble
			wantFov = 70 + 10 * a
			camPhase = "kickcam"
		else
			local blend = math.clamp((elapsed - camHold) / camBlend, 0, 1)
			if blend < 1 then
				camPhase = "blend"
			end
			blend = blend * blend -- ease-in: the camera is kicked away after the ball
			camPos = pullCF.Position:Lerp(chasePos, blend)
			camera.CFrame = pullCF:Lerp(chaseCF, blend) + wobble
			wantFov = 80 + 10 * math.clamp(hs / 260, 0, 1) - 8 * math.clamp((elapsed - 2.5) / 1.5, 0, 1) * (1 - math.clamp(hs / 260, 0, 1))
			if shortCam then
				wantFov = 80 + (shortFov - 80) * blend
			end
		end
		if not UIMotion.reduced then
			camera.FieldOfView += (wantFov + fovKick - camera.FieldOfView) * ease(if fovKick > 0.5 then 18 else 8, rdt)
		end
		if KickProbe.recording then
			if camPhase == "chase" then
				camPhase = if landAt >= 0 and elapsed - landAt < 0.03 + landHold + 0.14 then "landing" elseif not air then "roll" else "chase"
			end
			KickProbe.phase(camPhase)
		end
		showFrame += 1
		if probe or KickProbe.recording then -- [DEV] freeze the show on frame n after the ball left the foot (pictures)
			if workspace:GetAttribute("KKE_PauseFrame") == showFrame then
				workspace:SetAttribute("KKE_PauseFrame", nil)
				workspace:SetAttribute("KKE_Pause", true)
			end
		end
		distEvent.real = realOf(d, leg or legs[#legs])
		distEvent.z, distEvent.wall, distEvent.v = z, passed + 1, v -- ONE table reused every frame; the receiver reads it at once
		onEvent("dist", distEvent)
	end

	BallSim.pictureRate = 1
	BallSim.landRate = 1
	if not nbLanded then
		contact("stop", arcIndex, 0, 0)
	end
	live.active, live.ground = false, false
	flightDestroy()
	if power then
		power.finish()
	end
	-- batch AD1: the last stop gets the biggest dust ring; the field of view goes back
	if #listeners == 0 and VfxKit.live() < VfxKit.Cap and outcome.legs[#outcome.legs].result ~= "wall" then
		VfxKit.blobRing(Vector3.new(renderPos.X, groundY - F.BallRadius + 0.2, renderPos.Z), Vector3.yAxis, 0.8, 12, 1.5, 0.7, DUST)
	end
	game:GetService("TweenService"):Create(camera, TweenInfo.new(0.5), { FieldOfView = baseFov }):Play()
	task.delay(1.2, function()
		camera.CameraType = Enum.CameraType.Custom
		if ball.Parent then
			ball:Destroy()
		end
	end)
	do -- dev check (batch AF4): every landing of the last kick: vertical speed, s, lowest scaleY shown on the ball
		local parts = {}
		for i, l in ipairs(squashLog) do
			parts[i] = ("%.0f/%.2f/%.3f"):format(l.w, l.s, l.y)
		end
		workspace:SetAttribute("KKE_LastSquash", table.concat(parts, " "))
	end
	workspace:SetAttribute("KKE_LastMaxY", math.floor(peakY * 10) / 10) -- highest point of the ball in the last kick (dev check)
	workspace:SetAttribute("KKE_LastStopD", math.round(realOf(d, legs[#legs]) * 10) / 10)
	workspace:SetAttribute("KKE_LastStopX", math.round(d * 100) / 100) -- [DEV] batch EL1b: the same spot as a lane position -- where the ball stopped (dev check: must equal the server distance)
	-- batch AF1 dev checks: server distance, apex and swing of the first flight, its duration, when the apex came, how far from the lane centre
	-- the ball ever was and how far from the aim line it stopped
	workspace:SetAttribute("KKE_LastServerD", math.floor((outcome.stopD or outcome.d) * 10) / 10)
	workspace:SetAttribute("KKE_LastFlight", ("apex %.1f swing %.1f r1 %.0f time %.2f apexAt %.2f maxX %.1f stopOff %.1f"):format(
		peakY - groundY, maxSwing, path.r1, firstFlightT, if firstFlightT > 0 then apexT / firstFlightT else 0, maxAbsX, math.abs(x - aimX(toZ(d)))
	))
	return { endPos = renderPos, time = elapsed, wallHit = nil }
end

return BallSim
