-- Kungfu Kick Evolution: client MVP (hold the button, release on the timing, watch the ball fly)
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local KKE = ReplicatedStorage:WaitForChild("KKE")
local remotes = KKE:WaitForChild("Remotes")
local Balance = require(KKE.Balance)
local KickSim = require(KKE.KickSim)
local LaneRuler = require(KKE.LaneRuler)
local VirtualDistance = require(KKE.VirtualDistance)
local Econ = require(KKE.Econ)
local Lane = require(script.Lane)
local BallSim = require(script.BallSim)
local Strobe = require(script.Strobe)
local PowerBar = require(script.PowerBar)
local TuningPanel = require(script.TuningPanel)
local KickAnim = require(script.KickAnim)
local KickProbe = require(script.KickProbe)
local FrameClock = require(script.FrameClock)
local Tuning = require(script.Tuning)
local SecretShot = require(KKE.SecretShot)
local SecretShotFX = require(script.SecretShotFX)
local SecretCutscene = require(script.SecretCutscene)
Tuning.Secret = SecretShot.Tiers -- batch AF3s: the secret shot table (shared, because the server rolls with it)
task.spawn(SecretShotFX.init, remotes)
task.spawn(require(script.NoticeCard).init, remotes) -- batch PK1: what the other players did (server/Notices)
task.spawn(require(script.FarHaze).init) -- batch F1: haze of the sky colour at the far end of the view
task.spawn(require(script.PrivateScene).init) -- batch PK1: the other players are hidden around a kick
local ShotPath = require(script.ShotPath)
local PlotView = require(script.PlotView)
local TeamUI = require(script.TeamUI)
local GameUI = require(script.GameUI)
local Letterbox = require(script.Letterbox)
local PitchCut = require(script.PitchCut)
local RevealBricks = require(script.RevealBricks)
local TierFX = require(script.TierFX)
local NeonRings = require(script.NeonRings)
local MapKit = require(KKE.MapKit)
local VfxKit = require(script.VfxKit)
local Features = require(KKE.Features)
local FlightModel = require(KKE.FlightModel)
local UserInputService = game:GetService("UserInputService")
local PowerFX = require(script.PowerFX)
local UIMotion = require(script.UIMotion)
local TweenService = game:GetService("TweenService")
local UIStyle = require(script.UIStyle)
local Stands = require(script.Stands)
local Sideline = require(script.Sideline)
local UILayout = require(script.UILayout)
local SFX = require(script.SFX)
local SoundData = require(script.SoundData)
local Tutorial = require(script.Tutorial)
local SettingsUI = require(script.SettingsUI)
local KickVFX = require(script.KickVFX)
local ImpactFX = require(script.ImpactFX)
local GateSmash = require(script.GateSmash)
GateSmash.init()
-- batch AF2 / AF2s: ground impact by strength. Sound: impact_l3 / l4 / l5 of pack_impact on the contact frame (SFX.ground; the old wall
-- sounds while that pack is not loaded). Levels 1 and 2 keep ball_land only.
ImpactFX.init(function(level: number, index: number)
	if index > 1 and level < 3 then
		return
	end
	if level >= 3 then
		SFX.ground(level)
	end
end)
local ItemKit = require(KKE.ItemKit)
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local RequestKick = remotes:WaitForChild("RequestKick")
local ReleaseKick = remotes:WaitForChild("ReleaseKick")
local ReportKick = remotes:WaitForChild("ReportKick")
local xuValue = player:WaitForChild("leaderstats"):WaitForChild("Cash")

local busy, charging, wantRelease = false, false, false
local hudAfterKick = false -- the full HUD came back after a kick; it stays until the player leaves the kick zone and enters again
local kickX, kickZ = 0, 0
local laneX: number? = nil -- fixed lane centre; standing off to the side makes the ball travel diagonally toward the wall
local plan: any = nil -- flight path of the kick being prepared (ShotPath)
local kickCF = CFrame.new() -- kicking stance position, facing the direction the ball leaves the foot
local headline = ""
local meterMax, progressMax = 0, 0 -- the distance meter and Luck only go up within one kick (a rebounding ball does not lower the numbers)
local world = 1 -- world of the current kick (belt + 1)
local kickLuck = { base = 1, lk = 0, aura = 1, perfect = false } -- to show Luck running with the ball
local wallLines: { [number]: any } = {} -- cash line of each wall for the kick in flight (sent by the server, Ball and timing Streak already applied)
local playScale = 1 -- playback speed-up factor of the kick in flight (very long kicks are fast-forwarded evenly)

local function attrNum(name: string): number
	local v = player:GetAttribute(name)
	return if typeof(v) == "number" then v else 0
end

local function rootPos(): Vector3
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return if root then (root :: BasePart).Position else Vector3.zero
end

-- Cash on the HUD: amount the server has already added + the pending amount of the kick in flight
local function showXu(pending: number?)
	local extra = if pending and pending >= 1 then ("  (+%s)"):format(KickSim.fmt(pending)) else ""
	local perSec = player:GetAttribute("CashPerSec")
	local _ = extra
	PowerBar.setCash(math.floor(xuValue.Value), if typeof(perSec) == "number" then perSec else 0)
end

local teeBall: BasePart? = nil
local teeBase = Vector3.one * 1.5 -- real size of the placed ball mesh
local savedSpeed: number? = nil

local function humanoid(): Humanoid?
	local char = player.Character
	return char and char:FindFirstChildOfClass("Humanoid")
end

-- lock movement from holding the button until the kick is done so the character stands right at the ball
local function lockMove(lock: boolean)
	local hum = humanoid()
	if not hum then
		return
	end
	if lock and not savedSpeed then
		savedSpeed = hum.WalkSpeed
		hum.WalkSpeed = 0
	elseif not lock and savedSpeed then
		hum.WalkSpeed = savedSpeed
		savedSpeed = nil
	end
end

local function ballStart(): Vector3
	local p = kickCF * Vector3.new(KickAnim.ballSide, 0, -KickAnim.ballAhead)
	return Vector3.new(p.X, 0.2 + Balance.Flight.BallRadius, p.Z)
end

local function clearTee()
	if teeBall then
		teeBall:Destroy()
		teeBall = nil
	end
end

-- ball placed in front of the right foot while timing the release
local function placeTee()
	clearTee()
	local tier = player:GetAttribute("Ball")
	local b = ItemKit.clone(("Ball_%d"):format(if typeof(tier) == "number" then math.clamp(tier, 0, 6) else 0), nil) -- placed ball: mesh matches the equipped ball tier
	b.Name = "KKETee"
	teeBase = b.Size
	b.Anchored = true
	b.CanCollide = false
	b.Position = ballStart()
	b.Parent = Lane.root
	teeBall = b
end

-- Film the whole kick motion from the side, low; when the foot touches the ball, hand back so BallSim follows the ball
-- onward from this exact camera position.
local kickPlaying = false -- kick motion (including recovery and walking back to the spot) still playing
-- batch LV1: LEAVE works during a kick too. leavable = the ball has left the foot (flight, discovery scene, result card);
-- leaving = LEAVE was pressed in that time: the rest of the show is cut short, the result and the Cash are the server's.
local leavable, leaving = false, false
local rulerClock = { t = 0, d = 0 } -- batch EL1b: last real distance of the flying ball (for the real speed on the HUD)
local ballFlying = false -- batch AF5b: the ball of this kick is in flight (BallSim.run is running)
-- batch AF4 (Features.FlightV2): how flat the ball is pressed on the foot in the hit-stop of this kick (nil = the value of KickVFX)
local teeSquash: number? = nil
local kickQ = 2 -- batch K: quality of this kick as the server sent it (1 Miss .. 4 Perfect, 5 Chi special / secret shot)
local kickSerial = 0

