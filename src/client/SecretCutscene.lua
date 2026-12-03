--!strict
-- SECRET SHOT CUTSCENE (batch AF3s frame, batch G5 filled in): the SKY BICYCLE the owner approved in Blender
-- (blender/secret/secret_bicycle_v1.blend -> client/SecretCutData by export_secret_lua.py), played on this device INSTEAD of the normal
-- run-up when the server's kick result carries secretTier > 0: 125 samples at 30 fps (4.17 s) of the body, the ball and the camera, inside
-- the aura dome of the cutscene (3 meshes from the same .blend: ReplicatedStorage.KK_SecretFX, tools/BuildSecretFX.lua). Tiers 2 to 4 play
-- the same motion in their own colours. Picture only: the kick result is the server's; the server adds SecretShot.CutSeconds to its time
-- window (server/init). SecretCutscene.play yields for the length of the cutscene and returns the seconds it took (0 = nothing played).
-- batch U3: the cut to the flight is at the mark `release` (the ball leaves the foot, 2.83 s): play returns there and
-- SecretCutscene.endBall is where the ball was, so the flight can take it over (BallSim plan.joinFrom). The body goes on with its landing
-- and bow by itself (no camera, no ball) and ctx.onDone is called when it has finished. Before, the ball of the cutscene flew 360 studs
-- away and the flight then started again from the tee.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local SecretShot = require(KKE:WaitForChild("SecretShot"))
local Data = require(script.Parent.SecretCutData) :: any
local VfxKit = require(script.Parent.VfxKit)
local SFX = require(script.Parent.SFX)

local SecretCutscene = {}
SecretCutscene.ready = false
SecretCutscene.last = "" -- [DEV] read-out of the last cutscene
SecretCutscene.hitSound = false -- true = the contact sound of pack_fx was played (false: the caller plays the Perfect kick sound instead)
SecretCutscene.endBall = nil :: Vector3? -- where the ball was when the cutscene handed over to the flight

export type Context = {
	character: Model?,
	kickCFrame: CFrame?,
	outcome: any,
	ground: Vector3?, -- the player's start point on the ground
	ball: BasePart?, -- the ball on the tee: it is moved by the cutscene
	ballBase: Vector3?, -- its real size
	cancelled: (() -> boolean)?,
	onContact: ((Vector3) -> ())?, -- the foot hits the ball (sound, Special Move)
	onDone: (() -> ())?, -- the body has finished its landing (after play has returned)
}

local FAR = CFrame.new(0, -6000, 0)
local N: number = Data.count
local tracks: { [string]: { CFrame } }? = nil
local camCF: { CFrame } = {}
local dome: { { part: BasePart, centre: Vector3, spin: number, top: number } } = {}

local function v3(list: { number }, i: number): Vector3 -- sample i (0-based) of a flat x, y, z list
	return Vector3.new(list[i * 3 + 1], list[i * 3 + 2], list[i * 3 + 3])
end

local function build()
	local set: { [string]: { CFrame } } = {}
	for joint, q in pairs(Data.rot :: { [string]: { number } }) do
		local list = table.create(N)
		for i = 0, N - 1 do
			local py = if joint == "Root" then Data.hip[i * 3 + 2] else 0 -- the jump lives in the Root joint; the sideways and forward travel moves the root part
			list[i + 1] = CFrame.new(0, py, 0, q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3], q[i * 4 + 4])
		end
		set[joint] = list
	end
	tracks = set
	for i = 0, N - 1 do
		local p = v3(Data.cam, i)
		local q = Data.camRot
		camCF[i + 1] = CFrame.new(p.X, p.Y, p.Z, q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3], q[i * 4 + 4])
	end
end

