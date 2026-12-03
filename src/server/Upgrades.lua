--!strict
-- COACH DOJO: 4 Cash upgrades (Kick Power, Bounce & Roll, Luck, Training). Numbers come from Econ.
-- The server holds the levels (Profile) and deducts the money; the client only sends "which stat to buy, 1 level or max".
-- Buying only works while standing near the Coach's UPGRADE pad (the server checks the distance).
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local Profile = require(script.Parent.Profile)

local Upgrades = {}

local lastAction: { [Player]: number } = {}
local changed: (Player, string?) -> ()

function Upgrades.level(player: Player, key: string): number
	local p = Profile.get(player)
	return if p then (p.kick.L[Profile.LKey[key]] or 0) else 0
end

-- count: 1 | "max". Buys as many levels as affordable (never past the cap, never into negative money).
local function buy(player: Player, key: any, count: any): (boolean, string)
	local p = Profile.get(player)
	if not p then
		return false, "" -- profile not loaded yet: refuse quietly
	end
	if typeof(key) ~= "string" or not Econ.CashUpgrade[key] or (count ~= 1 and count ~= "max") then -- Kick Power is not for sale: it comes from training
		return false, "Invalid."
	end
	local now = os.clock()
	if now - (lastAction[player] or 0) < 0.2 then
		return false, "Too fast."
	end
	lastAction[player] = now
	if not Profile.near(player, "coach") then
		return false, "Go to the Coach Dojo to upgrade."
	end
	local u = Econ.Upgrades[key]
	local short = Profile.LKey[key]
	local L = p.kick.L
	local S = Econ.S(p.kick.w)
	local want = if count == "max" then 500 else 1
	local bought = 0
	while bought < want and L[short] < u.max do
		if not Profile.spend(player, math.ceil(Econ.upgradeCost(key, L[short]) * S)) then
			break
		end
		L[short] += 1
		bought += 1
	end
	if bought == 0 then
		if L[short] >= u.max then
			return false, u.label .. " is at max level."
		end
		return false, ("Not enough Cash (need %s)."):format(KickSim.fmt(math.ceil(Econ.upgradeCost(key, L[short]) * S)))
	end
	Profile.push(player)
	changed(player, key)
	return true, ("%s is now level %d."):format(u.label, L[short])
end

-- COACH HINT: how many more Kick Power levels a normal PERFECT kick needs to pass the next mark (computed with KickSim on a copy of the state).
-- Returns { wall = next mark, need = extra levels needed (0 = already enough, nil = more than 80 levels), done = all 20 marks passed }
local lastInfo: { [Player]: number } = {}
local function coachInfo(player: Player): { [string]: any }?
	local p = Profile.get(player)
	local now = os.clock()
	if not p or now - (lastInfo[player] or 0) < 0.3 then
		return nil
	end
	lastInfo[player] = now
	local k = p.kick
	if k.best >= Econ.WallCount then
		return { done = true }
	end
	local target = k.best + 1
	for extra = 0, 80 do
		local copy = KickSim.newState(k.w)
		copy.L = { pw = k.L.pw + extra, roll = k.L.roll, lk = k.L.lk }
		copy.ball, copy.aura, copy.best = k.ball, k.aura, k.best
		if KickSim.resolveKick(copy, 4).broke >= target then
			return { wall = target, need = extra }
		end
	end
	return { wall = target }
end

function Upgrades.remove(player: Player)
	lastInfo[player] = nil
	lastAction[player] = nil
end

-- onChange: called after each purchase (to recompute team income when Training goes up)
function Upgrades.init(remotes: Instance, onChange: (Player, string?) -> ())
	changed = onChange
	local action = Instance.new("RemoteFunction")
	action.Name = "UpgradeAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player, key: any, count: any)
		return buy(player, key, count)
	end
	local info = Instance.new("RemoteFunction")
	info.Name = "CoachInfo"
	info.Parent = remotes
	info.OnServerInvoke = function(player: Player)
		return coachInfo(player)
	end
end

return Upgrades
