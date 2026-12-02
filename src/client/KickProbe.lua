--!strict
-- KICK PROBE (batch AF5, dev check /kk probe on|off, place owner only): records every RENDERED frame of one kick, from the release of the
-- button to the result card, and works out the numbers of the frame-by-frame review (frame pacing, sync on the contact frame, how the
-- ball leaves the foot, the camera change, the smoothness of the chase, the landings, the same at 30 frames per second).
-- Switched off it costs nothing: no render step is bound and no table exists. Switched on, all columns are made once (MAX frames);
-- nothing is allocated while a kick is recorded. The recorder runs LAST in the render step (priority Last + 1), so it reads what the
-- player sees in that frame. Picture and timing only: it never changes a kick.
local RunService = game:GetService("RunService")
local Lane = require(script.Parent.Lane)

local KickProbe = {}

local MAX = 1200
KickProbe.on = false
KickProbe.recording = false
-- set by the kick code (plain fields, read by the recorder)
KickProbe.anim = 0 -- time position of the kick animation
KickProbe.driven = false -- the kick animation drives the joints
KickProbe.ballStep = "?" -- where in the frame the ball is placed (written once per kick)
KickProbe.camStep = "?"
KickProbe.meta = {} :: { [string]: any } -- facts of the kick (distance, timing, launch speed ...), filled by the kick code

KickProbe.PHASES = { "runup", "hitstop", "launch", "kickcam", "blend", "chase", "landing", "roll", "stop", "result" }
local PHASE_ID: { [string]: number } = {}
for i, name in ipairs(KickProbe.PHASES) do
	PHASE_ID[name] = i
end
-- events of a frame, one bit each
KickProbe.EVENTS = { "marker", "stopBegin", "stopEnd", "footFx", "kickSound", "contact", "landFx", "landSound", "camChange", "result", "shake", "release", "wall", "stop" }
local EVENT_BIT: { [string]: number } = {}
for i, name in ipairs(KickProbe.EVENTS) do
	EVENT_BIT[name] = bit32.lshift(1, i - 1)
end

local COLS = { "t", "dt", "ph", "an", "dr", "bx", "by", "bz", "sx", "sy", "sz", "cx", "cy", "cz", "lx", "ly", "lz", "fov", "px", "py", "vis", "dist", "ev", "kv", "fv" }
local col: { [string]: { number } } = {}
local n = 0
local clock = 0
local phase = 1
local pending = 0
local ball: BasePart? = nil
local ballBase = Vector3.one
local kickRoot: BasePart? = nil -- batch K: the kicker (is he / is his kicking foot in the picture)
local kickFoot: BasePart? = nil

function KickProbe.set(on: boolean)
	if on == KickProbe.on then
		return
	end
	KickProbe.on = on
	if on then
		for _, name in ipairs(COLS) do
			col[name] = table.create(MAX, 0)
		end
		RunService:BindToRenderStep("KKEKickProbe", Enum.RenderPriority.Last.Value + 1, function(dt: number)
			if not KickProbe.recording or n >= MAX then
				return
			end
			clock += dt
			n += 1
			local i = n
			local cam = workspace.CurrentCamera
			local cf = cam.CFrame
			local oz = Lane.originZ
			col.t[i], col.dt[i], col.ph[i], col.an[i], col.dr[i] = clock, dt, phase, KickProbe.anim, if KickProbe.driven then 1 else 0
			local b = ball
			if b and b.Parent then
				local p = b.Position
				local s = b.Size
				col.bx[i], col.by[i], col.bz[i] = p.X, p.Y, p.Z + oz
				col.sx[i], col.sy[i], col.sz[i] = s.X / ballBase.X, s.Y / ballBase.Y, s.Z / ballBase.Z
				local v, inside = cam:WorldToViewportPoint(p)
				local h = math.max(cam.ViewportSize.Y, 1)
				col.px[i], col.py[i], col.vis[i] = v.X / h, v.Y / h, if inside then 1 else 0
				col.dist[i] = (p - cf.Position).Magnitude
			else
				col.bx[i], col.by[i], col.bz[i] = 0, -1000, 0
				col.sx[i], col.sy[i], col.sz[i] = 1, 1, 1
				col.px[i], col.py[i], col.vis[i], col.dist[i] = 0, 0, -1, 0
			end
			local look = cf.LookVector
			col.cx[i], col.cy[i], col.cz[i] = cf.X, cf.Y, cf.Z + oz
			col.lx[i], col.ly[i], col.lz[i] = look.X, look.Y, look.Z
			col.fov[i] = cam.FieldOfView
			col.ev[i] = pending
			pending = 0
			local kr, kf = kickRoot, kickFoot
			if kr and kr.Parent then
				local _, inside = cam:WorldToViewportPoint(kr.Position)
				col.kv[i] = if inside then 1 else 0
			else
				col.kv[i] = -1
			end
			if kf and kf.Parent then
				local _, inside = cam:WorldToViewportPoint(kf.Position)
				col.fv[i] = if inside then 1 else 0
			else
				col.fv[i] = -1
			end
		end)
		-- [DEV] the numbers of the last kick for a test harness: Invoke("summary") -> JSON text; Invoke("csv") -> the CSV text
		local q = Instance.new("BindableFunction")
		q.Name = "KKE_ProbeQuery"
		q.OnInvoke = function(what: string): string
			if what == "csv" then
				return table.concat(KickProbe.csv(), "\n")
			end
			return game:GetService("HttpService"):JSONEncode(KickProbe.summary())
		end
		q.Parent = workspace
	else
		RunService:UnbindFromRenderStep("KKEKickProbe")
		KickProbe.recording = false
		table.clear(col)
		ball = nil
		local q = workspace:FindFirstChild("KKE_ProbeQuery")
		if q then
			q:Destroy()
		end
	end
