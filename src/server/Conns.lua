--!strict
-- PER-PLAYER CONNECTIONS on the server: collected in one table per player, all disconnected at PlayerRemoving (does not rely on the Player being destroyed).
--   Conns.on(player, signal, fn)  instead of  signal:Connect(fn)
local Players = game:GetService("Players")
local Conns = {}
local by: { [Player]: { RBXScriptConnection } } = {}

function Conns.on(player: Player, signal: RBXScriptSignal, fn: (...any) -> ()): RBXScriptConnection
	local list = by[player]
	if not list then
		list = {}
		by[player] = list
	end
	local conn = signal:Connect(fn)
	table.insert(list, conn)
	return conn
end

function Conns.clear(player: Player)
	local list = by[player]
	if list then
		by[player] = nil
		for _, conn in ipairs(list) do
			conn:Disconnect()
		end
	end
end

function Conns.count(player: Player): number
	return if by[player] then #by[player] else 0
end

Players.PlayerRemoving:Connect(Conns.clear)

return Conns