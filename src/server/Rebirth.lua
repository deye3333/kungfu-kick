--!strict
-- BELT UP (rebirth) at the Belt Up Shrine. Condition: reached The Wall (Mark 20) of the current world and standing at the Shrine.
-- Lose: Cash, the 4 Coach upgrade levels, boots, ball, mark progress, streak, Chi.
-- Keep: players and their income, Collection, slot count, aura, Gems, belt.
-- Gain: belt +1, a new world (S x100, marks x1.3 tougher, +25% Cash, +0.5 base Luck), Gems +50 x new belt number, Martial Points +3.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local Profile = require(script.Parent.Profile)

local Features = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("Features"))
local Rebirth = {}

local lastAction: { [Player]: number } = {}
local changed: (Player) -> ()

-- reset the "lose" part of the profile and move to the new belt's world (shared by Belt Up and the /kk belt command)
function Rebirth.apply(player: Player, belt: number)
	local p = Profile.get(player)
	if not p then
		return
	end
	local k = p.kick
	p.belt = belt
	k.w = belt + 1
	k.L.pw, k.L.roll, k.L.lk, k.L.hl = 0, 0, 0, 0
	k.shoe, k.ball = 0, 0
	p.ownShoe, p.ownBall = 0, 0
	p.trainXp, p.gymTier = 0, 1 -- Belt Up resets training together with the Kick Power level
	k.best, k.streak, k.chi = 0, 0, 0
	p.runStart, p.runCash = os.time(), 0
	local cash = Profile.cashValue(player)
	if cash then
		cash.Value = 0
	end
	Profile.push(player)
	changed(player)
end

local function ascend(player: Player): (boolean, string)
	local p = Profile.get(player)
	if not p then
		return false, "" -- profile not loaded yet: refuse quietly
	end
	if not Features.Rebirth then -- batch AD1: Belt Up is parked (shared/Features); data and code stay
		return false, "Belt Up is switched off for now."
	end
	local now = os.clock()
	if now - (lastAction[player] or 0) < 1 then
		return false, "Too fast."
	end
	lastAction[player] = now
	if p.belt >= #Econ.Belts - 1 then
		return false, "You already have the highest belt."
	end
	if Econ.Endless then -- batch EL1b: there is no wall to reach any more; Belt Up needs a new condition (the feature is switched off)
		return false, "Belt Up is not available."
	end
	if p.kick.best < Econ.WallCount then -- V3: Belt Up unlocks when the ball has touched The Wall
		return false, "Reach The Wall (Mark 20) first."
	end
	if p.busy then
		return false, "Wait for the kick to finish."
	end
	if not Profile.near(player, "temple") then
		return false, "Go to the Belt Up Shrine."
	end
	local belt = p.belt + 1
	Rebirth.apply(player, belt)
	p.martial += Econ.MartialPointsPerBelt
	Profile.addGems(player, Econ.GemsPerBelt * belt)
	Profile.push(player)
	return true, ("You are now a %s Belt!"):format(Econ.Belts[belt + 1])
end

-- REAL NUMBERS for the Shrine panel (3 columns Lose, Keep, Gain): the server computes and sends them, the client does not recompute. Read-only, rate-limited.
local lastInfo: { [Player]: number } = {}
local function info(player: Player)
	local p = Profile.get(player)
	local now = os.clock()
	if not p or now - (lastInfo[player] or 0) < 0.3 then
		return nil
	end
	lastInfo[player] = now
	local k = p.kick
	local base, onField, cards = 0, 0, 0
	for _ in pairs(p.team.cards) do
		cards += 1
	end
	for _, id in pairs(p.team.slots) do
		local c = p.team.cards[id]
		if c then
			base += c.income
			onField += 1
		end
	end
	local seen = 0
	for _ in pairs(p.book) do
		seen += 1
	end
	local train = Econ.Upgrades.Train.step ^ k.L.hl
	local cash = Profile.cashValue(player)
	local last = p.belt >= #Econ.Belts - 1
	return {
		belt = p.belt,
		last = last,
		best = k.best,
		can = k.best >= Econ.WallCount and not last and not Econ.Endless, -- endless lane: needs a new condition
		runMinutes = math.floor((os.time() - p.runStart) / 60),
		runCash = p.runCash,
		lose = { cash = if cash then cash.Value else 0, pw = k.L.pw, roll = k.L.roll, lk = k.L.lk, hl = k.L.hl, shoe = Econ.Shoes[k.shoe + 1].name, ball = Econ.Balls[k.ball + 1].name, best = k.best },
		keep = { players = cards, slots = p.team.unlocked, onField = onField, teamBase = base, teamNow = base * train, train = train, book = seen, aura = Econ.Auras[k.aura + 1].name, gems = p.gems, martial = p.martial },
		gain = { belt = p.belt + 1, gems = Econ.GemsPerBelt * (p.belt + 1), martial = Econ.MartialPointsPerBelt, world = p.belt + 2 },
	}
end

function Rebirth.remove(player: Player)
	lastInfo[player] = nil
	lastAction[player] = nil
end

-- onChange: called after a Belt Up (recompute pitch, name sign)
Rebirth.tryAscend = nil :: any -- set below, for the dev self test

function Rebirth.init(remotes: Instance, onChange: (Player) -> ())
	Rebirth.tryAscend = ascend
	changed = onChange
	local action = Instance.new("RemoteFunction")
	action.Name = "RebirthAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player)
		return ascend(player)
	end
	local infoRemote = Instance.new("RemoteFunction")
	infoRemote.Name = "RebirthInfo"
	infoRemote.Parent = remotes
	infoRemote.OnServerInvoke = function(player: Player)
		return info(player)
	end
end

return Rebirth
