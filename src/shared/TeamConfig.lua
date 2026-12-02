--!strict
-- Pitches + players: all the numbers (shared by client + server). Provisional test-build numbers, tune them here.
local TeamConfig = {}

-- The players' ECONOMY numbers (rarities, variants, slot prices, bench) come from Econ; this file keeps the pitch layout and a few helper functions.
local Econ = require(script.Parent.Econ)

TeamConfig.MaxPlots = 5
TeamConfig.BenchMax = Econ.BenchSize
TeamConfig.SlotCount = Econ.MaxSlots
TeamConfig.FreeSlots = Econ.FreeSlots
TeamConfig.SlotPrices = Econ.SlotPrices -- absolute Cash (not multiplied by S)
TeamConfig.SellSeconds = Econ.SellSeconds
TeamConfig.ActionCooldown = 0.25 -- seconds between two actions by one player
TeamConfig.Rarities = Econ.Rarities
TeamConfig.Variants = Econ.Variants
-- size of one pitch (studs) and the 11 positions in a 4-4-2 formation, in slot unlock order.
-- Pitch coordinates (the pitch frame, see TeamConfig.pitchCFrame): x across the pitch, towards the gate; z along the pitch.
TeamConfig.PlotSize = Vector3.new(30, 0, 44)
-- batch AC7: the training spot and the sell kiosk moved out in front of the fence, so the 11 pads use the whole pitch
TeamConfig.Pads = {
	{ x = -4, z = 14 }, -- striker
	{ x = 3.5, z = 2 }, -- midfielder
	{ x = 0, z = -19.5 }, -- keeper
	{ x = 4, z = 14 },
	{ x = -3.5, z = 2 },
	{ x = -3.5, z = -10 }, -- defender
	{ x = 3.5, z = -10 },
	{ x = -10.5, z = 2 },
	{ x = 10.5, z = 2 },
	{ x = -10.5, z = -10 },
	{ x = 10.5, z = -10 },
}
-- START AREA (batch AC6): FIVE pitches in ONE ROW right behind the kick zone (which covers d = -10 .. 0), gates facing it, so every
-- owner sees the kick zone from the gate. Batch AC7: in front of each front fence (d = -40) stands that pitch's own cluster, 13.4 deep
-- (training wall against the fence on the right of the gate, sell kiosk on the left); from there to the kick zone a 16-stud strip stays open. The pitch module is scaled to
-- PitchScale (0.8): 44.8 wide (along the gate side) x 39 deep; pitches are 50.8 apart (6-stud aisles). Pitch 1 is the middle one and the
-- row fills from the middle outwards. A server gives pitches to 5 players at most (set Max Players = 5 in Game Settings).
TeamConfig.BackWidth = 300 -- width of the ground behind the kick zone
TeamConfig.BackDepth = 140 -- ground behind the kick zone (the row of pitches and the trees behind it)
TeamConfig.PitchScale = 0.8 -- the MiniPitch module, its pads and its sign are scaled by this
TeamConfig.GateOffset = 16 -- the gate is this far from the grass centre (20 x PitchScale)
TeamConfig.PlotCenters = {
	Vector3.new(0, 0.2, -56), Vector3.new(-50.8, 0.2, -56), Vector3.new(50.8, 0.2, -56), Vector3.new(-101.6, 0.2, -56), Vector3.new(101.6, 0.2, -56),
}

-- PITCH FRAME of pitch `index` at height y: origin at the grass centre, local +X towards the gate (= towards the kick zone, world +Z),
-- local +Z along the gate side (world -X). TeamConfig.Pads, the training spot and the sell spot are all given in this frame.
function TeamConfig.pitchCFrame(index: number, y: number?): CFrame?
	local c = TeamConfig.PlotCenters[index]
	if not c then
		return nil
	end
	return CFrame.new(c.X, y or 0, c.Z) * CFrame.Angles(0, -math.pi / 2, 0)
end

-- where the owner appears: a few studs outside the gate, facing the kick zone
function TeamConfig.homeCFrame(index: number, y: number?): CFrame?
	local pitch = TeamConfig.pitchCFrame(index, y)
	if not pitch then
		return nil
	end
	local at = (pitch * CFrame.new(TeamConfig.GateOffset + 5, 0, 0)).Position
	return CFrame.lookAt(at, at + Vector3.zAxis)
end

-- selling a player = 30 seconds of its income (income fixed at discovery)
function TeamConfig.sellPrice(income: number): number
	return math.max(math.floor(income * TeamConfig.SellSeconds + 0.5), 1)
end

function TeamConfig.slotCost(unlocked: number): number?
	return TeamConfig.SlotPrices[unlocked - TeamConfig.FreeSlots + 1]
end
-- encodes the player standing on a slot so every client can build its model: "name|rarity|variant|income per second"
function TeamConfig.encode(name: string, rarity: number, variant: number, income: number): string
	return ("%s|%d|%d|%s"):format(name, rarity, variant, tostring(income))
end

function TeamConfig.decode(s: string): (string, number, number, number)
	local name, r, v, inc = s:match("^(.-)|(%d+)|(%d+)|(.+)$")
	return name or "?", tonumber(r) or 1, tonumber(v) or 0, tonumber(inc) or 0
end

return TeamConfig
