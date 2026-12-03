-- Kungfu Kick: server (ECONOMY V2, batch E)
-- The server judges the timing, computes the WHOLE kick result with KickSim.resolveKick, pays the reward, rolls the player. The client only replays it.
-- Player data lives in the profile (Profile), saved to DataStore through PlayerData (DataService + ProfileSchema).
local Players = game:GetService("Players")
local Conns = require(script.Conns)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PhysicsService = game:GetService("PhysicsService")

local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE.Balance)
local Econ = require(KKE.Econ)
local KickSim = require(KKE.KickSim)
local LaneRuler = require(KKE.LaneRuler)
local TeamConfig = require(KKE.TeamConfig)
local Profile = require(script.Profile)
local Team = require(script.Team)
local Upgrades = require(script.Upgrades)
local Shop = require(script.Shop)
local Rebirth = require(script.Rebirth)
local KickSpots = require(script.KickSpots)
local Notices = require(script.Notices)
local Features = require(KKE.Features)
local SecretShot = require(KKE.SecretShot)
local FlightModel = require(KKE.FlightModel)
local ItemModels = require(script.ItemModels)
local PlayerData = require(script.PlayerData)
local Tutorial = require(script.Tutorial)
local Settings = require(script.Settings)
local Training = require(script.Training)

---------------------------------------------------------------- collision groups
for _, name in ipairs({ "KKEBall", "KKENpc", "KKEDebris" }) do
	PhysicsService:RegisterCollisionGroup(name)
end
PhysicsService:CollisionGroupSetCollidable("KKEBall", "KKENpc", false)
PhysicsService:CollisionGroupSetCollidable("KKEBall", "KKEDebris", false)
PhysicsService:CollisionGroupSetCollidable("KKEDebris", "KKEDebris", false)
PhysicsService:CollisionGroupSetCollidable("KKEDebris", "KKENpc", false)

---------------------------------------------------------------- remote
local remotes = Instance.new("Folder")
remotes.Name = "Remotes"
local function remote(class: string, name: string)
	local r = Instance.new(class)
	r.Name = name
	r.Parent = remotes
	return r
end
local RequestKick = remote("RemoteFunction", "RequestKick")
local ReleaseKick = remote("RemoteFunction", "ReleaseKick")
local ReportKick = remote("RemoteEvent", "ReportKick")
remote("RemoteEvent", "SecretNote") -- batch AF3s chat line for tiers 3 and 4; batch PK1: not fired any more (server/Notices tells every secret shot)
Team.init(remotes)
Upgrades.init(remotes, function(player: Player, key: string?)
	Team.refresh(player) -- when Training changes, team income changes
	if key == "Power" then
		Tutorial.boughtPower(player) -- tutorial: a successful Kick Power purchase
	end
end)
Training.init(remotes, function(player: Player)
	Tutorial.boughtPower(player) -- tutorial: the first Kick Power level gained by training
end)
Tutorial.init(remotes)
Settings.init(remotes)
Shop.init(remotes)
Rebirth.init(remotes, function(player: Player)
	Team.refresh(player)
end)
KickSpots.init(remotes, function(player: Player): boolean -- batch AD1: kick spots; busy = that player's kick is being played
	local p = Profile.get(player)
	return p ~= nil and p.busy == true
end)
remotes.Parent = KKE
---------------------------------------------------------------- field
local function buildField()
	if workspace:FindFirstChild("KKEField") then
		return
	end
	local field = Instance.new("Folder")
	field.Name = "KKEField"
	local W = Balance.Wall
	local length = 2200 -- the part of the field built by the server; farther out the client lays grass following the ball (Lane)

	-- a Part is at most 2048 studs per axis so the field is split into several tiles
	local zStart, zEnd, chunk = 0, length, 1100
	for z0 = zStart, zEnd - 1, chunk do
		local len = math.min(chunk, zEnd - z0)
		local ground = Instance.new("Part")
		ground.Name = "Ground"
		ground.Anchored = true
		ground.Size = Vector3.new(300, 2, len) -- INVISIBLE collision ground (the visual is the Blender module GrassLane); 300 wide: lane + path + pitch area
		ground.Transparency = 1 -- field exactly as narrow as the wall width
		ground.Position = Vector3.new(0, -0.8, z0 + len / 2) -- field surface at y = 0.2
		ground.Material = Enum.Material.Grass
		ground.Color = Color3.fromRGB(86, 140, 70)
		ground.TopSurface = Enum.SurfaceType.Smooth
		ground.Parent = field
	end

	-- start area behind the kick zone: two rows of pitches, the Belt Up Shrine and the background houses
	local back = Instance.new("Part")
	back.Name = "Ground"
	back.Anchored = true
	back.Transparency = 1 -- only to stand on; the visual is the Blender plaza
	back.Size = Vector3.new(TeamConfig.BackWidth, 2, TeamConfig.BackDepth)
	back.Position = Vector3.new(0, -0.8, -TeamConfig.BackDepth / 2)
	back.Material = Enum.Material.Grass
	back.Color = Color3.fromRGB(86, 140, 70)
	back.TopSurface = Enum.SurfaceType.Smooth
	back.Parent = field

	local line = Instance.new("Part")
	line.Name = "KickLine"
	line.Anchored = true
	line.CanCollide = false
	line.Transparency = 1 -- the kick line is already on the plaza module
	line.Size = Vector3.new(W.Width, 0.1, 1)
	line.Position = Vector3.new(0, 0.25, 0)
	line.Material = Enum.Material.Neon
	line.Color = Color3.fromRGB(255, 255, 255)
	line.Parent = field

	local old = workspace:FindFirstChildOfClass("SpawnLocation")
	if old then
		old:Destroy()
	end
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 8)
	spawn.Position = Vector3.new(0, 0.3, -18) -- the strip between the kick zone and the first row of pitches (owners are then moved to their own gate)
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Parent = field

	field.Parent = workspace
	require(script.MapBuilder).build() -- static map around the Kick Spot: all modules made in Blender
