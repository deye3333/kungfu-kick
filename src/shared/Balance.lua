--!strict
-- Kungfu Kick Evolution: all balance numbers (shared by client + server). Numbers follow GDD v0.2.
local Econ = require(script.Parent.Econ)
local Balance = {}

Balance.BasePower = 12 -- base Kick Power (no stats/boots in the MVP build)

-- VERTICAL POWER METER (rule V3): the marker rises from the bottom to the top in Rise seconds, then comes back down.
-- Zones from the bottom up (share of the meter): Miss 36%, OK 32%, Good 22%, Perfect 10% at the very top.
Balance.Rhythm = {
	Rise = 1.3, -- seconds bottom -> top
	Period = 2.6, -- seconds for one full up and down
	PingGrace = 0.08, -- the server takes the client's release time if it is within 0.08 s of the server clock; otherwise it uses its own clock
	Zones = { -- ri = timing index in Econ.Rhythm (1 Miss, 2 OK, 3 Good, 4 Perfect); top = upper edge of the zone (0..1)
		{ ri = 1, top = 0.36 },
		{ ri = 2, top = 0.68 },
		{ ri = 3, top = 0.90 },
		{ ri = 4, top = 1.00 },
	},
}

-- TRAINING: since batch AA1 every mini pitch has its own training spot; its layout lives in shared/TrainingTiers (Spot).
-- TapBonus (batch AC7): while training, every intervalMin..intervalMax seconds the server offers a tap prompt that lives `window` seconds;
-- tapping it in time makes the next `reps` reps worth `mult` times the XP.
Balance.Training = { TapBonus = { intervalMin = 8, intervalMax = 12, window = 1.5, grace = 0.3, reps = 3, mult = 2 } }

-- SELL STALL (batch W1): standing in the red ring opens the Sell panel (bench players). The server checks Radius + Slack.
-- (batch AC3: the shared stall is gone; every mini pitch has its own sell spot, see shared/TrainingTiers.Sell)

-- KICK ZONE (batch AB): a tiled strip across the whole lane width at the start of the lane (Blender slab "KickZone", placed by MapV2.Layout).
-- Standing anywhere on it puts the player in the kick stance; the kick starts from the player's own spot, kept Margin studs inside the strip
-- so the run-up and the ball contact stay on the lane. The server checks the rectangle + Slack. d runs from Back to Front (the white line).
-- batch AD1: the strip shrank to a pad of 34 x 6 with FIVE KICK SPOTS (rings of SpotRadius, 7 studs apart). A player must stand in a ring to
-- take that spot (server/KickSpots keeps who holds which); walking across the pad does nothing. ExitBack: where LEAVE puts the player, behind the spot.
Balance.KickZone = { X = 0, HalfWidth = 17, Back = -6, Front = 0, Slack = 3, Margin = 1.5,
	Spots = { -14, -7, 0, 7, 14 }, SpotZ = -3, SpotRadius = 2, SpotSlack = 2.5, ExitBack = 5.5 }
function Balance.kickSpot(index: number): Vector3?
	local x = Balance.KickZone.Spots[index]
	return if x then Vector3.new(Balance.KickZone.X + x, 0, Balance.KickZone.SpotZ) else nil
end
function Balance.inKickZone(x: number, z: number, slack: number?): boolean
	local zone, s = Balance.KickZone, slack or 0
	return math.abs(x - zone.X) <= zone.HalfWidth + s and z >= zone.Back - s and z <= zone.Front + s
end
Balance.Wall = {
	CrackBonus = Econ.CrackBonus,
	DamageStages = 20, -- the wall shape changes every 5% HP: stage = floor((1 - HP%) / 5%)
	HoleScale = 1.6, -- the in-game hole is this many times bigger than the Blender formula so it shows on a 100 x 32 wall
	Count = Econ.WallCount,
	PerMaterial = 5, -- Paper, Wood, Brick, Glass
	BossEvery = Econ.BossEvery,
	Width = 100, -- lane width; the wall spans the whole width (no gaps at the sides)
	Height = 32, -- default wall height (the client can tune it in the panel: "Wall: height"); the boss is 25% taller
	BossHeight = 40,
}

