--!strict
-- ECONOMY V2 (batch E, 01/12): ONE single table of numbers for the whole game. Every module reads numbers from here and sets none of its own.
-- Numbers come from the designer's 30-run simulation: an average player breaks the wall-20 boss after ~51 minutes, ~10 million Cash, ~179 kicks.
-- Do NOT change numbers here on your own; if something looks wrong, report it to the designer.
--
-- World w = belt + 1. Every money amount is computed in BASE UNITS and then multiplied by S when added / subtracted / displayed.
local Features = require(script.Parent.Features)
local Econ = {}

Econ.Version = 3
-- batch EL1b step 3 (Features.EndlessLane): no wall at mark 20; the marks go on to mark 2,000, which only caps the numbers.
Econ.Endless = (Features :: any).EndlessLane == true
Econ.LastWall = 20 -- The Wall of the lane before batch EL1b (kept for old profiles and for the lane with the flag off)
Econ.WallCount = if Econ.Endless then 2000 else Econ.LastWall -- number of marks
Econ.BossEvery = 10
Econ.Decel = 20 -- stud/s^2
Econ.ShowMax = 10 -- maximum show time of one kick in seconds; longer kicks are fast-forwarded evenly
Econ.OverrunMax = 300 -- past all 20 walls the ball flies at most 300 more studs

-- per-world factors
function Econ.S(w: number): number
	return 100 ^ (w - 1)
end
function Econ.tough(w: number): number
	return 1.3 ^ (w - 1)
end
function Econ.cashW(w: number): number
	return 1.25 ^ (w - 1)
end
function Econ.luckBase(w: number): number
	return 1 + 0.5 * (w - 1)
end
function Econ.studPerE(w: number): number
	return 12 / Econ.tough(w)
end

-- timing: 1 Miss, 2 OK, 3 Good, 4 Perfect
Econ.Rhythm = { 0.7, 1.0, 1.3, 1.5 }
Econ.RhythmName = { "MISS", "OK", "GOOD", "PERFECT" }
Econ.Chi = { 5, 10, 15, 20 } -- Chi gained per kick by timing; at 100 the next kick is a Special Move (E x2)
Econ.ChiFull = 100
Econ.StreakMax = 10
Econ.StreakBonus = 0.03 -- kick Cash x(1 + 0.03 x streak)
Econ.PerfectLuck = 1.25
Econ.CrackBonus = 0.25 -- a cracked wall takes damage x(1 + 0.25 x share of HP already lost)
Econ.StudsPerCash = 5 -- 1 Cash per 5 studs of distance
Econ.FirstBreakMult = 2 -- the FIRST break adds 2 x R(N)
Econ.LuckPerQ = 0.25
Econ.LuckPerLevel = 0.1

-- walls
Econ.MarkFirst = 60 -- distance of mark 1
Econ.MarkStep = 1.25 -- every gap between two marks is this many times the gap before
Econ.MarkK = Econ.MarkFirst / (Econ.MarkStep - 1) -- 240
function Econ.wallD(n: number): number -- distance from the kick spot (studs): 60, 135, 229, ... 20577
	return Econ.MarkK * (Econ.MarkStep ^ n - 1)
end
function Econ.isBoss(n: number): boolean
	return n % Econ.BossEvery == 0
end
function Econ.wallHP(n: number, w: number): number
	return 8 * Econ.tough(w) * 1.42 ^ (n - 1) * (if Econ.isBoss(n) then 4 else 1)
end
function Econ.wallReward(n: number): number
	return 75 * 1.36 ^ (n - 1) * (if Econ.isBoss(n) then 5 else 1)
end

-- RULE V3 (batch V): kick for distance. Marks sit at the old wall positions; mark 20 is THE WALL (no HP, never breaks).
Econ.DistBase = 70 -- studs for E = 10
Econ.DistExp = 0.725
Econ.RecordMult = 2 -- first time a mark is passed: + 2 x its reward
Econ.RecordBig = { [10] = 5, [20] = 5 } -- record bonus multiplier at marks 10 and 20
function Econ.kickDistance(E: number, roll: number): number -- distance to where the ball STOPS, before the clamp to The Wall
	return Econ.DistBase * (math.max(E, 0) / 10) ^ Econ.DistExp * roll
