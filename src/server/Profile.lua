--!strict
-- PLAYER PROFILE: all of one player's data lives in ONE plain table (numbers, strings, tables) with a version number,
-- saved / loaded through ProfileSchema (saved form) + DataService (DataStore, session lock) + PlayerData (runtime wiring).
-- Cash lives in leaderstats.Cash (NumberValue) so the Roblox leaderboard can show it; everything else lives here.
-- The client reads state through Attributes on the Player (Profile.push); the client can never write.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local KickSim = require(KKE:WaitForChild("KickSim"))

local Profile = {}

Profile.Version = 2
-- upgrade name (Econ.Upgrades) -> key in kick.L
Profile.LKey = { Power = "pw", Roll = "roll", Luck = "lk", Train = "hl" }
local MapKit = require(KKE:WaitForChild("MapKit"))

local profiles: { [Player]: any } = {}

function Profile.create(player: Player)
	local kick = KickSim.newState(1)
	kick.L.hl = 0
	local p = {
		version = Profile.Version,
		gems = 0,
		belt = 0, -- 0 White .. 7 Black; world w = belt + 1
		martial = 0, -- Martial Points (nowhere to spend yet)
		kick = kick, -- the part KickSim.resolveKick reads / writes: w, L, shoe, ball, aura, best, streak, chi
		ownShoe = 0, -- highest tier bought
		ownBall = 0,
		ownAura = 0,
		team = { cards = {}, slots = {}, unlocked = Econ.FreeSlots, nextId = 1 },
		book = {}, -- Collection: [player name] = { [variant 0/1/2] = true }
		x2Cash = false, -- gamepass flag (not on sale yet)
		x2Luck = false,
		runStart = os.time(), -- start time of this run (reset on Belt Up)
		runCash = 0, -- total Cash earned in this run
		bookSeen = {}, -- [name] = true: already viewed in the Collection
		stats = { kicks = 0, perfects = 0, cashTotal = 0, playSec = 0 }, -- statistics (playSec gets the current session added at save time)
		sessionStart = os.time(),
		tutorial = 0, -- kicks made during the tutorial (server/Tutorial)
		tutBought = false, tutDone = false, tutStep = 1,
		trainXp = 0, -- training XP towards the next Kick Power level (server/Training)
		gymTier = 1, -- training station tier 1..13
		bestM = 0, -- best kick distance in metres
		settings = {}, -- settings [name] = boolean (server/Settings)
	}
	profiles[player] = p
	Profile.push(player)
	return p
end

function Profile.get(player: Player): any
	return profiles[player]
end

function Profile.remove(player: Player)
	profiles[player] = nil
end

function Profile.cashValue(player: Player): NumberValue?
	local ls = player:FindFirstChild("leaderstats")
	return ls and ls:FindFirstChild("Cash") :: NumberValue?
end

function Profile.addCash(player: Player, amount: number)
	local cash = Profile.cashValue(player)
	if cash and amount == amount and amount > 0 then
		cash.Value += amount
		local p = profiles[player]
		if p then
			p.runCash += amount
			if p.stats then
				p.stats.cashTotal += amount
			end
		end
	end
end

-- deduct money if there is enough; returns true when deducted
function Profile.spend(player: Player, amount: number): boolean
	local cash = Profile.cashValue(player)
	if not cash or amount ~= amount or amount < 0 or cash.Value < amount then
		return false
	end
	cash.Value -= amount
	return true
end

function Profile.addGems(player: Player, n: number)
	local p = profiles[player]
	if p and n > 0 then
		p.gems += n
		player:SetAttribute("Gems", p.gems)
	end
end

-- is the player standing within range of the interaction spot (checked by the server, the client is not trusted)
function Profile.near(player: Player, spot: string): boolean
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local at = MapKit.Spots[spot]
	if not root or not at then
		return false
	end
	local d = root.Position - at
	return Vector3.new(d.X, 0, d.Z).Magnitude <= MapKit.SpotRange
end

-- push state out to Attributes for the HUD and the client panels
function Profile.push(player: Player)
	local p = profiles[player]
	if not p then
		return
	end
	local k = p.kick
	for key, short in pairs(Profile.LKey) do
		player:SetAttribute("Up_" .. key, k.L[short])
	end
	player:SetAttribute("Shoe", k.shoe)
	player:SetAttribute("Ball", k.ball)
	player:SetAttribute("Aura", k.aura)
	player:SetAttribute("OwnShoe", p.ownShoe)
	player:SetAttribute("OwnBall", p.ownBall)
	player:SetAttribute("OwnAura", p.ownAura)
	player:SetAttribute("Gems", p.gems)
	player:SetAttribute("Belt", p.belt)
	player:SetAttribute("Martial", p.martial)
	player:SetAttribute("Best", k.best)
	player:SetAttribute("BestM", p.bestM or 0)
	player:SetAttribute("TrainXp", p.trainXp or 0)
	player:SetAttribute("GymTier", p.gymTier or 1)
	player:SetAttribute("Streak", k.streak)
	player:SetAttribute("Chi", k.chi) -- attribute renamed to English; the saved field stays "chi"
	-- the next mark to reach (so the HUD can show "Next: Mark N at x m")
	local nextN = math.min(k.best + 1, Econ.WallCount)
	player:SetAttribute("NextLeft", if k.best >= Econ.WallCount then 0 else 1) -- V3: marks have no HP (attribute kept for older HUD code)
	player:SetAttribute("NextMarkD", Econ.markD(nextN, k.w))
	player:SetAttribute("WallD", Econ.markD(Econ.WallCount, k.w))
	local seen = 0
	for _ in pairs(p.book) do
		seen += 1
	end
	player:SetAttribute("BookSeen", seen)
	player:SetAttribute("CanRebirth", k.best >= Econ.WallCount and p.belt < #Econ.Belts - 1 and not Econ.Endless) -- endless lane: needs a new condition
end

return Profile