-- After the kick the character walks back to the kicking position and turns to face the kick direction again, no instant teleport.
local function walkBack(char: Model, root: BasePart, startPos: Vector3)
	local hum = char:FindFirstChildOfClass("Humanoid")
	if not hum or not char.Parent then
		return
	end
	hum.WalkSpeed = if savedSpeed and savedSpeed > 0 then savedSpeed else 16 -- batch AD1: on a kick spot the saved speed is 0 (locked): walk back at normal speed
	hum:MoveTo(startPos)
	local t0 = os.clock()
	while char.Parent and os.clock() - t0 < 4 and not leaving do
		local d = root.Position - startPos
		if Vector3.new(d.X, 0, d.Z).Magnitude < 0.6 then
			break
		end
		task.wait()
	end
	if savedSpeed then
		hum.WalkSpeed = 0 -- movement still locked until finish()
	end
	local from = root.CFrame
	local to = CFrame.lookAt(root.Position, root.Position + kickCF.LookVector)
	local a = 0
	while a < 1 and char.Parent and not leaving do
		a = math.min(a + RunService.RenderStepped:Wait() / 0.25, 1)
		root.CFrame = from:Lerp(to, a)
	end
end

-- KICK-LOOP SOUND (SFX): the charge sound currently playing, walls broken in this kick (so the coin sound steps up a note), previous boss HP
local chargeSound: Sound? = nil
local CHARGE_LEAD = 1.2 -- seconds: peak of the charge sound measured from its start
local brokenThisKick = 0
local wallLeft: { [number]: number } = {}
local MAT_SOUND = { "paper", "wood", "brick", "glass" }
local KICK_SOUND = { PERFECT = "kick_perfect", GOOD = "kick_good", OK = "kick_ok", MISS = "kick_miss" }
local SPECIAL_SOUND = { [0] = "sp_force", "sp_wind", "sp_fire", "sp_thunder", "sp_tiger", "sp_dragon", "sp_divine" }
local flightInfo = { luck = 1, zone = 1, meters = 0, nextN = 1, remain = 0, frac = 0, fast = 1, speed = 0 }
local powerImpact: ((Vector3, Vector3) -> ())? = nil -- Special Move: function called on the exact ball-contact frame (returned by PowerFX.windup)