end
function Econ.markD(n: number, w: number): number -- distance of mark n in world w (studs from the kick spot)
	if n <= 0 then
		return 0
	end
	return Econ.wallD(n) * Econ.tough(w)
end
function Econ.markReward(n: number): number
	return 75 * 1.42 ^ (n - 1)
end
function Econ.recordBonus(n: number): number
	return Econ.RecordMult * Econ.markReward(n) * Econ.recordBig(n)
end
-- record bonus multiplier of mark n. Endless lane: every 10th mark is a big mark, as marks 10 and 20 were.
function Econ.recordBig(n: number): number
	if Econ.Endless then
		return if n > 0 and n % 10 == 0 then 5 else 1
	end
	return Econ.RecordBig[n] or 1
end
-- Kick Power and the Coach's 3 upgrades
function Econ.power(level: number, ball: number): number -- batch SH1: the Kick Power multiplier is the one of the equipped BALL
	return 10 * 1.10 ^ level * Econ.Balls[ball + 1].power
end
Econ.Upgrades = {
	Power = { label = "Kick Power", cost = 30, growth = 1.21, max = math.huge, step = 1.10, note = "Kick Power x1.10 per level" },
	Roll = { label = "Technique", cost = 80, growth = 1.45, max = 25, step = 1.04, note = "distance x1.04 per level" }, -- saved as L.roll (profiles up to v4 stored it as L.pen; ProfileSchema migrates it)
	Luck = { label = "Luck", cost = 150, growth = 1.5, max = 20, step = 0.1, note = "+0.1 Luck per level" },
	Train = { label = "Training", cost = 120, growth = 1.4, max = 30, step = 1.03, note = "team income x1.03 per level" },
}
Econ.UpgradeOrder = { "Roll", "Luck", "Train" } -- Kick Power is no longer bought with Cash: it comes from training XP (Econ.Train)
Econ.CashUpgrade = { Roll = true, Luck = true, Train = true } -- the only keys the Dojo sells

-- TRAINING (batch W1): Kick Power levels come from XP earned at the training wall of the player's own mini pitch.
--   XP for the next level = 30 * 1.21 ^ level (the old Cash price curve); one rep per second gives 5 * 2 ^ (tier - 1) XP;
--   station tier t -> t + 1 costs 60 * 2.6 ^ (t - 1) Cash (base units, x S of the world like every other price).
Econ.Train = { XpBase = 30, XpGrowth = 1.21, RepXp = 5, RepSeconds = 1, TierMax = 13, TierPrice = 60, TierGrowth = 2.6, LevelMax = 5000 }
function Econ.trainXpFor(level: number): number
	return Econ.Train.XpBase * Econ.Train.XpGrowth ^ level
end
function Econ.trainRepXp(tier: number): number
	return Econ.Train.RepXp * 2 ^ (tier - 1)
end
function Econ.trainTierPrice(tier: number): number -- price to go from `tier` to tier + 1
	return Econ.Train.TierPrice * Econ.Train.TierGrowth ^ (tier - 1)
end
function Econ.upgradeCost(key: string, level: number): number -- base units
	local u = Econ.Upgrades[key]
	return u.cost * u.growth ^ level
end

-- Shop: tiers count from 0
-- batch SH1 (the owner, 02/12: "buying the ball and the aura is enough"): there are no boots to buy any more. The ball of tier k carries the
-- Kick Power multiplier the boots of tier k had (power), keeps its own Cash multiplier (mult) and costs what both cost together.
--   before: boots x1 / 1.25 / 1.6 / 2.0 / 2.6 / 3.4 / 4.5 for 0 / 500 / 8e3 / 120e3 / 1.5e6 / 20e6 / 300e6
--           balls x1 / 1.2 / 1.45 / 1.75 / 2.1 / 2.6 / 3.2 for 0 / 1e3 / 15e3 / 200e3 / 2.5e6 / 30e6 / 400e6
-- batch G3 (03/12): the Cloud Ball (tier 1) costs 500 instead of 1,500, so a new player buys it after a few kicks; the other tiers keep the sum.
Econ.Balls = {
	{ name = "Leather Ball", power = 1, mult = 1, price = 0 }, { name = "Cloud Ball", power = 1.25, mult = 1.2, price = 500 }, { name = "Bronze Ball", power = 1.6, mult = 1.45, price = 23e3 },
	{ name = "Jade Ball", power = 2.0, mult = 1.75, price = 320e3 }, { name = "Fire Ball", power = 2.6, mult = 2.1, price = 4e6 }, { name = "Thunder Ball", power = 3.4, mult = 2.6, price = 50e6 },
	{ name = "Meteor Ball", power = 4.5, mult = 3.2, price = 700e6 },
}
Econ.Auras = { -- priced in Gems, kept forever; tier 0 = none yet
	{ name = "None", mult = 1, price = 0 }, { name = "Wind Chi", mult = 1.15, price = 30 }, { name = "Fire Chi", mult = 1.3, price = 120 },
	{ name = "Thunder Chi", mult = 1.5, price = 400 }, { name = "Tiger Chi", mult = 1.75, price = 1200 }, { name = "Dragon Chi", mult = 2.0, price = 3500 },
	{ name = "Divine Chi", mult = 2.5, price = 10000 },
}

