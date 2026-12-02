-- Feel tuning table (client). Edit the default numbers here once they have been settled with the in-game panel.
local Tuning = {}

Tuning.values = {
	TestPower = 12, -- Power (only has effect in Studio)
	JointAngle = 45, -- maximum joint bend angle (small = stiff)
	JointTwist = 30, -- maximum twist angle
	JointFriction = 8, -- resistance inside the joint (large = stiff, less wobble)
	LaunchForce = 45, -- launch speed of the piece that was hit when the ball is at standard speed (pieces far from the impact point get less)
	LaunchLift = 0.35, -- upward part of the launch (ratio of the launch force)
	Spin = 4, -- extra tumbling added (most rotation already comes from the impact point)
	LieTime = 4, -- seconds lying down before fading out
	BallBounce = 0.6, -- on each ground hit the vertical velocity is multiplied by this (0.6 = next bounce about 1/3 as high as the previous one)
	BounceKeep = 0.78, -- on each ground hit (once the ball has run out of power) the horizontal velocity is multiplied by this
	AirDrag = 0.005, -- air drag when the ball has run out of power but is still airborne (proportional to speed squared)
	TrailOn = 1, -- 1 = ball trail on, 0 = off
	TrailLength = 0.35, -- seconds: how long the trail lasts before fading
	CurveChance = 0.6, -- chance that a kick curves (split evenly left / right), otherwise it goes straight
	CurveMax = 7, -- largest sag of the curved path (studs, at the middle of the stretch to the wall)
	RollFriction = 3, -- the rolling ball decelerates evenly (studs/s per second); small = rolls far
	KickShotTime = 1.3, -- seconds from releasing the button to the foot touching the ball (run-up, leg swing), slow motion not included; 1.3 = the motion's original timing (KickData.strikeTime)
	KickCamDist = 12, -- camera distance to the character in the kick shot
	KickCamAngle = 40, -- degrees: 0 = level with the hip, 90 = straight from the front
	KickCamHeight = 0.5, -- camera height relative to the character's hip
	KickAngle = 20, -- degrees: loft angle of a normal kick (strong kicks go gradually lower, down to ~45%)
	GravityScale = 0.15, -- ball gravity relative to Roblox; 0.15 = first flight arc of ~1.4 s at normal kick speed, matching the Blender reference
	WallHeight = 32, -- wall height (studs); the boss is 25% taller
	RollDrag = 1, -- multiplier on energy loss while rolling (1 = as in the GDD, larger = stops sooner)
}

Tuning.defs = {
	{ key = "TestPower", label = "Kick Power (test)", min = 4, max = 1e7, mul = 1.5 },
	{ key = "JointAngle", label = "Joint: bend angle", min = 5, max = 120, step = 5 },
	{ key = "JointTwist", label = "Joint: twist angle", min = 0, max = 90, step = 5 },
	{ key = "JointFriction", label = "Joint: stiffness", min = 0, max = 60, step = 2 },
	{ key = "LaunchForce", label = "Launch force", min = 10, max = 200, step = 5 },
	{ key = "LaunchLift", label = "Launch lift", min = 0, max = 2, step = 0.05 },
	{ key = "Spin", label = "Tumble", min = 0, max = 40, step = 2 },
	{ key = "LieTime", label = "Lie time (s)", min = 1, max = 12, step = 0.5 },
	{ key = "BallBounce", label = "Ball: bounce", min = 0, max = 1, step = 0.05 },
	{ key = "BounceKeep", label = "Ball: horizontal speed kept on bounce", min = 0.3, max = 1, step = 0.02 },
	{ key = "AirDrag", label = "Ball: air drag", min = 0, max = 0.03, step = 0.001 },
	{ key = "TrailOn", label = "Ball trail: on/off", min = 0, max = 1, step = 1 },
	{ key = "TrailLength", label = "Ball trail: length", min = 0.1, max = 1, step = 0.05 },
	{ key = "KickShotTime", label = "Kick shot: duration", min = 0.75, max = 4, step = 0.1 },
	{ key = "KickCamDist", label = "Kick shot: distance", min = 4, max = 25, step = 1 },
	{ key = "KickCamAngle", label = "Kick shot: angle (deg)", min = -30, max = 90, step = 5 },
	{ key = "KickCamHeight", label = "Kick shot: height", min = -2, max = 8, step = 0.5 },
	{ key = "KickAngle", label = "Ball: kick angle (deg)", min = 0, max = 45, step = 2 },
	{ key = "GravityScale", label = "Ball: gravity (x)", min = 0.05, max = 1, step = 0.05 },
	{ key = "WallHeight", label = "Wall: height", min = 8, max = 60, step = 2 },
	{ key = "RollDrag", label = "Ball: roll drag (x)", min = 0.25, max = 4, step = 0.25 },
	{ key = "RollFriction", label = "Ball: roll friction", min = 1, max = 30, step = 1 },
	{ key = "CurveChance", label = "Ball: curve chance", min = 0, max = 1, step = 0.1 },
	{ key = "CurveMax", label = "Ball: max curve", min = 0, max = 12, step = 1 },
}

