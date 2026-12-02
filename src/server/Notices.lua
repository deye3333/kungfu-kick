--!strict
-- NOTICES TO THE OTHER PLAYERS (batch PK1). While a player kicks, the others do not see them (client/PrivateScene), so the big moments are
-- told in words: a small card at the top of the screen and a line in the chat. The text is built HERE, on the server, from the server's own
-- kick result; the remote only goes server -> client (nothing listens to a client firing it). At most one notice per player in 20 seconds.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE:WaitForChild("Econ"))
local LaneRuler = require(KKE:WaitForChild("LaneRuler"))
local SecretShot = require(KKE:WaitForChild("SecretShot"))

local Notices = {}

Notices.Gap = 20 -- seconds between two notices about the same player
local last: { [Player]: number } = {}
local event: RemoteEvent? = nil
Notices.sent = 0 -- [DEV] notices handed to the remote so far

local function short(d: number): string
	if d ~= d or d < 0 then
		return "0"
	end
	if d < 1000 then
		return tostring(math.floor(d))
	end
	local units = { "K", "M", "B", "T" }
	local u = 0
	while d >= 1000 and u < #units do
		d /= 1000
		u += 1
	end
	if d >= 1000 then
		return ("%.2e"):format(d * 1000 ^ #units)
	end
	return ("%.1f%s"):format(d, units[u])
end

local function nameOf(player: Player): string
	return string.sub(player.DisplayName, 1, 40)
end

-- "<DisplayName> landed a SECRET SHOT: SKY BICYCLE (1 in 100)!"
function Notices.secretText(player: Player, tier: number): string
	return ("%s landed a SECRET SHOT: %s (%s)!"):format(nameOf(player), SecretShot.Tiers[tier].name, SecretShot.oddsText(tier))
end

-- "<DisplayName> reached Mark 20 (20.6K studs)!"
function Notices.markText(player: Player, mark: number, world: number): string
	return ("%s reached Mark %d (%s studs)!"):format(nameOf(player), mark, short(LaneRuler.markDistance(mark) * Econ.tough(world)))
end

-- the mark worth telling among the marks a kick reached for the first time: the highest 10th mark, else mark 5 (nil = none)
function Notices.pickMark(firsts: { number }): number?
	local best: number? = nil
	for _, n in ipairs(firsts) do
		if typeof(n) == "number" and (n % 10 == 0 or n == 5) and (best == nil or n > best) then
			best = n
		end
	end
	return best
end

-- tells every OTHER player after `after` seconds. false = dropped (this player had a notice less than Notices.Gap seconds ago).
function Notices.send(subject: Player, text: string, after: number): boolean
	local now = os.clock()
	if now - (last[subject] or -1000) < Notices.Gap then
		workspace:SetAttribute("KKE_NoticesDropped", (workspace:GetAttribute("KKE_NoticesDropped") or 0) + 1) -- [DEV]
		return false
	end
	last[subject] = now
	task.delay(math.max(after, 0), function()
		local e = event
		if not e or subject.Parent == nil then
			return
		end
		for _, p in ipairs(Players:GetPlayers()) do
			if p ~= subject then
				e:FireClient(p, text)
			end
		end
		Notices.sent += 1
		workspace:SetAttribute("KKE_NoticesSent", Notices.sent) -- [DEV]
		workspace:SetAttribute("KKE_LastNotice", text)
	end)
	return true
end

function Notices.init(remotes: Instance)
	local e = Instance.new("RemoteEvent")
	e.Name = "Notice"
	e.Parent = remotes
	event = e
	Players.PlayerRemoving:Connect(function(player: Player)
		last[player] = nil
	end)
end

return Notices
