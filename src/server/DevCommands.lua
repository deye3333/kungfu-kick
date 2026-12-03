-- Quick dev chat commands, usable ONLY by the place owner (the server checks UserId = CreatorId; in Studio any tester can use them).
--   /kk cash 100000        add Cash
local Players = game:GetService("Players")
local Conns = require(script.Parent.Conns)
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE.Econ)
local SecretShot = require(KKE.SecretShot)
local KickSim = require(KKE.KickSim)
local Profile = require(script.Parent.Profile)
local Team = require(script.Parent.Team)
local Rebirth = require(script.Parent.Rebirth)
local DevCommands = {}

-- Commands that write the SAVED economy (Cash, Gems, levels, tiers, belt, cards). On a live server the owner's real
-- profile would keep these values (and they would count on any leaderboard), so they work in Studio only unless this is true.
local LIVE_ECONOMY_CMDS = false
local ECONOMY_CMDS = { cash = true, gems = true, lv = true, ball = true, aura = true, own = true, best = true, tier = true, belt = true, give = true, chi = true }

local function allowed(player: Player): boolean
	if RunService:IsStudio() then
		return true
	end
	return game.CreatorType == Enum.CreatorType.User and player.UserId == game.CreatorId
end

function DevCommands.init(remotes: Instance, states: { [Player]: any })
	local note = Instance.new("RemoteEvent")
	note.Name = "DevNote"
	note.Parent = remotes
	local last: { [Player]: number } = {}

	local function run(player: Player, text: string)
		if not allowed(player) then
			return
		end
		local now = os.clock()
		if now - (last[player] or 0) < 0.3 then -- rate limit
			return
		end
		last[player] = now
		local words = string.split(string.lower(text), " ")
		if words[1] ~= "/kk" then
			return
		end
		local s = states[player]
		local p = Profile.get(player)
		if not s or not p then
			return
		end
		local k = p.kick
		local cmd, a, b = words[2], words[3], words[4]
		if ECONOMY_CMDS[cmd or ""] and not LIVE_ECONOMY_CMDS and not RunService:IsStudio() then
			note:FireClient(player, ("[DEV] /kk %s changes saved data: Studio only (LIVE_ECONOMY_CMDS in DevCommands)"):format(cmd))
			return
		end
		local function int(v: any, lo: number, hi: number): number
			return math.clamp(math.floor(tonumber(v) or lo), lo, hi)
		end
		local msg = "commands: /kk cash n (adds) · gems n (sets) · lv power|roll|luck|train n · ball|aura 0-6 · tier 1-13 · best 0-20 · chi · timing miss|ok|good|perfect|off · belt 0-7 · give 1-6 [gold|rainbow] · reset · secret 1-4|off|test · selftest · flight cur|mid|high · vfx normal|perfect|weak · hold <seconds> · impact 1-5|test · reveal 1-6 · gate <height> · phone on|off|<width>x<height> · slow <0.1..1> · strobe on|off · probe on|off · data save|away <seconds>|wipe|test · tut reset|done|step <1-8> · audit · sfx status|test|on|off|<name>"
		if cmd == "cash" then
			local n = math.clamp(tonumber(a) or 0, 0, 1e30)
			Profile.addCash(player, math.floor(n))
			msg = ("added %s Cash"):format(KickSim.fmt(n))
		elseif cmd == "gems" then
			local n = int(a, 0, 1e9) -- batch P1: SETS the amount (it used to add, which could not take Gems back after a test)
			local prof = Profile.get(player)
			if prof then
				prof.gems = n
				player:SetAttribute("Gems", n)
			end
			msg = ("Gems set to %d"):format(n)
		elseif cmd == "lv" then
			local key = ({ power = "Power", roll = "Roll", luck = "Luck", train = "Train" })[a or ""]
			if key then
				local n = int(b, 0, math.min(Econ.Upgrades[key].max, 400))
				k.L[Profile.LKey[key]] = n
				msg = ("%s = level %d"):format(Econ.Upgrades[key].label, n)
			end
		elseif cmd == "ball" or cmd == "aura" then
			local n = int(a, 0, 6)
			local own = "own" .. string.upper(string.sub(cmd, 1, 1)) .. string.sub(cmd, 2)
			k[cmd] = n
			p[own] = math.max(p[own], n)
			msg = ("%s tier %d"):format(cmd, n)
		elseif cmd == "own" and (a == "ball" or a == "aura") then -- batch G3: /kk own ball|aura n sets the highest tier OWNED (to test buying again)
			local n = int(b, 0, 6)
			local own = "own" .. string.upper(string.sub(a, 1, 1)) .. string.sub(a, 2)
			p[own] = n
			k[a] = math.min(k[a], n)
			msg = ("%s owned up to tier %d"):format(a, n)
		elseif cmd == "best" then
			local n = int(a, 0, Econ.WallCount)
			k.best = n
			msg = ("farthest mark passed = %d"):format(n)
		elseif cmd == "timing" then -- force the timing tier for the typer's own following kicks (to self-test parts that need a Perfect kick); off = stop forcing
			local ri = ({ miss = 1, ok = 2, good = 3, perfect = 4 })[a or ""]
			s.forceRi = ri
			msg = if ri then ("following kicks always get %s timing (type /kk timing off to stop)"):format(Econ.RhythmName[ri]) else "timing no longer forced"
		elseif cmd == "chi" then
			k.chi = Econ.ChiFull
			msg = "Chi full: the next kick is a Special Move"
		elseif cmd == "tier" then -- training wall tier (the wall and ball of the player's own pitch change at once)
			local n = int(a, 1, Econ.Train.TierMax)
			p.gymTier = n
			msg = ("training wall tier %d"):format(n)
		elseif cmd == "belt" then
			if p.busy then
				msg = "wait for the kick to finish"
			else
				local n = int(a, 0, #Econ.Belts - 1)
				Rebirth.apply(player, n)
				msg = ("%s Belt, world %d (the part lost on Belt Up has been reset)"):format(Econ.Belts[n + 1], n + 1)
			end
		elseif cmd == "give" then
			local r = int(a, 1, #Econ.Rarities)
			local variant = if b == "gold" then 1 elseif b == "rainbow" then 2 else 0
			local got = Team.grant(player, r, variant, 0, 1)
			msg = if got then ("gave %s (%s)"):format(got.name, Econ.Rarities[r].name) else "no pitch yet"
		elseif cmd == "reset" then
			if not RunService:IsStudio() then -- like data wipe: Studio only, so the place owner's real profile is not wiped by mistake
				msg = "this command only works in Studio"
			elseif p.busy then
				msg = "wait for the kick to finish"
			else
				Profile.create(player)
				local cash = Profile.cashValue(player)
				if cash then
					cash.Value = 0
				end
				msg = "the whole profile has been reset"
			end
		elseif cmd == "secret" then -- batch AF3s: 1-4 = the next kick is that secret shot (also while Features.SecretShots is off) | off | test (Studio)
			if a == "test" then
				if RunService:IsStudio() then
					local ok, detail = SecretShot.selfTest()
					msg = (if ok then "SECRET TEST PASS: " else "SECRET TEST FAIL: ") .. detail
					print("[KKE] " .. msg)
				else
					msg = "secret test runs in Studio only"
				end
			else
				local n = SecretShot.clean(tonumber(a))
				s.forceSecret = if n > 0 then n else nil
				msg = if n > 0 then ("the next kick is %s (%s)"):format(SecretShot.Tiers[n].name, SecretShot.oddsText(n)) else "no secret shot forced"
			end
		elseif cmd == "dist" then -- batch EL1b: real distance (studs) of the typer's NEXT kick, once; rewards as a normal kick of that distance
			local n = tonumber(a)
			if n and n == n and n > 0 then
				s.forceDist = math.min(n, 1e300)
				msg = ("the next kick goes %s studs (with the flag EndlessLane off The Wall still stops it)"):format(tostring(s.forceDist))
			else
				s.forceDist = nil
				msg = "no distance forced. Use: /kk dist <studs>"
			end
		elseif cmd == "flight" then -- batch AF6: launch angle style of the typer's own following kicks (kept on the server, not saved)
			local FlightModel = require(KKE.FlightModel)
			if a == nil or a == "" then
				msg = "Flight style: " .. FlightModel.style(s.flightStyle)
			elseif FlightModel.Styles[a] then
				s.flightStyle = a
				msg = "Flight style: " .. a
			else
				msg = ("Flight style stays %s. Valid styles: %s"):format(FlightModel.style(s.flightStyle), table.concat(FlightModel.StyleNames, ", "))
			end
			print("[KKE] " .. msg)
		elseif cmd == "selftest" then
			local list, all = KickSim.selftest()
			local parts = {}
			for _, r in ipairs(list) do
				table.insert(parts, r.name .. (if r.pass then " PASS" else " FAIL (" .. r.detail .. ")"))
			end
			local flightOk, flightText = require(KKE.FlightModel).selftest() -- batch AF4
			table.insert(parts, "flight model" .. (if flightOk then " PASS" else " FAIL (" .. flightText .. ")"))
			all = all and flightOk
			-- batch AF6: 1,000 random kicks of every style (yields while it runs)
			local fuzzPass, fuzzN, fuzzBad = require(KKE.FlightModel).fuzz(1000, 20261202, task.wait)
			table.insert(parts, ("flight fuzz %d/%d"):format(fuzzPass, fuzzN) .. (if fuzzPass == fuzzN then " PASS" else " FAIL (" .. fuzzBad .. ")"))
			all = all and fuzzPass == fuzzN
			if flightOk then
				for line in string.gmatch(flightText, "[^\n]+") do
					if string.find(line, "^styles") or string.find(line, "^cur =") then
						table.insert(parts, line)
					end
				end
			end
			local rulerOk, rulerN, rulerBad = require(KKE.LaneRuler).selftest() -- batch EL1b
			table.insert(parts, "lane ruler " .. rulerN .. (if rulerOk then " PASS" else " FAIL (" .. rulerBad .. ")"))
			all = all and rulerOk
			msg = (if all then "SELFTEST PASS: " else "SELFTEST FAIL: ") .. table.concat(parts, " · ")
			print("[KKE] " .. msg)
		elseif cmd == "ad1test" then -- [Studio only] server checks of the batch AD1 requests: kick spots, hold-to-buy distance, BAG equip / unequip / swap, Belt Up switch
			if not RunService:IsStudio() then
				msg = "this command only works in Studio"
			else
				local KickSpots = require(script.Parent.KickSpots)
				local Training = require(script.Parent.Training)
				local Balance = require(KKE.Balance)
				local TrainingTiers = require(KKE.TrainingTiers)
				local Plots = require(script.Parent.Plots)
				local results = {}
				local pass = 0
				local function case(name: string, ok: boolean)
					table.insert(results, name .. (if ok then " PASS" else " FAIL"))
					if ok then
						pass += 1
					end
				end
				local char = player.Character
				local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart
				local hum = char and char:FindFirstChildOfClass("Humanoid") :: Humanoid
				local home = root.CFrame
				KickSpots.release(player, false)
				task.wait(0.3)
				root.CFrame = CFrame.new(-30, home.Position.Y, -30)
				case("spot: text index refused", not KickSpots.act(player, "enter", "2"))
				task.wait(0.3)
				case("spot: index 9 refused", not KickSpots.act(player, "enter", 9))
				task.wait(0.3)
				case("spot: too far refused", not KickSpots.act(player, "enter", 3))
				task.wait(0.3)
				local at = Balance.kickSpot(3) :: Vector3
				root.CFrame = CFrame.new(at.X, home.Position.Y, at.Z)
				task.wait(0.3)
				case("spot: enter in the ring", (KickSpots.of(player) == 3 or KickSpots.act(player, "enter", 3) == true) and KickSpots.of(player) == 3 and hum.WalkSpeed == 0 and player:GetAttribute("KickScene") == true and root.CollisionGroup == "KickScene")
				task.wait(0.3)
				case("spot: second enter refused", not KickSpots.act(player, "enter", 4))
				task.wait(0.3)
				case("spot: leave frees it", KickSpots.act(player, "leave") == true and KickSpots.of(player) == nil and hum.WalkSpeed > 0 and player:GetAttribute("KickScene") == false and root.CollisionGroup == "KKEChar" and (root.Position - at).Magnitude > Balance.KickZone.SpotRadius)
				-- hold-to-buy: far from the disc refused, next to it accepted (Cash added for the test)
				local plot = Plots.of(player)
				local pad = plot and TrainingTiers.padPosition(plot.index)
				if pad then
					local tier0 = p.gymTier or 1
					Profile.addCash(player, 1e9)
					task.wait(0.3)
					root.CFrame = CFrame.new(pad.X + 12, home.Position.Y, pad.Z)
					task.wait(0.3)
					case("pad: 12 studs away refused", not Training.act(player, "upgrade"))
					root.CFrame = CFrame.new(pad.X + 3, home.Position.Y, pad.Z)
					task.wait(0.3)
					case("pad: 3 studs away buys", Training.act(player, "upgrade") == true and p.gymTier == tier0 + 1)
					-- batch AD2: a second request right away is refused (no double buy); without Cash the request is refused and nothing is taken
					case("pad: second request within 0.25 s refused", not Training.act(player, "upgrade") and p.gymTier == tier0 + 1)
					task.wait(0.3)
					local value = Profile.cashValue(player)
					local had = if value then value.Value else 0
					Profile.spend(player, had)
					local tier1 = p.gymTier
					local okBuy, why = Training.act(player, "upgrade")
					case("pad: no Cash refused, nothing taken", okBuy == false and typeof(why) == "string" and why:find("Not enough") ~= nil and p.gymTier == tier1 and (value == nil or value.Value == 0))
					Profile.addCash(player, had)
				end
				-- BAG: equip, unequip, swap
				local team = p.team
				local got1 = Team.grant(player, 1, 0, 0, 1)
				local id1 = team.nextId - 1
				task.wait(0.35)
				local slotA: number? = nil
				for s, cid in pairs(team.slots) do
					if cid == id1 then
						slotA = s
					end
				end
				if got1 and slotA then
					case("bag: unequip", Team.handle(player, "remove", slotA) == true and team.slots[slotA] == nil)
					task.wait(0.35)
					case("bag: equip", Team.handle(player, "place", id1, slotA) == true and team.slots[slotA] == id1)
					task.wait(0.35)
					Team.grant(player, 1, 0, 0, 1)
					local id2 = team.nextId - 1
					for s, cid in pairs(team.slots) do
						if cid == id2 then
							team.slots[s] = nil -- make sure the second one is spare
						end
					end
					case("bag: swap", Team.handle(player, "swap", id2, slotA) == true and team.slots[slotA] == id2)
					task.wait(0.35)
					case("bag: swap of an equipped player refused", not Team.handle(player, "swap", id2, slotA))
					task.wait(0.35)
					case("bag: swap with text refused", not Team.handle(player, "swap", "x", slotA))
				else
					case("bag: test player on the pitch", false)
				end
				task.wait(0.35)
				local ok, why = Rebirth.tryAscend(player)
				case("belt up: refused while switched off", ok == false and typeof(why) == "string" and why:find("switched off") ~= nil)
				root.CFrame = home
				Profile.push(player)
				Team.refresh(player)
				msg = ("AD1 TEST %d/%d: %s"):format(pass, #results, table.concat(results, " · "))
				print("[KKE] " .. msg)
			end
		elseif cmd == "tut" then -- tutorial: reset (back to step 1) | done | step <1-8> (visual preview only, the profile is not changed)
			local Tutorial = require(script.Parent.Tutorial)
			if a == "reset" then
				Tutorial.reset(player)
				msg = "tutorial back to step 1"
			elseif a == "done" then
				Tutorial.done(player)
				msg = "tutorial: marked as finished"
			elseif a == "step" then
				note:FireClient(player, { cmd = "tut", step = int(b, 1, 8) })
				return
			else
				msg = "commands: /kk tut reset · done · step <1-8>"
			end
		elseif cmd == "data" then -- data saving: save | away <seconds> | wipe (Studio only) | test (Studio only)
			local PlayerData = require(script.Parent.PlayerData)
			if a == "save" then
				msg = "save profile: " .. PlayerData.devSave(player) .. (if PlayerData.usingMock() then " (in-memory fake store)" else "")
			elseif a == "away" then
				local sec = math.clamp(math.floor(tonumber(b) or 0), 0, 1e9)
				local gain = PlayerData.devAway(player, sec)
				msg = if gain > 0 then ("simulated %d seconds away: +%s Cash"):format(sec, KickSim.fmt(gain)) else ("simulated %d seconds away: nothing added (under 5 minutes or the team has no income)"):format(sec)
			elseif a == "wipe" then
				msg = if RunService:IsStudio() then "wipe test profile: " .. PlayerData.devWipe(player) else "this command only works in Studio"
			elseif a == "test" then
				if RunService:IsStudio() then
					local list = require(script.Parent.DataTest).run()
					local pass = 0
					for _, r in ipairs(list) do
						pass += if r.pass then 1 else 0
						print(("[KKE] DATA TEST %s: %s (%s)"):format(if r.pass then "PASS" else "FAIL", r.name, r.detail))
					end
					msg = ("DATA TEST %d/%d cases passed (details in Output)"):format(pass, #list)
					print("[KKE] " .. msg)
				else
					msg = "this command only works in Studio"
				end
			else
				msg = "commands: /kk data save · away <seconds> · wipe · test"
			end
		end
		Profile.push(player)
		Team.refresh(player)		-- effect preview commands: only sent to the client to play visuals, money and data are untouched
		if cmd == "vfx" then
			local level = if a == "perfect" or a == "weak" then a else "normal"
			note:FireClient(player, { cmd = "vfx", level = level })
			return
		elseif cmd == "sfx" then -- sound (only on the typer's device): status | test | on | off | <name> [semitones]
			note:FireClient(player, { cmd = "sfx", a = a or "", b = b })
			return
		elseif cmd == "audit" then -- Studio only: the client scans the visible UI (UILayout.audit)
			if RunService:IsStudio() then
				note:FireClient(player, { cmd = "audit", tag = a or "" })
			end
			return
		elseif cmd == "phone" then -- preview the phone layout in a fake frame at the top left: on | off | <width>x<height>
			local w, h = 812, 375
			local cw, chh = string.match(a or "", "^(%d+)x(%d+)$")
			if cw then
				w, h = math.clamp(tonumber(cw) :: number, 480, 1400), math.clamp(tonumber(chh) :: number, 280, 499)
			end
			note:FireClient(player, { cmd = "phone", on = a ~= "off" and a ~= nil, w = w, h = h })
			return
		elseif cmd == "hold" then -- visual check only: hold a near freeze-frame for n seconds when the foot touches the ball (0 = off)
			note:FireClient(player, { cmd = "hold", sec = math.clamp(tonumber(a) or 0, 0, 8) })
			return
		elseif cmd == "gate" then -- visual check only: a picture ball through the nearest zone gate at this height (client/GateSmash)
			note:FireClient(player, { cmd = "gate", height = math.clamp(math.floor(tonumber(a) or 25), 1, 200) })
			return
		elseif cmd == "reveal" then -- visual check only (batch G2): the brick reveal of rarity 1-6 on the typer's device
			note:FireClient(player, { cmd = "reveal", rarity = math.clamp(math.floor(tonumber(a) or 1), 1, 6) })
			return
		elseif cmd == "impact" then -- visual check only: ground impact level 1-5 on the next kick's first landing
			note:FireClient(player, { cmd = "impact", level = if a == "test" then 0 else math.clamp(math.floor(tonumber(a) or 1), 1, 5) }) -- test = 20 in a row
			return
		elseif cmd == "strobe" then -- visual check only (batch AF4): a ghost ball every 0.1 s along the flight, cleared by the next kick
			note:FireClient(player, { cmd = "strobe", on = a == "on" })
			return
		elseif cmd == "probe" then -- measurement only (batch AF5): records every rendered frame of the next kicks on the owner's device
			note:FireClient(player, { cmd = "probe", on = a == "on" })
			return
		elseif cmd == "slow" then
			note:FireClient(player, { cmd = "slow", rate = math.clamp(tonumber(a) or 1, 0.1, 1) })
			return
		end
		note:FireClient(player, "[DEV] " .. msg)
	end

	-- TextChatService (new chat): the /kk command is not shown to other players
	local ok, err = pcall(function()
		local command = Instance.new("TextChatCommand")
		command.Name = "KKDev"
		command.PrimaryAlias = "/kk"
		command.Triggered:Connect(function(source: TextSource, text: string)
			local player = Players:GetPlayerByUserId(source.UserId)
			if player then
				run(player, text)
			end
		end)
		command.Parent = TextChatService
	end)
	if not ok then
		warn("[KKE] could not create the /kk command:", err)
	end
	-- legacy chat
	local function hook(player: Player)
		Conns.on(player, player.Chatted, function(text)
			if TextChatService.ChatVersion == Enum.ChatVersion.LegacyChatService then
				run(player, text)
			end
		end)
	end
	Players.PlayerAdded:Connect(hook)
	for _, p in ipairs(Players:GetPlayers()) do
		hook(p)
	end
	Players.PlayerRemoving:Connect(function(p)
		last[p] = nil
	end)
end

return DevCommands
