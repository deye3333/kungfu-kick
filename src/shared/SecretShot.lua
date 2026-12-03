--!strict
-- SECRET SHOT (batch AF3s): the rare kicks. The whole table is here (the client reads it as Tuning.Secret); no number of it is repeated in code.
-- The SERVER picks the tier (server/init ReleaseKick): ONE random number per accepted kick against cumulative thresholds, rarest tier first, so
-- the chance of every tier is exactly the "1 in N" shown to the player. The force multiplier is applied in KickSim.resolveKick where the Chi
-- special multiplies (they stack); distance still goes through the same formula and the clamp to The Wall. The client never sends or picks a tier.
-- Off switch: Features.SecretShots (false = the server never rolls). Not wired yet: Luck gamepass scale, "kick 12" gift (waiting for the owner).
local SecretShot = {}

export type Tier = { name: string, odds: number, force: number, color: Color3, edge: Color3 }

-- odds = one in N kicks; force = multiplier on the kick energy E; color / edge = trail, banner and aura colours
SecretShot.Tiers = {
	{ name = "SKY BICYCLE", odds = 100, force = 2, color = Color3.fromRGB(200, 240, 255), edge = Color3.fromRGB(90, 200, 255) },
	{ name = "TIGER SOMERSAULT", odds = 250, force = 3, color = Color3.fromRGB(255, 170, 40), edge = Color3.fromRGB(255, 226, 90) },
	{ name = "DRAGON WHEEL", odds = 1000, force = 5, color = Color3.fromRGB(40, 220, 170), edge = Color3.fromRGB(255, 205, 60) },
	{ name = "HEAVEN BREAKER", odds = 10000, force = 10, color = Color3.fromRGB(30, 26, 40), edge = Color3.fromRGB(255, 205, 60) },
} :: { Tier }
SecretShot.Count = #SecretShot.Tiers
-- batch G5: length of the secret shot cutscene (client/SecretCutData: 125 samples at 30 fps). With Features.SecretCut the client plays it
-- instead of the run-up and the server widens the time window of the kick by the difference.
SecretShot.CutSeconds = 85 / 30 -- batch U3: was 124 / 30; the flight now takes over when the ball leaves the foot (mark release)
SecretShot.AnnounceFrom = 3 -- tiers from this one on are announced to the whole server

-- a valid tier number (1 .. Count) or 0 for anything else
function SecretShot.clean(tier: any): number
	if typeof(tier) == "number" and tier == math.floor(tier) and tier >= 1 and tier <= SecretShot.Count then
		return tier
	end
	return 0
end

-- PURE: one draw. rng() returns a number in [0, 1); scale multiplies every chance (1 = the table; later the Luck gamepass factor).
-- Returns the tier (1 .. Count) or 0.
function SecretShot.roll(rng: () -> number, scale: number?): number
	local u = rng()
	local k = scale or 1
	local acc = 0
	for tier = SecretShot.Count, 1, -1 do -- rarest first
		acc += k / SecretShot.Tiers[tier].odds
		if u < acc then
			return tier
		end
	end
	return 0
end

-- what the server does for one accepted kick: a forced tier (dev command) wins; switched off = never; otherwise one draw
function SecretShot.pick(enabled: boolean, forced: number?, rng: () -> number, scale: number?): number
	local f = SecretShot.clean(forced)
	if f > 0 then
		return f
	end
	if not enabled then
		return 0
	end
	return SecretShot.roll(rng, scale)
end

function SecretShot.force(tier: any): number
	local t = SecretShot.clean(tier)
	return if t > 0 then SecretShot.Tiers[t].force else 1
end

-- the tier colour for things that glow (trail, banner text): a dark tier colour (HEAVEN BREAKER) gives its edge colour instead
function SecretShot.glow(tier: number): Color3
	local info = SecretShot.Tiers[tier]
	return if info.color.R + info.color.G + info.color.B < 1 then info.edge else info.color
end

local function comma(n: number): string
	local s = tostring(math.floor(n))
	local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	return (out:gsub("^,", ""))
end

-- "1 in 1,000"
function SecretShot.oddsText(tier: number): string
	return "1 in " .. comma(SecretShot.Tiers[tier].odds)
end

-- "<name> landed DRAGON WHEEL (1 in 1,000)"
function SecretShot.announceText(displayName: string, tier: number): string
	return ("%s landed %s (%s)"):format(displayName, SecretShot.Tiers[tier].name, SecretShot.oddsText(tier))
end

-- DISTRIBUTION TEST (Studio, /kk secret test): n draws with a fixed seed; every tier count within `sigmas` standard deviations of n / odds;
-- switched off: 0 hits; a forced tier comes back even when switched off.
function SecretShot.selfTest(n: number?, seed: number?, sigmas: number?): (boolean, string)
	local N, K = n or 1000000, sigmas or 4
	local r = Random.new(seed or 20261202)
	local function rng(): number
		return r:NextNumber()
	end
	local hits = table.create(SecretShot.Count, 0)
	local off = 0
	for _ = 1, N do
		local t = SecretShot.pick(true, nil, rng)
		if t > 0 then
			hits[t] += 1
		end
		if SecretShot.pick(false, nil, rng) ~= 0 then
			off += 1
		end
	end
	local ok = off == 0
	local parts = {}
	for tier, info in ipairs(SecretShot.Tiers) do
		local p = 1 / info.odds
		local mean, sd = N * p, math.sqrt(N * p * (1 - p))
		local dev = (hits[tier] - mean) / sd
		if math.abs(dev) > K then
			ok = false
		end
		table.insert(parts, ("tier %d: %d hits, expected %.0f, %+.2f sd"):format(tier, hits[tier], mean, dev))
	end
	local forcedOk = true
	for tier = 1, SecretShot.Count do
		forcedOk = forcedOk and SecretShot.pick(false, tier, rng) == tier
	end
	forcedOk = forcedOk and SecretShot.pick(false, 9, rng) == 0 and SecretShot.pick(false, "4" :: any, rng) == 0 and SecretShot.clean(2.5) == 0
	ok = ok and forcedOk
	table.insert(parts, ("switched off: %d hits"):format(off))
	table.insert(parts, "forced tier / bad values: " .. (if forcedOk then "ok" else "WRONG"))
	return ok, ("%d draws; %s"):format(N, table.concat(parts, "; "))
end

return SecretShot
