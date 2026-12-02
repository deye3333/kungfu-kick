-- PROFILE READ/WRITE + SESSION LOCK. Knows nothing about profile contents (that is ProfileSchema's job), uses no external library.
-- Every outside dependency comes in as a parameter so the test script can build several "fake servers" on one fake store and fast-forward time:
--   DataService.new({ store = store with :UpdateAsync(key, fn), job = session id, now = () -> seconds, wait = (seconds) -> (),
--                     budget = (() -> boolean)?, spawn = ((fn) -> ())?, badStore = store for corrupt values? })
-- Rules:
--   * All reads and writes go through UpdateAsync, wrapped in pcall, retried 3 times on error (waiting 1, 2, 4 seconds), checking the request budget before each call.
--   * The function passed to UpdateAsync does NOT yield; on seeing another server's lock it returns nil to cancel the write.
--   * Session lock: field lock = { job, t }. Another server's lock that is still fresh (under LOCK_FRESH seconds) is not taken.
--   * open: when locked, retries OPEN_TRIES times, OPEN_WAIT seconds apart. Returns "ok" (with data), "locked", "error", "gone".
--     NEVER returns a blank profile on a read error or a lock. If this same server is still save-releasing that profile
--     (just left and rejoined) it waits for that save to finish before loading, so the newest copy is loaded.
--   * A stored value that is NOT A TABLE (corrupt): copy the raw value to badStore (key "<key>_<time>"), only then treat it as a new profile;
--     if the copy fails or there is no badStore, return "error" and do not overwrite.
--   * save: only writes for a key that finished open ("never save before loading is done"); on seeing another server's lock it does not write and returns "lost".
--     An autosave that is retrying while the profile has already been save-released is dropped (never overwrite a newer copy).
--   * closeAll (BindToClose): saves all open profiles in parallel AND waits for save-releases still in flight.
local DataService = {}
DataService.__index = DataService

DataService.LOCK_FRESH = 180
DataService.OPEN_TRIES = 5
DataService.OPEN_WAIT = 6
DataService.RETRY_WAITS = { 1, 2, 4 }
DataService.RELEASE_WAIT = 35 -- max seconds to wait for our own save-release before loading again

function DataService.new(opts: { [string]: any })
	local self = setmetatable({}, DataService)
	self.store = opts.store
	self.badStore = opts.badStore
	self.job = opts.job
	self.now = opts.now
	self.wait = opts.wait
	self.budget = opts.budget
	self.spawn = opts.spawn or task.spawn
	self.opened = {} :: { [string]: boolean } -- profile keys that finished loading and hold the session lock
	self.releasing = {} :: { [string]: number } -- profile keys with an unfinished save-release (count)
	self.inFlight = 0 -- total save-releases in flight
	return self
end

-- one UpdateAsync with retries. Returns (true, written value or nil if cancelled) or (false, error).
function DataService:_update(key: string, transform: (any) -> any, store: any?): (boolean, any)
	local lastErr: any = nil
	local target = store or self.store
	for attempt = 1, #DataService.RETRY_WAITS + 1 do
		if self.budget then -- request budget exhausted: wait up to 5 seconds before calling
			local waited = 0
			while not self.budget() and waited < 5 do
				self.wait(1)
				waited += 1
			end
		end
		local ok, res = pcall(function()
			return target:UpdateAsync(key, transform)
		end)
		if ok then
			return true, res
		end
		lastErr = res
		local pause = DataService.RETRY_WAITS[attempt]
		if pause then
			self.wait(pause)
		end
	end
	return false, lastErr
end

local function foreignLock(old: any, job: string): any
	local lock = if type(old) == "table" then old.lock else nil
	if type(lock) == "table" and lock.job ~= job then
		return lock
	end
	return nil
end

-- release the lock if it is ours (contents untouched)
function DataService:_release(key: string)
	self:_update(key, function(old)
		if type(old) ~= "table" or type(old.lock) ~= "table" or old.lock.job ~= self.job then
			return nil
		end
		old.lock = nil
		return old
	end)
end

-- LOAD + TAKE THE LOCK. isGone(): has the player left during the load (if so drop the result, release the lock if taken).
-- Returns: "ok", raw data, isNew  |  "locked"  |  "error"  |  "gone"
function DataService:open(key: string, isGone: (() -> boolean)?): (string, any, boolean?)
	local waited = 0
	while self.releasing[key] and waited < DataService.RELEASE_WAIT do -- just left and rejoined the same server: wait for the save-on-leave to finish
		self.wait(0.2)
		waited += 0.2
	end
	local overwriteBad = false -- only set after the corrupt value has been copied to badStore
	local try = 1
	while try <= DataService.OPEN_TRIES do
		local state = "locked"
		local bad: any = nil
		local ok, res = self:_update(key, function(old)
			local now = self.now()
			if old ~= nil and type(old) ~= "table" then
				if not overwriteBad then
					state, bad = "bad", old
					return nil -- corrupt copy not saved yet: do not overwrite
				end
				old = nil
			end
			local lock = foreignLock(old, self.job)
			if lock and type(lock.t) == "number" and now - lock.t < DataService.LOCK_FRESH then
				state = "locked"
				return nil -- another server's lock is still fresh: cancel the write
			end
			local data = if type(old) == "table" then old else {}
			state = if type(old) == "table" then "ok" else "new"
			data.lock = { job = self.job, t = now }
			return data
		end)
		if not ok then
			return "error", nil
		end
		if state == "bad" then
			if not self.badStore then
				return "error", nil
			end
			local copied = self:_update(("%s_%d"):format(key, self.now()), function()
				return { raw = bad, t = self.now(), from = key }
			end, self.badStore)
			if not copied then
				return "error", nil -- copy failed: kick, do not overwrite
			end
			overwriteBad = true -- corrupt copy kept: the next pass issues a new profile (does not count toward the lock tries)
		elseif state ~= "locked" then
			if isGone and isGone() then
				self:_release(key)
				return "gone", nil
			end
			self.opened[key] = true
			return "ok", res, state == "new"
		else
			if isGone and isGone() then
				return "gone", nil
			end
			if try < DataService.OPEN_TRIES then
				self.wait(DataService.OPEN_WAIT)
				if isGone and isGone() then
					return "gone", nil
				end
			end
			try += 1
		end
	end
	return "locked", nil
end

-- SAVE. release = true: release the lock (leaving the game, server closing); false: refresh lock.t (autosave).
-- Returns "ok" | "lost" (the lock belongs to another server: not written) | "error" | "closed" (not loaded yet or already released: not written)
function DataService:save(key: string, data: { [string]: any }, release: boolean): string
	if not self.opened[key] then
		return "closed"
	end
	if release then
		self.opened[key] = nil -- from here on no more saves for this key
		self.releasing[key] = (self.releasing[key] or 0) + 1
		self.inFlight += 1
	end
	local lost, skipped = false, false
	local ok = self:_update(key, function(old)
		lost, skipped = false, false
		if foreignLock(old, self.job) then
			lost = true
			return nil
		end
		if not release and not self.opened[key] then
			skipped = true
			return nil -- an autosave is retrying but the profile was already save-released (player left): drop it, never overwrite a newer copy
		end
		data.lock = if release then nil else { job = self.job, t = self.now() }
		return data
	end)
	if release then
		local n = (self.releasing[key] or 1) - 1
		self.releasing[key] = if n > 0 then n else nil
		self.inFlight -= 1
	end
	if lost then
		self.opened[key] = nil
		return "lost"
	end
	if skipped then
		return "closed"
	end
	return if ok then "ok" else "error"
end

function DataService:isOpen(key: string): boolean
	return self.opened[key] == true
end

-- SERVER CLOSING: save all open profiles in parallel and release their locks, and also wait for save-releases in flight (players who just left),
-- at most maxWait seconds in total. getData(key) returns the saved table (or nil to skip). Returns the number of profiles saved and the number still unfinished.
function DataService:closeAll(getData: (string) -> any, maxWait: number): (number, number)
	local pending, done = 0, 0
	local keys = {}
	for key in pairs(self.opened) do
		table.insert(keys, key)
	end
	for _, key in ipairs(keys) do
		pending += 1
		self.spawn(function()
			local data = getData(key)
			if data and self:save(key, data, true) == "ok" then
				done += 1
			end
			pending -= 1
		end)
	end
	local waited = 0
	while (pending > 0 or self.inFlight > 0) and waited < maxWait do
		self.wait(0.1)
		waited += 0.1
	end
	return done, pending + self.inFlight
end

return DataService
