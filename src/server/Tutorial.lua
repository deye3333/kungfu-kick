--!strict
-- TUTORIAL FOR THE FIRST 3 KICKS (batch Q): the state lives on the SERVER and only changes on real events (a kick fully resolved, a successful Kick Power purchase).
-- The client (client/Tutorial) only displays what the server pushes via Attributes. The tutorial gives NO Cash, Gems or anything else.
-- Profile fields (saved through ProfileSchema):
--   tutorial  kicks resolved during the tutorial          tutBought  first Kick Power level bought
--   tutDone   finished (or skipped)                       tutStep    step in progress: 1, 4, 5, 7 (0 when finished)
-- Steps held by the server (the client derives sub-steps B2, B3, B6 from what is happening locally):
--   1  no kick yet                                  4  kicked, "kick again"
--   5  2 kicks done, no Kick Power bought: lead to the Dojo   7  just bought 1 Kick Power level: back to the Kick Spot
--   8  the end (only the TutFinale Attribute so the client plays the closing line; the profile is already marked finished)
-- Shortcuts: buying Kick Power before step 5 skips 5..7; reaching the 6th kick without buying counts as finished.
-- Remote TutorialAction accepts exactly two commands: "skip" (mark finished) and "replay" (back to the first step, only when finished).
local Profile = require(script.Parent.Profile)

local Tutorial = {}

Tutorial.GiveUpKicks = 6 -- reaching this kick without buying a Kick Power level counts as finished, no forcing
local last: { [Player]: number } = {}

local function push(player: Player, p: any)
	player:SetAttribute("TutStep", if p.tutDone then 0 else p.tutStep)
end

local function finish(player: Player, p: any, finale: boolean)
	p.tutDone, p.tutStep = true, 0
	if finale then -- the client plays the closing line (B8) exactly once
		player:SetAttribute("TutFinale", (tonumber(player:GetAttribute("TutFinale")) or 0) + 1)
	end
	push(player, p)
end

-- a kick has just been resolved (the server settled it and paid the reward). perfect = that kick was a Perfect.
function Tutorial.kickDone(player: Player, perfect: boolean)
	local p = Profile.get(player)
	if not p or p.tutDone then
		return
	end
	p.tutorial += 1
	if p.tutorial == 1 then
		p.tutStep = 4
		player:SetAttribute("TutPerfect", perfect) -- the B4 line differs when kick 1 was a Perfect
	elseif p.tutorial == 2 then
		p.tutStep = if p.tutBought then 4 else 5
	elseif p.tutBought then
		finish(player, p, true)
		return
	elseif p.tutorial >= Tutorial.GiveUpKicks then
		finish(player, p, false)
		return
	else
		p.tutStep = 5
	end
	push(player, p)
end

-- just successfully bought at least 1 Kick Power level
function Tutorial.boughtPower(player: Player)
	local p = Profile.get(player)
	if not p or p.tutDone or p.tutBought then
		return
	end
	p.tutBought = true
	if p.tutStep == 5 then -- being led to buy: move on to "back to the Kick Spot". Buying earlier skips 5..7.
		p.tutStep = 7
	end
	push(player, p)
end

local function act(player: Player, what: any): boolean
	local p = Profile.get(player)
	if not p then
		return false -- profile not loaded yet: refuse quietly
	end
	if typeof(what) ~= "string" then
		return false
	end
	local now = os.clock()
	if now - (last[player] or 0) < 0.5 then
		return false
	end
	last[player] = now
	if what == "skip" then
		if p.tutDone then
			return false
		end
		finish(player, p, false)
		return true
	elseif what == "replay" then
		if not p.tutDone then
			return false
		end
		Tutorial.reset(player)
		return true
	end
	return false
end

-- back to the first step (the "replay" command and the dev command /kk tut reset). Does not touch money, levels or players.
function Tutorial.reset(player: Player)
	local p = Profile.get(player)
	if not p then
		return
	end
	p.tutorial, p.tutBought, p.tutDone, p.tutStep = 0, false, false, 1
	player:SetAttribute("TutPerfect", nil)
	push(player, p)
end

function Tutorial.done(player: Player)
	local p = Profile.get(player)
	if p then
		finish(player, p, false)
	end
end

-- called right after the profile has loaded
function Tutorial.loaded(player: Player)
	local p = Profile.get(player)
	if p then
		push(player, p)
	end
end

function Tutorial.remove(player: Player)
	last[player] = nil
end

function Tutorial.init(remotes: Instance)
	local action = Instance.new("RemoteFunction")
	action.Name = "TutorialAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player, what: any)
		return act(player, what)
	end
end

return Tutorial
