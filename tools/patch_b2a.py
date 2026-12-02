import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    return p, s.replace("\n", nl)


SRC = "F:\\KungfuKick\\src\\"
out = [
    patch(SRC + "server\\Plots.lua", [
        ("\t\tlocal padAt = pitch * CFrame.new(pos.x * SCALE, 0.1, pos.z * SCALE)\n",
         "\t\tlocal padAt = pitch * CFrame.new(pos.x * SCALE, 0.1, pos.z * SCALE)\n"
         "\t\tif brickAt then -- batch B2: Brick: the formation is turned a quarter turn, so the keeper stands in front of the brick goal (back of the pitch, world -Z) and the strikers by the gate\n"
         "\t\t\tpadAt = CFrame.new(brickAt.Position.X + pos.x, padAt.Y, brickAt.Position.Z + pos.z * BrickStart.FormationDepth)\n"
         "\t\tend\n"),
    ]),
    patch(SRC + "server\\BrickStart.lua", [
        ("BrickStart.SlabTop = 0.25 -- the pitch slab is this far above the ground\n",
         "BrickStart.SlabTop = 0.25 -- the pitch slab is this far above the ground\n"
         "BrickStart.FormationDepth = 0.82 -- TeamConfig.Pads z (-19.5 keeper .. 14 strikers) times this = studs from the pitch centre towards the gate\n"
         "BrickStart.PedestalUp = -0.7 -- the 2-stud display pedestal is sunk this much: its top is where the Cartoon pedestal top was\n"),
    ]),
    patch(SRC + "server\\MapBuilder.lua", [
        ("BrickStart.part(\"Pedestal\", BrickStart.at(86, -12 + (i - 1) * 8), map)", "BrickStart.part(\"Pedestal\", BrickStart.at(86, -12 + (i - 1) * 8, 0, BrickStart.PedestalUp), map)"),
    ]),
    patch(SRC + "client\\NeonRings.lua", [
        ("local NeonRings = {}\n",
         "local Features = require(ReplicatedStorage:WaitForChild(\"KKE\"):WaitForChild(\"Features\"))\n\n"
         "local NeonRings = {}\n\n"
         "-- height of a marker above MapKit.GroundY: `up` on the Cartoon paving, `brickUp` in the Brick start area (bare ground or a brick pad)\n"
         "function NeonRings.up(up: number, brickUp: number): number\n"
         "\tlocal kit = ReplicatedStorage:FindFirstChild(\"KK_MapV2\")\n"
         "\treturn if Features.MapStyle == \"Brick\" and kit and kit:FindFirstChild(\"KKB_UpgradePad\") then brickUp else up\n"
         "end\n"),
    ]),
    patch(SRC + "client\\Stations.lua", [
        ("NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + 0.14, at.Z), MapKit.SpotOpen,", "NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + NeonRings.up(0.14, 0), at.Z), MapKit.SpotOpen,"),
    ]),
    patch(SRC + "client\\init.client.lua", [
        ("NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + 0.39, at.Z), Z.SpotRadius,", "NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + NeonRings.up(0.39, 0.25), at.Z), Z.SpotRadius,"),
    ]),
    patch(SRC + "client\\TrainingSpot.lua", [
        ("-- at most half a stud from the spot; the collider and the ball contact plane stay where they are (bullseye face 0.05 in front of it).\n",
         "-- at most half a stud from the spot; the collider and the ball contact plane stay where they are (batch B2: the bullseye face lies on it).\n"),
        ("\t\treturn cf.Rotation + Vector3.new(math.round(cf.X), MapKit.GroundY, cf.Z)\n",
         "\t\treturn cf.Rotation + (Vector3.new(math.round(cf.X), MapKit.GroundY, cf.Z) - cf.LookVector * 0.05)\n"),
        ("\tlocal ground = spot.cf.Position\n\tneon[spot.index] = neon[spot.index] or {}\n",
         "\tlocal ground = spot.cf.Position\n"
         "\tlocal ringY = MapKit.GroundY + NeonRings.up(S.Up, 0) -- batch B2: Brick has no paving, the rings lie on the bare ground\n"
         "\tneon[spot.index] = neon[spot.index] or {}\n"),
        ("NeonRings.circle(ground, S.Radius, NEON_TRAIN)", "NeonRings.circle(Vector3.new(ground.X, ringY, ground.Z), S.Radius, NEON_TRAIN)"),
        ("\t\t\tringUp = 0.3\n", "\t\t\tringUp = 0.4 -- the brick pad is 0.4 thick\n"),
        ("NeonRings.circle(Vector3.new(pad.X, ground.Y + ringUp, pad.Z), S.PadRadius, NEON_UPGRADE)", "NeonRings.circle(Vector3.new(pad.X, ringY + ringUp, pad.Z), S.PadRadius, NEON_UPGRADE)"),
        ("\t\t-- Brick: the stall stands on whole studs in front of the fence row, counter towards the ring; an invisible block stops walking through it\n"
         "\t\tlocal at = CFrame.new(math.round(kioskAt.X), MapKit.GroundY, math.round(kioskAt.Z) + 1) * CFrame.Angles(0, math.pi, 0)\n",
         "\t\t-- Brick: the stall stands on whole studs, built into the fence row (batch B2: 2 studs further back, clear of the sell ring), counter towards\n"
         "\t\t-- the ring; an invisible block stops walking through it\n"
         "\t\tlocal at = CFrame.new(math.round(kioskAt.X), MapKit.GroundY, math.round(kioskAt.Z) - 1) * CFrame.Angles(0, math.pi, 0)\n"),
        ("NeonRings.circle(Vector3.new(sellAt.X, ground.Y, sellAt.Z), TrainingTiers.Sell.Radius, NEON_SELL)", "NeonRings.circle(Vector3.new(sellAt.X, ringY, sellAt.Z), TrainingTiers.Sell.Radius, NEON_SELL)"),
        ("\tbb.LightInfluence = 0\n\tbb.Parent = anchor\n\tif UIStyle.Theme == \"Cartoon\" then",
         "\tbb.LightInfluence = 0\n"
         "\tbb.Enabled = plot:FindFirstChild(\"KKB_Pitch\") == nil -- batch B2: the Brick pitch shows owner and income on its own gate board (server/Plots); no floating board\n"
         "\tbb.Parent = anchor\n\tif UIStyle.Theme == \"Cartoon\" then"),
    ]),
]
for p, s in out:  # every file checked before anything is written: src is never left half patched
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