end
buildField()

---------------------------------------------------------------- NPC template (R15, Humanoid and scripts removed)
local function buildNpcTemplate()
	local ok, model = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if not ok or not model then
		warn("[KKE] Could not create the R15 NPC template:", model)
		return
	end
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("LuaSourceContainer") or d:IsA("Humanoid") or d:IsA("Accessory") then
			d:Destroy()
		end
	end
	local hrp = model:FindFirstChild("HumanoidRootPart")
	if hrp then
		hrp:Destroy()
	end
	local lower = model:FindFirstChild("LowerTorso")
	if lower and lower:FindFirstChild("Root") then
		lower.Root:Destroy()
	end
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") then
			p.Anchored = true
			p.CanCollide = false
			p.CollisionGroup = "KKENpc"
			p.Massless = false
			local isTorso = p.Name:find("Torso") ~= nil
			p.Color = if isTorso then Color3.fromRGB(200, 60, 50) else Color3.fromRGB(235, 200, 160)
		end
	end
	model.PrimaryPart = lower
	local cf, size = model:GetBoundingBox()
	model:SetAttribute("FootOffset", model:GetPivot().Position.Y - (cf.Position.Y - size.Y / 2))
	model.Name = "NpcTemplate"
	model.Parent = KKE
end
task.spawn(buildNpcTemplate)

---------------------------------------------------------------- kick state (per session, not part of the profile)
type State = {
	phase: string, -- idle | charging | flying
	phaseAt: number,
	seed: number,
	t0: number,
	lockUntil: number, -- the server blocks a new kick until this time (run-up + show time of the previous kick)
	showTime: number,
	minShow: number, -- batch LV1: shortest honest show of the kick in flight (a kick into The Wall is shown faster than the model)
	settleAt: number, -- batch LV1: a report came before the earliest time: the kick is settled at this time instead (0 = none)
	gate: number, -- batch LV1: no new kick before this time (a kick settled early by LEAVE keeps its place in the rhythm)
	model: boolean, -- batch AF4: the show time of the kick in flight came from shared/FlightModel
	pending: any, -- { cash, hitN }: reward of the kick in flight, paid when the client finishes the replay (or when lockUntil passes)
	flags: number,
	perfectRun: number, -- consecutive PERFECT kicks (logged for later cheat review, no penalty yet)
}
local MAX_HITS_KEPT = 8
local RUNUP = 1.2 -- run-up seconds before the foot touches the ball (KickData.strikeTime)
local states: { [Player]: State } = {}
local rng = Random.new()

-- list of walls that are damaged or bosses already broken, sent to the client when a kick starts (left = HP fraction remaining 0..1)
local function beltTag(player: Player)
	local char = player.Character
	local head = char and char:FindFirstChild("Head")
	if not head then
		return
	end
	local old = head:FindFirstChild("KKEBelt")
	if old then
		old:Destroy()
	end
	if not Features.Rebirth then
		return -- batch AD1: no belt tag while Belt Up is parked
	end
	local belt = player:GetAttribute("Belt")
	belt = if typeof(belt) == "number" then belt else 0
	local gui = Instance.new("BillboardGui")
	gui.Name = "KKEBelt"
	gui.Size = UDim2.fromOffset(150, 22)
	gui.StudsOffset = Vector3.new(0, 2.6, 0)
	gui.MaxDistance = 90
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamBold
	label.TextSize = 15
	label.Text = (Econ.Belts[belt + 1] or "?") .. " Belt"
	label.TextColor3 = Color3.fromHex(Econ.BeltColors[belt + 1] or "FFFFFF")
	label.TextStrokeTransparency = 0.2
	label.Parent = gui
	gui.Parent = head