function SecretCutscene.init()
	if SecretCutscene.ready then
		return
	end
	local src = ReplicatedStorage:WaitForChild("KK_SecretFX", 10)
	if not src then
		return -- templates missing: a secret shot plays the normal run-up
	end
	build()
	local folder = Instance.new("Folder")
	folder.Name = "KKE_SecretCut"
	for _, spec in ipairs({ { key = "shell", spin = 0, top = 0.12 }, { key = "tilesA", spin = 0.25, top = 0.15 }, { key = "tilesB", spin = -0.4, top = 0.1 } }) do
		local info = Data.dome[spec.key]
		local tpl = src:FindFirstChild("KKB_" .. info.name .. "__fx")
		if not tpl or not tpl:IsA("BasePart") then
			folder:Destroy()
			return
		end
		local p = tpl:Clone()
		p.Anchored = true
		p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
		p.Material = if spec.key == "shell" then Enum.Material.SmoothPlastic else Enum.Material.Neon
		p.Transparency = 1
		p.CFrame = FAR
		p.Parent = folder
		table.insert(dome, { part = p, centre = Vector3.new(info.centre[1], info.centre[2], info.centre[3]), spin = spec.spin, top = spec.top })
	end
	folder.Parent = workspace
	SecretCutscene.ready = true
end

