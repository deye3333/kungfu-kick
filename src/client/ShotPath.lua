-- Sideways flight path of a kick: straight, curling left or curling right, picked at random from the seed given by the server.
-- Only the ball's path changes (X axis); energy, speed along the lane and the reward are unchanged.
-- Each leg (from where the ball currently is to the next wall) is a curve:
--   x(s) = x0 + (x1 - x0) * s + curl * sin(pi * s),  s = 0..1 along the Z axis
-- curl = the largest sag at mid-leg (studs); the ball bends out and still returns to the exact aim point on the wall.
local ShotPath = {}

export type Segment = { x0: number, z0: number, x1: number, z1: number, curl: number }

-- laneX: lane centre; firstZ: z of the first wall; chance: curl probability (0..1); maxCurl: maximum sag (studs)
function ShotPath.new(seed: number, laneX: number, chance: number, maxCurl: number, aimSpread: number)
	local rng = Random.new(seed * 31 + 17)
	local plan = {}
	plan.rng = rng
	plan.laneX = laneX
	plan.aimSpread = aimSpread
	plan.targetX = laneX + rng:NextNumber(-aimSpread, aimSpread) -- aim point on the first wall
	local roll = rng:NextNumber()
	local amount = rng:NextNumber(0.4, 1) * maxCurl
	-- positive curl = the ball sags towards +X
	plan.curl = if roll >= chance then 0 elseif roll < chance / 2 then amount else -amount
	plan.kind = if plan.curl == 0 then "straight" elseif plan.curl > 0 then "curl +X" else "curl -X"
	plan.count = 0
	return plan
end

-- the next leg, starting from the ball's current position; the curl weakens after each wall
function ShotPath.segment(plan, x0: number, z0: number, z1: number): Segment
	plan.count += 1
	local first = plan.count == 1
	local x1 = if first then plan.targetX else plan.laneX + plan.rng:NextNumber(-plan.aimSpread, plan.aimSpread)
	local curl = plan.curl * 0.55 ^ (plan.count - 1) * ShotPath.lengthScale(z1 - z0)
	return { x0 = x0, z0 = z0, x1 = x1, z1 = math.max(z1, z0 + 1), curl = curl }
end

-- a longer leg gets a proportionally larger sag (so the curve stays visible), capped so the ball does not fly off the pitch
function ShotPath.lengthScale(len: number): number
	return math.clamp(math.sqrt(math.max(len, 1) / 100), 1, 2.5)
end

local function progress(seg: Segment, z: number): number
	return math.clamp((z - seg.z0) / (seg.z1 - seg.z0), 0, 1)
end

function ShotPath.x(seg: Segment, z: number): number
	local s = progress(seg, z)
	return seg.x0 + (seg.x1 - seg.x0) * s + seg.curl * math.sin(math.pi * s)
end

-- dx/dz at z
function ShotPath.slope(seg: Segment, z: number): number
	local s = progress(seg, z)
	return ((seg.x1 - seg.x0) + seg.curl * math.pi * math.cos(math.pi * s)) / (seg.z1 - seg.z0)
end

-- direction the ball leaves the foot (unit, horizontal) when kicked from (x0, z0) to the first wall at z1
function ShotPath.launchDir(plan, x0: number, z0: number, z1: number): Vector3
	local len = math.max(z1 - z0, 1)
	local m = ((plan.targetX - x0) + plan.curl * ShotPath.lengthScale(len) * math.pi) / len
	return Vector3.new(m, 0, 1).Unit
end

return ShotPath