end

local joined: { [Player]: boolean } = {}
local function onPlayerAdded(player: Player)
	if joined[player] then
		return
	end
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local cash = Instance.new("NumberValue")
	cash.Name = "Cash"
	cash.Parent = ls
	ls.Parent = player
	joined[player] = true
	-- the profile loads on a separate thread (PlayerData.add). Until it is loaded there is no states / Profile entry, so every remote from this player is refused quietly.
	PlayerData.add(player)
	Conns.on(player, player.CharacterAdded, function()
		task.defer(beltTag, player)
		task.defer(function()
			task.wait(0.1) -- after the default spawn placement
			require(script.Plots).sendHome(player)
		end)
	end)
	Conns.on(player, player:GetAttributeChangedSignal("Belt"), function()
		beltTag(player)
	end)
	beltTag(player)
end
-- PlayerData calls this once the profile has loaded: only from here does the player have kick state and a pitch
PlayerData.init(remotes, function(player: Player)
	states[player] = { phase = "idle", phaseAt = 0, seed = 0, t0 = 0, lockUntil = 0, showTime = 0, minShow = 0, settleAt = 0, gate = 0, model = false, pending = nil, flags = 0, perfectRun = 0 }
	Team.add(player)
	require(script.Plots).sendHome(player) -- the pitch was just assigned: appear in front of its gate
	beltTag(player)
	Tutorial.loaded(player)
	Settings.push(player)
end, function(player: Player) -- before the final save (leaving the game, server closing): a kick in flight gets its reward (computed at release) paid right away
	local s = states[player]
	if s and s.pending and Profile.get(player) then
		Profile.addCash(player, s.pending.cash)
		s.pending = nil
	end
end)
Players.PlayerAdded:Connect(onPlayerAdded)
for _, p in ipairs(Players:GetPlayers()) do -- Studio: a player may join before the script runs
	onPlayerAdded(p)
end
Players.PlayerRemoving:Connect(function(player)
	PlayerData.remove(player) -- take the save snapshot right away (before the profile is removed), write and release the lock on a separate thread
	joined[player] = nil
	states[player] = nil
	Team.remove(player)
	Upgrades.remove(player)
	Tutorial.remove(player)
	Settings.remove(player)
	Shop.remove(player)
	Rebirth.remove(player)
	Profile.remove(player)
end)

-- end the kick in flight: pay Cash, unlock, push the new state to the HUD and the pitch
local function finish(player: Player, s: State)
	local pend = s.pending
	s.pending = nil
	s.phase = "idle"
	s.settleAt = 0
	local p = Profile.get(player)
	if not p then
		return
	end
	p.busy = false
	if pend then
		Profile.addCash(player, pend.cash)
		Tutorial.kickDone(player, pend.perfect == true) -- tutorial: the kick has been resolved
	end
	Profile.push(player)
	Team.refresh(player)
end

-- earliest server time an honest client can have finished showing the kick in flight
local function earliestSettle(s: State): number
	if s.model then -- batch AF4: the client flies the same model, so the show cannot honestly be shorter than its time
		return s.phaseAt + RUNUP + s.minShow - 0.3
	end
	return s.phaseAt + RUNUP + 0.85 * s.minShow - 0.2
end

