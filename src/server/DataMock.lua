-- IN-MEMORY FAKE STORE with the same interface as a DataStore (only :UpdateAsync is needed). Used for:
--   * Studio without API Services enabled: the game is still playable, data is lost when Play stops;
--   * the /kk data test self-check: several "fake servers" share one store, errors are simulated with failNext.
-- Values are deep-copied on read and on write (as if going over the network), and it never yields.
local DataMock = {}
DataMock.__index = DataMock

local function copy(v: any): any
	if type(v) ~= "table" then
		return v
	end
	local out = {}
	for k, x in pairs(v) do
		out[k] = copy(x)
	end
	return out
end

function DataMock.new()
	-- holdKey: the next UpdateAsync on this key will PAUSE midway (coroutine.yield) until the test script calls :resume(),
	-- to simulate a write that is still in flight
	return setmetatable({ data = {}, failNext = 0, calls = 0, writes = 0, holdKey = nil, held = {} }, DataMock)
end

function DataMock:UpdateAsync(key: string, transform: (any) -> any): any
	self.calls += 1
	if self.failNext > 0 then
		self.failNext -= 1
		error("DataMock: simulated error")
	end
	if self.holdKey == key and coroutine.isyieldable() then
		self.holdKey = nil
		table.insert(self.held, coroutine.running())
		coroutine.yield()
	end
	local new = transform(copy(self.data[key]))
	if new == nil then
		return nil
	end
	self.data[key] = copy(new)
	self.writes += 1
	return copy(new)
end

function DataMock:resume()
	local list = self.held
	self.held = {}
	for _, co in ipairs(list) do
		coroutine.resume(co)
	end
end

-- direct read (only for the test script and dev commands)
function DataMock:peek(key: string): any
	return copy(self.data[key])
end
function DataMock:put(key: string, value: any)
	self.data[key] = copy(value)
end

return DataMock