Balance.Flight = {
	SegmentLoss = 0.10, -- energy lost per 100-stud segment in flight
	HitLoss = 0.015, -- loss per object hit
	KRoll = 0.04, -- loss per stud while rolling
	StopRatio = 0.02, -- rolls until E is down to 2% of the next wall's HP, then stops
	ReachRatio = 0.4, -- with at least 40% of the next wall's HP the ball still flies on and HITS the wall (100% needed to break it, less and it bounces back)
	WallBumpKeep = 0.3, -- a rolling ball bumping a normal wall keeps 30% of E
	SpeedBase = 60,
	SpeedExp = 0.35,
	SpeedMin = 15,
	SpeedMax = 300,
	SegmentTime = 3.5, -- seconds for the ball to fly one segment at standard speed; longer segments mean a faster ball (real speed = segment / time)
	MaxApex = 10, -- highest arc apex (studs), 16 studs below the wall top so the ball never clears it
	BallRadius = 0.75, -- visible ball size, in proportion to a 5-stud-tall character
	SweepRadius = 2, -- sweep radius for hitting objects (GDD section 6: base Spin 2 studs)
	MaxTime = 45,
	Lofted = true, -- the ball is lofted according to power (vertical trajectory computed by the formula in shared/Loft); false = back to the old style (low flight, then roll)
}

-- ECONOMY numbers (power, wall HP, rewards, upgrade prices) all live in Econ. Only presentation numbers remain here.
Balance.Force = { Decel = Econ.Decel, PlayMax = Econ.ShowMax }
Balance.Upgrades = Econ.Upgrades
Balance.UpgradeOrder = Econ.UpgradeOrder

Balance.Objects = {
	MinPerSegment = 0, -- 0 = no objects on the lane at all (obstacles were removed entirely); raise these 2 numbers to bring NPCs back
	MaxPerSegment = 0, -- at most 15 because object id = segment * 16 + index
	MinGap = 7, -- two objects are at least this many studs apart (no overlap)
	WallClear = 15, -- no objects placed within this distance of the wall base
	NpcChance = 1, -- 1 = if objects are turned back on there are only NPCs, no obstacles
	Kinds = { "jar", "table", "lantern", "skylantern", "skylantern" }, -- jar, bamboo table, lantern, sky lantern (floats high up, for lofted balls)
	GoldenChance = 0.02,
	GoldenMult = 20,
	RewardPct = 0.08, -- 8% of the next wall's reward per hit
	ComboStep = 0.05,
	ComboMax = 3,
	LaneHalfWidth = 44, -- objects are scattered randomly across the lane width (6-stud margin at the edges)
}

Balance.Build = {
	Ahead = 3, -- segments built ahead of the ball
	Behind = 1, -- segments kept behind the ball
}

Balance.Kick = {
	Cooldown = 0.3,
	ChargeTimeout = 10,
	FlightTimeout = 60,
	MaxHitsReport = 220,
}

-- (PRESENTATION CONSTANTS, not economy numbers)
-- PLAYER DISCOVERY SCREEN: seconds until it closes by itself, counted from when it appears, by rarity (Common, Uncommon, Rare, Epic, Legendary, Mythic);
-- the name must finish appearing within the first NameFrac of that duration. A tap or key press skips it at once.
Balance.Reveal = { Auto = { 1.8, 1.8, 2.6, 2.6, 4, 4 }, NameFrac = 0.6 }

-- (PRESENTATION CONSTANTS, not economy numbers)
-- FALLING PAPER SCRAPS (Paper wall): gravity is Gravity times that of a normal shard, sideways sine sway of amplitude Sway studs, lives Life seconds, at most Max scraps per break.
Balance.Paper = { Gravity = 0.15, Sway = 0.6, Life = 2.5, Max = 24 }

-- OFFLINE INCOME (ECONOMY NUMBERS, batch N, simulated): once the profile is loaded, after being away OfflineMinSec seconds or more, add
-- Cash = team income per second x OfflineRate x seconds away (clamped to OfflineCapSec). Formula in KickSim.offlineCash.
Balance.OfflineRate = 0.15
Balance.OfflineCapSec = 7200
Balance.OfflineMinSec = 300

return Balance