RequestKick.OnServerInvoke = function(player)
	local s = states[player]
	local p = Profile.get(player)
	if not s or not p then
		return nil
	end
	local now = workspace:GetServerTimeNow()
	if s.phase == "flying" then
		if now < s.lockUntil then
			return nil -- the previous kick has not finished playing
		end
		finish(player, s) -- the client did not report done: once the show time is over the server settles it itself
	elseif s.phase == "charging" and now - s.phaseAt < Balance.Kick.ChargeTimeout then
		return nil
	end
	if now - s.phaseAt < Balance.Kick.Cooldown or now < s.gate then
		return nil
	end
	-- KICK ZONE: the character must be standing on the tiled strip (server check on the server's own copy of the position, with a little slack for lag)
	-- batch AD1: the player must HOLD one of the kick spots (server/KickSpots: entered through a checked request, kept in place by the server)
	if not KickSpots.of(player) then
		return nil
	end
	s.phase, s.phaseAt = "charging", now
	s.seed = rng:NextInteger(1, 2 ^ 30)
	s.t0 = now
	return { seed = s.seed, t0 = s.t0, w = p.kick.w, special = p.kick.chi >= Econ.ChiFull }
end

-- Button release: the server judges the timing and COMPUTES the kick result right there (which marks are passed, where the ball stops, how much Cash, which player).
-- The client only receives the result to replay it; no number from the client is used to pay rewards.
ReleaseKick.OnServerInvoke = function(player, clientTime)
	local s = states[player]
	local p = Profile.get(player)
	if not s or not p or s.phase ~= "charging" then
		return nil
	end
	local now = workspace:GetServerTimeNow()
	local t = now
	if typeof(clientTime) == "number" and clientTime == clientTime and clientTime >= s.t0 and math.abs(now - clientTime) <= Balance.Rhythm.PingGrace then
		t = clientTime
	end
	local tier, mult, ri = KickSim.rhythm(KickSim.barPos(t - s.t0))
	local forced = (s :: any).forceRi -- dev command /kk timing (only the place owner or Studio can set it, see DevCommands)
	if forced then
		ri = forced
		tier, mult = Econ.RhythmName[ri], Econ.Rhythm[ri]
	end
	p.stats.kicks += 1
	if ri == 4 then
		p.stats.perfects += 1
		s.perfectRun += 1
		if s.perfectRun >= 8 and s.perfectRun % 4 == 0 then
			print(("[KKE] %s (%d): %d PERFECT kicks in a row"):format(player.Name, player.UserId, s.perfectRun))
		end
	else
		s.perfectRun = 0
	end
	-- SECRET SHOT (batch AF3s): one random number per accepted kick, decided here; nothing from the client is read for it. The dev command
	-- /kk secret n (place owner, server/DevCommands) forces the tier of the next kick once, also while the feature is switched off.
	local dev: any = s
	local secret = SecretShot.pick(Features.SecretShots, dev.forceSecret, function()
		return rng:NextNumber()
	end)
	dev.forceSecret = nil
	local res = KickSim.resolveKick(p.kick, ri, s.seed, secret, dev.forceDist) -- forceDist: dev command /kk dist, once
	dev.forceDist = nil
	if secret > 0 then
		local book = p.stats.secret or table.create(SecretShot.Count, 0)
		book[secret] = (book[secret] or 0) + 1
		p.stats.secret = book
	end
	if res.d > (p.bestM or 0) then -- best distance in metres (1 stud = 1 m), shown as "BEST x m" on the HUD
		p.bestM = res.d
	end
	-- first-time Gems: normal mark +2, mark 10 +25, mark 20 +60
	local gems = 0
	for _, n in ipairs(res.firsts) do
		gems += Econ.gemsOfMark(n) -- endless lane: every 10th mark is a big mark (25, 60, 100, then 140); each mark pays once
	end
	if gems > 0 then
		Profile.addGems(player, gems)
	end
	local recruit = Team.recruit(player, res.luck, res.broke, Econ.clubOf(res.marks, res.wall)) -- exactly 1 player per kick; the pitch visuals update when the kick is settled
	s.showTime = res.time / res.scale
	-- batch LV1: the client shows a kick into The Wall at 60% of the launch speed or more (it never crawls up to the wall), so that show can
	-- be as short as half the model time. The earliest honest report is measured against this, not against the full model time.
	s.minShow = if res.wall then 0.5 * s.showTime else s.showTime
	s.model = false
	if Features.FlightV2 then
		-- batch AF4: the show time comes from the flight model, built here from the same distance, timing and seed as on the client
		local q = if res.special or (res.secretTier or 0) > 0 then 5 else ri
		-- batch AF6: the launch angle style of this player (server side only, never taken from the client; unknown = the default)
		local style = FlightModel.style(s.flightStyle)
		-- batch EL1b: the ball flies over the LANE distance (shared/LaneRuler; the real distance while the ruler is off). The client does the same.
		local world = p.kick.w or 1
		local T, flown = FlightModel.show(LaneRuler.lane(res.d, world), LaneRuler.lane(res.reach, world), res.wall, q, s.seed, nil, style)
		-- batch AF5: the slow motion off the foot makes the show longer by launchDelay(v0); the same pure function runs on the client
		local delay = if Features.LaunchSlowMo then FlightModel.launchDelay(flown.v0) else 0
		delay += FlightModel.contactExtra(q) -- batch K: the longer hit-stop on the foot, the same pure function as on the client
		-- batch NB1: the show stays on the landed ball for landingHold seconds (0 unless Features.NoBounce; not on a kick into The Wall)
		local hold = if res.wall then 0 else flown.landingHold
		res.flight = { T = T, q = q, seed = s.seed, delay = delay, style = style, hold = hold }
		if game:GetService("RunService"):IsStudio() then -- [DEV] compared with the client's own plan (workspace.KKE_LastModel)
			print(("[KKE] flight %s: T %.3f delay %.3f hold %.3f v0 %.1f angle %.2f apex %.1f level %d"):format(style, T, delay, hold, flown.v0, flown.angle, flown.apex, flown.impactLevel))
		end
		s.model = true
		s.minShow = T + delay + hold
		s.showTime = T + delay + hold + (if res.wall then 1.1 else 0) -- The Wall: hit-stop and the short rebound
	end
	if secret > 0 and Features.SecretCut then -- batch G5: the cutscene replaces the run-up, so the show is that much longer
		local extra = math.max(SecretShot.CutSeconds - RUNUP, 0)
		s.minShow += extra
		s.showTime += extra
	end
	s.settleAt = 0
	s.pending = { cash = res.cash, perfect = ri == 4 }
	s.phase, s.phaseAt = "flying", now
	s.lockUntil = now + RUNUP + s.showTime
	p.busy = true
	-- batch PK1: the other players do not see this kick; the big moments are told to them when the ball has landed (server/Notices: every
	-- secret shot, else the highest 10th mark or mark 5 reached for the first time). One notice per player in 20 seconds.
	local noteMark = Notices.pickMark(res.firsts)
	if secret > 0 then
		Notices.send(player, Notices.secretText(player, secret), RUNUP + s.showTime)
	elseif noteMark then
		Notices.send(player, Notices.markText(player, noteMark, p.kick.w or 1), RUNUP + s.showTime)
	end
	-- the 6-tier odds table at this kick's exact Luck (so the player discovery scene can highlight the winning row)
	local weights = Econ.rarityWeights(res.luck)
	local total = 0
	for _, wgt in ipairs(weights) do
		total += wgt
	end
	local odds = {}
	for i, wgt in ipairs(weights) do
		odds[i] = wgt / total
	end
	if recruit then
		recruit.odds, recruit.broke = odds, res.broke
	end
	return { tier = tier, mult = mult, ri = ri, outcome = res, recruit = recruit, gems = gems, w = p.kick.w, odds = odds, power = Econ.power(p.kick.L.pw, p.kick.ball) }
end

-- The client reports the replay is done: the server settles the kick (pays the reward computed at release). A report that comes too early is ignored, waiting for lockUntil.
-- clientHit = the point where the ball's path crosses the face of the wall that stops it; only used to redraw the crack, so it is type-checked, clamped, then stored.
ReportKick.OnServerEvent:Connect(function(player, clientHit)
	local s = states[player]
	local p = Profile.get(player)
	if not s or not p or s.phase ~= "flying" then
		return
	end
	local now = workspace:GetServerTimeNow()
	local earliest = earliestSettle(s)
	if now < earliest then -- too early: not dropped any more (the player stayed "busy" until the next kick), settled when the time has come
		if s.settleAt == 0 then
			s.flags += 1
			s.settleAt = earliest
		end
		return
	end
	finish(player, s)
end)

-- batch LV1 safety nets. (1) A kick whose report came early is settled at its earliest time. (2) A kick in flight EXPIRES 3 seconds after
-- its show time even if the client never reports: the reward computed at release is paid, the player is free again.
task.spawn(function()
	while true do
		task.wait(0.25)
		local now = workspace:GetServerTimeNow()
		for player, s in pairs(states) do
			if s.phase == "flying" and ((s.settleAt > 0 and now >= s.settleAt) or now >= s.lockUntil + 3) then
				finish(player, s)
			end
		end
	end
end)
-- LEAVE while the kick is still playing (server/KickSpots): the kick is settled NOW (paid once, with the numbers computed at release) and
-- the spot is given up; the next kick still has to wait until this one could have been reported honestly.
KickSpots.onLeaveBusy = function(player: Player)
	local s = states[player]
	if s and s.phase == "flying" then
		s.gate = math.max(s.gate, earliestSettle(s))
		finish(player, s)
	end
end

-- quick dev commands, usable only by the place owner (checked on the server)
ItemModels.init() -- tiered boots attached to the character's feet
Notices.init(remotes)
require(script.DevCommands).init(remotes, states)