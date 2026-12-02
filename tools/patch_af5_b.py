# batch AF5, part B: BallSim on the frame clock, slow motion off the foot, the new chase camera, probe hooks
import io

P = "F:\\KungfuKick\\src\\client\\BallSim.lua"
s = io.open(P, encoding="utf-8").read()


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (s.count(a), a[:70])
    s = s.replace(a, b)


rep("local Strobe = require(script.Parent.Strobe)\n", """local Strobe = require(script.Parent.Strobe)
local FrameClock = require(script.Parent.FrameClock)
local KickProbe = require(script.Parent.KickProbe)

-- batch AF5 (Features.KickSync): every smoothing of the kick camera follows dt (1 - e^(-k dt)); before, a fixed share per frame
local SYNC = Features.KickSync == true
local function ease(k: number, dt: number): number
	return if SYNC then 1 - math.exp(-k * dt) else math.clamp(dt * k, 0, 1)
end
""")
rep("""	for _, fn in ipairs(table.clone(listeners)) do
		task.spawn(fn, info)
	end""", """	KickProbe.event(if info.kind == "ground" then "contact" else info.kind)
	for _, fn in ipairs(table.clone(listeners)) do
		task.spawn(fn, info)
	end""")
rep("local function makeBall(pos: Vector3): (any, any)", "local function makeBall(pos: Vector3): (any, any, Vector3)")
rep("	return ball, mesh\nend", "	return ball, mesh, base\nend")
rep("	local ball, ballMesh = makeBall(startPos)", """	local ball, ballMesh, ballBase = makeBall(startPos)
	if KickProbe.on then -- [DEV] batch AF5
		KickProbe.setBall(ball, ballBase)
		KickProbe.event("release")
		if not plan.shakeShown then
			KickProbe.event("shake")
		end
	end""")
rep("""		workspace:SetAttribute("KKE_LastModel\"""", """		if KickProbe.recording then
			local m = KickProbe.meta
			m.v0, m.angle, m.r1, m.firstT, m.apex, m.showT = math.round(plan2.v0 * 10) / 10, math.round(plan2.angle * 10) / 10, math.round(plan2.r1 * 10) / 10, math.round(plan2.hops[1].T * 100) / 100, math.round(plan2.apex * 10) / 10, math.round(fmT * 100) / 100
			m.delay = math.round((tonumber(outcome.flight.delay) or 0) * 1000) / 1000
			m.level = level
		end
		workspace:SetAttribute("KKE_LastModel\"""")
rep("""	local probe = workspace:GetAttribute("KKE_Probe") == true -- [DEV] measurements: ball position (x, y, real lane z) every frame

	while ball.Parent and not done and not aborted do
		local rdt = RunService.RenderStepped:Wait() * slowRate() -- /kk slow: slows the show down to inspect effects
		while workspace:GetAttribute("KKE_Pause") == true and ball.Parent and not aborted do -- [DEV] freeze the show (pictures); the camera is free meanwhile
			RunService.RenderStepped:Wait()
		end
		if camKick.stop > 0 then -- batch AF2: hit-stop asked by the impact effect of the last frame
			local t0, hold = os.clock(), camKick.stop
			camKick.stop = 0
			while os.clock() - t0 < hold and ball.Parent do
				RunService.RenderStepped:Wait()
			end
		end
		elapsed += rdt
""", """	local probe = workspace:GetAttribute("KKE_Probe") == true -- [DEV] measurements: ball position (x, y, real lane z) every frame
	-- batch AF5 (Features.LaunchSlowMo): slow motion off the foot. The ball, its stretch, the trail and the effects read the PICTURE time
	-- (sdt per frame, from FlightModel.launchTau); the camera reads the real time (rdt, realT).
	local newCam = fm ~= nil and Features.LaunchSlowMo == true
	local launchV0 = if newCam and fm then fm.v0 else nil
	local launchU, realT = 0, 0
	local launchHalf = 0.5 * FlightModel.Launch.H
	local burst = false
	local lastLandS = 0
	local startLook = camStartCF.Position + camStartCF.LookVector * (startPos - camStart).Magnitude

	while ball.Parent and not done and not aborted do
		local rdt = FrameClock.wait() * slowRate() -- /kk slow: slows the show down to inspect effects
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
		end
		realT += rdt
		elapsed += sdt
""")
rep("""			tf += rdt
			local fd, h, fu, w = FlightModel.at(fm, tf)
			fh, fw, v = h, w, fu
			arrive = tf >= fmT or fd >= leg.d1
			if not arrive then
				d = fd
			end
			if flying then
				firstFlightT += rdt
			end""", """			tf += sdt
			local fd, h, fu, w = FlightModel.at(fm, tf)
			fh, fw, v = h, w, fu
			arrive = tf >= fmT or fd >= leg.d1
			if not arrive then
				d = fd
			end
			if flying then
				firstFlightT += sdt
			end""")
