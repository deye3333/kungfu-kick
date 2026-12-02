import io

p = r"F:\KungfuKick\src\client\BallSim.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)


def cut(a, b, new):
    global s
    i = s.index(a)
    j = s.index(b, i)
    s = s[:i] + new + s[j:]


rep(
    """-- Vertical: a gravity-style arc, then 2 to 4 bounces of decreasing height, then a roll. Very long kicks are fast-forwarded evenly (outcome.scale).
""",
    """-- Vertical: a gravity-style arc, then 2 to 4 bounces of decreasing height, then a roll. Very long kicks are fast-forwarded evenly (outcome.scale).
-- Batch AF1: the SHAPE of the flight (height, dive, swerve, bounce kicks) comes from client/FlightPath; the first flight is flown at a constant
-- horizontal speed (same duration as before), the ball spins about a tilted axis and the chase camera follows height and swerve with a lag.
-- BallSim.Contact fires once per ground contact, wall hit and stop (hooks for impact effects).
""",
)
rep(
    """local ShotPath = require(script.Parent.ShotPath)
""",
    """local FlightPath = require(script.Parent.FlightPath)
local Tuning = require(script.Parent.Tuning)
local ZoneData = require(KKE.ZoneData)
""",
)
rep(
    """local BallSim = {}
""",
    """local BallSim = {}

-- CONTACT SIGNAL (batch AF1): BallSim.Contact:Connect(function(info) ... end) -> { Disconnect }. Fired on the client, facts only:
--   kind "ground" | "wall" | "stop"; position (Vector3, where it is drawn); distance (studs along the lane); index (1 = first landing);
--   verticalSpeed, horizontalSpeed (studs/s as shown, at contact); serverDistance (the kick's distance from the server); marks (passed so far);
--   timing ("MISS" | "OK" | "GOOD" | "PERFECT"); special (Chi special); secretTier (nil for now)
local listeners: { (any) -> () } = {}
BallSim.Contact = {}
function BallSim.Contact:Connect(fn: (any) -> ())
	table.insert(listeners, fn)
	return {
		Disconnect = function()
			local i = table.find(listeners, fn)
			if i then
				table.remove(listeners, i)
			end
		end,
	}
end
local function fireContact(info: any)
	for _, fn in ipairs(table.clone(listeners)) do
		task.spawn(fn, info)
	end
end
""",
)
# old vertical profile helpers -> FlightPath
cut(
    "-- VERTICAL PROFILE of the forward leg",
    "-- outcome: the table from KickSim.resolveKick.",
    "",
)
rep(
    """	local arcs = BallSim.arcs(total, leg.result == "wall")
	local arcIndex = 1
""",
    """	local FT = Tuning.Flight
	local ri = math.clamp(math.floor(tonumber(outcome.ri) or 2), 1, 4)
	local quality = if outcome.special then 5 else ri
	local curl = tonumber(plan.curl) or 0
	local spinSide = if curl < 0 then -1 elseif curl > 0 then 1 elseif (tonumber(plan.seed) or 0) % 2 == 0 then 1 else -1
	-- AIM LINE: straight from the ball to the aim point (as before); the swerve is added on top of it and returns to it at the first landing
	local aimX0, aimX1 = startPos.X, tonumber(plan.targetX) or startPos.X
	local aimZ1 = math.max(total, startPos.Z + 50)
	local function aimX(z: number): number
		return aimX0 + (aimX1 - aimX0) * math.clamp((z - startPos.Z) / (aimZ1 - startPos.Z), 0, 1)
	end
	local laneX = tonumber(plan.laneX) or 0
	local room = Balance.Wall.Width / 2 - FT.LaneMargin - math.max(spinSide * (aimX0 - laneX), spinSide * (aimX1 - laneX))
	local gates = {}
	for zone = 1, #ZoneData.Zones do
		gates[zone] = ZoneData.gateD(zone, tonumber(plan.world) or 1)
	end
	local path = FlightPath.new(total, leg.result == "wall", quality, spinSide, tonumber(plan.seed) or 0, room, gates, Lane.WallHeight)
	local arcIndex = 1
""",
)
rep(
    """	local v = speedAt()
	local seg = ShotPath.segment(plan, startPos.X, startPos.Z, math.max(total, startPos.Z + 50))
""",
    """	local v = speedAt()
	-- first flight at a CONSTANT horizontal speed, in the time the decelerating ball needed for it (so the whole kick lasts as long as before)
	local flightTime = (leg.v0 - math.sqrt(math.max(leg.v0 * leg.v0 - 2 * decel * path.r1, 0))) / decel
	flightTime = math.max(flightTime, FT.MinFirstFlight * outcome.scale)
	local flightSpeed = path.r1 / math.max(flightTime, 1e-3)
	local spinTilt = FT.SpinTilt
	local maxSwing, maxAbsX, firstFlightT, apexT = 0, 0, 0, 0
	local function contact(kind: string, index: number, vertical: number, horizontal: number)
		fireContact({
			kind = kind,
			position = Vector3.new(x, if kind == "wall" then y else groundY - F.BallRadius, toZ(d) - Lane.originZ),
			distance = d,
			index = index,
			verticalSpeed = vertical,
			horizontalSpeed = horizontal,
			serverDistance = outcome.d,
			marks = passed,
			timing = Econ.RhythmName[ri],
			special = outcome.special == true,
			secretTier = nil,
		})
	end
""",
)
# x, y are declared after: move their declaration before `contact` uses them (Luau needs locals declared first)
rep(
    """	local x, y = startPos.X, startPos.Y
	local impactY, reboundLen = 0, 1
""",
    """	local impactY, reboundLen = 0, 1
""",
)
rep(
    """	local v = speedAt()
	-- first flight at a CONSTANT""",
    """	local v = speedAt()
	local x, y = startPos.X, startPos.Y
	-- first flight at a CONSTANT""",
)
rep(
    """		v = speedAt()
		if leg.result == "wall" and leg.dir > 0 then""",
    """		v = speedAt()
		local flying = leg.dir > 0 and d < path.r1
		if flying then
			v = flightSpeed
			firstFlightT += rdt
		end
		if leg.result == "wall" and leg.dir > 0 then""",
)
rep(
    """				onEvent("theWall", { first = firstMark[Econ.WallCount] == true })
""",
    """				onEvent("theWall", { first = firstMark[Econ.WallCount] == true })
				contact("wall", arcIndex, 0, v * scale)
""",
)
rep(
    """			x = ShotPath.x(seg, z)
			y = groundY + heightAt(arcs, d)
			while arcs[arcIndex] and d >= arcs[arcIndex].d1 do -- touched the ground at the end of an arc
				arcIndex += 1
				onEvent("bounce", { n = arcIndex - 1 })
""",
    """			local swerve = FlightPath.side(path, d)
			x = aimX(z) + swerve
			y = groundY + FlightPath.height(path, d)
			if d < path.r1 then
				maxSwing = math.max(maxSwing, math.abs(swerve))
				if y >= peakY then
					apexT = firstFlightT
				end
			end
			maxAbsX = math.max(maxAbsX, math.abs(x - laneX))
			while path.arcs[arcIndex] and d >= path.arcs[arcIndex].d1 do -- touched the ground at the end of an arc
				arcIndex += 1
				onEvent("bounce", { n = arcIndex - 1 })
				contact("ground", arcIndex - 1, -FlightPath.landSlope(path, arcIndex - 1) * v * scale, v * scale)
""",
)
rep(
    """		spinAngle += v * dt / F.BallRadius * leg.dir
""",
    """		-- SPIN the player can read: a steady rate about a tilted axis in the air, rolling with the speed (capped) on the ground
		spinAngle += (if flying then FT.SpinRate * (0.75 + 0.25 * FT.SwingQ[quality]) else math.min(v * scale / F.BallRadius, FT.RollSpinMax) * leg.dir) * rdt
		spinTilt += ((if flying then FT.SpinTilt else 0.15) - spinTilt) * math.clamp(rdt * 4, 0, 1)
""",
)
rep(
    """		-- the ball spins about its sideways axis in step with the distance travelled (not while it is stretched on a Perfect launch)
		ball.CFrame = CFrame.lookAt(renderPos, renderPos + flyDir) * (if stretching then CFrame.new() else CFrame.Angles(-(spinAngle % (2 * math.pi)), 0, 0))
		trailUpdate(renderPos, v * scale, y > groundY + 0.35, passed + 1)
""",
    """		-- topspin tilted towards the swerve side (not while the ball is stretched on a Perfect launch)
		ball.CFrame = if stretching
			then CFrame.lookAt(renderPos, renderPos + flyDir)
			else CFrame.new(renderPos) * CFrame.fromAxisAngle(Vector3.new(1, spinSide * spinTilt, 0).Unit, spinAngle % (2 * math.pi))
		trailUpdate(renderPos, v * scale, y > groundY + 0.35, passed + 1, spinAngle)
""",
)
rep(
    """		-- straight behind the ball: same x as the ball (eased), 3.5 above it (eased, so it dips as the ball falls), no sideways offset
		local wantSide = Vector3.new(x, y + 3.5, 0)
		camSide = camSide:Lerp(wantSide, math.clamp(rdt * 7, 0, 1))
""",
    """		-- batch AF1: yaw stays on the lane axis. The camera follows the ball sideways with a short lag (the swerve shows as the ball drifting
		-- off-centre) and in height with a lag (the lane falls away in the climb; in the dive the camera stays above the ball for a moment,
		-- so the landing spot is seen before the hit). Higher above the ball at altitude: pitch about 8 degrees near the ground, 14 up high.
		local C = FT.Cam
		local wantY = y + C.Up + C.UpHigh * math.clamp((y - groundY) / C.AltFull, 0, 1)
		local camY = camSide.Y + (wantY - camSide.Y) * math.clamp(rdt * (if wantY > camSide.Y then C.RiseRate else C.FallRate), 0, 1)
		camY = math.max(math.clamp(camY, wantY - C.MaxBelow, wantY + C.MaxAbove), groundY + 2)
		local camX = camSide.X + (x - camSide.X) * math.clamp(rdt / C.SideLag, 0, 1)
		camSide = Vector3.new(math.clamp(camX, x - C.MaxSide, x + C.MaxSide), camY, 0)
""",
)
rep(
    """	flightDestroy()
	if power then""",
    """	contact("stop", arcIndex, 0, 0)
	flightDestroy()
	if power then""",
)
rep(
    """	workspace:SetAttribute("KKE_LastStopD", math.floor(d * 10) / 10) -- where the ball stopped (dev check: must equal the server distance)
""",
    """	workspace:SetAttribute("KKE_LastStopD", math.floor(d * 10) / 10) -- where the ball stopped (dev check: must equal the server distance)
	-- batch AF1 dev checks: server distance, apex and swing of the first flight, its duration, when the apex came, how far from the lane centre
	-- the ball ever was and how far from the aim line it stopped
	workspace:SetAttribute("KKE_LastServerD", math.floor((outcome.stopD or outcome.d) * 10) / 10)
	workspace:SetAttribute("KKE_LastFlight", ("apex %.1f swing %.1f r1 %.0f time %.2f apexAt %.2f maxX %.1f stopOff %.1f"):format(
		peakY - groundY, maxSwing, path.r1, firstFlightT, if firstFlightT > 0 then apexT / firstFlightT else 0, maxAbsX, math.abs(x - aimX(toZ(d)))
	))
""",
)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
