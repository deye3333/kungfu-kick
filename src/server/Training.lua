--!strict
-- TRAINING SPOT (batch W1, moved into the mini pitches in batch AA1): Kick Power levels come from training XP, not from Cash.
-- Every mini pitch has its own spot (shared/TrainingTiers); a player can only train at the spot of the pitch they own.
-- The SERVER owns the rep clock. The client only sends "start" / "stop" / "upgrade"; reps are granted from elapsed server time
-- while the player's character is inside the ring of their OWN pitch (ownership + distance check), at most one rep per Econ.Train.RepSeconds.
-- Nothing is granted while offline. Belt Up resets trainXp and gymTier (server/Rebirth).
--   XP per rep = 5 * 2 ^ (gymTier - 1);  XP for the next level = 30 * 1.21 ^ level;  tier t -> t + 1 costs 60 * 2.6 ^ (t - 1) Cash (x S).
-- Batch AC7: TAP BONUS, see Balance.Training.TapBonus (remote event TrainingTap -> client, action "tap" <- client, attribute TrainBonus).
-- Attributes pushed to the clients: Training (boolean), TrainT0 (server time the rep clock started: rep k lands at TrainT0 + k * RepSeconds,
-- every client plays the drill animation from it), TrainXp, GymTier, TrainReps (running counter).
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local TrainingTiers = require(KKE:WaitForChild("TrainingTiers"))
local Balance = require(KKE:WaitForChild("Balance"))
local Econ = require(KKE:WaitForChild("Econ"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local Profile = require(script.Parent.Profile)
local Plots = require(script.Parent.Plots)

local Training = {}

-- tap bonus: nextTap = server time of the next prompt; tapId / tapUntil = the prompt on offer (0 = none); bonus = x2 reps left
type Session = { active: boolean, lastRep: number, lastAction: number, reps: number, nextTap: number, tapId: number, tapUntil: number, tapSeq: number, bonus: number, locked: boolean, holdAt: number, walk: number, jumpH: number, jumpP: number }
local TAP = Balance.Training.TapBonus
local rng = Random.new()
local tapEvent: RemoteEvent
local sessions: { [Player]: Session } = {}
local onLevelUp: (Player) -> ()

local function sessionOf(player: Player): Session
	local s = sessions[player]
	if not s then
		s = { active = false, lastRep = 0, lastAction = 0, reps = 0, nextTap = 0, tapId = 0, tapUntil = 0, tapSeq = 0, bonus = 0, locked = false, holdAt = 0, walk = 16, jumpH = 7.2, jumpP = 50 }
		sessions[player] = s
	end
	return s
end

-- horizontal distance from the player's character to a point on the map (math.huge when there is no character)
local function distanceTo(player: Player, x: number, d: number): number
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return math.huge
	end
	return Vector3.new(root.Position.X - x, 0, root.Position.Z - d).Magnitude
end

-- only the owner of a pitch can train at its spot
local function inRing(player: Player): boolean
	local plot = Plots.of(player)
	local cf = plot and TrainingTiers.spotCFrame(plot.index)
	local s = TrainingTiers.Spot
	return cf ~= nil and distanceTo(player, cf.Position.X, cf.Position.Z) <= s.Radius + s.Slack
end

local function onPad(player: Player): boolean
	local plot = Plots.of(player)
	local pos = plot and TrainingTiers.padPosition(plot.index)
	local s = TrainingTiers.Spot
	return pos ~= nil and distanceTo(player, pos.X, pos.Z) <= s.PadReach + 1.5 -- batch AD1: hold F on or near the disc
end

-- LOCK (batch AC7 supplement): while training the character stands on the stance and cannot walk or jump. The server sets WalkSpeed and
-- jump to 0 at once, lets the client glide the character onto the stance for a moment, then puts it there itself and anchors the root.
-- Every step the position is checked; more than 1 stud off and it is put back. Only "stop" (the STOP TRAINING button), death, a reset or
-- leaving releases the lock; on release the character is placed just outside the ring, facing the kick zone.
local function bodyOf(player: Player): (Humanoid?, BasePart?)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return hum, if root and root:IsA("BasePart") then root else nil
end

local function lock(player: Player, s: Session, now: number)
	local hum = bodyOf(player)
	if hum then
		if hum.WalkSpeed > 0 then
			s.walk, s.jumpH, s.jumpP = hum.WalkSpeed, hum.JumpHeight, hum.JumpPower
		end
		hum.WalkSpeed, hum.JumpHeight, hum.JumpPower = 0, 0, 0
	end
	s.locked, s.holdAt = true, now + 0.45
end

local function hold(player: Player, s: Session)
	local _, root = bodyOf(player)
	local plot = Plots.of(player)
	local cf = plot and TrainingTiers.spotCFrame(plot.index)
	if not root or not cf then
		return
	end
	local off = Vector3.new(root.Position.X - cf.Position.X, 0, root.Position.Z - cf.Position.Z).Magnitude
	if off > 1 or not root.Anchored then
		root.AssemblyLinearVelocity = Vector3.zero
		root.CFrame = cf.Rotation + Vector3.new(cf.Position.X, root.Position.Y, cf.Position.Z)
		root.Anchored = true
	end
end

local function unlock(player: Player, s: Session)
	if not s.locked then
		return
	end
	s.locked = false
	local hum, root = bodyOf(player)
	if hum then
		hum.WalkSpeed, hum.JumpHeight, hum.JumpPower = s.walk, s.jumpH, s.jumpP
	end
	if root then
		root.Anchored = false
		local plot = Plots.of(player)
		local out = plot and TrainingTiers.exitCFrame(plot.index)
		if out and hum and hum.Health > 0 then
			root.CFrame = out.Rotation + Vector3.new(out.Position.X, root.Position.Y, out.Position.Z)
		end
	end
end

local function stop(player: Player)
	local s = sessionOf(player)
	unlock(player, s)
	if s.active then
		s.active = false
		player:SetAttribute("Training", false)
	end
	if s.tapId ~= 0 or s.bonus ~= 0 then -- stopping cancels the prompt and any x2 reps left
		s.tapId, s.tapUntil, s.bonus = 0, 0, 0
		player:SetAttribute("TrainBonus", 0)
	end
end

-- add XP and turn it into Kick Power levels; returns the number of levels gained
function Training.addXp(player: Player, xp: number): number
	local p = Profile.get(player)
	if not p or xp ~= xp or xp <= 0 then
		return 0
	end
	local L = p.kick.L
	local gained = 0
	p.trainXp = (p.trainXp or 0) + xp
	while L.pw < Econ.Train.LevelMax and p.trainXp >= Econ.trainXpFor(L.pw) do
		p.trainXp -= Econ.trainXpFor(L.pw)
		L.pw += 1
		gained += 1
	end
	if L.pw >= Econ.Train.LevelMax then
		p.trainXp = 0
	end
	return gained
end

local function step(now: number)
	for player, s in pairs(sessions) do
		if not s.active then
			continue
		end
		local p = Profile.get(player)
		if not p or p.busy or not inRing(player) then -- left the ring, started a kick or the profile is gone: training stops
			stop(player)
			continue
		end
		local hum = bodyOf(player)
		if not hum or hum.Health <= 0 then -- died or reset: training ends (no teleport)
			stop(player)
			continue
		end
		if s.locked and now >= s.holdAt then
			hold(player, s)
		end
		if now >= s.nextTap then -- offer a tap prompt (the client shows a button for TAP.window seconds)
			s.tapSeq += 1
			s.tapId, s.tapUntil = s.tapSeq, now + TAP.window
			s.nextTap = now + rng:NextNumber(TAP.intervalMin, TAP.intervalMax)
			tapEvent:FireClient(player, s.tapId, TAP.window)
		end
		local reps = math.floor((now - s.lastRep) / Econ.Train.RepSeconds)
		if reps <= 0 then
			continue
		end
		if reps > 2 then -- a stalled server never pays out a burst: restart the clock (and tell the clients, so the animation follows)
			reps = 1
			s.lastRep = now
			player:SetAttribute("TrainT0", now)
		else
			s.lastRep += reps * Econ.Train.RepSeconds -- keep the beat exact: rep k lands at TrainT0 + k * RepSeconds
		end
		s.reps += reps
		local repXp, xp = Econ.trainRepXp(p.gymTier or 1), 0
		for _ = 1, reps do
			if s.bonus > 0 then
				s.bonus -= 1
				xp += repXp * TAP.mult
				player:SetAttribute("TrainBonus", s.bonus)
			else
				xp += repXp
			end
		end
		local gained = Training.addXp(player, xp)
		player:SetAttribute("TrainXp", p.trainXp)
		player:SetAttribute("TrainReps", s.reps)
		if gained > 0 then
			Profile.push(player)
			onLevelUp(player)
		end
	end
end

local function act(player: Player, what: any, arg: any): (boolean, string)
	local p = Profile.get(player)
	if not p then
		return false, "" -- profile not loaded yet: refuse quietly
	end
	if typeof(what) ~= "string" then
		return false, "Invalid."
	end
	local s = sessionOf(player)
	local now = os.clock()
	if now - s.lastAction < 0.25 then
		return false, "Too fast."
	end
	s.lastAction = now
	if what == "start" then
		if s.active then
			return true, ""
		end
		if p.busy then
			return false, "Wait for the kick to finish."
		end
		if not inRing(player) then
			return false, "Stand inside the training ring on your own pitch."
		end
		s.active = true
		s.lastRep = workspace:GetServerTimeNow() -- the first rep lands one full rep time after starting
		lock(player, s, s.lastRep)
		s.nextTap = s.lastRep + rng:NextNumber(TAP.intervalMin, TAP.intervalMax)
		s.tapId, s.tapUntil, s.bonus = 0, 0, 0
		player:SetAttribute("TrainBonus", 0)
		player:SetAttribute("TrainT0", s.lastRep)
		player:SetAttribute("Training", true)
		return true, ""
	elseif what == "tap" then
		-- the tap answers ONE prompt: right id, still training, inside the window (+ grace for lag), once
		local t = workspace:GetServerTimeNow()
		if typeof(arg) ~= "number" or arg ~= arg or not s.active or s.tapId == 0 or arg ~= s.tapId or t > s.tapUntil + TAP.grace then
			return false, ""
		end
		s.tapId, s.tapUntil = 0, 0
		s.bonus = TAP.reps
		player:SetAttribute("TrainBonus", s.bonus)
		return true, ""
	elseif what == "stop" then
		stop(player)
		return true, ""
	elseif what == "upgrade" then
		local tier = p.gymTier or 1
		if tier >= Econ.Train.TierMax then
			return false, "The training wall is at max tier."
		end
		if not onPad(player) then
			return false, "Stand on or next to the upgrade pad of your own pitch."
		end
		local price = math.ceil(Econ.trainTierPrice(tier) * Econ.S(p.kick.w))
		if not Profile.spend(player, price) then
			return false, ("Not enough Cash (need %s)."):format(KickSim.fmt(price))
		end
		p.gymTier = tier + 1
		Profile.push(player)
		return true, ("Training wall is now tier %d (%s): +%s XP per rep."):format(p.gymTier, TrainingTiers.of(p.gymTier).name, KickSim.fmt(Econ.trainRepXp(p.gymTier)))
	end
	return false, "Invalid."
end

Training.act = act -- for the dev self test

function Training.remove(player: Player)
	local s = sessions[player]
	if s then
		unlock(player, s)
	end
	sessions[player] = nil
end

-- levelUp: called after training raised the Kick Power level (HUD refresh, tutorial)
function Training.init(remotes: Instance, levelUp: (Player) -> ())
	onLevelUp = levelUp
	local action = Instance.new("RemoteFunction")
	action.Name = "TrainingAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player, what: any, arg: any)
		return act(player, what, arg)
	end
	tapEvent = Instance.new("RemoteEvent")
	tapEvent.Name = "TrainingTap"
	tapEvent.Parent = remotes
	local acc = 0
	RunService.Heartbeat:Connect(function(dt: number)
		acc += dt
		if acc >= 0.05 then
			acc = 0
			step(workspace:GetServerTimeNow())
		end
	end)
	Players.PlayerRemoving:Connect(Training.remove)
end

return Training