-- rarities and the 24 players
Econ.Rarities = {
	{ name = "Common", chance = 58, exp = 0, income = 0.1, color = Color3.fromRGB(240, 240, 240), gems = 1 },
	{ name = "Uncommon", chance = 26, exp = 0.3, income = 0.25, color = Color3.fromHex("4BE36A"), gems = 2 },
	{ name = "Rare", chance = 11.5, exp = 0.6, income = 0.6, color = Color3.fromHex("39B6FF"), gems = 3 },
	{ name = "Epic", chance = 3.8, exp = 0.9, income = 1.6, color = Color3.fromHex("8B6CFF"), gems = 5 },
	{ name = "Legendary", chance = 0.65, exp = 1.2, income = 5, color = Color3.fromHex("FFC531"), gems = 10 },
	{ name = "Mythic", chance = 0.05, exp = 1.5, income = 25, color = Color3.fromHex("E5383B"), gems = 25 },
}
-- CLUBS (batch W1): 10 original clubs, each covering 2 marks. The zone where the ball STOPS decides the club of the discovered player;
-- the rarity roll and income rules are unchanged. All names are invented: no real people, clubs, crests or kits.
-- players are listed Common, Uncommon, Rare, Epic, Legendary, Mythic. colors = { main, accent } (hex), used for kits, mark signs and ground stripes.
Econ.Clubs = {
	{ name = "Bamboo Village FC", colors = { "3FA34D", "FFFFFF" }, players = { "Tao Lin", "Bo Wen", "Min Zhao", "Jun Fei", "Kai Long", "Shen Crane" } },
	{ name = "Harbor Dockers", colors = { "1F2E5C", "FF8A2A" }, players = { "Finn Hale", "Otis Reed", "Milo Marsh", "Jasper Tide", "Rory Brannock", "Gus Anchor" } },
	{ name = "Samba Coast", colors = { "FFD23F", "1FA8A0" }, players = { "Rafa Lume", "Tico Bravo", "Nilo Sereno", "Davi Marola", "Zeca Ventura", "Leo Solaris" } },
	{ name = "Northern Foundry", colors = { "7C8794", "D43A32" }, players = { "Olaf Brandt", "Henrik Stahl", "Viktor Eisen", "Lars Hammer", "Magnus Forge", "Bjorn Anvil" } },
	{ name = "Alpine Eagles", colors = { "FFFFFF", "6EC1F2" }, players = { "Luca Monti", "Enzo Vetta", "Remy Glacier", "Matteo Cima", "Fabio Aquila", "Ugo Bianco" } },
	{ name = "Desert Falcons", colors = { "D9B67A", "E0A91B" }, players = { "Samir Dune", "Karim Sahel", "Idris Oasis", "Tariq Zephyr", "Nabil Mirage", "Zayd Falcon" } },
	{ name = "Royal Capital", colors = { "6B3FA0", "E8B93B" }, players = { "Hugo Laurent", "Felix Regent", "Arthur Crown", "Leon Sceptre", "Cedric Monarch", "Julian Royale" } },
	{ name = "Thunder Bay Storm", colors = { "17255A", "D7F23A" }, players = { "Aki Volt", "Ren Tempest", "Sora Gale", "Hiro Bolt", "Koji Raiden", "Kenzo Thunder" } },
	{ name = "Dragon Gate United", colors = { "D42B2B", "1A1A1A" }, players = { "Wei Drako", "Long Ember", "Feng Scale", "Jin Blaze", "Rui Fang", "Zhan Wyrm" } },
	{ name = "Celestial Phoenix", colors = { "B5162B", "F2C230" }, players = { "Sol Ember", "Aurelio Flame", "Cael Ashwing", "Orion Pyre", "Lucius Dawn", "Ignis Rex" } },
}
-- club of the zone where the ball stopped: before mark 2 -> club 1; between mark 2k and 2k + 2 -> club k + 1; at The Wall -> club 10
function Econ.clubOf(marksPassed: number, atWall: boolean?): number
	if Econ.Endless then -- the ten clubs come round again: marks 20-21 are club 1 once more
		return (math.floor(math.max(marksPassed, 0) / 2)) % #Econ.Clubs + 1
	end
	if atWall then
		return #Econ.Clubs
	end
	return math.clamp(math.floor(marksPassed / 2) + 1, 1, #Econ.Clubs)
end
-- batch EL1b (pure, for the lane without The Wall): zone, club and round of a ball that has passed m marks. Two marks per zone, ten
-- clubs per round: marks 0-1 zone 1, 2-3 zone 2, ... 20-21 zone 11 = club 1 again, round 2.
function Econ.zoneOfMark(m: number): (number, number, number)
	local zone = math.floor(math.max(m, 0) / 2) + 1
	return zone, (zone - 1) % #Econ.Clubs + 1, math.floor((zone - 1) / #Econ.Clubs) + 1
end
local ROMAN = { { 1000, "M" }, { 900, "CM" }, { 500, "D" }, { 400, "CD" }, { 100, "C" }, { 90, "XC" }, { 50, "L" }, { 40, "XL" }, { 10, "X" }, { 9, "IX" }, { 5, "V" }, { 4, "IV" }, { 1, "I" } } :: { { any } }
function Econ.roman(n: number): string -- 1..3999
	n = math.clamp(math.floor(n), 1, 3999)
	local out = ""
	for _, r in ipairs(ROMAN) do
		while n >= r[1] do
			out ..= r[2]
			n -= r[1]
		end
	end
	return out
end
-- club name as shown on the lane: the plain name in round 1, from round 2 on with the round in Roman numerals ("BAMBOO VILLAGE FC II")
function Econ.clubTitle(club: number, round: number): string
	local name = string.upper(Econ.Clubs[math.clamp(club, 1, #Econ.Clubs)].name)
	return if round >= 2 then name .. " " .. Econ.roman(round) else name
end
-- club that owns mark n (marks 1-2 club 1, 3-4 club 2, ... 19-20 club 10)
function Econ.clubOfMark(n: number): number
	if Econ.Endless then
		return (math.max(math.ceil(n / 2), 1) - 1) % #Econ.Clubs + 1
	end
	return math.clamp(math.ceil(n / 2), 1, #Econ.Clubs)
end
-- Econ.Players[rarity][club] = display name. STABLE PLAYER IDS: "c<club 2 digits>r<rarity>", e.g. c03r5 = Zeca Ventura.
-- Profiles are saved by id, never by display name. Do NOT change released ids; to merge / change ids add to ProfileSchema.Renames.
Econ.Players = {} :: { { string } }
Econ.PlayerIdOf = {} :: { [string]: string } -- name -> id
Econ.PlayerById = {} :: { [string]: { name: string, rarity: number, club: number } } -- id -> name, rarity, club
for r = 1, #Econ.Rarities do
	Econ.Players[r] = {}
	for c, club in ipairs(Econ.Clubs) do
		local name = club.players[r]
		local id = ("c%02dr%d"):format(c, r)
		Econ.Players[r][c] = name
		Econ.PlayerIdOf[name] = id
		Econ.PlayerById[id] = { name = name, rarity = r, club = c }
	end
end
-- LEGACY: the 24 pre-club players (ids "p<rarity><1..4>") all become the Bamboo Village FC player of the same rarity
-- (ProfileSchema.Renames maps the ids; the old display names stay readable here for profiles saved by name). Never shown to players.
Econ.LegacyIds = {} :: { [string]: string }
local LEGACY_NAMES = {
	{ "Thủ môn Tay Mơ", "Hậu vệ Chân Đất", "Tiền vệ Gió Thoảng", "Tiền đạo Nhập Môn", "Rookie Keeper", "Barefoot Defender", "Breeze Midfielder", "Novice Striker" },
	{ "Thủ môn Tay Sắt", "Hậu vệ Núi Đá", "Tiền vệ Bước Mây", "Tiền đạo Hổ Con", "Iron Hands Keeper", "Stone Hill Defender", "Cloud Step Midfielder", "Tiger Cub Striker" },
	{ "Thủ môn Thiết Chưởng", "Hậu vệ Tường Đồng", "Tiền vệ Rồng Cuộn", "Tiền đạo Hổ Vồ", "Iron Palm Keeper", "Bronze Wall Defender", "Coiling Dragon Midfielder", "Pouncing Tiger Striker" },
	{ "Thủ môn Kim Chung", "Hậu vệ Thái Sơn", "Tiền vệ Vô Ảnh", "Tiền đạo Lôi Cước", "Golden Bell Keeper", "Great Mountain Defender", "Shadowless Midfielder", "Thunder Kick Striker" },
	{ "Thủ môn Bất Động", "Hậu vệ Huyền Vũ", "Tiền vệ Phong Thần", "Tiền đạo Hỏa Long", "Immovable Keeper", "Black Tortoise Defender", "Wind Spirit Midfielder", "Fire Dragon Striker" },
	{ "Thủ môn Thiên Thủ", "Hậu vệ Kim Cang", "Tiền vệ Thái Cực", "Tiền đạo Long Thần", "Thousand Hands Keeper", "Diamond Defender", "Tai Chi Midfielder", "Dragon God Striker" },
}
for r, names in ipairs(LEGACY_NAMES) do
	local id = ("c01r%d"):format(r)
	for _, name in ipairs(names) do
		Econ.PlayerIdOf[name] = id
	end
	for i = 1, 4 do
		Econ.LegacyIds[("p%d%d"):format(r, i)] = id
	end
end
Econ.Variants = { -- variant: 0 = normal
	{ name = "Gold", chance = 5, mult = 2, color = Color3.fromRGB(255, 205, 50) },
	{ name = "Rainbow", chance = 1, mult = 5, color = Color3.fromRGB(255, 120, 220) },
}
Econ.IncomeGrowth = 1.25 -- player income x1.25^(marks passed in the discovery kick)
Econ.SellSeconds = 30
Econ.BenchSize = 16
Econ.FreeSlots = 3
Econ.MaxSlots = 11
Econ.SlotPrices = { 400, 2.5e3, 15e3, 90e3, 500e3, 3e6, 18e6, 100e6 } -- ABSOLUTE Cash (not multiplied by S)

-- Gems
Econ.GemsFirstWall = 2
Econ.GemsBoss = { [10] = 25, [20] = 60 }
-- Gems for passing mark n for the first time. Endless lane: every 10th mark is a big mark: 25 (mark 10), 60 (20), 100 (30), 140 (40 and on).
function Econ.gemsOfMark(n: number): number
	if Econ.Endless and n > 0 and n % 10 == 0 then
		return if n == 10 then 25 elseif n == 20 then 60 elseif n == 30 then 100 else 140
	end
	return Econ.GemsBoss[n] or Econ.GemsFirstWall
end
Econ.GemsPerBelt = 50
Econ.Belts = { "White", "Yellow", "Orange", "Green", "Blue", "Brown", "Red", "Black" }
Econ.BeltColors = { "F4F1E8", "FFC531", "FF7A2F", "4BE36A", "39B6FF", "9A6A3C", "E5383B", "20222B" }
Econ.MartialPointsPerBelt = 3

function Econ.rarityWeights(luck: number): { number }
	local w = {}
	for r, info in ipairs(Econ.Rarities) do
		w[r] = info.chance * luck ^ info.exp
	end
	return w
end
-- base income per second of one player (already multiplied by S, fixed at discovery)
function Econ.playerIncome(rarity: number, variant: number, broke: number, w: number): number
	local v = Econ.Variants[variant]
	return Econ.Rarities[rarity].income * Econ.IncomeGrowth ^ broke * (if v then v.mult else 1) * Econ.S(w)
end

return Econ
