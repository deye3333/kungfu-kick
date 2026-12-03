--!strict
-- SAVED FORM OF THE PROFILE (DataStore KK_Profile_v1): default table, version migration, filling missing fields, CLAMPING every number on load.
-- Pure module (no DataStore calls, no yield): DataService handles read/write and the session lock, PlayerData wires it to the runtime state.
-- The saved table holds only numbers, strings, booleans and tables with STRING keys or contiguous arrays (DataStore rejects sparse numeric keys, NaN, infinity).
--   v, cash, gems, martial, belt, best (farthest mark passed; the wall-break fields bossDead / hpRem / hits were dropped in v4),
--   L = { pw, roll, lk, hl }, ball, aura (equipped), ownBall, ownAura (bought), chi (the boots fields shoe / ownShoe were dropped in v6),
--   team = { unlocked, nextId, cards = { { id, pid = PLAYER ID (Econ.PlayerById), variant, income, broke } }, slots = { ["slot"] = id } },
--   book = { [player id] = mask of variants seen }, bookSeen = { ids viewed in the Collection },
--   run = { sec, cash } (current run), stats = { kicks, perfects, cashTotal, playSec, lastSeen },
--   tutorial (kicks made in the tutorial), tutBought, tutDone, tutStep (step in progress), settings = { reduced?, legend? },
--   lock = { job, t } (session lock, written by DataService). The timing Streak is NOT saved.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local SecretShot = require(KKE:WaitForChild("SecretShot"))
local KickSim = require(KKE:WaitForChild("KickSim"))

local ProfileSchema = {}

