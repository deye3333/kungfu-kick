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

return Tuning