-- special = a Special Move kick: camera drops 2 studs, moves 15% closer, tilts 3 degrees while charging; 0.08 s freeze on contact
local function filmKick(tier: string, special: boolean?)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not char or not root then
		return
	end
	-- stand exactly where the ball was placed (kickX, kickZ), facing the kick direction
	local startPos = Vector3.new(kickX, root.Position.Y, kickZ)
	local startCF = CFrame.lookAt(startPos, startPos + kickCF.LookVector)
	root.CFrame = startCF
	local T = Tuning.values
	root.Anchored = true -- move the character manually along the motion's run-up
	kickPlaying = true
	Letterbox.show() -- black bars for the run-up and the strike (batch AC7)
	KickAnim.use(tier) -- kick pose by timing: Miss / OK-Good / Perfect
	local setTime, stop = KickAnim.drive(char)
	local strike = KickAnim.strikeTime
	if KickProbe.on then -- [DEV] batch AF5
		KickProbe.driven = true
		KickProbe.setBall(teeBall, teeBase)
		KickProbe.setKicker(char)
		KickProbe.ballStep, KickProbe.camStep = FrameClock.where, FrameClock.where
	end
	local rate = strike / math.max(T.KickShotTime, 0.1)
	local camera = workspace.CurrentCamera
	local from = camera.CFrame
	camera.CameraType = Enum.CameraType.Scriptable
	local ang = math.rad(T.KickCamAngle) -- 0 = level with the right hip, positive = diagonally toward the front
	-- midway between the stance and the ball (the ball may be offset sideways: ballSide)
	local mid = startCF * Vector3.new(KickAnim.ballSide * 0.5, 0, -KickAnim.ballAhead * 0.5)
	local camPos = startCF * Vector3.new(KickAnim.ballSide * 0.5 + math.cos(ang) * T.KickCamDist, T.KickCamHeight, -KickAnim.ballAhead * 0.5 - math.sin(ang) * T.KickCamDist)
	local t, real = 0, 0
	local function advance(dt: number)
		-- slow motion for a beat right before the foot touches the ball
		local slow = if not UIMotion.reduced and t >= strike - KickAnim.slowWindow and t < strike then KickAnim.slowRate else 1 -- Reduce motion: no slow motion
		local dev = workspace:GetAttribute("KKE_Slow") -- /kk slow
		t += dt * rate * slow * (if typeof(dev) == "number" then math.clamp(dev, 0.1, 1) else 1)
		setTime(t)
		KickProbe.anim = t
		-- diagonal run-up: advance by travel, shift sideways by side (the character's X axis)
		root.CFrame = startCF * CFrame.new(KickAnim.side(t), 0, -KickAnim.travel(t))
	end
	local fx = KickVFX.begin(char, tier, attrNum("Aura")) -- charge wind tinted with the equipped Chi colour
	local lastDt = 1 / 60
	while t < strike do
		local dt = FrameClock.wait()
		lastDt = dt
		real += dt
		advance(dt)
		fx.step(t / strike) -- charge gathers around the foot during the run-up
		-- charge sound: its peak is 1.2 s into the sound, so start it when 1.2 s (real time, slow motion included) remain before the foot touches the ball
		if not chargeSound then
			local slowFrom = strike - KickAnim.slowWindow
			local slowK = if UIMotion.reduced then 1 else KickAnim.slowRate
			local left = if t < slowFrom then (slowFrom - t) / rate + KickAnim.slowWindow / (rate * slowK) else (strike - t) / (rate * slowK)
			if left <= CHARGE_LEAD then
				chargeSound = SFX.play("charge", { skip = CHARGE_LEAD - left }) -- performance shorter than 1.2 s: skip the beginning so the peak still lands on ball contact
				player:SetAttribute("KKE_SfxCharge", os.clock())
				player:SetAttribute("KKE_SfxChargeSkip", math.max(CHARGE_LEAD - left, 0))
			end
		end
		local a = math.clamp(real / 0.3, 0, 1)
		a = a * a * (3 - 2 * a)
		local look = mid:Lerp(root.Position, 0.5) + Vector3.new(0, 0.3, 0)
		local shot = CFrame.lookAt(camPos, look)
		if special and not UIMotion.reduced then
			local s = math.clamp((t - 0.2) / 0.9, 0, 1)
			s = s * s * (3 - 2 * s)
			local near = camPos:Lerp(look, 0.15 * s) - Vector3.new(0, math.min(2 * s, camPos.Y - 1.2), 0)
			shot = CFrame.lookAt(near, look) * CFrame.Angles(0, 0, math.rad(3 * s))
		end
		camera.CFrame = from:Lerp(shot, a)
	end
	-- foot touches the ball: hit-stop (animation + ball pause for a few frames, ball squashes flat; PERFECT spins in place), then the ball flies
	task.delay(0.5, Letterbox.hide) -- the bars leave as the camera turns to chase the ball
	local ballPos, dir = ballStart(), kickCF.LookVector
	local hold, squash = fx.impact(ballPos, dir)
	if KickProbe.on then
		KickProbe.event("marker")
		KickProbe.event("stopBegin")
		KickProbe.event("footFx")
		KickProbe.event("kickSound")
		KickProbe.phase("hitstop")
	end
	local bulge = 0.5
	if teeSquash then -- flatter with the strength of the kick; the other two axes swell as in the secret cutscene (0.8 against 0.62)
		squash, bulge = teeSquash, 0.44
	end
	-- KICK SOUND: same frame as the impact effect and the freeze. A Special Move plays its own Chi sound INSTEAD of the kick sound, ambience ducks 50% for 0.6 s.
	SFX.stop(chargeSound, 0.03)
	chargeSound = nil
	player:SetAttribute("KKE_SfxChargeLead", os.clock() - (player:GetAttribute("KKE_SfxCharge") or os.clock()) + (player:GetAttribute("KKE_SfxChargeSkip") or 0)) -- position within the charge sound at ball contact (target: 1.2)
	if special then
		SFX.impact(SPECIAL_SOUND[attrNum("Aura")] or "sp_force")
		SFX.duckAmbient(0.5, 0.6)
	else
		SFX.impact(KICK_SOUND[tier] or "kick_ok")
	end
	if special or tier == "PERFECT" then
		SFX.play("cheer_short", { delay = 0.15 })
	end
	if special then
		hold = 0.08
	end
	-- batch K (Features.ContactBeat): the hit-stop lasts by timing (FlightModel.Contact.Hitstop), so the flat ball on the foot is seen
	local beatHold = if Features.KickSync and Features.LaunchSlowMo and teeSquash then FlightModel.contactHold(kickQ) else nil
	if beatHold then
		hold = beatHold
	end
	if UIMotion.reduced then
		hold = 0 -- Reduce motion: no freeze when the foot touches the ball
	end
	local tee = teeBall
	local teeMesh = tee
	local h0 = os.clock()
	-- batch AF5 (Features.KickSync): the hit-stop runs on the frame clock of the kick and lasts at least 4 RENDERED frames (3 at 30 frames
	-- per second); the ball is flat from its first frame (the contact frame) and the camera shake starts in that frame too
	local sync = Features.KickSync and hold > 0
	local held, shown = 0, 0
	local floorFrames = if lastDt > 1 / 45 then 3 else 4
	if beatHold then
		floorFrames = if lastDt > 1 / 45 then 4 else 6
	end
	local fov0 = camera.FieldOfView
	local shotCF = camera.CFrame
	local kickShake = if sync and not UIMotion.reduced then math.max(fx.shake, 0.25) else 0
	if kickShake > 0 then
		KickProbe.event("shake")
		if plan then
			plan.shakeShown = true
		end
	end
	while if sync then held < hold or shown < floorFrames else os.clock() - h0 < hold do
		local u = if sync then math.clamp(held / hold, 0.35, 1) else (os.clock() - h0) / hold
		if beatHold then -- flat at once, deepest from the middle of the hit-stop on; the camera pushes in lightly (field of view -4 and back)
			u = math.clamp(held / (0.5 * hold), 0.35, 1)
			if not UIMotion.reduced then
				camera.FieldOfView = fov0 - 4 * math.sin(math.clamp(held / hold, 0, 1) * math.pi)
			end
		end
		if tee and teeMesh then
			local sq = 1 - (1 - squash) * math.sin(math.clamp(u, 0, 1) * math.pi * 0.5)
			tee.Size = Vector3.new(1 + (1 - sq) * bulge, 1 + (1 - sq) * bulge, sq) * teeBase
			tee.CFrame = CFrame.lookAt(ballPos + dir * (1 - sq) * Balance.Flight.BallRadius, ballPos + dir * 4)
				* CFrame.Angles(0, 0, if tier == "PERFECT" then u * 14 else 0)
		end
		if kickShake > 0 then
			local k = kickShake * (1 - 0.5 * math.clamp(held / hold, 0, 1)) * 2
			camera.CFrame = shotCF + Vector3.new(math.noise(held * 30, 0) * k, math.noise(0, held * 30) * k, 0)
		end
		if workspace:GetAttribute("KKE_PauseBeat") == shown then -- [DEV] freeze on frame n of the hit-stop (0 = the contact frame), for pictures
			workspace:SetAttribute("KKE_PauseBeat", nil)
			workspace:SetAttribute("KKE_Pause", true)
			while workspace:GetAttribute("KKE_Pause") == true do
				FrameClock.wait()
			end
		end
		shown += 1
		held += FrameClock.wait()
	end
	if kickShake > 0 then
		camera.CFrame = shotCF
	end
	if beatHold then
		camera.FieldOfView = fov0
	end
	KickProbe.event("stopEnd")
	fx.release(ballPos, dir)
	TierFX.fly(dir) -- batch G3
	if powerImpact then -- Special Move: star flash twice as big, three shock rings, FOV +12, scene brightens again, name banner slides out
		powerImpact(ballPos, dir)
		powerImpact = nil
	elseif tier == "PERFECT" and not UIMotion.reduced and not Features.LaunchSlowMo then -- Perfect: FOV +6 then back within 0.25 s (batch AF5: the burst off the foot does it)
		local base = 70 -- batch AD3: fixed default
		camera.FieldOfView = base + 6
		TweenService:Create(camera, TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { FieldOfView = base }):Play()
	end
	local devHold = workspace:GetAttribute("KKE_Hold") -- [DEV] /kk hold n: hold a near-freeze for n real seconds right at ball contact to inspect the visuals (does not change the kick result)
	if typeof(devHold) == "number" and devHold > 0 then
		local prev = workspace:GetAttribute("KKE_Slow")
		workspace:SetAttribute("KKE_Slow", 0.1)
		workspace:SetAttribute("KKE_ImpactAt", os.clock())
		task.wait(devHold)
		workspace:SetAttribute("KKE_Slow", prev)
		workspace:SetAttribute("KKE_ImpactAt", nil)
	end
	if plan then
		plan.shake = if UIMotion.reduced then 0 else fx.shake -- shake by timing tier: Good half, Perfect full
	end
	-- the follow-through keeps playing while the camera already follows the ball
	task.spawn(function()
		while t < KickAnim.duration and char.Parent and not leaving do
			-- batch K: in the slow motion off the foot the follow-through is slowed with the ball (BallSim.pictureRate; 1 otherwise)
			advance(FrameClock.wait() * (if beatHold then BallSim.pictureRate else 1))
		end
		fx.stop()
		stop()
		KickProbe.driven = false
		root.Anchored = false
		if not leaving then -- LEAVE: the server has put the character behind the pad
			walkBack(char, root, startPos)
		end
		kickPlaying = false
	end)
end

-- SECRET SHOT CUTSCENE (batch G5): replaces filmKick for a secret shot. The body, the ball on the tee and the camera play the samples of
-- client/SecretCutData; then the character walks back and the flight starts as after any kick. Returns false when nothing could be played.
local function playSecretCut(tier: number, o: any): boolean
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not char or not root then
		return false
	end
	local startPos = Vector3.new(kickX, root.Position.Y, kickZ)
	root.CFrame = CFrame.lookAt(startPos, startPos + kickCF.LookVector)
	root.Anchored = true
	kickPlaying = true
	Letterbox.show()
	PowerBar.setMode("hidden") -- only the cutscene and its banner are on the screen
	if chargeSound then
		SFX.stop(chargeSound, 0.03)
		chargeSound = nil
	end
	local dir = kickCF.LookVector
	local took = SecretCutscene.play(tier, {
		character = char,
		kickCFrame = kickCF,
		outcome = o,
		ground = Vector3.new(kickX, ballStart().Y - 0.75, kickZ), -- the ball rests 0.75 above the ground in the samples
		ball = teeBall,
		ballBase = teeBase,
		cancelled = function()
			return leaving
		end,
		onContact = function(at: Vector3)
			if not SecretCutscene.hitSound then -- batch U4: the cutscene has its own contact sound (pack_fx); this one while it is not loaded
				SFX.impact(KICK_SOUND.PERFECT)
			end
			SFX.play("cheer_short", { delay = 0.15 })
			Stands.cheer()
			if powerImpact then
				powerImpact(at, dir)
				powerImpact = nil
			end
		end,
		onDone = function() -- batch U3: the body has landed (under the flight, or at once when nothing was played or on LEAVE)
			task.spawn(function()
				root.Anchored = false
				if not leaving and root.Parent then
					walkBack(char, root, startPos)
				end
				kickPlaying = false
			end)
		end,
	})
	if took <= 0 then
		root.Anchored = false
		kickPlaying = false
		Letterbox.hide()
		return false
	end
	Letterbox.flash() -- white flash on the cut from the cutscene to the flight
	task.delay(0.3, Letterbox.hide)
	TierFX.fly(dir)
	if plan then
		plan.shake = if UIMotion.reduced then 0 else 1
		plan.joinFrom = SecretCutscene.endBall -- batch U3: the flight picks the ball up where the cutscene left it
	end
	return true
end

-- CAMERA RESET (batch AD3): the ONE place that gives the camera back after a kick, whatever way the kick ended: field of view to the default 70
-- within 0.3 s, the Humanoid as subject, and the normal follow camera unless a kick spot is held (there the stance camera takes over).
local DEFAULT_FOV = 70
local function resetCamera()
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	if math.abs(camera.FieldOfView - DEFAULT_FOV) > 0.05 then
		TweenService:Create(camera, TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { FieldOfView = DEFAULT_FOV }):Play()
	end
	local hum = humanoid()
	if hum then
		camera.CameraSubject = hum
	end
	if typeof(player:GetAttribute("KickSpot")) ~= "number" then
		camera.CameraType = Enum.CameraType.Custom
	end
end

local function finish()
	TierFX.stop()
	busy = false
	leavable, leaving = false, false
	resetCamera()
	Tutorial.phase("idle")
	GameUI.setBusy(false)
	PowerBar.setMode("main")
	Stands.focus(0)
	Lane.rebase(0) -- return the lane to its real position around the Kick Spot
	clearTee()
	lockMove(false)
	PowerBar.setButtonEnabled(true)
end

local function onBallEvent(kind: string, d: any)
	if kind == "speed" then
		playScale = d.scale
	elseif kind == "mark" then
		-- the ball passed distance mark n: coin sound one note higher per mark in this kick, cash pops at the mark
		SFX.play("coin", { rate = 2 ^ (SoundData.CoinSteps[math.min(brokenThisKick, #SoundData.CoinSteps - 1) + 1] / 12) })
		brokenThisKick += 1
		PowerBar.setResult(("%s · Mark %d"):format(headline, d.n))
		local line = wallLines[d.n]
		if line then
			if d.first then
				PowerBar.popWall(d.n, line.cash + line.firstCash, true, Econ.gemsOfMark(d.n), true)
			else
				PowerBar.addShot(line.cash + line.firstCash)
			end
		end
	elseif kind == "land" then -- batch NB1: the one landing of the kick; levels 3 and up get their own impact sound (ImpactFX)
		if d.level < 3 then
			SFX.play("ball_land", { gain = 1 })
		end
		TierFX.land(d.level) -- batch G3: the burst of the ball tier and the Chi tier
		KickProbe.event("landSound")
	elseif kind == "bounce" then
		SFX.play("ball_land", { gain = math.max(1 - 0.2 * d.n, 0.3) })
		KickProbe.event("landSound")
	elseif kind == "theWall" then
		-- the ball slammed into The Wall: existing wall impact sounds, the crowd goes wild, Belt Up unlocks the first time
		SFX.play("crack_brick", { wallFree = true })
		SFX.play("boss_phase", { wallFree = true })
		SFX.play("cheer_big", { delay = 0.3 })
		Stands.cheer()
		Sideline.cheer()
		local line = wallLines[Econ.WallCount]
		if line then
			PowerBar.popWall(Econ.WallCount, line.cash + line.firstCash, d.first == true, if d.first then Econ.GemsBoss[Econ.WallCount] or 0 else 0, true)
		end
		if d.first then
			GameUI.banner(("THE WALL! +%d Gems\nBELT UP UNLOCKED"):format(Econ.GemsBoss[Econ.WallCount] or 0), nil, 4)
			if Features.Rebirth then
				GameUI.guide("temple")
			end
		else
			GameUI.banner("THE WALL!", nil, 2.5)
		end
	elseif kind == "dist" then
		-- distance meter running with the ball + the next mark
		local nextN = math.min(d.wall, Econ.WallCount)
		-- batch EL1b: d.z is the ball's place ON THE LANE; every number on the screen is the real distance
		local zReal = if LaneRuler.on and typeof(d.real) == "number" then d.real else LaneRuler.real(d.z, KickSim.world)
		local speedReal = d.v
		if LaneRuler.on then
			local nowT = os.clock()
			if zReal > rulerClock.d and nowT > rulerClock.t and nowT - rulerClock.t < 0.5 then
				speedReal = (zReal - rulerClock.d) / (nowT - rulerClock.t)
			elseif d.v <= 0 then
				speedReal = 0
			end
			rulerClock.t, rulerClock.d = nowT, zReal
		end
		meterMax = math.max(meterMax, VirtualDistance.toMeters(zReal))
		progressMax = math.max(progressMax, math.min(KickSim.progress(zReal), (d.wall - 1) + 0.999))
		local luck = (kickLuck.base + Econ.LuckPerQ * progressMax + Econ.LuckPerLevel * kickLuck.lk) * (if kickLuck.perfect then Econ.PerfectLuck else 1) * kickLuck.aura
		local markAt, segStart = KickSim.wallZ(nextN), KickSim.wallZ(d.wall - 1)
		SFX.wind(d.v * playScale) -- wind follows the ball speed (fast-forwarded kicks use the displayed speed)
		local F = flightInfo -- one table reused every frame (PowerBar.setFlight reads it at once)
		F.luck = luck
		F.zone = d.wall -- marks passed + 1
		F.meters = meterMax
		F.nextN = nextN
		F.remain = math.max(markAt - zReal, 0)
		F.frac = (zReal - segStart) / math.max(markAt - segStart, 1)
		F.fast = playScale
		F.speed = speedReal
		PowerBar.setFlight(F)
	end
end
local function release()
	if not charging then
		wantRelease = busy -- released before the server answered: release as soon as the answer arrives
		return
	end
	charging = false
	SFX.holdStop() -- hold wind fades out in 50 ms
	Tutorial.phase("busy") -- tutorial: button released, the kick is playing
	local t = workspace:GetServerTimeNow()
	PowerBar.stop()
	local res = ReleaseKick:InvokeServer(t)
	if not res then
		finish()
		return
	end
	local o = res.outcome
	-- release sound by timing tier + charge sound (peak lands on ball contact) + 3 run-up steps
	if res.ri == 4 then
		SFX.play("rel_perfect")
	else
		SFX.play("rel_tick", { rate = if res.ri == 1 then 0.8 elseif res.ri == 3 then 1.2 else 1 })
	end
	for _, at in ipairs({ 0.3, 0.6, 0.9 }) do
		SFX.play("step", { delay = at })
	end
	local incomeBefore = attrNum("CashPerSec") -- team income before this kick (the server only updates the pitch when the kick settles)
	world = res.w
	headline = ("%s%s x%.1f%s"):format(if o.special then "SPECIAL MOVE · " else "", res.tier, res.mult * (if o.special then 2 else 1), "") -- batch AF1: every kick swerves now, so the CURVE tag is gone
	-- SECRET SHOT (batch AF3s): the tier is in the server's result; the client only shows it (banner, trail colour, level 5 impact, cutscene frame)
	local secretTier = SecretShot.clean(o.secretTier)
	plan.trailTint = if secretTier > 0 then SecretShot.glow(secretTier) else nil
	if secretTier > 0 then
		headline = "SECRET SHOT · " .. headline
		SecretShotFX.banner(secretTier, Features.SecretCut and SecretCutscene.ready)
	end
	plan.perfect = res.tier == "PERFECT" or o.special or secretTier > 0 -- brighter, thicker trail
	plan.world = world -- batch AF1: the flight shape needs the zone gate distances of this world
	kickLuck = { base = Econ.luckBase(world), lk = attrNum("Up_Luck"), aura = Econ.Auras[attrNum("Aura") + 1].mult, perfect = res.tier == "PERFECT" }
	PowerBar.setResult(headline)
	PowerBar.showTier(res.tier, res.mult * (if o.special then 2 else 1))
	PowerBar.showFormula((res.power or 0) * Econ.S(world), res.tier, res.mult, o.special == true) -- the power calculation of this kick
	table.clear(wallLines)
	for _, line in ipairs(o.lines or {}) do
		wallLines[line.n] = line
	end
	plan.power = nil
	if o.special or res.tier == "PERFECT" then
		Stands.cheer() -- the crowd jumps and raises hands on a Perfect or Special Move kick
		Sideline.cheer()
	end
	if o.special then -- SPECIAL MOVE: its own visuals by equipped Chi (PowerFX); t = 0 is the button release
		local char = player.Character
		if char then
			powerImpact = PowerFX.windup(char, attrNum("Aura"))
		end
		plan.power = attrNum("Aura")
	end
	teeSquash = nil
	kickQ = if o.special or secretTier > 0 then 5 else math.clamp(tonumber(res.ri) or 2, 1, 4)
	if Features.FlightV2 and typeof(o.flight) == "table" then
		kickQ = math.clamp(math.floor(tonumber(o.flight.q) or kickQ), 1, 5)
		teeSquash = if secretTier > 0 then 0.34 elseif o.special then 0.38 else ({ 0.80, 0.68, 0.56, 0.45 })[math.clamp(res.ri, 1, 4)]
	end
	KickVFX.color = PowerBar.chargeColor -- batch AD1: the contact shock ring takes the colour the meter had on release
	if KickProbe.on then -- [DEV] batch AF5: one record per kick, t = 0 here
		KickProbe.begin()
		local m = KickProbe.meta
		m.d, m.tier, m.special, m.secret, m.wall = o.d, res.tier, o.special == true, secretTier, o.wall == true
		m.sync, m.slowMo = Features.KickSync, Features.LaunchSlowMo
	end
	-- batch G5: a secret shot plays its cutscene instead of the run-up (and the normal run-up when the cutscene is not available)
	if not (secretTier > 0 and Features.SecretCut and SecretCutscene.ready and playSecretCut(secretTier, o)) then
		filmKick(if o.special then "PERFECT" else res.tier, o.special) -- Special Move uses the PERFECT pose
	end
	clearTee()
	meterMax, progressMax = 0, 0
	playScale = 1
	PowerBar.beginFlight()
	PowerBar.setMove(if o.special then PowerFX.Moves[attrNum("Aura")] else nil) -- top left: name of the Special Move in flight
	-- batch LV1: from here LEAVE cuts the show short; and a flight that runs 3 s over its show time is ended (safety net)
	kickSerial += 1
	local serial = kickSerial
	local flying = true
	leavable = true
	ballFlying = true
	local showTime = (tonumber(o.time) or 0) / math.max(tonumber(o.scale) or 1, 1)
	if Features.FlightV2 and typeof(o.flight) == "table" then
		showTime = (tonumber(o.flight.T) or showTime) + (tonumber(o.flight.delay) or 0) + (if o.wall then 1.1 else 0) -- batch AF4: the model's time, as on the server (AF5: plus the slow motion off the foot)
	end
	local devSlow = workspace:GetAttribute("KKE_Slow") -- [DEV] /kk slow stretches the show: the safety net waits as much longer
	task.spawn(function()
		local left = showTime / (if typeof(devSlow) == "number" then math.clamp(devSlow, 0.1, 1) else 1) + 3
		while left > 0 do
			local dt = task.wait(0.1)
			if workspace:GetAttribute("KKE_Pause") ~= true then -- [DEV] a frozen show does not run the clock down
				left -= dt
			end
		end
		if flying and serial == kickSerial then
			BallSim.abort()
		end
	end)
	-- res.outcome = result already computed by the server (walls broken, stop position); the client only replays it and reports when done
	-- batch G2: the cracks of the landing pit glow in the rarity colour of the footballer this kick has won
	ImpactFX.rarityTone = if Features.RevealBricks and RevealBricks.ready and res.recruit then RevealBricks.Colors[math.clamp(math.floor(tonumber(res.recruit.rarity) or 1), 1, 6)] else nil
	local result = BallSim.run(ballStart() + Vector3.new(0, 0.1, 0), res.outcome, plan, onBallEvent)
	ImpactFX.rarityTone = nil
	flying = false
	ballFlying = false
	SFX.windStop() -- ball stopped: wind fades out in 150 ms
	if not o.wall then
		SFX.play("ball_land", { gain = 0.5 }) -- the ball rolls to a stop
	end
	KickProbe.phase("stop")
	PowerBar.addShot(o.distCash or 0) -- add the remaining flight-distance cash: "This kick" now equals the result card total
	if leaving then -- LEAVE during the flight: no result scenes; the server has settled the kick already
		PowerBar.setMove(nil)
		while kickPlaying do
			task.wait()
		end
		finish()
		return
	end
	ReportKick:FireServer(result.wallHit) -- includes the point where the ball really hit the wall (only so the server remembers where to draw the crack, no effect on rewards)
	task.wait(0.5)
	PowerBar.setResult(("%s · %d marks · %s · +%s"):format(headline, o.broke, UIStyle.meters(o.d), UIStyle.money(o.cash)))
	-- result board (2 s max, pressing KICK skips it) then the "player discovery" scene where the ball stopped
	PowerBar.setMove(nil)
	-- sequence: player discovery (where the ball stopped) then the result card (closes itself after 5 s, a tap or KICK skips it)
	if KickProbe.on then
		KickProbe.event("result")
		KickProbe.phase("result")
		task.delay(0.25, KickProbe.finish)
	end
	if res.recruit and not leaving then
		-- ball blocked by the wall: the player appears IN FRONT of the wall (back toward the Kick Spot), not mixed into the wall
		local where = if o.wall then result.endPos - Vector3.new(0, 0, 12) else result.endPos
		local bricks = Features.RevealBricks and RevealBricks.ready
		if bricks then -- batch G2: assembled from bricks beside the pit, then the Discovery screen with the footballer already standing
			PowerBar.setMode("hidden")
			local spot = Vector3.new(where.X, 0.25, where.Z + 6)
			TeamUI.revealSound(res.recruit.rarity)
			local club = RevealBricks.play(res.recruit, Vector3.new(where.X, 0.3, where.Z), spot, CFrame.lookAt(spot + Vector3.new(4, 4.5, 10), spot + Vector3.new(0, 3, 0)))
			TeamUI.reveal(res.recruit, where, { figure = true, club = club })
			RevealBricks.clear()
		else
			TeamUI.reveal(res.recruit, where)
		end
		Letterbox.flash() -- white flash as the Discovery scene closes (batch AC7)
		local rec = res.recruit
		if rec.placed and typeof(rec.slot) == "number" then
			task.wait(0.2) -- under the flash
			-- camera cut to the own pitch: the new footballer pops up on its pad (batch AC9; AD1: effect by rarity).
			-- batch U5: after the brick reveal it is assembled there from bricks in 0.5 s (this replaces the "On your pitch" banner)
			PitchCut.play(rec.slot, rec.rarity, bricks)
		elseif not (rec.sold and rec.sold.self) and typeof(rec.bench) == "number" then
			GameUI.banner(("Added to bench (%d/%d)"):format(rec.bench, Econ.BenchSize), nil, 2, 0.24)
		end
	end
	if not leaving then
		PowerBar.setMode("hidden") -- hide the HUD so the result card is not covered
		GameUI.result(o, world, res.tier, { recruit = res.recruit, gems = res.gems, incomeBefore = incomeBefore })
	end
	hudAfterKick = true
	PowerBar.setFocus(false) -- the full HUD returns once the Discovery scene and the result card are closed (batch AC9)
	PowerBar.setMode("main")
	while kickPlaying do -- wait for the recovery motion and the walk back to the spot before allowing the next kick
		task.wait()
	end
	finish()
end

-- KICK ZONE: the player must stand on the tiled strip at the start of the lane to kick (the server checks again)
local function onKickSpot(): boolean
	return typeof(player:GetAttribute("KickSpot")) == "number" -- batch AD1: holding one of the kick spots (server/KickSpots)
end

local function beginCharge()
	if busy then
		GameUI.skip() -- result card showing: KICK skips it
		return
	end
	if not onKickSpot() then
		return -- batch AD1: a mouse press anywhere else on the map is not a kick
	end
	if player:GetAttribute("DataState") ~= "ready" then
		return -- profile still loading: no kicking yet
	end
	busy, wantRelease = true, false
	hudAfterKick = false
	PowerBar.setFocus(true) -- batch AC13: every kick starts with the reduced HUD, also the second kick without leaving the zone
	GameUI.setBusy(true)
	PowerBar.setButtonEnabled(false)
	local res = RequestKick:InvokeServer()
	if not res then
		finish()
		PowerBar.setResult("Not ready yet. Try again in a moment.") -- batch LV1: e.g. right after leaving a kick in flight
		return
	end
	local spotAt = Balance.kickSpot(player:GetAttribute("KickSpot") :: number) or rootPos()
	local pos = Vector3.new(spotAt.X, 0, spotAt.Z) -- batch AD1: the kick starts from the centre of the held spot
	local halfW = Balance.Wall.Width / 2
	local zone = Balance.KickZone
	-- the kick starts from the player's own spot, pulled a little inside the strip so the run-up starts on the tiles and the ball sits just past the white line
	kickX, kickZ = math.clamp(pos.X, -halfW + 3, halfW - 3), math.clamp(pos.Z, zone.Back + zone.Margin, zone.Front - zone.Margin)
	laneX = 0 -- pitch centre: the wall spans the full pitch width, so you can kick from anywhere on the line
	-- random flight path from the server seed: straight or curved; the character faces the direction the ball leaves the foot
	local T = Tuning.values
	plan = ShotPath.new(res.seed, laneX :: number, 1, T.CurveMax, Balance.Wall.Width * 0.25)
	plan.seed = res.seed -- the vertical trajectory (Loft) shares the seed with the server
	local at = Vector3.new(kickX, 0, kickZ)
	kickCF = CFrame.lookAt(at, at + ShotPath.launchDir(plan, kickX, kickZ + KickAnim.ballAhead, KickSim.wallZ(1)))
	lockMove(true)
	world = res.w
	Lane.begin(laneX :: number, res.seed, res.walls, res.w)
	placeTee()
	TierFX.charge(ballStart()) -- batch G3: the pieces of the ball tier and the Chi tier gather around the ball
	PowerBar.setResult("")
	PowerBar.setCombo("")
	PowerBar.start(res.t0)
	charging = true
	SFX.kickBegin()
	SFX.holdStart() -- quiet wind, rising in pitch with hold time
	brokenThisKick = 0
	table.clear(wallLeft)
	for _, wl in ipairs(res.walls or {}) do
		wallLeft[wl.n] = wl.left
	end
	Tutorial.phase("hold") -- tutorial: holding the button
	if wantRelease then
		release()
	end
end


-- Effect preview command (the server has checked place-owner permission before sending it down): only plays visuals on the client, changes no money or data.
local function devCommand(c: any)
	if c.cmd == "probe" then -- [DEV] batch AF5: frame recorder of the kick
		KickProbe.set(c.on == true)
		PowerBar.setResult(if c.on then "[DEV] kick probe on" else "[DEV] kick probe off")
	elseif c.cmd == "strobe" then -- [DEV] batch AF4: ghost balls along the flight path
		Strobe.set(c.on == true)
		PowerBar.setResult(if c.on then "[DEV] strobe on: a ghost ball every 0.1 s" else "[DEV] strobe off")
	elseif c.cmd == "slow" then
		workspace:SetAttribute("KKE_Slow", c.rate)
		PowerBar.setResult(("[DEV] playback speed x%.2f"):format(c.rate))
	elseif c.cmd == "vfx" then -- play the impact effect on a ball placed in front of the character
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not char or not root then
			return
		end
		local dir = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z).Unit
		local at = root.Position + dir * 6
		local ballPos = Vector3.new(at.X, 0.2 + Balance.Flight.BallRadius, at.Z)
		local tier = if c.level == "perfect" then "PERFECT" elseif c.level == "weak" then "MISS" else "OK"
		local fx = KickVFX.begin(char, tier)
		task.spawn(function()
			for i = 1, 20 do
				fx.step(0.6 + i * 0.02)
				task.wait(0.03)
			end
			local hold = fx.impact(ballPos, dir)
			local slow = workspace:GetAttribute("KKE_Slow")
			task.wait(hold / (if typeof(slow) == "number" then math.clamp(slow, 0.1, 1) else 1))
			fx.release(ballPos, dir)
			task.wait(2)
			fx.stop()
		end)
		PowerBar.setResult("[DEV] impact effect: " .. tier)
	elseif c.cmd == "sfx" then -- [DEV] status | test | on | off | <name> [step]
		if c.a == "status" then
			for _, line in ipairs(SFX.status()) do
				print("[KKE] SFX " .. line)
			end
			player:SetAttribute("KKE_SfxStatus", table.concat(SFX.status(), " ;; "))
			PowerBar.setResult(("[DEV] SFX: ready=%s, playback=%s"):format(tostring(SFX.Ready), if SFX.UseRegion then "PlaybackRegion" else "fallback"))
		elseif c.a == "test" then
			task.spawn(function()
				local pass, bad = SFX.selfTest()
				for _, line in ipairs(bad) do
					print("[KKE] SFX TEST FAIL " .. line)
				end
				local msg = ("SFX TEST %d/%d sounds passed (%s)"):format(pass, #SoundData.Order, if SFX.UseRegion then "PlaybackRegion" else "fallback")
				print("[KKE] " .. msg)
				player:SetAttribute("KKE_SfxTest", msg .. " | " .. table.concat(bad, " ;; "):sub(1, 3000))
				PowerBar.setResult("[DEV] " .. msg)
			end)
		elseif c.a == "on" or c.a == "off" then
			SFX.Enabled = c.a == "on"
			PowerBar.setResult("[DEV] sound " .. (if SFX.Enabled then "on" else "off"))
		elseif SoundData.Sounds[c.a] then
			local step = tonumber(c.b)
			SFX.play(c.a, { wallFree = true, rate = if step then 2 ^ (step / 12) else 1 })
			PowerBar.setResult(("[DEV] playing %s"):format(c.a))
		else
			PowerBar.setResult("[DEV] /kk sfx status · test · on · off · <name> [semitones]")
		end
	elseif c.cmd == "tut" then -- [DEV] only preview one tutorial step for 8 s, does not change the profile
		Tutorial.preview(c.step)
		PowerBar.setResult(("[DEV] previewing tutorial step %d"):format(c.step))
	elseif c.cmd == "audit" then -- [DEV, Studio only] scan the visible UI, print offending elements; the result is written to an Attribute to read back
		local list = UILayout.audit()
		for _, line in ipairs(list) do
			print("[KKE] AUDIT " .. line)
		end
		print(("[KKE] AUDIT %s: %d items (%s, %d x %d)"):format(tostring(c.tag), #list, UILayout.mode, UILayout.metrics.W, UILayout.metrics.H))
		player:SetAttribute("KKE_Audit", ("%s|%d|%s"):format(tostring(c.tag), #list, table.concat(list, " ;; "):sub(1, 3500)))
	elseif c.cmd == "phone" then
		UILayout.setPreview(if c.on then c.w else nil, if c.on then c.h else nil)
		PowerBar.setResult(if c.on then ("[DEV] fake phone frame %d x %d"):format(c.w, c.h) else "[DEV] fake phone frame off")
	elseif c.cmd == "reveal" then -- [DEV] the brick reveal of this rarity, picture only
		task.spawn(function()
			RevealBricks.demo(c.rarity)
			PitchCut.demo(c.rarity)
		end)
		PowerBar.setResult(("[DEV] brick reveal, rarity %d"):format(c.rarity))
	elseif c.cmd == "impact" then -- the next kick's first ground contact plays this impact level
		if c.level == 0 then
			ImpactFX.selfTest()
			PowerBar.setResult("[DEV] ground impact: 20 in a row (result: workspace attribute KKE_ImpactTest)")
		else
			ImpactFX.force(c.level)
			PowerBar.setResult(("[DEV] next kick: ground impact level %d"):format(c.level))
		end
	elseif c.cmd == "gate" then -- [DEV] a picture-only ball through the nearest zone gate at this height
		PowerBar.setResult("[DEV] " .. GateSmash.demo(c.height))
	elseif c.cmd == "hold" then
		workspace:SetAttribute("KKE_Hold", if c.sec > 0 then c.sec else nil)
		PowerBar.setResult(("[DEV] freeze at ball contact: %s s"):format(tostring(c.sec)))
	end
end

-- message line of the /kk test command (only the place owner receives it)
task.spawn(function()
	local note = remotes:WaitForChild("DevNote", 10)
	if note then
		(note :: RemoteEvent).OnClientEvent:Connect(function(text)
			if typeof(text) == "string" then
				PowerBar.setResult(text)
			elseif typeof(text) == "table" then
				devCommand(text)
			end
		end)
	end
end)

PowerBar.init(playerGui, function()
	task.spawn(beginCharge)
end, function()
	task.spawn(release)
end)
showXu()
xuValue.Changed:Connect(function()
	showXu()
end)
player:GetAttributeChangedSignal("CashPerSec"):Connect(function()
	showXu()
end)
-- Kick Power line at the bottom left: E of an OK kick at the current level
local function showPower()
	PowerBar.setPower(UIStyle.num(Econ.power(attrNum("Up_Power"), attrNum("Ball")) * Econ.S(attrNum("Belt") + 1)))
end
showPower()
for _, name in ipairs({ "Up_Power", "Ball", "Belt" }) do
	player:GetAttributeChangedSignal(name):Connect(showPower)
end
-- KICK SPOTS (batch AD1): the kick pad has five rings. Stepping into a free ring asks the server for that spot; on success the character
-- glides to its centre facing the lane and stays there (the server stops and holds it) until LEAVE. While a spot is held: close kick camera,
-- reduced HUD, hold the mouse (or the screen) anywhere to charge, release to kick.
do
	local kickSpotAction = remotes:WaitForChild("KickSpotAction") :: RemoteFunction
	local Z = Balance.KickZone
	for i = 1, #Z.Spots do
		local at = Balance.kickSpot(i) :: Vector3
		NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + NeonRings.up(0.39, 0.25), at.Z), Z.SpotRadius, Color3.new(1, 1, 1))
	end
	local noEnterUntil, lastTry = 0, 0
	local leaveHolder = UIStyle.button(PowerBar.gui :: any, "LEAVE", 24, { size = UDim2.fromOffset(300, 64), pos = UDim2.new(0.5, 0, 1, -116), anchor = Vector2.new(0.5, 1), color = UIStyle.C.pink, radius = 18, stroke = 5, shadow = 6 }, function()
		noEnterUntil = os.clock() + 1.5
		if busy and leavable and not leaving then -- batch LV1: a kick is still playing: end its show now
			leaving = true
			BallSim.abort()
			GateSmash.restore()
			GameUI.skip()
		end
		task.spawn(function()
			local ok, okFlag, msg = pcall(function()
				return kickSpotAction:InvokeServer("leave")
			end)
			if ok and not okFlag and typeof(msg) == "string" and msg ~= "" then
				PowerBar.setResult(msg)
			end
		end)
	end)
	leaveHolder.Visible = false
	-- batch AF5b: LEAVE works while the ball flies, so it stays on screen, but at 60% in the bottom right corner where it does not cover
	-- the ball; it is back at its place and size when the ball has stopped (result card, standing on the spot). During the run-up
	-- (LEAVE has no effect there) it is hidden as before.
	-- (the button has its own UIScale for the press animation, so it sits in a frame that is scaled and moved)
	local leaveWrap = Instance.new("Frame")
	leaveWrap.Name = "LeaveWrap"
	leaveWrap.BackgroundTransparency = 1
	leaveWrap.Size, leaveWrap.AnchorPoint, leaveWrap.Position = leaveHolder.Size, leaveHolder.AnchorPoint, leaveHolder.Position
	leaveWrap.Parent = leaveHolder.Parent
	leaveHolder.Position = UDim2.fromScale(0.5, 1)
	leaveHolder.Parent = leaveWrap
	local leaveScale = Instance.new("UIScale")
	leaveScale.Parent = leaveWrap
	local leaveHome, leaveAway = leaveWrap.Position, UDim2.new(1, -112, 1, -20)
	local leaveSmall: boolean? = nil
	local function leaveShape(small: boolean, instant: boolean?)
		if small == leaveSmall then
			return
		end
		leaveSmall = small
		local info = TweenInfo.new(if instant then 0 else 0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
		TweenService:Create(leaveScale, info, { Scale = if small then 0.6 else 1 }):Play()
		TweenService:Create(leaveWrap, info, { Position = if small then leaveAway else leaveHome }):Play()
	end
	local function glideTo(at: Vector3)
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		if not root or not root:IsA("BasePart") then
			return
		end
		local from = root.CFrame
		local p = Vector3.new(at.X, from.Position.Y, at.Z)
		local to = CFrame.lookAt(p, p + Vector3.zAxis)
		local a = 0
		while a < 1 and root.Parent do
			a = math.min(a + RunService.RenderStepped:Wait() / 0.25, 1)
			root.AssemblyLinearVelocity = Vector3.zero
			root.CFrame = from:Lerp(to, a * a * (3 - 2 * a))
		end
	end
	local was: boolean? = nil
	-- KICK STANCE CAMERA: while a spot is held (and no kick is playing) the camera blends to the close kick framing; LEAVE gives the normal camera back.
	local stanceConn: RBXScriptConnection? = nil
	local function stance(on: boolean)
		local camera = workspace.CurrentCamera
		if on and not stanceConn then
			stanceConn = RunService.RenderStepped:Connect(function(dt: number)
				if busy or kickPlaying then
					return -- the kick film and the ball chase own the camera
				end
				local p = rootPos()
				local T = Tuning.values
				local ang = math.rad(T.KickCamAngle)
				local base = CFrame.lookAt(p, p + Vector3.zAxis)
				local camPos = base * Vector3.new(math.cos(ang) * T.KickCamDist * 1.3, T.KickCamHeight + 2, -math.sin(ang) * T.KickCamDist * 1.3)
				camera.CameraType = Enum.CameraType.Scriptable
				camera.CFrame = camera.CFrame:Lerp(CFrame.lookAt(camPos, p + Vector3.new(0, 0.5, 4)), math.clamp(dt * 4, 0, 1))
			end)
		elseif not on and stanceConn then
			stanceConn:Disconnect()
			stanceConn = nil
			if not busy and not kickPlaying then
				camera.CameraType = Enum.CameraType.Custom
			end
		end
	end
	local lastAura = 0
	local fovOffSince: number? = nil
	task.spawn(function()
		while true do
			task.wait(0.15)
			local p = rootPos()
			local mine = player:GetAttribute("KickSpot")
			local on = typeof(mine) == "number"
			local now = os.clock()
			if not on and not busy and now > noEnterUntil and now - lastTry > 0.6 and player:GetAttribute("Training") ~= true and player:GetAttribute("DataState") == "ready" then
				for i = 1, #Z.Spots do
					local at = Balance.kickSpot(i) :: Vector3
					if Vector3.new(p.X - at.X, 0, p.Z - at.Z).Magnitude <= Z.SpotRadius then
						lastTry = now
						task.spawn(function()
							local ok, okFlag = pcall(function()
								return kickSpotAction:InvokeServer("enter", i)
							end)
							if ok and okFlag then
								glideTo(at)
							end
						end)
						break
					end
				end
			end
			if charging and now - lastAura > 0.28 and not UIMotion.reduced then -- 3D charge aura around the kicker, in the colour of the power meter
				lastAura = now
				VfxKit.ring(Vector3.new(p.X, MapKit.GroundY + 0.5, p.Z), Vector3.yAxis, 1.1, 2.7, 0.42, PowerBar.chargeColor, 0.12, 14)
			end
			leaveShape(Features.LeaveSmall and busy and ballFlying, not leaveHolder.Visible)
			leaveHolder.Visible = on and (not busy or leavable) and not (Features.NoBounce and ballFlying) -- batch NB2: no LEAVE while the ball flies and during the hold (it covered the pit)
			-- camera safety net (batch AD3): outside a kick the field of view must be the default; off for more than a second -> put back.
			-- Leaving a spot, dying or respawning also ends here (the spot attribute goes away).
			local ownView = busy or kickPlaying or player:GetAttribute("Training") == true -- batch AE1: the training view has its own field of view
			if not ownView and math.abs(workspace.CurrentCamera.FieldOfView - 70) > 0.5 then
				fovOffSince = fovOffSince or now
				if now - (fovOffSince :: number) > 1 then
					fovOffSince = nil
					resetCamera()
				end
			else
				fovOffSince = nil
			end
			if was == true and not on and not busy then
				resetCamera() -- just left the spot (LEAVE, death, respawn)
			end
			if not busy then
				stance(on)
			end
			if not on then
				hudAfterKick = false
			end
			if not busy then
				PowerBar.setFocus(on and not hudAfterKick) -- reduced HUD in the kick stance (batch AC9)
			end
			if not busy and on ~= was then
				was = on
				PowerBar.setButtonEnabled(on)
				PowerBar.setResult(if not on then "" elseif UserInputService.TouchEnabled and not UserInputService.MouseEnabled then "HOLD THE SCREEN, RELEASE NEAR THE TOP" else "HOLD MOUSE, RELEASE NEAR THE TOP")
			elseif busy then
				was = nil
			end
		end
	end)
end
PlotView.init()
task.spawn(RevealBricks.init) -- batch G2: pool of the brick reveal
if Features.SecretCut then
	task.spawn(SecretCutscene.init) -- batch G5: dome of the secret shot cutscene
end
if Features.TierFX then
	task.spawn(TierFX.init) -- batch G3: pool of the tier effects
end
Stands.init()
-- the ball flew through a zone gate: show the club name of the zone (batch AC2)
require(script.ZoneScenery).onEnter = function(zone: number)
	-- batch EL1b step 3: the zones have no end; the ten clubs come round again and carry the round in Roman numerals from round 2 on
	local clubN = (zone - 1) % #Econ.Clubs + 1
	local round = math.floor((zone - 1) / #Econ.Clubs) + 1
	local club = Econ.Clubs[clubN]
	if club and busy then -- only while a kick is in flight
		-- batch AF4 (gate boards off): the club name in the main club colour (lightened when too dark to read on the ink outline),
		-- top centre under the Luck number, 1.2 s, pops in
		local main = Color3.fromHex(club.colors[1])
		local lum = 0.299 * main.R + 0.587 * main.G + 0.114 * main.B
		if lum < 0.45 then
			main = main:Lerp(Color3.new(1, 1, 1), 0.45)
		end
		GameUI.banner(Econ.clubTitle(clubN, round), main, 1.2, 0.25)
		workspace:SetAttribute("KKE_LastZoneBanner", ("%d %s"):format(zone, Econ.clubTitle(clubN, round))) -- dev check
	end
end
-- batch AC4: the rope-fence onlookers by the lane edge (client/Sideline) are no longer built: the Dojo, the Shop and the lane banks stand there now
require(script.CoachNPC).init() -- Coach: idle motion driven by code
require(script.AuraView).init() -- Chi around characters (every player), built on the client
require(script.ShopDisplay).init() -- display items rotating on pedestals in front of the Shop
TeamUI.init(playerGui, remotes)
GameUI.init(playerGui, remotes)
local Stations = require(script.Stations)
local TrainingSpot = require(script.TrainingSpot)
TrainingSpot.init() -- wall-ball training spots in the mini pitches (batch AA1)
Stations.init(remotes) -- training HUD, upgrade pad button and sell stall (batch W1 / AA1)
SFX.init() -- sound: build the Sound pool, preload the 7 assets on a separate thread
SettingsUI.init(remotes)
Tutorial.init(playerGui, remotes)
UILayout.start() -- after every UI module is built: measure the screen, pick desktop / phone mode, listen for screen size changes
-- The in-game tuning panel was removed: all numbers are tuned in Balance / TeamConfig / Tuning (modules), no tuning UI any more.

-- build the preview lane as soon as the player joins
KKE:WaitForChild("NpcTemplate", 10)
if not busy then
	laneX = 0
	Lane.begin(laneX :: number, 1, nil, attrNum("Belt") + 1)
end
-- belt up (or a test command changing the belt): rebuild the lane for the new world
player:GetAttributeChangedSignal("Belt"):Connect(function()
	if not busy then
		Lane.begin(0, 1, nil, attrNum("Belt") + 1)
	end
end)