function SecretCutscene.play(tier: number, ctx: Context): number
	local char = ctx.character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local set = tracks
	local kickCF, ground = ctx.kickCFrame, ctx.ground
	if not SecretCutscene.ready or not set or not char or not root or not root:IsA("BasePart") or not kickCF or not ground then
		return 0
	end
	local t = SecretShot.clean(tier)
	local info = SecretShot.Tiers[math.max(t, 1)]
	local main, edge = SecretShot.glow(math.max(t, 1)), info.edge
	local look = Vector3.new(kickCF.LookVector.X, 0, kickCF.LookVector.Z)
	look = if look.Magnitude > 0.01 then look.Unit else -Vector3.zAxis
	local G = CFrame.lookAt(ground, ground + look) -- the frame the samples are written in: the start point on the ground, facing down the lane
	local rootCF = CFrame.lookAt(Vector3.new(ground.X, root.Position.Y, ground.Z), Vector3.new(ground.X, root.Position.Y, ground.Z) + look)
	local map: { [string]: any } = {}
	for _, m in ipairs(char:GetDescendants()) do
		if (m:IsA("Motor6D") or m:IsA("AnimationConstraint")) and set[m.Name] then
			map[m.Name] = m
		end
	end
	local camera = workspace.CurrentCamera
	local camFrom = camera.CFrame
	local fovFrom = camera.FieldOfView
	camera.CameraType = Enum.CameraType.Scriptable
	dome[1].part.Color = main:Lerp(Color3.new(0, 0, 0), 0.82)
	dome[2].part.Color = main
	dome[3].part.Color = edge
	local ball, ballBase = ctx.ball, ctx.ballBase or Vector3.one * 1.5
	local M = Data.marks
	local idx, frac = 1, 0
	local function pose()
		for name, m in pairs(map) do
			local track = set[name]
			m.Transform = track[idx]:Lerp(track[idx + 1], frac)
		end
	end
	local stepped = RunService.Stepped:Connect(pose)
	local started = os.clock()
	local clock = 0
	local hit, landed = false, false
	local wind = SFX.play("cut_wind") -- batch U4: rises for the 77 samples up to the contact, cut on that frame
	local contactAt = 0
	local total = (N - 1) / Data.fps
	local cutAt = math.min(M.release, N - 1) / Data.fps -- the flight takes over here
	local tail = false -- true = after the cut: body and dome only
	local lastBall = G * v3(Data.ball, 0)
	local function frame(): boolean
		local dt = RunService.RenderStepped:Wait()
		local slow = workspace:GetAttribute("KKE_Slow") -- [DEV] /kk slow
		if typeof(slow) == "number" then
			dt *= math.clamp(slow, 0.05, 1)
		end
		clock = math.min(clock + dt, total)
		if ctx.cancelled and ctx.cancelled() then
			return false
		end
		local f = math.clamp(clock * Data.fps, 0, N - 1)
		local i = math.min(math.floor(f), N - 2)
		idx, frac = i + 1, f - i
		pose()
		-- body: the root part carries the sideways and forward travel of the hip
		local h = v3(Data.hip, i):Lerp(v3(Data.hip, i + 1), frac)
		root.CFrame = rootCF * CFrame.new(h.X, 0, h.Z)
		-- ball
		local bp = G * v3(Data.ball, i):Lerp(v3(Data.ball, i + 1), frac)
		if not tail then
			lastBall = bp
		end
		if not tail and ball and ball.Parent then
			local s = Data.ballScale[i + 1] + (Data.ballScale[i + 2] - Data.ballScale[i + 1]) * frac
			ball.Size = ballBase * s
			ball.CFrame = CFrame.new(bp) * CFrame.Angles(if f > M.contact then (f - M.contact) * 0.9 else 0, 0, 0)
		end
		-- camera: the first 0.25 s blend from where the camera was
		if not tail then
			local shot = G * camCF[i + 1]:Lerp(camCF[i + 2], frac)
			local blend = math.clamp(clock / 0.25, 0, 1)
			camera.CFrame = camFrom:Lerp(shot, blend * blend * (3 - 2 * blend))
			camera.FieldOfView = fovFrom + (Data.camFov[i + 1] + (Data.camFov[i + 2] - Data.camFov[i + 1]) * frac - fovFrom) * blend
		end
		-- dome: grows in between the marks domeIn and domeFull, fades in the 8 samples after the cut; the tile rows turn against each other
		local k = math.min(math.clamp((f - M.domeIn) / math.max(M.domeFull - M.domeIn, 1), 0, 1), math.clamp((M.release + 9 - f) / 8, 0, 1))
		for _, d in ipairs(dome) do
			d.part.Transparency = 1 - (1 - d.top) * k
			d.part.CFrame = G * CFrame.new(d.centre) * CFrame.Angles(0, clock * d.spin, 0)
		end
		if not hit and f >= M.contact - 1 then -- the foot meets the ball, upside down in the air
			hit = true
			contactAt = clock
			SFX.stop(wind, 0.03)
			wind = nil
			SecretCutscene.hitSound = SFX.loaded("cut_hit") and SFX.play("cut_hit") ~= nil
			VfxKit.flash(bp, 9, 0.22, edge)
			VfxKit.ring(bp, Vector3.yAxis, 1, 9, 0.35, main, 0.5)
			VfxKit.ring(bp, look, 0.8, 6, 0.3, edge, 0.35)
			VfxKit.stars(bp, 8, 22, 0.9, 0.5, edge)
			if ctx.onContact then
				ctx.onContact(bp)
			end
		end
		if not landed and f >= M.land - 1 then -- back on the feet
			landed = true
			local feet = G * Vector3.new(h.X, 0.1, h.Z)
			VfxKit.puffRing(feet, Vector3.yAxis, 1.2, 9, 1.4, 0.5, Color3.fromRGB(235, 235, 240))
			VfxKit.ring(feet, Vector3.yAxis, 1, 7, 0.4, main, 0.35)
		end
		return true
	end
	local function finish()
		stepped:Disconnect()
		for _, d in ipairs(dome) do
			d.part.Transparency = 1
			d.part.CFrame = FAR
		end
		if ctx.onDone then
			ctx.onDone()
		end
	end
	local whole = true
	while clock < cutAt do
		if not frame() then
			whole = false
			break
		end
	end
	camera.FieldOfView = fovFrom
	SFX.stop(wind, 0.05) -- cancelled before the contact
	if whole then
		SFX.play("cut_boom") -- the ball leaves the foot: the frame of the cut to the flight
	end
	SecretCutscene.endBall = lastBall
	local took = os.clock() - started
	SecretCutscene.last = ("tier %d, cut to the flight at %.2f s, contact at %.2f s, cancelled %s"):format(t, took, contactAt, tostring(not whole))
	workspace:SetAttribute("KKE_SecretCut", SecretCutscene.last)
	if not whole then
		finish()
		return took
	end
	tail = true
	task.spawn(function() -- the landing and the bow, under the flight
		while clock < total do
			if not frame() then
				break
			end
		end
		workspace:SetAttribute("KKE_SecretCut", SecretCutscene.last .. (", body done at %.2f s, landed %s"):format(os.clock() - started, tostring(landed)))
		finish()
	end)
	return took
end

return SecretCutscene