-- BALL FLIGHT SHAPE (batch AF1): height, dive, swerve, spin, trail ribbons and chase camera. Presentation only (client/FlightPath, BallSim).
-- batch EL1a: how far the sides of the lane (stands, crowd, flags, lanterns, zone props, clouds) stand ready around the ball. One number
-- for all of them. FarShadow: beyond this distance from the camera a stand casts no shadow.
Tuning.Lane = { ViewAhead = 4000, ViewBehind = 240, FarShadow = 600 }

Tuning.Flight = {
	-- height of the first flight: apex = clamp(ApexK * sqrt(first flight length), ApexMin, ApexMax) * HeightQ[quality]
	ApexK = 2.2,
	ApexMin = 8,
	ApexMax = 160,
	ApexSteep = 0.6, -- the apex is never more than this share of the first flight length (tiny kicks)
	ApexAt = 0.58, -- share of the flight where the apex comes
	DiveExp = 2.6, -- shape of the descent: larger = stays up longer, then dives more steeply
	HeightQ = { 0.7, 0.9, 1.0, 1.15, 1.3 }, -- Miss, OK, Good, Perfect, Chi special
	BounceRatio = 0.42, -- each bounce apex is this share of the one before
	MinFirstFlight = 0.6, -- seconds: a very short first flight is slowed down to this so it can be read
	-- sideways swing of the first flight: A = clamp(SwingK * first flight length, SwingMin, SwingMax) * SwingQ[quality]
	SwingK = 0.14,
	SwingMin = 4,
	SwingMax = 20,
	SwingAt = 0.55, -- share of the flight where the swing peaks
	SwingQ = { 0.4, 0.7, 0.85, 1.0, 1.15 },
	MissWobble = 1.2, -- studs: a Miss also wobbles
	MissWobbleTurns = 3,
	LaneMargin = 6, -- the ball stays this far inside the lane edges
	-- after the first landing
	BounceKickMin = 3, -- degrees towards the spin side on each bounce
	BounceKickMax = 6,
	StopDrift = 5, -- studs: all bounce kicks together never move the ball further than this from the aim line
	RollCurl = 1, -- studs: the roll curls this much more
	-- zone gate crossbar (studs above the ground, measured on KK2_ZoneGate: underside 38.9, top 64.6): no arc passes between Low and High
	GateLow = 36,
	GateHigh = 67,
	GateDepth = 10,
	GateBlend = 90, -- studs over which the ball eases under or over a crossbar
	-- spin the player can see
	SpinRate = 13, -- radians per second in flight (about 2 turns per second)
	SpinTilt = 0.75, -- tilt of the spin axis towards vertical (0 = pure topspin)
	RollSpinMax = 18, -- radians per second on the ground (follows the speed up to this)
	-- pair of thin ribbons twisting around the trail
	RibbonCount = 10, -- segments per ribbon
	RibbonRadius = 1.5, -- ball radii away from the path
	RibbonWidth = 0.32, -- ball radii
	RibbonTurn = 1, -- ribbon phase per radian of ball spin
	-- chase camera: yaw stays on the lane axis; it follows the ball sideways and in height with a lag
	Cam = {
		SideLag = 0.25, -- seconds
		MaxSide = 9, -- studs the ball may drift from the camera axis
		Up = 3.5, -- camera height above the ball near the ground
		UpHigh = 2.5, -- extra height at altitude (pitch goes from about 8 to about 14 degrees)
		AltFull = 40, -- altitude at which the extra height is complete
		RiseRate = 5, -- 1/s: how fast the camera follows a climbing ball
		FallRate = 2.5, -- 1/s: slower on the way down, so it stays above the ball in the dive
		MaxBelow = 5, -- studs the camera may lag below its place
		MaxAbove = 10, -- studs the camera may stay above its place
	},
}

-- batch K: the numbers of the contact beat (Hitstop by timing, HoldClose, BlendEnd). They are shared with the server, which adds the
-- same extra time to the show, so they live in shared/FlightModel.Contact; this is the same table.
Tuning.Launch = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("FlightModel")).Contact

return Tuning
