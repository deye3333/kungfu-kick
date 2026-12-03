--!strict
-- PLAYER SETTINGS (batch Q): stored in the profile's `settings` field, pushed to the client as Attribute "Set_<name>".
-- Remote SettingsAction(name, value): the server only accepts names in Settings.Names with a true / false value.
-- A missing Attribute (nil) means the player has not chosen yet: the client uses the default (Reduce motion follows the device setting).
local Profile = require(script.Parent.Profile)

local Settings = {}

Settings.Names = { reduced = true, legend = true } -- reduced: Reduce motion; legend: Always show timing guide
Settings.Volumes = { sfxVol = true, ambVol = true } -- effects / ambient volume: number 0..1, rounded to 0.05

-- clamp a volume value sent by the client: only finite numbers are accepted; returns nil on wrong type, NaN or infinity
function Settings.cleanVolume(value: any): number?
	if typeof(value) ~= "number" or value ~= value or value == math.huge or value == -math.huge then
		return nil
	end
	return math.floor(math.clamp(value, 0, 1) * 20 + 0.5) / 20
end
Settings.Scales = { uiScale = true } -- batch AE2: the player's UI Scale, number 0.6..1.2 (batch U1: was 1.4), rounded to 0.05

-- clamp a UI Scale sent by the client: only finite numbers; returns nil on wrong type, NaN or infinity
function Settings.cleanScale(value: any): number?
	if typeof(value) ~= "number" or value ~= value or value == math.huge or value == -math.huge then
		return nil
	end
	return math.floor(math.clamp(value, 0.6, 1.2) * 20 + 0.5) / 20
end
local last: { [Player]: number } = {}
local lastScale: { [Player]: number } = {}

function Settings.push(player: Player)
	local p = Profile.get(player)
	if not p then
		return
	end
	for name in pairs(Settings.Names) do
		local v = p.settings[name]
		player:SetAttribute("Set_" .. name, if type(v) == "boolean" then v else nil)
	end
	for name in pairs(Settings.Volumes) do
		local v = p.settings[name]
		player:SetAttribute("Set_" .. name, if type(v) == "number" then v else nil)
	end
	for name in pairs(Settings.Scales) do
		local v = p.settings[name]
		player:SetAttribute("Set_" .. name, if type(v) == "number" then v else nil)
	end
end

local function set(player: Player, name: any, value: any): boolean
	local p = Profile.get(player)
	if not p then
		return false -- profile not loaded yet: refuse quietly
	end
	if typeof(name) ~= "string" then
		return false
	end
	if Settings.Scales[name] then
		value = Settings.cleanScale(value)
		if value == nil then
			return false
		end
		local t = os.clock()
		if t - (lastScale[player] or 0) < 1 then
			return false -- at most one UI Scale write a second; extras are dropped
		end
		lastScale[player] = t
		p.settings[name] = value
		player:SetAttribute("Set_" .. name, value)
		return true
	elseif Settings.Volumes[name] then
		value = Settings.cleanVolume(value)
		if value == nil then
			return false
		end
	elseif not Settings.Names[name] or typeof(value) ~= "boolean" then
		return false
	end
	local now = os.clock()
	if now - (last[player] or 0) < 0.2 then
		return false
	end
	last[player] = now
	p.settings[name] = value
	player:SetAttribute("Set_" .. name, value)
	return true
end

function Settings.remove(player: Player)
	last[player] = nil
	lastScale[player] = nil
end

function Settings.init(remotes: Instance)
	local action = Instance.new("RemoteFunction")
	action.Name = "SettingsAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player, name: any, value: any)
		return set(player, name, value)
	end
end

return Settings
