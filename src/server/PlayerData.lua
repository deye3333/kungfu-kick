--!strict
-- WIRES DATA SAVING INTO THE RUNNING GAME: pick the store, load the profile on join, autosave, save on leave, BindToClose, offline income.
-- DataService handles read/write + session lock; ProfileSchema handles the saved form + number clamping; this module only coordinates per Player.
--   * Store: `KK_Profile_v1`, key `u_<UserId>`; Studio uses its own store `KK_Profile_studio`. If Studio has API Services off it runs
--     on the in-memory fake store (DataMock) and prints ONE warning line. Outside Studio it NEVER falls back to the fake store: a read error kicks the player.
--   * While loading: the player has no profile yet (Profile.get = nil) so every remote refuses quietly; Attribute DataState = "loading" so the client
--     shows "Loading profile...". Only after loading is the profile created, offline income added, onLoaded called, and DataState set to "ready".
--   * Never save before loading is done. On a read error or a lock the player is kicked, no blank profile is issued.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local DataStoreService = game:GetService("DataStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local KickSim = require(KKE:WaitForChild("KickSim"))
local Profile = require(script.Parent.Profile)
local Team = require(script.Parent.Team)
local ProfileSchema = require(script.Parent.ProfileSchema)
local DataService = require(script.Parent.DataService)
local DataMock = require(script.Parent.DataMock)

local PlayerData = {}

local MSG_LOCKED = "Your profile is open on another server. Please rejoin in 3 minutes."
local MSG_ERROR = "Could not load your data. Your data is still safe. Please rejoin in a few minutes."
local AUTOSAVE = 60
local CLOSE_WAIT = 25

type Session = { key: string, nextSave: number, saving: boolean }
local sessions: { [Player]: Session } = {} -- only exists after loading is done
local byKey: { [string]: Player } = {}
local svc: any = nil
local usingMock = false
local closing = false
local welcome: RemoteEvent
local onLoaded: (Player) -> ()
local flush: ((Player) -> ())? = nil -- settle pending rewards (a kick in flight) before taking the save snapshot

local function keyOf(player: Player): string
	return "u_" .. player.UserId
end

local function pickStore(): (any, boolean)
	local studio = RunService:IsStudio()
	local name = if studio then "KK_Profile_studio" else "KK_Profile_v1"
	local ok, store = pcall(function()
		return DataStoreService:GetDataStore(name)
	end)
	if ok and store then
		if not studio then
			return store, false
		end
		local probed = pcall(function() -- Studio: try one read (cancelled write) to see whether API Services is enabled
			return store:UpdateAsync("__probe", function()
				return nil
			end)
		end)
		if probed then
			return store, false
		end
	elseif not studio then -- outside Studio never fall back to the fake store: use a store that always errors, the player is kicked with the safe message
		warn("[KKE] Could not open DataStore " .. name .. ": " .. tostring(store))
		return { UpdateAsync = function()
			error("DataStore could not be opened")
		end }, false
	end
	warn("[KKE] DataStore is not available in Studio (API Services is off): running on the in-memory fake store, data is not saved.")
	return DataMock.new(), true
end

local function budget(): boolean
	local ok, n = pcall(function()
		return DataStoreService:GetRequestBudgetForRequestType(Enum.DataStoreRequestType.UpdateAsync)
	end)
	return not ok or n > 0
end

local function service(): any
	while not svc do
		task.wait(0.1)
	end
	return svc
end

-- saved table of a player in game (numbers clamped); nil if loading is not done
local function snapshot(player: Player, final: boolean?): any
	local p = Profile.get(player)
	local cash = Profile.cashValue(player)
	if not p or not cash or not sessions[player] then
		return nil
	end
	if final and flush then
		flush(player)
	end
	return ProfileSchema.toSaved(p, cash.Value, os.time())
end

-- offline income: add Cash (counted in this run's Cash earned) and tell the client to show the "WELCOME BACK" card
local function grantAway(player: Player, awaySec: number): number
	local p = Profile.get(player)
	if not p then
		return 0
	end
	local gain, away = KickSim.offlineCash(Team.perSecond(p), awaySec) -- the very same team income function used during play
	if gain > 0 then
		Profile.addCash(player, gain)
		welcome:FireClient(player, { cash = gain, away = away })
	end
	return gain
end

local function load(player: Player)
	player:SetAttribute("DataState", "loading")
	local key = keyOf(player)

	local status, raw = service():open(key, function()
		return player.Parent == nil
	end)
	if status == "gone" then
		return
	end
	if player.Parent == nil then -- left right as loading finished: release the lock, create no profile
		if status == "ok" then
			service().opened[key] = nil
			service():_release(key)
		end
		return
	end
	if status ~= "ok" then
		player:Kick(if status == "locked" then MSG_LOCKED else MSG_ERROR)
		return
	end
	local okSetup, err = pcall(function()
		local saved, sold = ProfileSchema.sanitize(raw)
		for _, s in ipairs(sold) do -- cards whose id is no longer in the game: auto-sold at the normal price, added to Cash
			print(("[KKE] %s: card id '%s' is no longer in the game, auto-sold +%s Cash"):format(key, s.pid, KickSim.fmt(s.pay)))
		end
		local now = os.time()
		local p = Profile.create(player)
		local cash = Profile.cashValue(player)
		if cash then
			cash.Value = ProfileSchema.apply(p, saved, now)
		end
		sessions[player] = { key = key, nextSave = os.clock() + AUTOSAVE, saving = false }
		byKey[key] = player
		onLoaded(player) -- create kick state, get a pitch, push Attributes
		Profile.push(player)
		player:SetAttribute("DataState", "ready")
		if saved.stats.lastSeen then -- a new profile has no lastSeen yet: nothing to add
			grantAway(player, now - saved.stats.lastSeen)
		end
	end)
	if not okSetup then -- profile setup failed: do not leave the player stuck on "loading", save nothing, release the lock then kick
		warn("[KKE] Profile setup failed:", err)
		sessions[player] = nil
		byKey[key] = nil
		Profile.remove(player)
		service().opened[key] = nil
		service():_release(key)
		player:Kick(MSG_ERROR)
	end
end

local function saveNow(player: Player, release: boolean): string
	local s = sessions[player]
	local data = snapshot(player)
	if not s or not data then
		return "closed"
	end
	if s.saving and not release then
		return "busy"
	end
	s.saving = true
	local status = service():save(s.key, data, release)
	s.saving = false
	if status == "lost" then -- the lock belongs to another server: do not write, kick
		sessions[player] = nil
		byKey[s.key] = nil
		if player.Parent then
			player:Kick(MSG_LOCKED)
		end
	elseif status == "error" then
		warn(("[KKE] Saving profile %s failed, will retry at the next autosave."):format(s.key))
	end
	return status
end

function PlayerData.add(player: Player)
	task.spawn(load, player)
end

-- called in PlayerRemoving BEFORE the profile is removed: take the save snapshot right away (no yield), then write and release the lock on a separate thread
function PlayerData.remove(player: Player)
	local s = sessions[player]
	if not s then
		return -- loading not done: save nothing
	end
	local data = snapshot(player, true)
	sessions[player] = nil
	byKey[s.key] = nil
	if closing or not data then
		return -- BindToClose takes care of it
	end
	task.spawn(function() -- DataService counts save-releases in flight: BindToClose and a reload on the same server will wait for it
		local status = service():save(s.key, data, true)
		if status == "error" then
			warn(("[KKE] Saving profile %s on leave failed."):format(s.key))
		end
	end)
end

function PlayerData.isLoaded(player: Player): boolean
	return sessions[player] ~= nil
end

function PlayerData.usingMock(): boolean
	return usingMock
end

---------------------------------------------------------------- dev commands (DevCommands checks permission before calling)
function PlayerData.devSave(player: Player): string
	return saveNow(player, false)
end
-- simulate being away n seconds: add money as on load and show the card; returns the Cash added
function PlayerData.devAway(player: Player, sec: number): number
	return grantAway(player, sec)
end
-- wipe the test profile (Studio only): reset the live profile to defaults then save over it
function PlayerData.devWipe(player: Player): string
	local p = Profile.get(player)
	local cash = Profile.cashValue(player)
	if not p or not cash or not sessions[player] or not RunService:IsStudio() then
		return "closed"
	end
	cash.Value = ProfileSchema.apply(p, (ProfileSchema.sanitize(nil)), os.time())
	Profile.push(player)
	Team.refresh(player)
	return saveNow(player, false)
end

function PlayerData.init(remotes: Instance, loaded: (Player) -> (), settle: ((Player) -> ())?)
	onLoaded = loaded
	flush = settle
	welcome = Instance.new("RemoteEvent")
	welcome.Name = "Welcome" -- server-to-client only (the WELCOME BACK card); the server listens to nothing on this remote
	welcome.Parent = remotes
	task.spawn(function()
		local store, mock = pickStore()
		usingMock = mock
		local job = game.JobId
		if job == "" then -- Studio: JobId is empty, generate a session id at server start
			job = HttpService:GenerateGUID(false)
		end
		-- store that keeps corrupt (non-table) values before a new profile is issued; if it cannot be opened DataService reports an error and does not overwrite
		local badStore: any = nil
		if mock then
			badStore = DataMock.new()
		else
			local okBad, bs = pcall(function()
				return DataStoreService:GetDataStore("KK_Profile_bad")
			end)
			badStore = if okBad then bs else nil
		end
		svc = DataService.new({ store = store, badStore = badStore, job = job, now = os.time, wait = task.wait, budget = if mock then nil else budget })
	end)
	-- autosave every 60 seconds counted from when each player finished loading (so it is spread across players), also refreshing lock.t
	task.spawn(function()
		while true do
			task.wait(1)
			if closing then
				break
			end
			local now = os.clock()
			for player, s in pairs(sessions) do
				if now >= s.nextSave and not s.saving then
					s.nextSave = now + AUTOSAVE
					task.spawn(saveNow, player, false)
				end
			end
		end
	end)
	game:BindToClose(function()
		closing = true
		if not svc then
			return
		end
		local data: { [string]: any } = {}
		for player, s in pairs(sessions) do -- snapshot first: players are removed one by one while the server closes
			data[s.key] = snapshot(player, true)
		end
		-- closeAll also waits for save-on-leave writes still in progress (the server closes right after the last player leaves), no more than CLOSE_WAIT seconds in total
		svc:closeAll(function(key)
			return data[key]
		end, if usingMock then 0 else CLOSE_WAIT)
	end)
end

return PlayerData
