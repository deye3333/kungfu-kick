--!strict
-- Distance shown to the player (metres). It is now the REAL distance on the lane: 1 stud = 1 m,
-- wall N sits exactly at KickSim.wallZ(N) = 1000 * 3^(N-1) studs (1,000, 3,000, 9,000, ...).
-- The client (HUD, wall labels) and the server (records, later leaderboards) share this module.
local KickSim = require(script.Parent.KickSim)

local VirtualDistance = {}

function VirtualDistance.wallMeters(n: number): number
	return KickSim.wallZ(n)
end

-- z: real position of the ball along the lane (studs, kick spot at z = 0)
function VirtualDistance.toMeters(z: number): number
	return math.max(z, 0) -- real distance: 1 stud = 1 m
end

local UNITS = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" }

-- shortens big numbers: 950 m; 1.2K m; 3.4M m; 5.6B m; ...
function VirtualDistance.fmt(m: number): string
	if m ~= m or m < 0 then
		m = 0
	end
	if m >= 1e36 then -- batch EL1b: beyond the suffixes: 1.59e196 m
		m = math.min(m, 1e308)
		local e = math.floor(math.log10(m))
		return ("%.2fe%d m"):format(m / 10 ^ e, e)
	end
	if m < 1000 then
		return ("%d m"):format(math.floor(m + 0.5))
	end
	local i = 1
	while m >= 1000 and i < #UNITS do
		m /= 1000
		i += 1
	end
	local text = if m >= 100 then ("%d"):format(math.floor(m)) else ("%.1f"):format(m)
	return text .. UNITS[i] .. " m"
end

return VirtualDistance