end

-- a new kick: t = 0 is the release of the button
function KickProbe.begin()
	if not KickProbe.on then
		return
	end
	n, clock, phase, pending = 0, 0, 1, 0
	table.clear(KickProbe.meta)
	KickProbe.recording = true
end

function KickProbe.finish()
	KickProbe.recording = false
end

function KickProbe.phase(name: string)
	local id = PHASE_ID[name]
	if id ~= phase then
		if (id == 5 or id == 6) and phase < id then
			pending = bit32.bor(pending, EVENT_BIT.camChange)
		end
		phase = id
	end
end

function KickProbe.event(name: string)
	pending = bit32.bor(pending, EVENT_BIT[name])
end

function KickProbe.setBall(part: BasePart?, base: Vector3?)
	ball = part
	ballBase = base or (if part then part.Size else Vector3.one)
end

function KickProbe.setKicker(char: Model?)
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local foot = char and (char:FindFirstChild("RightFoot") or char:FindFirstChild("Right Leg"))
	kickRoot = if root and root:IsA("BasePart") then root else nil
	kickFoot = if foot and foot:IsA("BasePart") then foot else nil
end

-- ---------------------------------------------------------------------------------------------------------------------------------
-- NUMBERS (worked out after the kick; this part allocates freely)
local function has(i: number, name: string): boolean
	return bit32.band(col.ev[i], EVENT_BIT[name]) ~= 0
end

local function round(x: number, d: number?): number
	local k = 10 ^ (d or 2)
	return math.round(x * k) / k
end

