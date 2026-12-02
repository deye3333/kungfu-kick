-- DATA SAVING SELF-TEST (/kk data test, Studio only): builds several "fake servers" (DataService) on ONE fake store (DataMock),
-- with a fake clock that fast-forwards instantly (wait only adds time); it never touches the real DataStore or a live player's profile.
-- Returns a list of { name, pass, detail }.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local DataService = require(script.Parent.DataService)
local DataMock = require(script.Parent.DataMock)
local ProfileSchema = require(script.Parent.ProfileSchema)

local DataTest = {}

function DataTest.run(): { { name: string, pass: boolean, detail: string } }
	local out = {}
	local clock = { t = 1.7e9, onWait = nil :: ((number) -> ())? }
	local function server(job: string, store: any)
		return DataService.new({
			store = store, job = job,
			now = function()
				return clock.t
			end,
			wait = function(sec: number)
				clock.t += sec
				if clock.onWait then
					clock.onWait(sec)
				end
			end,
			spawn = function(fn)
				fn()
			end,
		})
	end
	local function case(name: string, fn: () -> (boolean, string?))
		clock.onWait = nil
		local ok, pass, detail = pcall(fn)
		if not ok then
			pass, detail = false, "error: " .. tostring(pass)
		end
		table.insert(out, { name = name, pass = pass == true, detail = detail or "" })
	end
	local function profile(cash: number)
		local d = ProfileSchema.default()
		d.cash = cash
		return d
	end

	local store = DataMock.new()
	local A, B = server("A", store), server("B", store)
	store:put("u_1", profile(500))

	case("two servers compete for one profile", function()
		local sa, da = A:open("u_1")
		local t0 = clock.t
		local sb, db = B:open("u_1")
		local held = store:peek("u_1")
		return sa == "ok" and da.cash == 500 and sb == "locked" and db == nil and held.lock.job == "A" and not B:isOpen("u_1"),
			("A = %s, B = %s after waiting %d seconds, lock held by %s"):format(sa, sb, clock.t - t0, tostring(held.lock.job))
	end)

	case("a lock older than 180 seconds can be taken", function()
		clock.t += 200 -- A stays silent (no autosave) for more than 180 seconds
		local sb, db = B:open("u_1")
		local held = store:peek("u_1")
		return sb == "ok" and db.cash == 500 and held.lock.job == "B", ("B = %s, lock held by %s"):format(sb, tostring(held.lock.job))
	end)

	case("a save after losing the lock does not write", function()
		local writes = store.writes
		local status = A:save("u_1", profile(999), false) -- A still thinks it holds the profile
		local held = store:peek("u_1")
		return status == "lost" and held.cash == 500 and held.lock.job == "B" and store.writes == writes and not A:isOpen("u_1"),
			("A save = %s, Cash in store = %s"):format(status, tostring(held.cash))
	end)

	case("BindToClose saves everything", function()
		local s2 = DataMock.new()
		local C = server("C", s2)
		for i = 1, 3 do
			s2:put("u_" .. i, profile(i))
			C:open("u_" .. i)
		end
		local done, left = C:closeAll(function(key)
			return profile(1000 + tonumber(key:sub(3)) :: number)
		end, 25)
		local ok = done == 3 and left == 0
		for i = 1, 3 do
			local d = s2:peek("u_" .. i)
			ok = ok and d.cash == 1000 + i and d.lock == nil
		end
		return ok, ("saved %d, left %d"):format(done, left)
	end)

	case("leaving during load writes nothing and keeps no lock", function()
		-- (a) the profile is held by another server, the player leaves while waiting for the lock
		local s3 = DataMock.new()
		local other, D = server("X", s3), server("D", s3)
		s3:put("u_7", profile(70))
		other:open("u_7")
		local writes = s3.writes
		local gone = false
		clock.onWait = function()
			gone = true
		end
		local st1 = D:open("u_7", function()
			return gone
		end)
		clock.onWait = nil
		local a = s3:peek("u_7")
		-- (b) the profile is free, the player leaves right during the read: a lock that was taken must be released, contents unchanged
		s3:put("u_8", profile(80))
		local st2 = D:open("u_8", function()
			return true
		end)
		local b = s3:peek("u_8")
		local st3 = D:save("u_8", profile(1), true) -- never save before loading is done
		return st1 == "gone" and a.lock.job == "X" and s3.writes == writes + 2 and st2 == "gone" and b.lock == nil and b.cash == 80 and st3 == "closed"
			and s3:peek("u_8").cash == 80 and not D:isOpen("u_7") and not D:isOpen("u_8"),
			("waiting for lock = %s, during read = %s (lock %s, Cash %s), save afterwards = %s"):format(st1, st2, tostring(b.lock), tostring(b.cash), st3)
	end)

	case("a corrupt profile still loads and is clamped", function()
		local s4 = DataMock.new()
		local cards, slots = {}, {}
		for i = 1, 40 do
			cards[i] = { id = i, name = Econ.Players[1 + i % 6][1 + i % 4], rarity = 99, variant = 7, income = i, broke = -3 }
		end
		cards[41] = { id = 41, name = "Unknown Player", rarity = 1, variant = 0, income = 5, broke = 0 }
		cards[42] = { id = 42, name = Econ.Players[1][1], rarity = 1, variant = 0, income = 0 / 0, broke = 0 }
		for i = 1, 11 do
			slots[tostring(i)] = i
		end
		s4:put("u_9", {
			cash = 0 / 0, gems = -50, belt = 99, best = 1e9, martial = math.huge,
			L = { pw = 1e12, roll = 99, lk = -4, hl = 2.7 },
			shoe = 42, ball = 3, ownBall = 1, aura = "x", chi = 1e9,
			bossDead = { 10, 10, 7, 9999 }, hpRem = { ["3"] = -1, ["4"] = 0 / 0, ["999"] = 5 },
			team = { unlocked = 4, nextId = 2, cards = cards, slots = slots },
			book = { ["Unknown Player"] = 1, [Econ.Players[2][1]] = 99 }, bookSeen = { "Unknown Player", 5 },
			stats = "broken", run = { sec = -9, cash = math.huge }, settings = { reduced = true, bad = 3 },
		})
		local E = server("E", s4)
		local st, raw = E:open("u_9")
		local d = ProfileSchema.sanitize(raw)
		local field = 0
		for _ in pairs(d.team.slots) do
			field += 1
		end
		local bad = {}
		local function need(cond: boolean, what: string)
			if not cond then
				table.insert(bad, what)
			end
		end
		need(st == "ok", "load " .. st)
		need(d.v == ProfileSchema.Version and d.cash == Econ.SellSeconds * 5 and d.gems == 0 and d.martial == 1e6, "money (incl. auto-sold unknown card) / Gems / Martial Points")
		need(d.belt == #Econ.Belts - 1 and d.best == Econ.WallCount, "belt / farthest mark")
		need(d.L.pw == 5000 and d.L.roll == Econ.Upgrades.Roll.max and d.L.lk == 0 and d.L.hl == 2, "upgrade levels")
		need(d.shoe == nil and d.ownShoe == nil and d.ball == 1 and d.ownBall == 1 and d.aura == 0, "ball / Chi / dropped boots fields (v6)")
		need(d.chi == Econ.ChiFull and d.bossDead == nil and d.hpRem == nil and d.hits == nil, "Chi / dropped wall-break fields (v4)")
		need(field == 4, ("on pitch %d (need 4)"):format(field))
		need(#d.team.cards == 4 + Econ.BenchSize, ("players %d (need %d)"):format(#d.team.cards, 4 + Econ.BenchSize))
		need(d.team.nextId >= 41, "nextId")
		for _, c in ipairs(d.team.cards) do
			need(Econ.PlayerById[c.pid] ~= nil and c.name == nil and c.variant <= #Econ.Variants and c.broke == 0 and c.income == c.income, "card " .. c.id)
		end
		need(d.book["Unknown Player"] == nil and d.book["ten:Unknown Player"] == nil and d.book[Econ.PlayerIdOf[Econ.Players[2][1]]] ~= nil and #d.bookSeen == 0, "Collection")
		need(d.stats.kicks == 0 and d.stats.lastSeen == nil and d.run.sec == 0 and d.run.cash == 1e300, "stats / run")
		need(d.settings.reduced == true and d.settings.bad == nil, "settings")
		-- load into the runtime profile then save again: must give the same clamped table (no NaN produced)
		local p = { kick = KickSim.newState(1) }
		local cash = ProfileSchema.apply(p, d, clock.t)
		local again = ProfileSchema.toSaved(p, cash, clock.t)
		need(#again.team.cards == #d.team.cards and again.L.pw == d.L.pw and again.belt == d.belt and again.cash == d.cash and again.stats.lastSeen == clock.t, "save again after load")
		return #bad == 0, if #bad == 0 then ("on pitch %d, bench %d, every number clamped"):format(field, #d.team.cards - field) else table.concat(bad, "; ")
	end)

	case("3 store errors in a row never yield a blank profile", function()
		local s5 = DataMock.new()
		s5:put("u_5", profile(777))
		local F = server("F", s5)
		s5.failNext = 3 -- 3 errors in a row: only the fourth call succeeds, and it must return the real profile
		local st1, d1 = F:open("u_5")
		F:save("u_5", d1, true)
		s5.failNext = 99 -- store fully down: reports an error, no data, the store is not written
		local writes = s5.writes
		local st2, d2 = F:open("u_5")
		s5.failNext = 0
		return st1 == "ok" and d1.cash == 777 and st2 == "error" and d2 == nil and s5.writes == writes and not F:isOpen("u_5") and s5:peek("u_5").cash == 777,
			("3 errors then success = %s (Cash %s); errors forever = %s"):format(st1, tostring(d1 and d1.cash), st2)
	end)

	case("offline income: 0, 299, 300, 7,200 seconds and 3 days", function()
		local want = { { 0, 0 }, { 299, 0 }, { 300, 218 * 0.15 * 300 }, { 7200, 235440 }, { 3 * 86400, 235440 } }
		local parts, ok = {}, true
		for _, w in ipairs(want) do
			local got = KickSim.offlineCash(218, w[1])
			ok = ok and math.abs(got - w[2]) < 0.5
			table.insert(parts, ("%d seconds = %d"):format(w[1], math.floor(got + 0.5)))
		end
		ok = ok and KickSim.offlineCash(218, -50) == 0 and KickSim.offlineCash(0, 7200) == 0
		return ok, table.concat(parts, ", ")
	end)

	case("player id rename: cards and Collection follow the new id", function()
		local old = ProfileSchema.Renames
		ProfileSchema.Renames = { cu_1 = "c01r3", cu_2 = "cu_1" } -- cu_2 -> cu_1 -> p34 (two-hop rename)
		local raw = ProfileSchema.default()
		raw.team.cards = { { id = 1, pid = "cu_1", variant = 1, income = 12, broke = 2 }, { id = 2, pid = "cu_2", variant = 0, income = 3, broke = 0 } }
		raw.team.slots = { ["1"] = 1 }
		raw.book = { cu_1 = 2 }
		raw.bookSeen = { "cu_2" }
		local d, sold = ProfileSchema.sanitize(raw)
		ProfileSchema.Renames = old
		local p = { kick = KickSim.newState(1) }
		ProfileSchema.apply(p, d, clock.t)
		local name = Econ.PlayerById.c01r3.name
		return #sold == 0 and #d.team.cards == 2 and d.team.cards[1].pid == "c01r3" and d.team.cards[2].pid == "c01r3" and d.book.c01r3 == 3 and d.bookSeen[1] == "c01r3"
			and p.team.cards[1].name == name and p.team.cards[1].rarity == 3 and p.book[name] == 3 and d.cash == 0,
			("2 old-id cards became %s (%s), Collection mask %s"):format(tostring(d.team.cards[1].pid), name, tostring(d.book.c01r3))
	end)

	case("unknown player id: auto-sold at the normal price, never thrown away", function()
		local raw = ProfileSchema.default()
		raw.cash = 100
		raw.team.cards = { { id = 1, pid = "p11", variant = 0, income = 2, broke = 0 }, { id = 2, pid = "khong_co", variant = 2, income = 40, broke = 5 } }
		raw.team.slots = { ["1"] = 2, ["2"] = 1 }
		local d, sold = ProfileSchema.sanitize(raw)
		local pay = Econ.SellSeconds * 40
		return #sold == 1 and sold[1].pid == "khong_co" and sold[1].pay == pay and d.cash == 100 + pay and #d.team.cards == 1 and d.team.cards[1].pid == "c01r1" -- batch W1: the legacy id p11 is renamed to the Bamboo Village FC player of the same rarity
			and d.team.slots["1"] == nil and d.team.slots["2"] == 1,
			("sold %s for %d, Cash %d became %d"):format(tostring(sold[1] and sold[1].pid), pay, 100, d.cash)
	end)

	-- the cases below need a write "in flight": the fake store pauses inside UpdateAsync (holdKey) until :resume() is called
	local function co(fn: () -> ())
		coroutine.resume(coroutine.create(fn))
	end

	case("BindToClose waits for a save-on-leave in flight", function()
		local s6 = DataMock.new()
		local G = server("G", s6)
		s6:put("u_1", profile(1))
		G:open("u_1")
		s6.holdKey = "u_1"
		co(function()
			G:save("u_1", profile(55), true) -- the last player leaves: the write is still in flight
		end)
		local flying = G.inFlight
		local ticks = 0
		clock.onWait = function()
			ticks += 1
			if ticks == 3 then
				s6:resume() -- the write finishes after 3 wait ticks
			end
		end
		local t0 = clock.t
		local _, left = G:closeAll(function()
			return nil
		end, 25)
		local d = s6:peek("u_1")
		return flying == 1 and left == 0 and ticks >= 3 and d.cash == 55 and d.lock == nil and G.inFlight == 0,
			("in flight %d, waited %d ticks (%.1f seconds), Cash in store %s"):format(flying, ticks, clock.t - t0, tostring(d.cash))
	end)

	case("a retrying autosave does not overwrite after a save-release", function()
		local s7 = DataMock.new()
		local H = server("H", s7)
		s7:put("u_1", profile(1))
		H:open("u_1")
		s7.failNext = 1 -- the autosave's first write fails, it must wait 1 second then retry
		local released = ""
		clock.onWait = function()
			if released == "" then
				released = H:save("u_1", profile(200), true) -- during the wait: the player leaves, the new copy is saved and the lock released
			end
		end
		local auto = H:save("u_1", profile(100), false) -- the older copy
		local d = s7:peek("u_1")
		return released == "ok" and auto == "closed" and d.cash == 200 and d.lock == nil, ("save-on-leave = %s, autosave = %s, Cash in store %s, lock %s"):format(released, auto, tostring(d.cash), tostring(d.lock))
	end)

	case("rejoining the same server before the save-on-leave is done: wait, then load the new copy", function()
		local s8 = DataMock.new()
		local K = server("K", s8)
		s8:put("u_1", profile(1))
		K:open("u_1")
		s8.holdKey = "u_1"
		co(function()
			K:save("u_1", profile(900), true)
		end)
		local ticks = 0
		clock.onWait = function()
			ticks += 1
			if ticks == 4 then
				s8:resume()
			end
		end
		local st, d = K:open("u_1") -- rejoin immediately
		return st == "ok" and d.cash == 900 and ticks >= 4 and s8:peek("u_1").lock.job == "K", ("load = %s after %d wait ticks, Cash %s"):format(st, ticks, tostring(d and d.cash))
	end)

	case("non-table value in the store: copied to the bad store before a new profile is issued", function()
		local s9, bad = DataMock.new(), DataMock.new()
		s9:put("u_4", "junk")
		local M = DataService.new({ store = s9, badStore = bad, job = "M", now = function()
			return clock.t
		end, wait = function(sec)
			clock.t += sec
		end, spawn = function(fn)
			fn()
		end })
		bad.failNext = 99 -- (a) copy fails: kick, the store is not overwritten
		local st1 = M:open("u_4")
		local kept = s9:peek("u_4")
		bad.failNext = 0 -- (b) copy succeeds: keep the corrupt copy then issue a new profile
		local st2, d2, isNew = M:open("u_4")
		local copies, rawCopy = 0, nil
		for key, v in pairs(bad.data) do
			copies += 1
			rawCopy = v.raw
			if key:sub(1, 4) ~= "u_4_" then
				copies = -99
			end
		end
		local N = server("N", s9) -- (c) server without a bad store: reports an error, does not overwrite
		s9:put("u_5", 12345)
		local st3 = N:open("u_5")
		return st1 == "error" and kept == "junk" and st2 == "ok" and isNew == true and type(d2) == "table" and copies == 1 and rawCopy == "junk" and st3 == "error" and s9:peek("u_5") == 12345,
			("copy failed = %s (store unchanged), copy ok = %s with %d copies in the bad store, no bad store = %s"):format(st1, st2, copies, st3)
	end)

	case("tutorial: an old profile with 3+ kicks counts as finished, a step in progress survives save and load", function()
		local old5 = { v = 2, stats = { kicks = 5 } } -- a v2 profile has no tutorial fields
		local old1 = { v = 2, stats = { kicks = 1 } }
		local a, b, fresh = ProfileSchema.sanitize(old5), ProfileSchema.sanitize(old1), ProfileSchema.sanitize(nil)
		-- at step 5 (2 kicks done, no Kick Power bought): must be intact after save and reload
		local p = { kick = KickSim.newState(1) }
		ProfileSchema.apply(p, fresh, clock.t)
		p.tutorial, p.tutBought, p.tutDone, p.tutStep = 2, false, false, 5
		local saved = ProfileSchema.toSaved(p, 0, clock.t)
		local q = { kick = KickSim.newState(1) }
		ProfileSchema.apply(q, (ProfileSchema.sanitize(saved)), clock.t)
		local weird = ProfileSchema.sanitize({ v = 3, tutorial = 2, tutBought = "yes", tutStep = 99 }) -- unknown step: derived again from the kick count and the purchase
		return a.tutDone == true and a.tutStep == 0 and b.tutDone == false and b.tutStep == 1 and fresh.tutDone == false and fresh.tutStep == 1
			and q.tutorial == 2 and q.tutStep == 5 and q.tutDone == false and q.tutBought == false and weird.tutStep == 5 and weird.tutBought == false,
			("old 5 kicks: done=%s; old 1 kick: step %d; new: step %d; reloaded: step %d after %d kicks; unknown step became %d"):format(tostring(a.tutDone), b.tutStep, fresh.tutStep, q.tutStep, q.tutorial, weird.tutStep)
	end)

	case("settings: intact after save and load, unknown names and wrong-type values are dropped", function()
		local p = { kick = KickSim.newState(1) }
		ProfileSchema.apply(p, (ProfileSchema.sanitize(nil)), clock.t)
		p.settings = { reduced = true, legend = false }
		local s10 = DataMock.new()
		local S = server("S", s10)
		S:open("u_1")
		S:save("u_1", ProfileSchema.toSaved(p, 0, clock.t), true)
		local _, raw = server("S2", s10):open("u_1")
		local back = ProfileSchema.sanitize(raw)
		local dirty = ProfileSchema.sanitize({ v = 3, settings = { reduced = "yes", legend = 1, volume = true, [5] = true, hack = false } })
		return back.settings.reduced == true and back.settings.legend == false and next(dirty.settings) == nil,
			("reloaded: reduced=%s legend=%s; dirty table has %s entries left"):format(tostring(back.settings.reduced), tostring(back.settings.legend), if next(dirty.settings) == nil then "0" else "some")
	end)

	case("v5 field rename: profiles v1 to v4 keep their Chi and Bounce & Roll level under the new keys", function()
		local bad = {}
		for v = 1, 4 do
			local d = ProfileSchema.sanitize({ v = v, cash = 10, khi = 55, L = { pw = 3, pen = 7, lk = 2, hl = 1 }, stats = { kicks = 9 } })
			if d.v ~= ProfileSchema.Version or d.chi ~= 55 or d.L.roll ~= 7 or d.L.pw ~= 3 or d.khi ~= nil or d.L.pen ~= nil then
				table.insert(bad, ("v%d -> chi %s, roll %s"):format(v, tostring(d.chi), tostring(d.L.roll)))
			end
		end
		local now = ProfileSchema.sanitize({ v = 5, chi = 40, L = { pw = 1, roll = 4, lk = 0, hl = 0 } })
		if now.chi ~= 40 or now.L.roll ~= 4 then
			table.insert(bad, "v5 profile changed")
		end
		return #bad == 0, if #bad == 0 then "v1..v4: chi 55, roll 7 kept; v5 untouched" else table.concat(bad, "; ")
	end)
	case("volume: clamped 0..1, rounded to 0.05; out-of-range numbers, NaN, wrong type", function()
		local Settings = require(script.Parent.Settings)
		local c = Settings.cleanVolume
		local okClean = c(0.33) == 0.35 and c(7) == 1 and c(-3) == 0 and c(0 / 0) == nil and c(math.huge) == nil and c("to") == nil and c(true) == nil and c(0.7) == 0.7
		local d = ProfileSchema.sanitize({ v = 3, settings = { sfxVol = 0.42, ambVol = 55, reduced = true } })
		local e = ProfileSchema.sanitize({ v = 3, settings = { sfxVol = 0 / 0, ambVol = "to", legend = 0.5 } })
		return okClean and d.settings.sfxVol == 0.4 and d.settings.ambVol == 1 and d.settings.reduced == true and next(e.settings) == nil,
			("0.33 became %s; 7 became %s; -3 became %s; NaN, infinity, text rejected; loaded 0.42 became %s, 55 became %s"):format(tostring(c(0.33)), tostring(c(7)), tostring(c(-3)), tostring(d.settings.sfxVol), tostring(d.settings.ambVol))
	end)
	case("farthest mark: kept up to the last mark, over the cap, negative, NaN, infinity (batch EL1b)", function()
		local cap = Econ.WallCount
		local function best(v: any): number
			return ProfileSchema.sanitize({ v = ProfileSchema.Version, best = v }).best
		end
		local far = ProfileSchema.sanitize({ v = ProfileSchema.Version, best = 45, bestM = 5.5e6 })
		local p = { kick = KickSim.newState(1) }
		ProfileSchema.apply(p, far, clock.t)
		local back = ProfileSchema.sanitize(ProfileSchema.toSaved(p, 0, clock.t))
		local ok = best(cap) == cap and best(cap + 1) == cap and best(-3) == 0 and best(0 / 0) == 0 and best(math.huge) == cap
		local okFar = back.best == math.min(45, cap) and back.bestM == 5.5e6
		return ok and okFar, ("cap %d: %d kept, %d became %d, -3 became %d, NaN became %d, infinity became %d; best 45 / 5.5e6 studs saved and loaded as %d / %g"):format(cap, best(cap), cap + 1, best(cap + 1), best(-3), best(0 / 0), best(math.huge), back.best, back.bestM)
	end)
	case("boots folded into the ball (batch SH1, v5 to v6): tiers, broken values, twice the same, money and players untouched", function()
		local function old(shoe: any, ball: any): { [string]: any }
			return { v = 5, cash = 12345, gems = 77, best = 9, shoe = shoe, ownShoe = shoe, ball = ball, ownBall = ball,
				team = { unlocked = 3, nextId = 2, cards = { { id = 1, pid = Econ.PlayerIdOf[Econ.Players[1][1]], variant = 0, income = 5, broke = 0 } }, slots = { ["1"] = 1 } } }
		end
		local function go(shoe: any, ball: any): number
			local d = ProfileSchema.sanitize(old(shoe, ball))
			return if d.ball == d.ownBall and d.shoe == nil and d.ownShoe == nil and d.v == ProfileSchema.Version then d.ownBall else -1
		end
		local a, b, c, e = go(3, 1), go(0, 4), go(6, 6), go(2, 2)
		local none = ProfileSchema.sanitize({ v = 5, ball = 2, ownBall = 3 })
		local junk = { go(99, 2), go(-1, 2), go("5", 2), go(0 / 0, 2), go(2.5, 2) }
		local okJunk = true
		for _, v in ipairs(junk) do
			okJunk = okJunk and v == 2
		end
		local once = ProfileSchema.sanitize(old(4, 2))
		local twice = ProfileSchema.sanitize(ProfileSchema.sanitize(old(4, 2)))
		local p = { kick = KickSim.newState(1) }
		local cash = ProfileSchema.apply(p, once, clock.t)
		local back = ProfileSchema.toSaved(p, cash, clock.t)
		local fresh = ProfileSchema.default()
		local okKeep = once.cash == 12345 and once.gems == 77 and once.best == 9 and #once.team.cards == 1 and once.team.slots["1"] == 1
		local okTwice = twice.ball == once.ball and twice.ownBall == once.ownBall and twice.cash == once.cash and twice.v == once.v
		local okBack = back.ball == 4 and back.ownBall == 4 and back.shoe == nil and back.ownShoe == nil and back.cash == 12345 and p.ownShoe == nil and p.kick.shoe == nil
		local okLower = ProfileSchema.sanitize({ v = 6, ball = 1, ownBall = 5 }).ball == 1 -- a v6 profile keeps a lower ball it chose to carry
		local okRange = ProfileSchema.sanitize({ v = 6, ball = 9, ownBall = 9 }).ownBall == 0 and ProfileSchema.sanitize({ v = 6, ball = -2, ownBall = 0 / 0 }).ball == 0
		local ok = a == 3 and b == 4 and c == 6 and e == 2 and none.ownBall == 3 and none.ball == 3 and okJunk and okKeep and okTwice and okBack and okLower and okRange and fresh.shoe == nil and fresh.ownShoe == nil
		return ok, ("(boots 3, ball 1) = %d; (0, 4) = %d; (6, 6) = %d; (2, 2) = %d; no boots field keeps ball %d; boots 99, -1, text, NaN, 2.5 count as 0: %s; twice the same: %s; Cash, Gems, best, players kept: %s; saved again without boots: %s"):format(
			a, b, c, e, none.ownBall, tostring(okJunk), tostring(okTwice), tostring(okKeep), tostring(okBack))
	end)
	case("uiScale: default on an old profile, clamp low and high, NaN, string, table, save and load round trip", function()
		local Settings = require(script.Parent.Settings)
		local c = Settings.cleanScale
		local okClean = c(0.1) == 0.6 and c(9) == 1.4 and c(0.83) == 0.85 and c(1) == 1 and c(0 / 0) == nil and c(math.huge) == nil and c("big") == nil and c({}) == nil and c(true) == nil
		local old = ProfileSchema.sanitize({ v = 3, settings = { reduced = true } })
		local low = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 0.2 } })
		local high = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 7 } })
		local bad = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 0 / 0 } })
		local bad2 = ProfileSchema.sanitize({ v = 3, settings = { uiScale = "1.2" } })
		local bad3 = ProfileSchema.sanitize({ v = 3, settings = { uiScale = { 1 } } })
		local again = ProfileSchema.sanitize({ v = 3, settings = { uiScale = ProfileSchema.sanitize({ v = 3, settings = { uiScale = 1.23 } }).settings.uiScale } })
		local ok = okClean and old.settings.uiScale == nil and low.settings.uiScale == 0.6 and high.settings.uiScale == 1.4 and bad.settings.uiScale == nil and bad2.settings.uiScale == nil and bad3.settings.uiScale == nil and again.settings.uiScale == 1.25
		return ok, ("old profile: %s (client default 1.0); 0.2 became %s; 7 became %s; NaN, text, table dropped; 1.23 saved and loaded as %s"):format(tostring(old.settings.uiScale), tostring(low.settings.uiScale), tostring(high.settings.uiScale), tostring(again.settings.uiScale))
	end)
	case("secret shot book: missing on an old profile, clamped, wrong types dropped, save and load round trip", function()
		local old = ProfileSchema.sanitize({ v = 3, cash = 10, stats = { kicks = 9 } })
		local dirty = ProfileSchema.sanitize({ v = 5, stats = { kicks = 50, secret = { 3, -2, "x", 0 / 0, 7 } } })
		local wrong = ProfileSchema.sanitize({ v = 5, stats = { kicks = 5, secret = "many" } })
		local over = ProfileSchema.sanitize({ v = 5, stats = { kicks = 5, secret = { 1e9, 2.7, 0, 0 } } })
		local p = { kick = KickSim.newState(1) }
		ProfileSchema.apply(p, (ProfileSchema.sanitize(nil)), clock.t)
		local fresh = #p.stats.secret == 4 and p.stats.secret[1] == 0 and p.stats.secret[4] == 0
		p.stats.kicks = 2000
		p.stats.secret = { 12, 5, 1, 0 }
		local back = ProfileSchema.sanitize(ProfileSchema.toSaved(p, 0, clock.t))
		local function same(t: any, a: number, b: number, c: number, d: number): boolean
			return type(t) == "table" and #t == 4 and t[1] == a and t[2] == b and t[3] == c and t[4] == d
		end
		local ok = same(old.stats.secret, 0, 0, 0, 0) and old.stats.kicks == 9 and same(dirty.stats.secret, 3, 0, 0, 0) and same(wrong.stats.secret, 0, 0, 0, 0)
			and same(over.stats.secret, 5, 2, 0, 0) and fresh and same(back.stats.secret, 12, 5, 1, 0)
		return ok, ("old v3 profile: %s; dirty {3,-2,'x',NaN,7}: %s; text: %s; over the kick count: %s; saved and loaded: %s"):format(
			table.concat(old.stats.secret, ","), table.concat(dirty.stats.secret, ","), table.concat(wrong.stats.secret, ","), table.concat(over.stats.secret, ","), table.concat(back.stats.secret, ","))
	end)

	return out
end
return DataTest
