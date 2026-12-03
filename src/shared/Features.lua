--!strict
-- FEATURE SWITCHES (batch AD1). Systems that are parked for now: their code and saved data stay, a flag only hides them and makes the
-- server refuse their requests. Flip a flag back to true to bring the system back.
local Features = {}

Features.Rebirth = false -- Belt Up: shrine, its neon ring, the belt chip on the HUD, the "White Belt" overhead tag, the Belt Up panel and remote
Features.DecorHouses = false -- decoration buildings of the start area (houses, village gates, drums, dummies, weapon rack); the Coach Dojo and the Equipment shop stay
-- ART STYLE of the start area and the training walls (batch B1b): "Brick" (style v2, templates built by tools\BuildBrick.lua) or "Cartoon"
-- (style v1). Going back: set "Cartoon" here and run tools\BuildBrick.lua with STYLE = "Cartoon" (lighting preset). When the Brick templates
-- are missing, the game falls back to Cartoon by itself.
Features.MapStyle = "Brick"
-- BRICK LANE (batch B2): the kick lane in style v2 (floor, banks, stands, spectators, zone gates, mark pillars, flags, lanterns, clouds).
-- Only used while MapStyle is "Brick" and the lane templates exist (shared/MapV2.brickLane); false = the Cartoon lane as before.
Features.BrickLane = true
-- BRICK TEXTURE SET (batch TX1): "v2" = rounded square studs with a crisp bevel, "v1" = the soft studs of batch B1b. The ids live in
-- shared/BrickTex. The textures sit on the templates saved in the place, so after changing this run tools\SwitchBrickTex.lua in Edit.
Features.BrickTex = "v2"
-- SECRET SHOTS (batch AF3s): the server rolls a rare kick tier for every accepted kick (shared/SecretShot). false = never rolled, the game
-- plays exactly as before; the owner's dev command /kk secret 1-4 still forces the next kick, to try it out.
Features.SecretShots = true -- batch G5 (03/12): on, the cutscene test passed
-- GATE BOARDS (batch AF4): false = a zone gate is only its two posts beside the lane (club colours on the posts); the sign board, the
-- beam and the slab across the lane are not built, so nothing stands above the lane. The club name of a new zone shows on the HUD
-- instead. Also switches off the gate smash and the "under or over the bar" rule of the AF1 flight. true = the full gate as before.
Features.GateBoards = false
-- GATE SMASH (batch GS1): a ball that flies into the sign board or the beam of a zone gate breaks it (client/GateSmash: picture and
-- sound on the kicker's device only, the distance is not touched). false = the ball passes through the gate as before. Needs GateBoards.
Features.GateSmash = false
-- GATE SMASH, SECOND LOOK (batch GS2, needs GateSmash): the broken part is replaced by a lattice of 2 x 4 / 2 x 2 bricks in its own
-- colours that tears open from the crossing point, thick shock rings, streaks and a light camera shake (client/GateBurst; needs the
-- template FXBrick4 of tools\BuildGateBricks.lua). false = the first look of batch GS1.
Features.GateSmashV2 = false
-- FLIGHT V2 (batch AF4): the ball flies real physics solved to the server distance (shared/FlightModel: launch angle by timing, drag,
-- bounces that lose speed, a roll), the trail is laid along the real path, and the server takes the show time of a kick from the same
-- model. false = the flight of batch AF1 (client/FlightPath) with the show time of KickSim.
Features.FlightV2 = true
-- KICK SYNC (batch AF5): the run-up, the hit-stop, the ball and the kick camera run from ONE render step (client/FrameClock), the
-- hit-stop lasts at least 4 rendered frames (3 at 30 frames per second), the camera shake starts on the contact frame, the kick pose is
-- written in the frame it belongs to, every camera smoothing follows dt, the landing shake follows the impact speed, and the trail is
-- wider. false = as batch AF4.
Features.KickSync = true
-- SLOW MOTION OFF THE FOOT (batch AF5, needs FlightV2): for 0.30 s after the hit-stop the picture runs slow and bursts away
-- (shared/FlightModel.launchTau), the camera swings behind the ball in the first half of it and then chases at a distance that keeps
-- the ball readable. The show lasts FlightModel.launchDelay(v0) longer; the server adds the same time. false = as batch AF4.
Features.LaunchSlowMo = true
-- CONTACT BEAT (batch K, needs KickSync and LaunchSlowMo): the moment the foot meets the ball is SEEN. The hit-stop lasts by timing
-- (Miss 0.10 s, OK 0.14, Good 0.16, Perfect 0.18, Chi special and secret shot 0.22; never under 6 rendered frames, 4 at 30 frames per
-- second) in the close-up, the camera then stays at the close-up for 0.12 s more while the ball leaves the foot in slow motion (the
-- kicker's finish pose is in the picture), and only then swings behind the ball. The slow motion lasts 0.42 s (before: 0.30) and starts
-- slower (35 studs/s). Numbers: shared/FlightModel.Contact and FlightModel.Launch (client/Tuning.Launch points at them); the server adds the same
-- extra time to the show. false = as place version 164.
Features.ContactBeat = true
-- LEAVE shrinks to the bottom right corner while the ball flies (batch AF5b, dropped before it was finished): off
Features.LeaveSmall = false
-- batch NB1: the ball flies one arc and stands still where it lands (no bounces, no roll); the landing is the climax.
-- off = the bounces and the roll of the version before (server and client read it through FlightModel)
Features.NoBounce = true
-- IMPACT FRAMES (batch NB2, needs NoBounce): a landing of impact level 4 or 5 gets one white frame, one dark frame with rays from the
-- landing point and speed lines at the edge of the screen for 0.2 s (client/ImpactFrames). Never with reduced motion. false = no screen beat;
-- the 3D part of the landing stays.
Features.ImpactFrames = true
-- LANE RULER (batch EL1b, shared/LaneRuler): the lane is drawn true to scale up to mark 5; every later mark takes 160 studs of lane, so a
-- far kick flies a readable arc (The Wall, mark 20, stands at X 2,892.42). Marks, gates, zones, the flight and the camera use the lane
-- position; every number on the screen is the real distance. false = the lane 1 : 1 as before (server and client read it through LaneRuler).
Features.LaneRuler = true

-- FAR HAZE (batch F1): the far end of the lane and the outer edge of the grass fade into haze of the sky colour (client/FarHaze sets
-- Atmosphere Density, Offset, Haze and Color while the game runs; the Lighting saved in the place is not changed). false = the
-- Atmosphere of the place as it is.
Features.FarHaze = false -- off: the tries of 03/12 gave a dark blue band at the horizon and a bluer grass close by (docs\AD1_log.md, F1)

-- SIDE WALLS (batch S1, needs BrickLane): a closed brick wall 120 studs high behind the stands of both sides, with a pillar in the club
-- colour every 160 studs (client/Stands), so the outer edge of the grass is never in the picture. false = open sides as before.
Features.SideWalls = true

-- ENDLESS LANE (batch EL1b step 3, uses the lane ruler): The Wall at mark 20 is gone, the ball flies as far as the kick carries it. The
-- marks, their rewards and the club zones go on past mark 20 (the ten clubs come round again: "BAMBOO VILLAGE FC II"); every 10th mark
-- is a big mark (record bonus x5; Gems once: 25, 60, 100, then 140). Mark 2,000 only caps the numbers. false = The Wall at mark 20.
Features.EndlessLane = true

-- BRICK REVEAL (batch G2): the footballer won by a kick is assembled from bricks beside the landing pit (client/RevealBricks), the cracks of
-- the pit glow in the rarity colour, and the camera cut to the own pitch (client/PitchCut) is not played. false = the Discovery scene and
-- the pitch cut as before.
Features.RevealBricks = true

-- TIER EFFECTS (batch G3): the equipped ball tier and Chi tier add their own pieces to the charge, the flight and the landing
-- (client/TierFX). false = kicks look the same for every tier, as before.
Features.TierFX = true

-- SECRET SHOT CUTSCENE (batch G5): a secret shot plays the SKY BICYCLE cutscene (client/SecretCutscene) instead of the normal run-up; the
-- server allows the kick SecretShot.CutSeconds more (minus the normal run-up). false = a secret shot uses the normal run-up.
Features.SecretCut = true

return Features
