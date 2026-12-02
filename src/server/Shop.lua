--!strict
-- BALL & CHI SHOP (batch SH1: no boots any more): Ball (Cash; Kick Power and Cash-per-kick multipliers), Aura (Gems, Luck multiplier, kept forever).
-- A request for boots or any unknown kind is refused quietly (nothing changes) and still counts for the rate limit.
-- Tiers are bought in order; a newly bought tier is equipped automatically. Owned tiers can be swapped freely.
-- The server checks distance to the shop, checks data types, and rate-limits. Cash prices are multiplied by the current world's S.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local Profile = require(script.Parent.Profile)

local Shop = {}

local KINDS = {
	ball = { list = Econ.Balls, own = "ownBall", use = "ball", gems = false },
	aura = { list = Econ.Auras, own = "ownAura", use = "aura", gems = true },
}
local lastAction: { [Player]: number } = {}

-- kind: "ball" | "aura"; tier: 0..6. Owned tier: equip it. Next tier: buy then equip.
local function act(player: Player, kind: any, tier: any): (boolean, string)
	local p = Profile.get(player)
	local info = if typeof(kind) == "string" then KINDS[kind] else nil
	if not p then
		return false, "" -- profile not loaded yet: refuse quietly
	end
	local now = os.clock()
	local tooFast = now - (lastAction[player] or 0) < 0.2
	lastAction[player] = now -- every request counts, valid or not
	if not info or typeof(tier) ~= "number" or tier ~= tier or tier ~= math.floor(tier) or tier < 0 or tier > #info.list - 1 then
		return false, "Invalid."
	end
	if tooFast then
		return false, "Too fast."
	end
	if not Profile.near(player, "shop") then
		return false, "Go to the Ball Shop."
	end
	local item = info.list[tier + 1]
	if tier <= p[info.own] then
		p.kick[info.use] = tier
		Profile.push(player)
		return true, "Equipped " .. item.name .. "."
	end
	if tier ~= p[info.own] + 1 then
		return false, "Buy the previous tier first."
	end
	if info.gems then
		if p.gems < item.price then
			return false, ("Not enough Gems (need %d)."):format(item.price)
		end
		p.gems -= item.price
	else
		local price = math.ceil(item.price * Econ.S(p.kick.w))
		if not Profile.spend(player, price) then
			return false, ("Not enough Cash (need %s)."):format(KickSim.fmt(price))
		end
	end
	p[info.own] = tier
	p.kick[info.use] = tier
	Profile.push(player)
	return true, "Bought " .. item.name .. "!"
end

function Shop.remove(player: Player)
	lastAction[player] = nil
end

function Shop.init(remotes: Instance)
	local action = Instance.new("RemoteFunction")
	action.Name = "ShopAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player, kind: any, tier: any)
		return act(player, kind, tier)
	end
end

return Shop