local function stats(list: { number }): (number, number, number)
	if #list == 0 then
		return 0, 0, 0
	end
	local s = table.clone(list)
	table.sort(s)
	return s[math.max(1, math.ceil(#s * 0.5))], s[math.max(1, math.ceil(#s * 0.95))], s[#s]
end

local function eventNames(i: number): string
	local out = {}
	for _, name in ipairs(KickProbe.EVENTS) do
		if has(i, name) then
			table.insert(out, name)
		end
	end
	return table.concat(out, "+")
end

local function firstEvent(name: string, from: number?, to: number?): number?
	for i = from or 1, to or n do
		if has(i, name) then
			return i
		end
	end
	return nil
end

-- angle between the view directions of frames i - 1 and i (degrees)
local function rotStep(i: number): number
	local d = col.lx[i] * col.lx[i - 1] + col.ly[i] * col.ly[i - 1] + col.lz[i] * col.lz[i - 1]
	return math.deg(math.acos(math.clamp(d, -1, 1)))
end

local function posStep(i: number): number
	local dx, dy, dz = col.cx[i] - col.cx[i - 1], col.cy[i] - col.cy[i - 1], col.cz[i] - col.cz[i - 1]
	return math.sqrt(dx * dx + dy * dy + dz * dz)
end

-- step of the ball on the screen between frames a and b (percent of the screen height)
local function screenStep(a: number, b: number): number
	local dx, dy = col.px[b] - col.px[a], col.py[b] - col.py[a]
	return math.sqrt(dx * dx + dy * dy) * 100
end

-- diameter of the ball on the screen (percent of the screen height)
local function diameter(i: number): number
	local view = 2 * math.max(col.dist[i], 0.1) * math.tan(math.rad(col.fov[i]) / 2)
	return ballBase.Y / view * 100
end

local function footFlat(i: number): boolean
	return col.ph[i] == 2 and math.min(col.sx[i], col.sy[i], col.sz[i]) < 0.97
end

local function landFlat(i: number): boolean
	return col.ph[i] >= 6 and col.sy[i] < 0.97
end

function KickProbe.frames(): number
	return n
end

function KickProbe.summary(): { [string]: any }
	local out: { [string]: any } = {}
	if not KickProbe.on or n < 10 then
		out.error = "no kick recorded"
		return out
	end
	for k, v in pairs(KickProbe.meta) do
		out[k] = v
	end
	out.ballStep, out.camStep = KickProbe.ballStep, KickProbe.camStep
	-- B1 frame pacing
	local dts = {}
	for i = 1, n do
		dts[i] = col.dt[i]
	end
	local dMed, dP95, dMax = stats(dts)
	local long, longBy = 0, {}
	for i = 1, n do
		if col.dt[i] > 1.5 * dMed then
			long += 1
			local name = KickProbe.PHASES[col.ph[i]]
			longBy[name] = (longBy[name] or 0) + 1
		end
	end
	out.b1 = { frames = n, fps = round(n / math.max(col.t[n], 1e-3), 1), dtMedMs = round(dMed * 1000, 1), dtP95Ms = round(dP95 * 1000, 1), dtMaxMs = round(dMax * 1000, 1), longFrames = long, longBy = longBy }
	-- B2 sync on the contact frame
	local f0: number? = nil
	for i = 1, n do
		if footFlat(i) then
			f0 = i
			break
		end
	end
	local rel = firstEvent("release")
	local b2: { [string]: any } = {}
	if f0 then
		local worst = 0
		for _, name in ipairs({ "marker", "stopBegin", "footFx", "kickSound", "shake" }) do
			local at = firstEvent(name)
			if at then
				b2[name] = at - f0
				worst = math.max(worst, math.abs(at - f0))
			else
				b2[name] = "none"
			end
		end
		b2.worst = worst
		b2.pass = worst <= 1
		b2.f0, b2.f0t = f0, round(col.t[f0], 3)
	end
	out.b2 = b2
	-- B3 the contact and the ball leaving the foot
	local b3: { [string]: any } = {}
	local flat = 0
	for i = 1, n do
		if footFlat(i) and col.vis[i] == 1 then
			flat += 1
		end
	end
	b3.footFlatFrames = flat
	local chase0: number? = nil
	if rel then
		for i = rel, n do
			if col.ph[i] >= 6 then
				chase0 = i
				break
			end
		end
		local maxStep, sum, cnt = 0, 0, 0
		for i = rel + 1, math.min(rel + 15, n) do
			local s = screenStep(i - 1, i)
			maxStep = math.max(maxStep, s)
			sum += s
			cnt += 1
		end
		local off, minDia = 0, math.huge
		for i = rel, chase0 or n do
			if col.vis[i] ~= 1 then
				off += 1
			end
			minDia = math.min(minDia, diameter(i))
		end
		b3.launchStepMaxPct, b3.launchStepMeanPct = round(maxStep), round(sum / math.max(cnt, 1))
		b3.offScreenBeforeChase = off
		b3.minDiameterBeforeChasePct = round(minDia)
		b3.releaseFrame, b3.chaseFrame = rel, chase0
		b3.launchToChaseS = if chase0 then round(col.t[chase0] - col.t[rel], 3) else nil
	end
	out.b3 = b3
	-- K (batch K): the moment the foot meets the ball. Frames are counted from F0 (first frame with the flat ball on the foot).
	local kk: { [string]: any } = {}
	if f0 and rel then
		local frames, minScale, both, minDia, minFov = 0, 1, 0, math.huge, math.huge
		for i = f0, rel - 1 do
			if footFlat(i) then
				frames += 1
				minScale = math.min(minScale, col.sx[i], col.sy[i], col.sz[i])
				minDia = math.min(minDia, diameter(i))
				minFov = math.min(minFov, col.fov[i])
				if col.vis[i] == 1 and col.fv[i] == 1 then
					both += 1
				end
			end
		end
		kk.flatFrames, kk.flatMs = frames, round((col.t[rel] - col.t[f0]) * 1000, 0)
		kk.minScale, kk.diameterPct, kk.footAndBallFrames, kk.minFov = round(minScale, 3), round(minDia), both, round(minFov, 1)
		kk.releaseAfterF0 = rel - f0
		-- the camera leaves the close-up: first frame it is more than 0.3 studs / more than 3 studs from where it stood at F0
		local move, leave = nil, nil
		for i = f0, n do
			local dx, dy, dz = col.cx[i] - col.cx[f0], col.cy[i] - col.cy[f0], col.cz[i] - col.cz[f0]
			local dd = math.sqrt(dx * dx + dy * dy + dz * dz)
			if not move and dd > 0.3 then
				move = i
			end
			if dd > 3 then
				leave = i
				break
			end
		end
		kk.camMovesAfterF0 = if move then move - f0 else "never"
		kk.camLeavesAfterRelease = if leave then leave - rel else "never"
		kk.closeAfterReleaseS = if leave then round(col.t[leave] - col.t[rel], 3) else "never"
		local seen = 0
		for i = rel, n do
			if col.kv[i] ~= 1 then
				break
			end
			seen += 1
		end
		kk.kickerFramesAfterRelease = seen
		kk.kickerAfterReleaseS = round(col.t[math.min(rel + seen, n)] - col.t[rel], 3)
		-- the ball between the release and the chase view: frames out of the picture, smallest diameter
		local off, dia = 0, math.huge
		for i = rel, chase0 or n do
			if col.vis[i] ~= 1 then
				off += 1
			end
			dia = math.min(dia, diameter(i))
		end
		kk.offScreenToChase, kk.minDiameterToChasePct = off, round(dia)
		kk.blendDoneS = if chase0 then round(col.t[chase0] - col.t[rel], 3) else nil
	end
	out.k = kk
	-- B4 from the close-up to the chase view
	local b4: { [string]: any } = {}
	if rel and chase0 then
		local blend, maxPos, maxRot = 0, 0, 0
		for i = rel + 1, chase0 do
			if col.ph[i] == 5 or i == chase0 then
				blend += 1
			end
			maxPos = math.max(maxPos, posStep(i))
			maxRot = math.max(maxRot, rotStep(i))
		end
		b4.framesReleaseToChase = chase0 - rel
		b4.blendFrames = blend
		b4.maxPosStep, b4.maxRotStepDeg = round(maxPos), round(maxRot)
		b4.cut = blend <= 2 or maxRot > 45
	end
	out.b4 = b4
	-- B5 smoothness of the chase
	local b5: { [string]: any } = {}
	if chase0 then
		local last = n
		for i = chase0, n do
			if col.ph[i] >= 9 then
				last = i - 1
				break
			end
		end
		local rots, drots, steps = {}, {}, {}
		local drotAt: { number } = {}
		local dMin, dMaxDist, off, minDia = math.huge, 0, 0, math.huge
		for i = chase0 + 1, last do
			local r = rotStep(i)
			table.insert(rots, r)
			if i > chase0 + 1 then
				local dr = math.abs(r - rotStep(i - 1))
				table.insert(drots, dr)
				drotAt[i] = dr
			end
			table.insert(steps, screenStep(i - 1, i))
			dMin, dMaxDist = math.min(dMin, col.dist[i]), math.max(dMaxDist, col.dist[i])
			if col.vis[i] ~= 1 then
				off += 1
			end
			minDia = math.min(minDia, diameter(i))
		end
		local rMed, rP95, rMax = stats(rots)
		local qMed, qP95, qMax = stats(drots)
		local mean = 0
		for _, s in ipairs(steps) do
			mean += s
		end
		mean /= math.max(#steps, 1)
		local var = 0
		for _, s in ipairs(steps) do
			var += (s - mean) * (s - mean)
		end
		local jerks = {}
		for i, dr in pairs(drotAt) do
			if dr > 3 * qP95 and dr > 0.02 then
				table.insert(jerks, { f = i, d = dr })
			end
		end
		table.sort(jerks, function(a, b)
			return a.d > b.d
		end)
		local top = {}
		for k = 1, math.min(5, #jerks) do
			local j = jerks[k]
			top[k] = ("f%d %s %.2f %s"):format(j.f, KickProbe.PHASES[col.ph[j.f]], j.d, eventNames(j.f))
		end
		b5.frames = last - chase0
		b5.rotMed, b5.rotP95, b5.rotMax = round(rMed, 3), round(rP95, 3), round(rMax, 3)
		b5.drotMed, b5.drotP95, b5.drotMax = round(qMed, 3), round(qP95, 3), round(qMax, 3)
		b5.jerks, b5.top = #jerks, top
		b5.screenJitterPct = round(math.sqrt(var / math.max(#steps, 1)), 3)
		b5.distMin, b5.distMax = round(dMin, 1), round(dMaxDist, 1)
		b5.offScreen = off
		b5.minDiameterPct = round(minDia)
		b5.jerkLimit = round(3 * qP95, 3)
	end
	out.b5 = b5
	-- B6 every landing
	local b6 = {}
	local limit = (b5.jerkLimit or 0) :: number
	for i = 1, n do
		if has(i, "contact") then
			local f = 0
			for k = i, math.min(i + 14, n) do
				if landFlat(k) then
					f += 1
				end
			end
			local fx, snd = firstEvent("landFx", math.max(i - 5, 1), math.min(i + 5, n)), firstEvent("landSound", math.max(i - 5, 1), math.min(i + 5, n))
			local jerk = 0
			for k = math.max(i, 3), math.min(i + 1, n) do
				jerk = math.max(jerk, math.abs(rotStep(k) - rotStep(k - 1)))
			end
			table.insert(b6, { f = i, flat = f, fx = if fx then fx - i else "none", sound = if snd then snd - i else "none", camJerkDeg = round(jerk, 3), camJerk = limit > 0 and jerk > limit })
		end
	end
	out.b6 = b6
	-- B7 the same at 30 frames per second: only every second frame is shown (both ways of choosing)
	local b7 = {}
	for parity = 0, 1 do
		local foot = 0
		for i = 1, n do
			if i % 2 == parity and footFlat(i) then
				foot += 1
			end
		end
		local maxStep = 0
		if rel then
			local a = rel + (rel + parity) % 2
			for k = 1, 8 do
				local i0, i1 = a + (k - 1) * 2, a + k * 2
				if i1 <= n then
					maxStep = math.max(maxStep, screenStep(i0, i1))
				end
			end
		end
		local lands = {}
		for i = 1, n do
			if has(i, "contact") then
				local f = 0
				for k = i, math.min(i + 14, n) do
					if k % 2 == parity and landFlat(k) then
						f += 1
					end
				end
				table.insert(lands, f)
			end
		end
		b7[parity + 1] = { footFlat = foot, footPass = foot >= 2, launchStepMaxPct = round(maxStep), landFlat = lands }
	end
	out.b7 = b7
	-- B8 helpers: how long the run-up was, frames in which the kick pose was not driven before the ball stopped, how often things fired
	local marker = firstEvent("marker")
	local idle, counts = 0, {}
	for i = 1, n do
		if col.ph[i] <= 2 and col.dr[i] == 0 then
			idle += 1
		end
		for _, name in ipairs({ "footFx", "kickSound", "release", "result" }) do
			if has(i, name) then
				counts[name] = (counts[name] or 0) + 1
			end
		end
	end
	local resultAt, stopAt = firstEvent("result"), firstEvent("stop")
	out.b8 = {
		runupS = if marker then round(col.t[marker], 3) else nil,
		undrivenFrames = idle,
		counts = counts,
		resultAfterStopS = if resultAt and stopAt then round(col.t[resultAt] - col.t[stopAt], 3) else nil,
		fovEnd = round(col.fov[n], 1),
	}
	return out
end

-- CSV of the windows of the review: 20 frames before the contact frame to 45 after the release, 10 frames around every landing, the
-- whole camera change. Returns the lines (header first).
function KickProbe.csv(): { string }
	local lines = { "frame,t,dt_ms,phase,ball_x,ball_y,ball_z,scale_y,cam_x,cam_y,cam_z,cam_rot_deg,fov,screen_x,screen_y,events" }
	if not KickProbe.on or n < 10 then
		return lines
	end
	local keep = table.create(n, false)
	local function window(a: number, b: number)
		for i = math.max(a, 1), math.min(b, n) do
			keep[i] = true
		end
	end
	local f0: number? = nil
	for i = 1, n do
		if footFlat(i) then
			f0 = i
			break
		end
	end
	local rel = firstEvent("release")
	if f0 then
		window(f0 - 20, (rel or f0) + 45)
	end
	for i = 1, n do
		if has(i, "contact") then
			window(i - 10, i + 10)
		end
		if col.ph[i] == 4 or col.ph[i] == 5 then
			keep[i] = true
		end
	end
	for i = 1, n do
		if keep[i] then
			table.insert(lines, ("%d,%.4f,%.1f,%s,%.2f,%.2f,%.2f,%.3f,%.2f,%.2f,%.2f,%.3f,%.1f,%.4f,%.4f,%s"):format(
				i, col.t[i], col.dt[i] * 1000, KickProbe.PHASES[col.ph[i]], col.bx[i], col.by[i], col.bz[i], math.min(col.sx[i], col.sy[i], col.sz[i]),
				col.cx[i], col.cy[i], col.cz[i], if i > 1 then rotStep(i) else 0, col.fov[i], col.px[i], col.py[i], eventNames(i)))
		end
	end
	return lines
end

return KickProbe
