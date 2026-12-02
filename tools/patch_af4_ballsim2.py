# batch AF4: BallSim part 2: ball spin / squash / stretch, the new trail, the camera hold and the short-kick camera, the strobe ghosts
p = r'F:\KungfuKick\src\client\BallSim.lua'
s = open(p, encoding='utf-8').read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


rep('''local DUST = Color3.fromHex("FFF8EA")
''', '''local DUST = Color3.fromHex("FFF8EA")
-- batch AF4: tone of the trail by timing (Miss, OK, Good, Perfect); a Chi special is gold, a secret shot has its tier colour
local TONE = { Color3.fromRGB(196, 204, 216), Color3.fromRGB(255, 250, 235), Color3.fromRGB(57, 182, 255), Color3.fromRGB(255, 197, 49) }
''')
rep('''local VfxKit = require(script.Parent.VfxKit)
local MapKit = require(KKE.MapKit)
''', '''local VfxKit = require(script.Parent.VfxKit)
local MapKit = require(KKE.MapKit)
local Strobe = require(script.Parent.Strobe)
''')
# camera timing
rep('''	local renderPos = startPos
	local done = false
''', '''	local renderPos = startPos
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
		shortCam = total < 140
	end
	Strobe.begin()
''')
rep('''		spinAngle += (if flying then FT.SpinRate * (0.75 + 0.25 * FT.SwingQ[quality]) else math.min(v * scale / F.BallRadius, FT.RollSpinMax) * leg.dir) * rdt
		spinTilt += ((if flying then FT.SpinTilt else 0.15) - spinTilt) * math.clamp(rdt * 4, 0, 1)
''', '''		local air = leg.dir < 0 or y > groundY + 0.05
		if fm then
			-- batch AF4 spin: backspin in the air off the foot (axis tilted to the swerve side), then the ball takes the spin of the ground:
			-- on the ground it turns exactly with its rolling speed (shown up to 40 rad/s, above that the eye sees no difference)
			local want = if not air then math.min(v / F.BallRadius, 40) * leg.dir elseif arcIndex == 1 and leg.dir > 0 then -launchSpin else spinRate
			spinRate += (want - spinRate) * math.clamp(rdt * 14, 0, 1)
			spinTilt += ((if air and arcIndex == 1 then FT.SpinTilt else 0) - spinTilt) * math.clamp(rdt * 6, 0, 1)
			spinCF = (CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinRate * rdt) * spinCF):Orthonormalize()
			spinAngle += spinRate * rdt
		else
			spinAngle += (if flying then FT.SpinRate * (0.75 + 0.25 * FT.SwingQ[quality]) else math.min(v * scale / F.BallRadius, FT.RollSpinMax) * leg.dir) * rdt
			spinTilt += ((if flying then FT.SpinTilt else 0.15) - spinTilt) * math.clamp(rdt * 4, 0, 1)
		end
''')
rep('''		local stretching = plan.perfect and elapsed < 0.3
		-- topspin tilted towards the swerve side (not while the ball is stretched on a Perfect launch)
		ball.CFrame = if stretching
			then CFrame.lookAt(renderPos, renderPos + flyDir)
			else CFrame.new(renderPos) * CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinAngle % (2 * math.pi))
		trailUpdate(renderPos, v * scale, y > groundY + 0.35, passed + 1, spinAngle)
''', '''		local stretching = not fm and plan.perfect and elapsed < 0.3
		if fm then
			-- batch AF4 shape: off the foot the ball is stretched along its velocity for 0.2 s; every landing squashes it flat for 0.08 s
			if elapsed < 0.2 and level > 0 then
				local f = 1 - elapsed / 0.2
				ball.CFrame = CFrame.lookAt(renderPos, renderPos + flyDir)
				ballMesh.Scale = Vector3.new(1 - 0.03 * level * f, 1 - 0.03 * level * f, 1 + 0.14 * level * f)
				shaped = true
			elseif landAt >= 0 and elapsed - landAt < 0.08 then
				local sq = 1 - 0.3 * math.sin((elapsed - landAt) / 0.08 * math.pi)
				ball.CFrame = CFrame.new(renderPos - Vector3.new(0, F.BallRadius * (1 - sq), 0))
				ballMesh.Scale = Vector3.new(1 + (1 - sq) * 0.5, sq, 1 + (1 - sq) * 0.5)
				shaped = true
			else
				if shaped then
					ballMesh.Scale = Vector3.one
					shaped = false
				end
				ball.CFrame = CFrame.new(renderPos) * spinCF
			end
			if trail2 then
				trail2(x, y, z, Lane.originZ, math.sqrt(v * v + fw * fw), air, rdt)
			end
			if Strobe.on then
				Strobe.step(x, y, z, rdt)
			end
		else
			-- topspin tilted towards the swerve side (not while the ball is stretched on a Perfect launch)
			ball.CFrame = if stretching
				then CFrame.lookAt(renderPos, renderPos + flyDir)
				else CFrame.new(renderPos) * CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinAngle % (2 * math.pi))
			trailUpdate(renderPos, v * scale, y > groundY + 0.35, passed + 1, spinAngle)
		end
''')
rep('''		local chaseCF = CFrame.lookAt(chasePos, Vector3.new(chasePos.X, y + 0.6, renderPos.Z + 9)) -- looks along the lane axis only: level horizon
		local wantFov = 70
		if elapsed < CAM_PULL then
			local a = elapsed / CAM_PULL
''', '''		local chaseCF = CFrame.lookAt(chasePos, Vector3.new(chasePos.X, y + 0.6, renderPos.Z + 9)) -- looks along the lane axis only: level horizon
		local shortFov = 70
		if shortCam then
			chasePos = Vector3.new(startPos.X, 7, startPos.Z - 15)
			chaseCF = CFrame.lookAt(chasePos, renderPos + Vector3.new(0, 0.6, 0))
			shortFov = math.clamp(math.deg(2 * math.atan(20 / math.max((renderPos - chasePos).Magnitude, 1))), 24, 70)
		end
		local wantFov = 70
		if elapsed < camHold then
			local a = math.clamp(elapsed / camPull, 0, 1)
''')
rep('''			local blend = math.clamp((elapsed - CAM_PULL) / CAM_BLEND, 0, 1)
''', '''			local blend = math.clamp((elapsed - camHold) / camBlend, 0, 1)
''')
rep('''			wantFov = 80 + 10 * math.clamp(hs / 260, 0, 1) - 8 * math.clamp((elapsed - 2.5) / 1.5, 0, 1) * (1 - math.clamp(hs / 260, 0, 1))
''', '''			wantFov = 80 + 10 * math.clamp(hs / 260, 0, 1) - 8 * math.clamp((elapsed - 2.5) / 1.5, 0, 1) * (1 - math.clamp(hs / 260, 0, 1))
			if shortCam then
				wantFov = 80 + (shortFov - 80) * blend
			end
''')
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok')
