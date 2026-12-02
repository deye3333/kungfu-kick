--!strict
-- The player's Team: discovering a player after each kick, placing into a slot, removing, selling, unlocking slots, "Best lineup", Collection,
-- and adding Cash every second. Every result is decided by the server; the client only sends "what it wants to do" plus an id.
-- Data lives in the profile (Profile): team = { cards, slots, unlocked, nextId }, book = { [name] = bitmask of variants seen }.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local TeamConfig = require(KKE:WaitForChild("TeamConfig"))
local Econ = require(KKE:WaitForChild("Econ"))
local Balance = require(KKE:WaitForChild("Balance"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local Plots = require(script.Parent.Plots)
local TrainingTiers = require(KKE:WaitForChild("TrainingTiers"))
local Profile = require(script.Parent.Profile)

local Team = {}

-- income: Cash/s fixed at discovery (already multiplied by that world's S); broke: marks passed in the discovery kick
export type Card = { id: number, name: string, rarity: number, variant: number, income: number, broke: number }

local rng = Random.new()
local stateRemote: RemoteEvent
local lastAction: { [Player]: number } = {}

local function count(t: { [any]: any }): number
	local n = 0
	for _ in pairs(t) do
		n += 1
	end
	return n
end

local function slotOf(team: any, id: number): number?
	for slot, cid in pairs(team.slots) do
		if cid == id then
			return slot
		end
	end
	return nil
end

local function perSecond(p: any): number
	local total = 0
	for _, id in pairs(p.team.slots) do
		local c = p.team.cards[id]
		if c then
			total += c.income
		end
	end
	return total * Econ.Upgrades.Train.step ^ p.kick.L.hl
end

Team.perSecond = perSecond -- team income per second (already multiplied by Training): shared by the payout loop and offline income

-- send the full state to the owner, update slot visuals for everyone
local function sync(player: Player)
	local p = Profile.get(player)
	if not p then
		return
	end
	local team = p.team
	local plot = Plots.of(player)
	if plot then
		for slot = 1, TeamConfig.SlotCount do
			local c = team.cards[team.slots[slot]]
			Plots.setPad(plot, slot, slot > team.unlocked, if c then TeamConfig.encode(c.name, c.rarity, c.variant, c.income) else nil)
		end
	end
	player:SetAttribute("CashPerSec", perSecond(p))
	local list = {}
	for id, c in pairs(team.cards) do
		table.insert(list, { id = id, name = c.name, rarity = c.rarity, variant = c.variant, income = c.income, broke = c.broke, slot = slotOf(team, id) })
	end
	stateRemote:FireClient(player, {
		cards = list,
		unlocked = team.unlocked,
		slotCost = TeamConfig.slotCost(team.unlocked),
		book = p.book,
		seen = p.bookSeen, -- [name] = true: already viewed in the Collection (so the NEW badge stays correct after rejoining)
		plot = if plot then plot.index else nil,
	})
end

local function pickWeighted(list: { number }): number
	local total = 0
	for _, w in ipairs(list) do
		total += w
	end
	local r = rng:NextNumber(0, total)
	for i, w in ipairs(list) do
		r -= w
		if r <= 0 then
			return i
		end
	end
	return #list
end

local function benchCount(team: any): number
	return count(team.cards) - count(team.slots)
end

-- add a player to the profile (shared by kicks and the /kk give command). Returns data for the client to play the discovery scene.
-- When the bench is full the weakest benched player is sold automatically (possibly the new one).
function Team.grant(player: Player, rarity: number, variant: number, broke: number, luck: number, club: number?): { [string]: any }?
	local p = Profile.get(player)
	if not p or not Plots.of(player) then
		return nil
	end
	local team = p.team
	local clubIndex = math.clamp(math.floor(club or 1), 1, #Econ.Clubs) -- the club of the zone where the ball stopped
	local name = Econ.Clubs[clubIndex].players[rarity]
	local income = Econ.playerIncome(rarity, variant, broke, p.kick.w)
	local id = team.nextId
	team.nextId += 1
	team.cards[id] = { id = id, name = name, rarity = rarity, variant = variant, income = income, broke = broke }
	-- Collection: the first time this NAME is seen it rewards Gems; mark the variant as seen
	local mask = p.book[name] or 0
	local isNew = mask == 0
	p.book[name] = bit32.bor(mask, bit32.lshift(1, variant))
	local gems = 0
	if isNew then
		gems = Econ.Rarities[rarity].gems
		Profile.addGems(player, gems)
	end
	local placed = false
	local placedSlot: number? = nil
	for slot = 1, team.unlocked do -- if an unlocked slot is free, put the player straight on the pitch
		if not team.slots[slot] then
			team.slots[slot] = id
			placed = true
			placedSlot = slot
			break
		end
	end
	local sold = nil
	if benchCount(team) > TeamConfig.BenchMax then
		local weakest: Card? = nil
		for cid, c in pairs(team.cards) do
			if not slotOf(team, cid) and (not weakest or c.income < weakest.income) then
				weakest = c
			end
		end
		if weakest then
			team.cards[weakest.id] = nil
			local pay = TeamConfig.sellPrice(weakest.income)
			Profile.addCash(player, pay)
			sold = { name = weakest.name, pay = pay, self = weakest.id == id }
		end
	end
	return { name = name, rarity = rarity, variant = variant, income = income, luck = luck, isNew = isNew, gems = gems, placed = placed, slot = placedSlot, bench = benchCount(team), sold = sold, club = clubIndex }
end

-- Roll exactly 1 player for the kick: rarity by luck (weight = base rate x luck^exponent), 1 of 4 names, Gold / Rainbow variant.
function Team.recruit(player: Player, luck: number, broke: number, club: number?): { [string]: any }?
	local rarity = pickWeighted(Econ.rarityWeights(luck))
	local variant = 0
	local v = rng:NextNumber(0, 100)
	if v < Econ.Variants[2].chance then
		variant = 2
	elseif v < Econ.Variants[2].chance + Econ.Variants[1].chance then
		variant = 1
	end
	return Team.grant(player, rarity, variant, broke, luck, club)
end

-- SELL SPOT: selling only works while standing in the sell ring of the player's OWN pitch (server check), and only for benched players
local function atSellStall(player: Player): boolean
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local plot = Plots.of(player)
	local at = plot and TrainingTiers.sellPosition(plot.index)
	local stall = TrainingTiers.Sell
	if not at or not root or not root:IsA("BasePart") then
		return false
	end
	return Vector3.new(root.Position.X - at.X, 0, root.Position.Z - at.Z).Magnitude <= stall.Radius + stall.Slack
end

local function isInt(v: any, lo: number, hi: number): boolean
	return typeof(v) == "number" and v == v and math.floor(v) == v and v >= lo and v <= hi
end

-- action: "place" (id, slot) | "remove" (slot) | "sell" (id) | "unlock" | "best"
local function handle(player: Player, action: any, a: any, b: any): (boolean, string)
	local p = Profile.get(player)
	if not p then
		return false, "" -- profile not loaded yet: refuse quietly
	end
	if typeof(action) ~= "string" then
		return false, "Invalid."
	end
	local now = os.clock()
	if now - (lastAction[player] or 0) < TeamConfig.ActionCooldown then
		return false, "Too fast."
	end
	lastAction[player] = now
	if not Plots.of(player) then
		return false, "You have no pitch (all 6 pitches on this server are taken)."
	end
	local team = p.team

	if action == "place" then
		if not isInt(a, 1, 2 ^ 31) or not isInt(b, 1, TeamConfig.SlotCount) then
			return false, "Invalid."
		end
		if not team.cards[a] then
			return false, "Player not found."
		end
		if b > team.unlocked then
			return false, "This slot is locked."
		end
		if team.slots[b] then
			return false, "This slot is taken."
		end
		local from = slotOf(team, a)
		if from then
			team.slots[from] = nil
		end
		team.slots[b] = a
		return true, ""
	elseif action == "swap" then -- batch AD1 (BAG, pitch full): benched player a takes slot b, the player who was there goes to the bench
		if not isInt(a, 1, 2 ^ 31) or not isInt(b, 1, TeamConfig.SlotCount) then
			return false, "Invalid."
		end
		if not team.cards[a] then
			return false, "Player not found."
		end
		if slotOf(team, a) then
			return false, "That player is already on the pitch."
		end
		if b > team.unlocked or not team.slots[b] then
			return false, "Pick an equipped player to swap out."
		end
		team.slots[b] = a
		return true, ""
	elseif action == "remove" then
		if not isInt(a, 1, TeamConfig.SlotCount) or not team.slots[a] then
			return false, "Invalid."
		end
		if benchCount(team) >= TeamConfig.BenchMax then
			return false, "The bench is full."
		end
		team.slots[a] = nil
		return true, ""
	elseif action == "sell" or action == "sellCommon" then
		if not atSellStall(player) then
			return false, "Stand in the sell ring of your own pitch."
		end
		if action == "sellCommon" then -- every benched Common player at once
			local total, n = 0, 0
			for cid, c in pairs(team.cards) do
				if c.rarity == 1 and not slotOf(team, cid) then
					team.cards[cid] = nil
					total += TeamConfig.sellPrice(c.income)
					n += 1
				end
			end
			if n == 0 then
				return false, "No Common players on the bench."
			end
			Profile.addCash(player, total)
			return true, ("Sold %d Common players for %s Cash."):format(n, KickSim.fmt(total))
		end
		if not isInt(a, 1, 2 ^ 31) or not team.cards[a] then
			return false, "Player not found."
		end
		if slotOf(team, a) then
			return false, "Bench the player first."
		end
		local sold = team.cards[a]
		team.cards[a] = nil
		local pay = TeamConfig.sellPrice(sold.income)
		Profile.addCash(player, pay)
		return true, ("Sold for %s Cash."):format(KickSim.fmt(pay))
	elseif action == "unlock" then
		local cost = TeamConfig.slotCost(team.unlocked)
		if not cost or team.unlocked >= TeamConfig.SlotCount then
			return false, "All slots are unlocked."
		end
		if not Profile.spend(player, cost) then
			return false, ("Not enough Cash (need %s)."):format(KickSim.fmt(cost))
		end
		team.unlocked += 1
		return true, ("Unlocked slot %d."):format(team.unlocked)
	elseif action == "best" then -- put the highest-income players into the unlocked slots
		local all = {}
		for _, c in pairs(team.cards) do
			table.insert(all, c)
		end
		table.sort(all, function(x, y)
			if x.income ~= y.income then
				return x.income > y.income
			end
			return x.id < y.id
		end)
		table.clear(team.slots)
		for slot = 1, math.min(team.unlocked, #all) do
			team.slots[slot] = all[slot].id
		end
		return true, "Best lineup set."
	end
	return false, "Invalid."
end

Team.handle = handle -- for the dev self test

function Team.add(player: Player)
	if not Plots.assign(player) then
		player:SetAttribute("NoPitch", true) -- every pitch is taken: the client tells the player (they can still kick)
	end
	sync(player)
end

-- recompute and resend the state (called when the Training level changes, after a kick, after a Belt Up)
function Team.refresh(player: Player)
	sync(player)
end

function Team.remove(player: Player)
	lastAction[player] = nil
	Plots.release(player)
end

function Team.init(remotes: Instance)
	Plots.build()
	local action = Instance.new("RemoteFunction")
	action.Name = "TeamAction"
	action.Parent = remotes
	stateRemote = Instance.new("RemoteEvent")
	stateRemote.Name = "TeamState"
	stateRemote.Parent = remotes

	action.OnServerInvoke = function(player: Player, act: any, a: any, b: any)
		local ok, msg = handle(player, act, a, b)
		if ok then
			sync(player)
		end
		return ok, msg
	end
	-- a client that has just loaded asks for the state again (shares the rate limit with actions)
	stateRemote.OnServerEvent:Connect(function(player: Player, what: any)
		local now = os.clock()
		if now - (lastAction[player] or 0) < TeamConfig.ActionCooldown then
			return
		end
		lastAction[player] = now
		if what == "seen" then -- the client just opened the Collection: every name owned counts as viewed (the server takes them from the profile, no list is accepted from the client)
			local p = Profile.get(player)
			if p then
				p.bookSeen = p.bookSeen or {}
				for name in pairs(p.book) do
					p.bookSeen[name] = true
				end
			end
			return
		end
		sync(player)
	end)
	-- one shared loop adds Cash every second for every player
	task.spawn(function()
		while true do
			task.wait(1)
			for _, player in ipairs(game:GetService("Players"):GetPlayers()) do
				local p = Profile.get(player)
				if p then
					local inc = perSecond(p)
					if inc > 0 then
						Profile.addCash(player, inc)
					end
				end
			end
		end
	end)
end

return Team