ProfileSchema.Version = 6
local SETTING_NAMES = { reduced = true, legend = true } -- matches server/Settings.Names
local SETTING_VOLUMES = { sfxVol = true, ambVol = true } -- matches server/Settings.Volumes: number 0..1 rounded to 0.05
local TUT_STEPS = { [1] = true, [4] = true, [5] = true, [7] = true } -- valid tutorial steps while in progress (server/Tutorial)
-- PLAYER ID RENAMES: [old id] = new id, applied on load (cards and Collection). A card whose id is no longer in the game (still not found after renaming)
-- is AUTO-SOLD at the normal sell price (Econ.SellSeconds seconds of the card's saved base income), added to Cash; never thrown away.
ProfileSchema.Renames = table.clone(Econ.LegacyIds) :: { [string]: string } -- batch W1: the 24 pre-club ids become the Bamboo Village FC player of the same rarity
local BIG = 1e300 -- cap for Cash and income (below the overflow threshold)
local POWER_MAX = 5000 -- Kick Power has no cap in Econ; clamped so 1.1^level does not overflow
local MAX_HITS = 8
local MAX_CARDS_READ = 400 -- never walk more than this many elements of a corrupt player array

local function num(v: any, lo: number, hi: number, def: number): number
	if type(v) ~= "number" or v ~= v then -- wrong type or NaN
		return def
	end
	return math.clamp(v, lo, hi) -- infinity is clamped to the cap / floor
end
local function int(v: any, lo: number, hi: number, def: number): number
	return math.floor(num(v, lo, hi, def))
end
local function tbl(v: any): { [any]: any }
	return if type(v) == "table" then v else {}
end

-- player id after applying the rename table (at most 8 hops so it cannot loop forever)
local function resolve(pid: any): string?
	if type(pid) ~= "string" then
		return nil
	end
	for _ = 1, 8 do
		local to = ProfileSchema.Renames[pid]
		if not to then
			break
		end
		pid = to
	end
	return pid
end
local LMAX = { pw = POWER_MAX, roll = Econ.Upgrades.Roll.max, lk = Econ.Upgrades.Luck.max, hl = Econ.Upgrades.Train.max }

function ProfileSchema.default(): { [string]: any }
	return {
		v = ProfileSchema.Version,
		cash = 0, gems = 0, martial = 0, belt = 0,
		best = 0,
		L = { pw = 0, roll = 0, lk = 0, hl = 0 },
		ball = 0, aura = 0, ownBall = 0, ownAura = 0,
		chi = 0,
		team = { unlocked = Econ.FreeSlots, nextId = 1, cards = {}, slots = {} },
		book = {}, bookSeen = {},
		run = { sec = 0, cash = 0 },
		stats = { kicks = 0, perfects = 0, cashTotal = 0, playSec = 0, secret = table.create(SecretShot.Count, 0) }, -- secret[tier] = secret shots landed (batch AF3s) -- lastSeen only exists after the first save
		trainXp = 0, gymTier = 1, bestM = 0, -- training XP towards the next Kick Power level, training station tier (1..13), best distance in metres (batch W1)
		tutorial = 0, tutBought = false, tutDone = false, tutStep = 1, -- tutorial for the first 3 kicks (server/Tutorial)
		settings = {},
	}
end

-- version migration: MIGRATE[v] takes a version v table and returns a version v + 1 table
local MIGRATE: { [number]: (any) -> any } = {
	[0] = function(d) -- copy with no version number written: treat as v1
		d.v = 1
		return d
	end,
	[1] = function(d) -- v1 saved players by NAME: convert to stable ids (an unknown name is kept as "ten:<name>" so the clamping step auto-sells it)
		local function pidOf(name: any): any
			return if type(name) == "string" then (Econ.PlayerIdOf[name] or "ten:" .. name) else name
		end
		local team = if type(d.team) == "table" then d.team else {}
		if type(team.cards) == "table" then
			for _, c in ipairs(team.cards) do
				if type(c) == "table" and c.pid == nil then
					c.pid = pidOf(c.name)
					c.name = nil
				end
			end
		end
		if type(d.book) == "table" then
			local book = {}
			for name, mask in pairs(d.book) do
				book[pidOf(name)] = mask
			end
			d.book = book
		end
		if type(d.bookSeen) == "table" then
			for i, name in ipairs(d.bookSeen) do
				d.bookSeen[i] = pidOf(name)
			end
		end
		d.v = 2
		return d
	end,
	[2] = function(d) -- v2 has no tutorial state: a profile with 3 or more kicks counts as finished
		local st = if type(d.stats) == "table" then d.stats else {}
		local kicks = if type(st.kicks) == "number" and st.kicks == st.kicks then st.kicks else 0
		if d.tutDone == nil then
			d.tutDone = kicks >= 3
		end
		d.v = 3
		return d
	end,
	[3] = function(d) -- v3 still carried the wall-break fields (boss walls broken, wall HP left, hit points): rule V3 has one unbreakable wall, drop them
		if type(d.bossDead) == "table" and table.find(d.bossDead, Econ.LastWall) then -- a broken wall-20 boss means the last mark was reached
			d.best = Econ.LastWall
		end
		d.bossDead, d.hpRem, d.hits = nil, nil, nil
		d.v = 4
		return d
	end,
	[4] = function(d) -- v4 used two Vietnamese-derived field names: "khi" (Chi meter) and L."pen" (Bounce & Roll level). v5 stores them as "chi" and L."roll"; values are kept as they are.
		if d.khi ~= nil then
			d.chi = d.khi
			d.khi = nil
		end
		if type(d.L) == "table" and d.L.pen ~= nil then
			d.L.roll = d.L.pen
			d.L.pen = nil
		end
		d.v = 5
		return d
	end,
	[5] = function(d) -- v5 had boots and a ball. v6 (batch SH1) has the ball only: it carries the Kick Power of the boots. The ball owned becomes the
		-- higher one of the two tiers and is equipped; the boots fields are dropped; no Cash is paid back. A broken tier counts as 0.
		local function t(v0: any): number
			return if type(v0) == "number" and v0 == v0 and v0 == math.floor(v0) and v0 >= 0 and v0 <= #Econ.Balls - 1 then v0 else 0
		end
		local own = math.max(t(d.ownShoe), t(d.ownBall))
		d.ownBall, d.ball = own, own
		d.shoe, d.ownShoe = nil, nil
		d.v = 6
		return d
	end,
}

-- LOAD: takes anything read from the store, returns a valid saved table (never errors). The `lock` field is kept as is.
-- Also returns the list of cards auto-sold because their id is no longer in the game: { { pid, pay } } (already added to cash).
function ProfileSchema.sanitize(raw: any): ({ [string]: any }, { { pid: string, pay: number } })
	local d = tbl(raw)
	local v = int(d.v, 0, 1e6, 0)
	while v < ProfileSchema.Version and MIGRATE[v] do
		d = MIGRATE[v](d)
		v += 1
	end
	local out = ProfileSchema.default()
	local sold: { { pid: string, pay: number } } = {}
	out.lock = if type(d.lock) == "table" then d.lock else nil
	out.cash = num(d.cash, 0, BIG, 0)
	out.gems = int(d.gems, 0, 1e12, 0)
	out.martial = int(d.martial, 0, 1e6, 0)
	out.belt = int(d.belt, 0, #Econ.Belts - 1, 0)
	local w = out.belt + 1
	out.best = int(d.best, 0, Econ.WallCount, 0)
	local L = tbl(d.L)
	for key, max in pairs(LMAX) do
		out.L[key] = int(L[key], 0, max, 0)
	end
	-- ball, Chi tiers: anything outside the game data tables is dropped (to 0); the equipped item never exceeds the bought tier
	local function tier(v0: any, count: number): number
		local t = if type(v0) == "number" and v0 == v0 and v0 == math.floor(v0) and v0 >= 0 and v0 <= count - 1 then v0 else 0
		return t
	end
	out.ownBall, out.ownAura = tier(d.ownBall, #Econ.Balls), tier(d.ownAura, #Econ.Auras)
	out.ball = math.min(tier(d.ball, #Econ.Balls), out.ownBall)
	out.aura = math.min(tier(d.aura, #Econ.Auras), out.ownAura)
	out.chi = num(d.chi, 0, Econ.ChiFull, 0)
	-- team
	local team = tbl(d.team)
	out.team.unlocked = int(team.unlocked, Econ.FreeSlots, Econ.MaxSlots, Econ.FreeSlots)
	local byId: { [number]: any } = {}
	local maxId = 0
	local cards = tbl(team.cards)
	for i = 1, math.min(#cards, MAX_CARDS_READ) do
		local c = cards[i]
		if type(c) == "table" and type(c.pid) == "string" and type(c.id) == "number" and c.id == math.floor(c.id) and c.id >= 1 and c.id < 2 ^ 31 and not byId[c.id] then
			local pid = resolve(c.pid) :: string
			local info = Econ.PlayerById[pid] -- rarity comes from the id, the saved number is not trusted
			local income = num(c.income, 0, BIG, 0)
			if info and income > 0 then
				byId[c.id] = { id = c.id, pid = pid, variant = int(c.variant, 0, #Econ.Variants, 0), income = income, broke = int(c.broke, 0, Econ.WallCount, 0) }
			elseif income > 0 and #sold < 64 then -- id no longer in the game: auto-sell at the normal sell price, never thrown away
				local pay = Econ.SellSeconds * income
				out.cash = math.min(out.cash + pay, BIG)
				table.insert(sold, { pid = c.pid:sub(1, 40), pay = pay })
			end
			maxId = math.max(maxId, c.id)
		end
	end
	local onField: { [number]: boolean } = {}
	for key, id in pairs(tbl(team.slots)) do -- at most as many on the pitch as unlocked slots, one slot per player
		local slot = tonumber(key)
		if slot and slot == math.floor(slot) and slot >= 1 and slot <= out.team.unlocked and type(id) == "number" and byId[id] and not onField[id] and not out.team.slots[tostring(slot)] then
			out.team.slots[tostring(slot)] = id
			onField[id] = true
		end
	end
	local bench = {}
	for id, c in pairs(byId) do
		if onField[id] then
			table.insert(out.team.cards, c)
		else
			table.insert(bench, c)
		end
	end
	table.sort(bench, function(a, b) -- bench holds at most 16: keep the highest-income players
		if a.income ~= b.income then
			return a.income > b.income
		end
		return a.id < b.id
	end)
	for i = 1, math.min(#bench, Econ.BenchSize) do
		table.insert(out.team.cards, bench[i])
	end
	table.sort(out.team.cards, function(a, b)
		return a.id < b.id
	end)
	out.team.nextId = math.max(int(team.nextId, 1, 2 ^ 31 - 1, 1), maxId + 1)
	-- Collection
	for key, mask in pairs(tbl(d.book)) do -- the Collection is also saved by id
		local pid = resolve(key)
		if pid and Econ.PlayerById[pid] then
			local m = int(mask, 0, 2 ^ (#Econ.Variants + 1) - 1, 0)
			if m > 0 then
				out.book[pid] = bit32.bor(out.book[pid] or 0, m)
			end
		end
	end
	for _, c in ipairs(out.team.cards) do -- a player currently owned has certainly been seen
		out.book[c.pid] = bit32.bor(out.book[c.pid] or 0, bit32.lshift(1, c.variant))
	end
	for _, key in ipairs(tbl(d.bookSeen)) do
		local pid = resolve(key)
		if pid and out.book[pid] and not table.find(out.bookSeen, pid) then
			table.insert(out.bookSeen, pid)
		end
	end
	local run = tbl(d.run)
	out.run.sec = num(run.sec, 0, 1e9, 0)
	out.run.cash = num(run.cash, 0, BIG, 0)
	local st = tbl(d.stats)
	out.stats.kicks = int(st.kicks, 0, 1e12, 0)
	out.stats.perfects = int(st.perfects, 0, out.stats.kicks, 0)
	out.stats.cashTotal = num(st.cashTotal, 0, BIG, 0)
	out.stats.playSec = num(st.playSec, 0, 1e10, 0)
	-- batch AF3s: secret shot book, one counter per tier. Missing on older profiles (filled with 0); never more than the kicks made.
	local book = tbl(st.secret)
	out.stats.secret = table.create(SecretShot.Count, 0)
	for i = 1, SecretShot.Count do
		out.stats.secret[i] = int(book[i], 0, out.stats.kicks, 0)
	end
	if type(st.lastSeen) == "number" and st.lastSeen == st.lastSeen and st.lastSeen > 0 then
		out.stats.lastSeen = math.clamp(math.floor(st.lastSeen), 1, 1e11)
	end
	out.trainXp = num(d.trainXp, 0, BIG, 0)
	out.gymTier = int(d.gymTier, 1, Econ.Train.TierMax, 1)
	out.bestM = num(d.bestM, 0, if Econ.Endless then 1e200 else 1e9, 0) -- endless lane: up to the distance of mark 2,000 in the last world
	out.tutorial = int(d.tutorial, 0, 100, 0)
	out.tutBought = d.tutBought == true
	out.tutDone = d.tutDone == true
	if out.tutDone then
		out.tutStep = 0
	else
		local step = int(d.tutStep, 0, 8, 0)
		if not TUT_STEPS[step] then -- unknown or missing step: derive it again from the kicks made and whether a Kick Power level was bought
			step = if out.tutorial <= 0 then 1 elseif out.tutorial == 1 or out.tutBought then 4 else 5
		end
		out.tutStep = step
	end
	for key, val in pairs(tbl(d.settings)) do -- only real setting names with a true / false value are accepted; unknown names or wrong types are dropped
		if type(key) == "string" and SETTING_NAMES[key] and type(val) == "boolean" then
			out.settings[key] = val
		elseif type(key) == "string" and SETTING_VOLUMES[key] and type(val) == "number" and val == val and val ~= math.huge and val ~= -math.huge then
			out.settings[key] = math.floor(math.clamp(val, 0, 1) * 20 + 0.5) / 20
		elseif key == "uiScale" and type(val) == "number" and val == val and val ~= math.huge and val ~= -math.huge then -- batch AE2
			out.settings[key] = math.floor(math.clamp(val, 0.6, 1.2) * 20 + 0.5) / 20
		end
	end
	return out, sold
end

-- SAVE: from the runtime profile (Profile) to the saved table. cash = current Cash, now = time (seconds) written as lastSeen.
function ProfileSchema.toSaved(p: any, cash: number, now: number): { [string]: any }
	local k = p.kick
	local d = ProfileSchema.default()
	d.cash, d.gems, d.martial, d.belt = cash, p.gems, p.martial, p.belt
	d.best = k.best
	d.L = { pw = k.L.pw, roll = k.L.roll, lk = k.L.lk, hl = k.L.hl or 0 }
	d.ball, d.aura = k.ball, k.aura
	d.ownBall, d.ownAura = p.ownBall, p.ownAura
	d.chi = k.chi
	d.team.unlocked, d.team.nextId = p.team.unlocked, p.team.nextId
	for _, c in pairs(p.team.cards) do
		table.insert(d.team.cards, { id = c.id, pid = Econ.PlayerIdOf[c.name], variant = c.variant, income = c.income, broke = c.broke })
	end
	for slot, id in pairs(p.team.slots) do
		d.team.slots[tostring(slot)] = id
	end
	for name, mask in pairs(p.book) do
		local pid = Econ.PlayerIdOf[name]
		if pid then
			d.book[pid] = mask
		end
	end
	for name in pairs(p.bookSeen or {}) do
		local pid = Econ.PlayerIdOf[name]
		if pid then
			table.insert(d.bookSeen, pid)
		end
	end
	table.sort(d.bookSeen)
	d.run = { sec = math.max(now - p.runStart, 0), cash = p.runCash }
	local st = p.stats or {}
	d.stats = { kicks = st.kicks or 0, perfects = st.perfects or 0, cashTotal = st.cashTotal or 0, playSec = (st.playSec or 0) + math.max(now - (p.sessionStart or now), 0), lastSeen = now, secret = st.secret }
	d.tutorial = p.tutorial or 0
	d.trainXp, d.gymTier, d.bestM = p.trainXp or 0, p.gymTier or 1, p.bestM or 0
	d.tutBought, d.tutDone, d.tutStep = p.tutBought == true, p.tutDone == true, p.tutStep or 1
	d.settings = p.settings or {}
	return (ProfileSchema.sanitize(d)) -- clamp once more before writing: never put NaN / infinity into the store
end

-- LOAD into the runtime profile: write the fields of the (sanitized) saved table onto p. Returns the Cash to put into leaderstats.
function ProfileSchema.apply(p: any, d: any, now: number): number
	local k = p.kick
	p.gems, p.martial, p.belt = d.gems, d.martial, d.belt
	k.w = d.belt + 1
	k.best, k.streak, k.chi = d.best, 0, d.chi -- the timing Streak is not saved
	k.L.pw, k.L.roll, k.L.lk, k.L.hl = d.L.pw, d.L.roll, d.L.lk, d.L.hl
	k.ball, k.aura = d.ball, d.aura
	p.ownBall, p.ownAura = d.ownBall, d.ownAura
	p.team = { cards = {}, slots = {}, unlocked = d.team.unlocked, nextId = d.team.nextId }
	for _, c in ipairs(d.team.cards) do
		local info = Econ.PlayerById[c.pid]
		p.team.cards[c.id] = { id = c.id, name = info.name, rarity = info.rarity, variant = c.variant, income = c.income, broke = c.broke }
	end
	for key, id in pairs(d.team.slots) do
		p.team.slots[tonumber(key) :: number] = id
	end
	p.book = {}
	for pid, mask in pairs(d.book) do
		p.book[Econ.PlayerById[pid].name] = mask
	end
	p.bookSeen = {}
	for _, pid in ipairs(d.bookSeen) do
		p.bookSeen[Econ.PlayerById[pid].name] = true
	end
	p.runStart = now - d.run.sec -- a run only counts seconds actually played
	p.runCash = d.run.cash
	p.stats = { kicks = d.stats.kicks, perfects = d.stats.perfects, cashTotal = d.stats.cashTotal, playSec = d.stats.playSec, secret = table.clone(d.stats.secret) }
	p.sessionStart = now
	p.tutorial = d.tutorial
	p.trainXp, p.gymTier, p.bestM = d.trainXp, d.gymTier, d.bestM
	p.tutBought, p.tutDone, p.tutStep = d.tutBought, d.tutDone, d.tutStep
	p.settings = d.settings
	return d.cash
end

return ProfileSchema