rep("""					local t0 = os.clock()
					while os.clock() - t0 < 0.12 and ball.Parent do
						local u = (os.clock() - t0) / 0.12
						local sq = 1 - 0.45 * math.sin(math.clamp(u, 0, 1) * math.pi)
						ballMesh.Scale = Vector3.new(1 + (1 - sq) * 0.5, 1 + (1 - sq) * 0.5, sq)
						RunService.RenderStepped:Wait()
					end""", """					local got = 0
					while got < 0.12 and ball.Parent do
						local sq = 1 - 0.45 * math.sin(math.clamp(got / 0.12, 0, 1) * math.pi)
						ballMesh.Scale = Vector3.new(1 + (1 - sq) * 0.5, 1 + (1 - sq) * 0.5, sq)
						got += FrameClock.wait()
					end""")
rep("""				table.insert(squashLog, { w = land.w, s = landS, y = 1 })""", """				lastLandS = landS
				table.insert(squashLog, { w = land.w, s = landS, y = 1 })""")
rep("""			spinRate += (want - spinRate) * math.clamp(rdt * 14, 0, 1)
			spinTilt += ((if air and arcIndex == 1 then FT.SpinTilt else 0) - spinTilt) * math.clamp(rdt * 6, 0, 1)
			spinCF = (CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinRate * rdt) * spinCF):Orthonormalize()
			spinAngle += spinRate * rdt""", """			spinRate += (want - spinRate) * ease(14, sdt)
			spinTilt += ((if air and arcIndex == 1 then FT.SpinTilt else 0) - spinTilt) * ease(6, sdt)
			spinCF = (CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinRate * sdt) * spinCF):Orthonormalize()
			spinAngle += spinRate * sdt""")
rep("				trail2(x, y, z, Lane.originZ, math.sqrt(v * v + fw * fw), air, rdt)", "				trail2(x, y, z, Lane.originZ, math.sqrt(v * v + fw * fw), air, sdt)")
rep("				Strobe.step(x, y, z, rdt)", "				Strobe.step(x, y, z, sdt)")
rep("		flightUpdate(renderPos, flyDir, v * scale, rdt)", "		flightUpdate(renderPos, flyDir, v * scale, sdt)")
rep("			power.update(renderPos, flyDir, v * scale, rdt)", "			power.update(renderPos, flyDir, v * scale, sdt)")

# the camera block
a = s.index("		-- CAMERA: hold the kick framing, then blend to the chase camera")
b = s.index("		distEvent.z, distEvent.wall, distEvent.v = z, passed + 1, v -- ONE table reused every frame")
s = s[:a] + """		-- CAMERA. Before batch AF5: hold the kick framing, then blend to the chase camera (behind and above the ball, looking down the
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
			local far = 0.95 * ballBase.Y / (0.012 * 2 * math.tan(math.rad(camera.FieldOfView) / 2))
			local room = far * far - (camSide.Y - y) ^ 2 - (camSide.X - x) ^ 2
			back = math.min(back, math.sqrt(math.max(room, 196)))
			if realT < launchHalf and renderPos.Z - back > startPos.Z - 7 then -- not past the kicker yet: his finish pose stays in view
				back = renderPos.Z - (startPos.Z - 7)
				camBack = back - camLag
			end
		end
		local chasePos = Vector3.new(camSide.X, camSide.Y, renderPos.Z - back)
		local chaseCF = CFrame.lookAt(chasePos, Vector3.new(chasePos.X, y + 0.6, renderPos.Z + 9)) -- looks along the lane axis only: level horizon
		local shortFov = 70
		if shortCam then
			chasePos = Vector3.new(startPos.X, 7, startPos.Z - 15)
			chaseCF = CFrame.lookAt(chasePos, renderPos + Vector3.new(0, 0.6, 0))
			shortFov = math.clamp(math.deg(2 * math.atan(20 / math.max((renderPos - chasePos).Magnitude, 1))), 24, 70)
		end
		local wantFov = 70
		local camPhase = "chase"
		if newCam then
			local a = math.clamp(realT / launchHalf, 0, 1)
			a = a * a * (3 - 2 * a)
			if a < 1 then
				-- the view turns onto the ball at once (b), the camera travels to its place behind the ball (a)
				local chaseLook = if shortCam then renderPos + Vector3.new(0, 0.6, 0) else Vector3.new(chasePos.X, y + 0.6, renderPos.Z + 9)
				camPos = camStart:Lerp(chasePos, a)
				camera.CFrame = CFrame.lookAt(camPos, startLook:Lerp(renderPos:Lerp(chaseLook, a), math.min(1, 3 * a))) + wobble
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
""" + s[b:]
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
