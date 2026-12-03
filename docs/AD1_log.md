# AD1 log (started 2026-12-02 12:48 machine time, backup src_v3t_20261202)

## Done (about 13:45 machine time)
- New assets: KK3_KickZone 94747470949592 (pad 34 x 6, five chalk rings), KK3_AD1 75099776560951 (LaneFloor 2,000 studs, EquipSign, Pillar3), KK3_LaneBank rev b 112917253606378 (+ LaneBankLong), KK3_People rev b 83232947426926 (low-poly spectator rows), KK3_Zones rev d 104453388308470 (flags and lamps without outline).
- New files: shared/Features.lua, server/KickSpots.lua; patches tools/patch_ad1_a..e.py; Blender: build_ad1.py, edits in build_kick_zone.py, build_lane_bank.py, build_zones.py, build_people3.py.
- Tests: selftest 8/8, data test 18/18, /kk ad1test 14/14 (kick spots, hold-to-buy distance, BAG equip / unequip / swap, Belt Up refused), Play: ring entry + lock + mouse hold kick + aura colours + chase camera straight behind the ball + NEW tag + LEAVE; disc does not auto-buy, 0.3 s hold does nothing, 1 s hold buys; BAG opens with EQUIPPED cards; lane floor continuous (-140..20, 20..2020, 2020..4020); gates standing to 3,260 studs.
- Numbers at the kick spot (1 player, Studio): before 1,694 instances / 71.6k tris / 79 draw calls; after 1,197 instances / 66.2k tris / 81 draw calls. Peak during a power-400 flight (measured before the last cut of spectators and marks): 1,496 instances, 102k tris, 115 draw calls.
- Not reached / not checked: 60k triangle ceiling at the kick spot (66k); flight peak above the ceilings; BAG swap through the UI failed once (inner EQUIP button cleared the swap) -> fixed, not re-clicked; EquipSign moved onto the shop roof after the picture (position checked by number only); no picture of the ball landing; phone / touch input not tried; tools/BuildPlace.lua updated for the new packs but not run.
- Own choices: static lane tiles end at d = 20, long floor from 20, banks from 40; no zone ground tint on the long floor; pitch diagram kept inside the BAG; x2 / KICK button still usable; Features.Rebirth also removes the spot from MapKit.Spots; mark posts built 3,600 studs ahead (was 7,000).

## AD2 + AD3 (2026-12-02)
- AD2: client/WorldPrompt (new) + Stations: press F once on the yellow disc; green = buys (bounce), red = wobble + deny, grey MAX. Big bottom bar removed. ad1test 16/16 (2 new pad cases). Backup src_v3u_20261202.
- AD3 A: resetCamera() (FOV 70, Custom, Humanoid) on every kick exit + safety net; base FOV fixed 70 in BallSim / PowerFX / perfect. 6 kicks (2 normal, 2 Perfect, 2 Chi-full) all ended FOV 70.
- AD3 B: ball CastShadow on + blob shadow KKEBallShadow under the ball.
- AD3 C: Lighting ClockTime 10.5, GeographicLatitude -10 (sun 50 deg), ShadowSoftness 0.18, Ambient (80,80,110), OutdoorAmbient (120,125,160), EnvironmentDiffuseScale 0.35, Brightness 3. Before: 14 / -8 / 0.35 / (110,105,125) / (150,150,170) / 0.5. CastShadow back on trees + EquipSign, off on WallPillar. Kick spot: 68,684 triangles, 88 draw calls (was 66,200 / 81).
- Not seen: MCP captures show no cast shadows at all (also with the old sun), GlobalShadows true, character 18/18 parts cast; Studio quality Automatic. Lighting.Technology not readable through MCP. Owner to check by eye.
- selftest 8/8, data test 18/18, src = place 81/81. Backup src_v3v_20261202. Not saved.
## AE1 (2026-12-02)
- client/TrainFeel (new): side view (t 66 deg, R 14, h 2, FOV 58, right side on all 5 pitches by raycast), wall recoil 0.25 stud + 2.5 deg in 0.06 s, rest by 0.30 s, ring + 5 pooled chunks (Shard_Brick_2), 3D +XP pop, growth burst. Stations: camera, Level bar tween/flash/bump. Main script: FOV safety net skips training. Old per-hit dust() removed. Backup src_v3w_20261202.
- selftest 8/8, ad1test 16/16, data test 18/18. 60 fps measured in Play.

## AE2 (2026-12-02)
- client/UIBar (new shared pill bar), Level bar 20 units tall / 34% wide; STOP TRAINING pill 136x34 above the streak pill; UI Scale 0.6..1.4 (UILayout.userScale, metrics.b = auto x user; TeamUI root keeps 610 units of height so panels cap near 118%); server Settings.cleanScale + 1 write/s; ProfileSchema accepts settings.uiScale; data test 19 cases. slotBar centred. Selene 0 errors (4 old + 1 new fixed). StyLua only on the 2 new files (old files were never formatted). Backup src_v3x_20261202.
- Other bars (boss, chi, power meter, flight progress) not converted to UIBar yet.

## AF1 (2026-12-02): ball flight with height and swerve
- New client/FlightPath.lua (shape of the flight), Tuning.Flight (all numbers), BallSim uses it; BallTrail has two spin ribbons; chase camera lags in height and sideways.
- BallSim.Contact signal (ground / wall / stop) for AF2 and AF3; dev attributes KKE_LastFlight, KKE_LastContact, KKE_LastServerD.
- Gate crossbars: the ball dips under or hops over near a gate (Tuning.Flight.Gate*).
- Backup before the batch: backup\src_v3y_20261202.


## Batch B1b (2026-12-02): START AREA in art style v2 "Brick" (sample A)
- Switch: `Features.MapStyle = "Brick"` (src\shared\Features.lua). "Cartoon" + tools\BuildBrick.lua with STYLE = "Cartoon" brings back the old start area, walls and lighting.
- The start area is built at RUNTIME (it never was static in Workspace): server\BrickStart.lua (layout table, colliders) is called by server\MapBuilder.lua; server\Plots.lua puts the Brick pitch over the invisible Cartoon pitch (still PrimaryPart and collider); client\TrainingSpot.lua uses the Brick wall / pad / stall templates. Result in play: workspace.KKEMap.Brick_StartArea.
- Meshes: blender\brick\build_b1.py (+ kkb_common.soften) -> roblox_assets\brick\KKB_B1.fbx, asset 136762977611549, 30 pieces, 19,634 triangles. Templates: ServerStorage.KKB, ReplicatedStorage.KK_Training (KKB_TrainWall1..13), ReplicatedStorage.KK_MapV2 (KKB_UpgradePad, KKB_SellStall), built by tools\BuildBrick.lua.
- Lighting preset "Brick": Brightness 2.4, Ambient (150,152,165), OutdoorAmbient (185,190,205), EnvironmentDiffuseScale 0.2, EnvironmentSpecularScale 0.1, ShadowSoftness 0.45, KK_Grade Saturation 0.10 / Contrast 0 / white, Bloom 0.4 / 24 / 1.6, Atmosphere Density 0.2 Haze 0, flat sky decal 121830712347884.
- Measured on concept\brick\b1_wide.png (tools\kkb_measure.py): green lit_S 0.61 lit_V 0.91 shade_V 0.83; red lit_S 0.62; sky S 0.72 V 0.90.
- Still Cartoon: the lane (grass, banks, stands, zone gates, marks, The Wall), the Coach, shop items and price tags, player pads on the HUD, neon rings.

## AF2 - ground impact by strength (2026-12-02)
- Meshes: blender\brick\build_fx_impact.py -> roblox_assets\brick\KKB_FX_Impact.fbx (10 meshes, 495 triangles), asset 86563595305011.
  Templates: tools\BuildImpactFX.lua -> ReplicatedStorage.KK_ImpactFX (FXBrick1, FXBrick2, FXPillar, FXChip: stud recipe, never scaled;
  FXCrack, FXRing, FXDome, FXColumn, FXDust, FXDirt: white unit pieces scaled in game).
- Code: src\client\ImpactFX.lua (pool of 229 parts, 5 levels, roll trail, stop puff, /kk impact test); BallSim: BallSim.Live, BallSim.impulse
  (shake, FOV, hit-stop, camera linger), contact info + curl / world / direction; old touchdown dust only when nobody listens.
  Dev: /kk impact 1-5 (next kick), /kk impact test (20 in a row, result in workspace attribute KKE_ImpactTest).
- Level = marks the kick reaches (from the server distance): < 3: 1, 3-6: 2, 7-11: 3, 12+: 4; +1 Perfect, +1 Chi special, -1 Miss; later bounces -1.
- Added beyond the brief: camera linger (ImpactFX.Linger, seconds per level; false = off) and forward carry of debris, because the chase camera
  passes the landing spot in about 0.1 s at 130 studs/s.
- Tests: selene 0 errors; selftest 8/8; data test 19/19; ad1test 16/16 (needs a free pitch slot); impact test PASS (peak 226/229, parked 229/229,
  worst spawn 0.72 ms, worst update 1.23 ms). Pictures: concept\af2\impact_L1..L5.png, impact_L5_b.png.
- Backup before the change: backup\src_v4a_20261202. Patches: tools\patch_af2.py, patch_af2b.py .. patch_af2e.py.

## B2 phase 2 (2026-12-02): Brick kick lane
- 2a (saved v132): B1b fixes (keeper formation depth, pedestal height, ring heights on Brick pads, sell stall, old OwnerBoard hidden).
- 2b (saved v134, 17:41): lane in style v2 behind Features.BrickLane (now true). New client/BrickLane.lua; shared/MapV2.brickLane(), BankHeight 8;
  Stands (floor, banks, bank edge, stands, crowd rows, clouds), ZoneScenery (gate + club name by code, flags, lanterns), Lane (mark pillars +
  number by code, line flat on the floor), ImpactFX (no zone tint on the Brick lane), MapBuilder (d = 0 tile invisible), BrickStart (LaneApron,
  BankEnd + colliders). Assets: KKB_B1 rev b 134481137477606 (brighter red, bullseye tiers 5, 8, 9), KKB_B2 70814343380775 (20 meshes, 2,324 tris).
- Tests: selene 0 errors / 70 warnings; selftest 8/8; data test 19/19; ad1test 16/16; real kick 1,127 m through gates 1-4.
- Kick spot: down the lane 76 draw calls, 38,366 triangles; back to the base 44 draw calls, 40,002 triangles (Stats.Scene*).
- Pictures: concept\brick\b2_lane.png, b2_gate.png, b2_stands.png. Grass lit S 0.57 V 0.91, shade V 0.74-0.80.
- Still Cartoon: 33 zone props, The Wall + its posts and crane, Coach, Shop items and price tags, mountain backdrop.
- Backup before 2b: backup\src_v4c_20261202. Patch: tools\patch_b2b.py. Off switch: Features.BrickLane = false.

## B2c (2026-12-02): Brick lane small fixes
- Gate name fills the board (canvas 16 px per stud, TextScaled stops at 100 px); mark number big on top, distance below (club name dropped);
  start-area clouds use KKB_CloudB30 (BrickStart.Swap); BankEnd collision = eight 1-stud steps (walkable).
- Grass: lane floor vertex colours are laneA 72DD56 (S 0.61) / laneB 65CE4A (S 0.64), same palette family as grassA 68D94E (S 0.64). In b2_lane.png the
  nearest row measures S 0.61, rows further away S 0.56: the loss comes with viewing distance / grazing angle, not the palette. Kept.
- Sunlit red brick (Sell-side torii, wall5 capture): median V 0.90 (target 0.86).
- Kicks: 6 real kicks (54 m .. The Wall 20,577 m). Ball height when crossing gates: 2-17 at gate 1; 22 at gate 3 and 36 at gates 2 and 4 on two
  kicks = inside the board / beam band (board 22-28, gate top 38). Not fixed: design decision.
- Tests: selene 0 errors / 70 warnings; selftest 8/8; ad1test 16/16; data test 19/19. Backup: backup\src_v4d_20261202. Patches: tools\patch_b2c.py, patch_b2c2.py.

## AF3s (2026-12-02): secret shot system (code only, no cutscene)
- shared/SecretShot.lua: table of the 4 tiers (client: Tuning.Secret), pure roll(rng, scale), pick(enabled, forced, rng, scale), selfTest.
  Features.SecretShots = false. Server ReleaseKick picks the tier (one random number, rarest first), KickSim.resolveKick(st, ri, seed, secretTier)
  multiplies E next to the Chi special; result carries secretTier. Profile: stats.secret[1..4] (filled with 0 on old profiles, clamped to the kick
  count; schema version stays 5). Remote SecretNote (server -> all) for tiers 3 and 4. /kk secret 1-4|off|test.
- Client: SecretShotFX (banner, chat line), trail tint (BallTrail), level 5 impact (ImpactFX, already there), SecretCutscene.play frame.
- Tests: secret test PASS (1,000,000 draws: 10052 / 4095 / 1016 / 92 hits, all within 1.6 sd; off = 0); data test 20/20 (new case: secret book);
  fake secretTier sent on RequestKick / ReleaseKick / ReportKick ignored (result secretTier 0, E0 10); forced kicks tier 1-4; selftest 8/8;
  ad1test 16/16 (needs a free pitch slot, a free bench place and no kick in flight). selene 0 errors / 70 warnings.
- Backup: backup\src_v4e_20261202. Patches: tools\patch_af3s.py, patch_af3s2.py .. patch_af3s4.py.

## AF2s (02/12/2026, Save v142 at 18:33): dedicated ground impact sounds for levels 3, 4, 5
- New pack `pack_impact` (7.386 s): asset 115817601523978 (`KK_pack_impact`, moderation Approved, Use permission granted to universe 10780145320 through `PATCH /asset-permissions-api/v1/assets/permissions`). Sounds impact_l3 (0.80 s, vol 0.74, pitchVar 0.05), impact_l4 (2.50 s, 0.88, 0.04), impact_l5 (3.63 s, 0.96, 0).
- Files from the listening page were SHA-256 checked (wav f4e7fd3a...48ae, manifest 226737b7...8049). The page's manifest uses the ORIGINAL Vietnamese sound names and categories; the game uses the English ones since the v3 rename. So `audio\manifest.json` = the English manifest + the 3 new sounds and the new pack (`tools\af2s_manifest.py`, numbers copied, asserted equal for the 54 old sounds); the page's file is kept as `audio\manifest_source_af2s.json`, the previous manifest as `audio\manifest_before_af2s.json`.
- `SoundData.lua` regenerated: 57 sounds, 5 packs; the 54 old rows are byte-identical (`tools\af2s_compare.py`).
- `SFX.lua`: pool pack_impact = 3 voices; the pack is OPTIONAL (Ready does not wait for it, no warning); `SFX.loaded(name)`; `SFX.ground(level)` plays impact_l3 / l4 / l5 with manifest volume and pitch variation, or crack_brick / break_brick / boss_break (gain 0.9, wallFree) while the pack is not loaded; attribute `KKE_SfxGround` = level|name|event frame|Play frame|pack or fallback. `/kk sfx test` skips an optional pack that is not loaded.
- `init.client.lua`: the ImpactFX callback calls `SFX.ground(level)` for level >= 3 (levels 1, 2 unchanged). `ImpactFX.selfTest` now plays the sound with each of its 20 impacts.
- Tests: sfx status 8/8 ok; sfx test 57/57; kicks forced to level 3, 4, 5: Play on the event frame, volume 0.74 / 0.88 / 0.96, speed within pitchVar, regions as in the manifest; fallback (SoundId emptied): 12/12 calls played the old sounds, none silent; impact test PASS 3 runs (worst frame 21.7, 31.0, 28.0 ms); selene 0 errors; selftest PASS; ad1test 16/16; data test 20/20. Nobody has listened to the three sounds in the game.

## GS1 (02/12/2026, Save v144 at 19:25): the ball smashes the board or the beam of a zone gate
- Gate re-exported as split meshes: `blender\brick\build_gs1.py` -> `roblox_assets\brick\KKB_GS1.fbx`, asset 115087891840369; template rebuilt by `tools\BuildGateSmash.lua` (6 meshes: stud, tint, board, beamL/M/R). RUN IT AGAIN after `tools\BuildBrick.lua` (with the one-mesh gate the game still works: the gate only shakes).
- `client\GateSmash.lua` (new): pool of 40 pieces (FXBrick2 16, FXBrick1 12, FXChip 12) + 2 rings, made once (`workspace.KKE_GateSmash`, 42 children); `BallSim.onStep` hook; board y 21.5..28.5, beam up to y 34; parts come back after 2 s on the slowed show clock (weak device: 8 pieces, no ring, 0.5 s). Picture and sound on the kicker's device only; distance untouched. `Features.GateSmash = true`. `/kk gate <height>`.
- Tests: `/kk gate` 10 and 60 no trigger, 25 board, 32 beam, 36 no trigger (beam top 34: the brief's 36 passes over it). Real kick: beam of zone 4 smashed, flight 8.5 s, worst frame 19.7 ms, no new Instance from GateSmash, Output clean. selene 0 errors, selftest 8/8, ad1test 16/16, data test 20/20.
- Not seen: the ring in a picture, pitch rise over several gates, FOV bump. Backup `backup\src_v4g_20261202`, patch `tools\patch_gs1.py`.

## AF3v (02/12/2026, Save v146 at 19:31): secret shot pictures, trail colour
- `client\BallTrail.lua`: with a tint the ribbon body = tint x 0.55 and the head segments = tint (they were white and bloomed to white).
- Pictures `concept\af3\secret_t2.png`, `secret_t3.png`, `secret_t4.png` (window 2374x1112, not 16:9). Tier 3 trail cyan, tier 4 gold; OPEN: tier 2 (orange) still shows yellow after 2 rounds.
- First ground contact of secret kicks tier 2, 3, 4: level 5 with impact_l5 on the same frame. Second-player announcement not tested. `Features.SecretShots` stays false.

## BL1 (02/12/2026, Save v147 at 19:34): build line in Settings
- `client\SettingsUI.lua`: label `BuildLabel` under the last row, size 12, muted, 35% transparent: "Build Studio" in Studio, "Build v" .. game.PlaceVersion otherwise. No remote, nothing saved. Panel size unchanged (a first try with +16 height put the panel 7 px into the top bar strip at 140%).
- Tests (window 2374x1112): UI Scale 0.6 / 1.0 / 1.4: label inside the panel, below the rows, text fits, panel on screen. The "Build v" branch has not been seen (it only runs in a published game).

## GS2 part A (02/12/2026, NOT tested, NOT saved): second look of the gate smash behind Features.GateSmashV2 = false
- New `client\GateBurst.lua` (brick lattice 2 x 4 / 2 x 2 in the part's colours, tear from the crossing point, crooked bricks at beam ends, 2 rings to 30 studs, 10 streaks, pools 64 + 68 + 4 + 20 built in init); `GateSmash.lua` calls it when the flag is on and the gate is the split one (else first look); shake 0.3 x 0.7^(n-1) through BallSim.impulse. Patch `tools\patch_gs2.py`, backup `backup\src_v4h_20261202`.
- New mesh FXBrick4 (4 x 1 x 2): `blender\brick\build_gs2.py` -> `roblox_assets\brick\KKB_GS2.fbx`, asset 116841487200969, added to ReplicatedStorage.KK_ImpactFX by `tools\BuildGateBricks.lua` (run again after BuildImpactFX.lua).
- `BallTrail.lua`: an orange tint (secret tier 2) is drawn from (255, 96, 16), body at 45%. Plain kicks: same values as before.
- selene 0 errors / 70 warnings. Nothing has been played.

## LV1 (02/12/2026, tested in Play): LEAVE refused after a kick that reached The Wall
- Cause: BallSim shows a wall kick at >= 60% of launch speed, so the show ends about 2.4 s before the server's earliest report time (RUNUP + 0.85 x showTime - 0.2). The server dropped that early ReportKick, p.busy stayed true until the next kick: LEAVE answered "Wait for the kick to finish."
- Server (`init.server.lua`, `KickSpots.lua`): an early report is kept and settled at the earliest honest time (wall kicks: minShow = half the show time); sweep every 0.25 s settles a flying kick at settleAt or lockUntil + 3 s; LEAVE during a kick settles it at once (`KickSpots.onLeaveBusy`, paid once), next RequestKick refused until the left kick's earliest report time (`s.gate`).
- Client (`init.client.lua`, `BallSim.abort`, `GateSmash.restore`, `GateBurst.clear`): LEAVE shown during the flight; pressing it ends the show (camera, effects, hidden parts back); flight aborted 3 s past its show time. Patch `tools\patch_leave1.py`, backup `backup\src_v4i_20261202`.
- Tests: selftest 8/8, data 20/20, ad1test 16/16 (needs gym tier < 13 and a free pitch slot), 5 kicks with LEAVE after each, LEAVE in flight twice (paid once, re-entered and kicked again), /kk impact 5, /kk secret 1 (flag off). Not exercised: the 3 s expiry timers themselves, the "Not ready yet" gate message. During the result card the HUD is hidden as before: a tap closes the card, then LEAVE.

## AF4 (02/12/2026, tested in Play, saved as version 156 at 21:35): flight from one model, gate boards off, real ball shadow, squash by impact speed
- Flags: `Features.FlightV2 = true` (FlightModel solved to the server distance, BallSim show, server show time from the same model), `Features.GateBoards = false` (new), `Features.GateSmash = false`, `GateSmashV2 = false`, `SecretShots = false`. Ceiling = AF1 apex rule.
- Gate = two posts only: `blender\brick\build_gateposts.py` -> `roblox_assets\brick\KKB_GatePosts.fbx`, asset 131360635416094; templates KK_MapV2.KKB_GatePostL / KKB_GatePostR built by `tools\BuildGatePosts.lua`; `ZoneScenery.gateOf` uses them, no sign, no beams; `FlightPath` drops the gate dodge; `GateSmash` does nothing, `/kk gate` answers "Gate boards are off". KKB_ZoneGate untouched.
- Zone banner when the ball crosses a gate line: club main colour (lightened when dark), 1.2 s, at 25% screen height.
- BallSim: blob shadow removed, `ball.CastShadow = true`; squash s = clamp(|w| / 120, 0, 1), none under 12 studs/s, scaleY = 1 - 0.32 s^0.8, sides 1 / sqrt(scaleY), bottom pinned to the lane.
- Dev attributes on workspace: KKE_Pause, KKE_Probe (KKE_P), KKE_PauseAt, KKE_LastSquash, KKE_LastZoneBanner (plus KKE_LastModel, KKE_LastStopD, KKE_LastServerD).
- Tests: 8 real kicks (187 to 1315 and a wall kick), stop = server each time; selftest PASS; data 20/20; ad1test 16/16; LEAVE in flight paid once; selene 0 errors / 70 warnings. Pictures in `concept\af4` (tools\af4_pics.ps1). Not exercised: kicks near 100 studs (min OK kick 187), the 3 s expiry, secret cutscene time.

## AF5 (02/12/2026): kick probe, one frame clock, slow motion off the foot. Saved as version 161 (22:19), not published.
- Flags (shared/Features): `KickSync = true`, `LaunchSlowMo = true` (needs FlightV2). Both false = batch AF4 exactly. Others unchanged (SecretShots false, GateBoards false, GateSmash false, GateSmashV2 false).
- New: `client/FrameClock` (one BindToRenderStep at Camera+1 = 201, dt clamped to 1/20; without KickSync it is RenderStepped:Wait), `client/KickProbe` (owner only, `/kk probe on|off`, columns preallocated for 1200 frames, recorder at Last+1, summary b1..b8 and csv through the BindableFunction workspace.KKE_ProbeQuery while on).
- shared/FlightModel: `Launch = { H = 0.30, FirstSpeed = 180 }`, `launchS0`, `launchDelay(v0) = 0.75 H (1 - s0)`, `launchTau(v0, u)`; selftest checks the 5 values of the brief. The numbers live here and not in client/Tuning because the server needs them.
- Server: `res.flight.delay`, `minShow = T + delay`, `showTime = T + delay (+1.1 wall)`; the kick expires 3 s after that (measured about T + delay + 3, paid once).
- Client: run-up, hit-stop, ball and kick camera on FrameClock; hit-stop at least 4 rendered frames (3 under 45 fps), ball flat and camera shake from the contact frame; KickAnim writes the pose in its own frame; BallSim: picture time by launchTau, first flight frame drawn at once, swing camera (0.5 H) then chase at clamp(14 + 0.02 speed, 14, 60) with FOV 70..88, look height eased, every easing 1 - exp(-k dt), landing shake by impact strength; BallTrail2 width 1.5 x (0.55 + 0.09 level).
- Tools: `tools\af5_collect.py` (Studio log -> concept\af5\probe_summary.json, probe_*.csv), `tools\patch_af5_a.py`, `patch_af5_b.py`, `af5_pics.ps1`.
- Measured at 60 fps, quality Automatic (before -> after): sync at the contact frame worst 2..4 frames -> 0; foot flat 2..4 -> 4 frames; ball off screen before the chase 2..7 frames -> 0; smallest ball before the chase 0.02..1.74 % -> 1.36..3.59 % of the screen height; chase rotation p95 1.05..1.69 -> 0.38..0.82 deg/frame; 30 fps simulation foot flat 1 -> 2.
- Not solved in the 2 rounds: the swing turns 28..50 deg/frame at its peak; launch screen step up to 17 % (limit 12); the kicker is not in frame during the swing; in the first frames the ball is behind the LEAVE button and the distance text; the dust column of a landing hides the flat ball; under 20 fps the run-up runs slow (dt clamp), 1.93 s at 15 fps.
- Tests: selftest PASS (with the launch checks), data 20/20, ad1test 16/16, selene 0 errors / 69 warnings, 3 last kicks (154 Miss, 435 Perfect, wall 20568.5) stop = server, quick tap, 3 presses around the result card (2 kicks, 1 press closed the card), LEAVE and re-enter then kick. No kick near 100 studs exists (shortest 154).

## TX1 + AF6 (02/12/2026). Saved as version 164 (22:55), not published.
- TX1 (brick textures v2): NOT applied, the place still shows v1. Done: `tools\tex2.py` (SHA-256 103bc63c...c40e, sums 12902673 / 33265312 / 529441711), images in `roblox_assets\kkb2_*.png`, uploaded as 124192137178444 (stud colour), 82827899277134 (checker colour), 114584826127654 (normal), all Approved.
- New `shared/BrickTex` = the one table of brick image ids (sets v1 and v2, shared roughness 115027790081037); `Features.BrickTex = "v1"`; the five build tools (`tools\BuildBrick.lua`, BuildGateBricks, BuildGatePosts, BuildGateSmash, BuildImpactFX) read `BrickTex.current()` (patch `tools\patch_tx1.py`). Before TX1 the ids were only written in those five tools.
- Switching the place: `tools\SwitchBrickTex.lua` with TARGET = "v2" or "v1", run in Edit; it changed 128 maps (ReplicatedStorage 90, ServerStorage 38) on 64 SurfaceAppearances and back. Set Features.BrickTex to the same name.
- Why v2 is off: every SurfaceAppearance with v2 colour + v2 normal + the roughness map renders plain grey (no error in Output). The same two v2 images WITHOUT the roughness map render correctly, v2 colour + v1 normal too. The first load happened while the normal was still "Reviewing", so the texture pack Roblox baked for exactly that triple looks stuck. Ways out (not taken, both outside the brief): re-upload the normal (new id) or leave the roughness map out of the v2 set.
- Picture cameras (Play, HUD hidden): wall = camera (55, 8, 30) looking at (55, 8, 36); floor = camera (20, 5.4, 11) looking at (20, 0.2, 14). `concept\tx1`: tex_wall_before, tex_floor_before, tex_v2_grey_wall, tex_v2_test_pillar_no_rough.
- AF6 (launch angle styles), `shared/FlightModel`: `Styles` (floor angle per quality: cur 0.2 x5, mid 9/16/18/21/24, high 11/24/28/32/35), `MinAngle = 0.2`, `DefaultStyle = "mid"` ("cur" = version 161), `style(name)`, `ceilingFar(q) = 160 x ceil x HeightScale`, `plan(D, q, seed, opts, style)`, `show(..., style)`, `fuzz(n, seed, yield)`. Physics untouched. Patches `tools\patch_af6_model.py`, `patch_af6_wire.py`.
- Server: `states[player].flightStyle` (not saved), `res.flight.style`; the show time and the busy flag come from the plan of that style. Client (BallSim) draws the style it receives; unknown = default. Owner command `/kk flight`, `/kk flight cur|mid|high`.
- Tests: selftest PASS with 31/31 style check values, cur = version 161 6/6 (seed 12345, under 1e-6), fuzz 1000/1000; data 20/20; ad1test 16/16; selene 0 errors / 69 warnings. Real kicks (60 fps): server T = client show on every kick (4.953, 3.846, 7.572, 2.520), stop = server. 980 OK: cur 11.24 deg apex 43.8, mid 16.9 deg apex 64.0, high 23.78 deg apex 102.4.
- Probe, style mid: 980 OK / 435 Perfect / 3290 Chi special: off screen in chase 0 / 0 / 0, smallest ball 1.6 / 2.53 / 1.4 %, rotation p95 0.83 / 0.82 / 0.73 deg per frame, long frames 0. No camera number changed. The 435 kick left the frame for 1 frame during the swing (AF5 swing, not touched).

## K: contact beat (02/12, 23:17 to 23:58)
Owner 23:14: the flat ball on the foot was lost, the cut to the flight came too early. Root: AF5 removed the hold on the kicker (the swing and the release ran at once); AF6 did not change it.
- Features.ContactBeat (on; off = version 164). FlightModel.Contact: Hitstop by timing 0.10 / 0.14 / 0.16 / 0.18 / 0.22 s (Miss, OK, Good, Perfect, special), Base 0.06, HoldClose 0.12, BlendEnd 0.38. FlightModel.Launch with the beat: H 0.42, FirstSpeed 35.
- Server adds contactExtra(q) to the launch delay (same pure function as the client), so T server = T client.
- Client: hit-stop holds the flat ball on the foot (floor 6 frames, 4 under 45 fps), FOV -4 and back; after the release the camera stays near the close-up 0.12 s, then blends to the chase by 0.38 s; the follow-through of the kicker runs at the picture rate of the slow motion.
- Measured at 60 fps (flat frames / ms): Miss 7 / 118, OK 9 / 150, Perfect 11 / 183, Perfect + Chi 14 / 234. Version 164 was 4 frames, 67 ms. Ball in frame on every frame up to the chase; sync 0.
- selftest PASS, data test 20/20, ad1test 11/12 (bag test fails with a full bench 16/16; not re-run), selene 0 errors.
- Pictures concept\k1\: contact_0, contact_mid, release_3, handoff.

## AF5b: DROPPED (coordinator 23:52, owner 23:46: no more kick analysis tasks, new style "kick, fly, land, done")
- BallTrail2.lua and ImpactFX.lua put back to the state of version 164 (commit 82e1a40). The AF5b work stays in commit d1927d2 only.
- LEAVE shrinking in flight stays in the code behind Features.LeaveSmall = false. PowerBar: timing line and metres shown 0.3 s after the release (kept, used by the contact beat).
- TX1b part 0 (23:20): tests (a) stud v2 + normal v2 + rough, (b) stud v1 + normal v2 + rough, (c) chk4 v2 + normal v2 + rough: all three GREY after 60 s. Place stays on v1. No upload.

## NB1: one arc, the ball stands still where it lands (03/12, 00:16 to 00:40)
Owner 02/12 23:19: kick, fly, land and done (no bounce, no roll). Server distance rule untouched; picture and timing only.
- Features.NoBounce (on; off = the bounces and roll of version 172, checked with one kick: 5 hops, selftest 31/31 + 6/6).
- FlightModel: with NoBounce one hop to exactly D; far ceiling max(FarCap 280, FarSlope 0.07 x D) x timing factor; plan gets impactU, impactW,
  impactAngle, impactLevel (1 + steps 70/130/200/270 reached by the vertical landing speed), landingHold = clamp(0.40 + 0.0012 w, 0.45, 0.85).
  A kick into The Wall is aimed WallOver 26 studs behind the wall (DEVIATION from "keep the wall rule": one arc of the old rule met the wall 1500 studs up).
- selftest: 30 / 30 one-arc check values (23 flights, 7 level / hold); fuzz 1000/1000 (D 15 to 20,000).
- Server: show = T + launch delay + landingHold (0 on a wall kick). Display name "Bounce & Roll" -> "Technique" (Econ label, guide line, Dojo
  description "The ball flies 4% farther per level.", settings hint). Keys, numbers, prices, saved data untouched.
- BallSim: landing = one "ground" and one "stop" contact in the same frame, squash along the impact direction, sinks 25 to 35% of the radius in
  0.08 s, hit-stop 2 to 6 frames by level, back to 92%, camera drops beside the path and pushes in for landingHold. Flight under 1 s: no chase.
- ImpactFX.land: pit dragged back by the landing speed, chips fan ahead, rings of floor bricks pop / tilt / settle (1 ring level 3, 2 level 4,
  3 level 5), flat hollow dust ring, tall dust only level 4 and 5 after 0.14 s. Glow colour from ImpactFX.crackColor. Pool only, no new Instance.
- Kicks (D / angle / apex / T server = T client / level / hold): 144 Miss 10.71 / 8.7 / 0.600 / 1 / 0.461; 229.5 OK 16.77 / 21.2 / 0.933 / 2 / 0.498;
  979.8 OK 15.26 / 81.6 / 1.829 / 3 / 0.592; 2173 Perfect + Chi 24.06 / 297.8 / 3.495 / 5 / 0.766; wall 20568.5: T 8.754, apex 1874.8.
  Stop = server distance on every kick. data test 20/20, ad1test 16/16 (the test needs a free pitch slot, 2 free bench places, gym tier under max).
- NOT done: slow motion of the picture at the landing (level 3+); result card timing not measured; pictures at 16 fps (Studio in the background).
- Pictures concept\nb1\: side_980, land_1, land_hold, strong_land, dojo_technique.

## NB2 (03/12, about 00:36 to 00:55, PC clock): the landing reads better (coordinator brief 00:45, owner asleep)
- Trail: fades and thins in the last 0.25 s before the landing, hidden once the ball stands (BallTrail2 update has an 8th value `vis`).
- Dome of level 4 and 5: thin shell (transparency 0.95) gone in 0.25 s + a bright neon ring that runs out over the floor; dark pit bottom
  centred under the ball; cracks start 2.1 studs out and none runs towards the camera; energy column of level 5 stands 7 studs ahead of the ball.
- Slow motion of the picture at the landing, level 3+: 0.35 x for 0.18 / 0.24 / 0.30 s real (BallSim.landRate; ImpactFX pieces and the ball's
  squash follow it). Client only, the hold lasts the same real time, server numbers untouched.
- Level 4 and 5: client/ImpactFrames (Features.ImpactFrames = true): 1 white frame, 1 dark frame with 16 rays from the landing point, 22 speed
  lines at the screen edge for 0.2 s; camera knocked back 0.07 s, then the push-in. Nothing with reduced motion.
- LEAVE hidden while the ball flies and during the hold (init.client: ballFlying), back with the result card.
- Tests: selftest PASS, fuzz 1000/1000, data test 20/20, ad1test 16/16 (after the usual prep: 3 bench cards sold, pitch slot 1 emptied),
  selene 0 errors, no CreatorError. Kicks: Miss 144 (T 0.591, level 1), OK 979.8 (T 1.876, level 3), Perfect + Chi 2173 (T 3.532, level 5);
  stop = server distance on all three.
- Weak points: the white and dark frames were not caught in a picture (only the speed lines, in strong_land); a white cone of another effect
  still sticks out of the ball at the end of the hold (strong_hold); land_980 was taken before the crack gap; Studio in the background (16 fps).
- MCP note: start_stop_play got stuck ("Start play hasn't finished yet") after a start sent during a stop; Play was started with
  StudioTestService:ExecutePlayModeAsync from Edit instead.
- Pictures concept\nb1\v2\: land_980, strong_land, strong_hold.

## EL1b lane ruler (03/12, about 00:55 to 01:04, PC clock), Features.LaneRuler = true
- shared/LaneRuler (pure): K = Econ.MarkK = 240, 1 : 1 up to mark 5 (D5 492.421875), then 160 studs of lane per mark, MaxMark 2000.
  markIndex, markDistance, toLane, toReal, markX; lane(d, world) / real(x, world) are what the game calls (identity while the flag is off;
  other worlds: the marks keep their lane place). Econ: MarkFirst / MarkStep / MarkK (wallD reads them, same numbers), zoneOfMark, roman,
  clubTitle. /kk selftest: "lane ruler 108 / 108".
- Through the ruler: mark pillars and The Wall (client/Lane: wall at X 2,892.42), zone starts and gates (ZoneData.startOf, so ZoneScenery,
  ImpactFX zone tint and GateSmash follow), the flight on server and client (FlightModel.show gets the lane distance and lane reach; BallSim
  converts the server legs once, a rebound keeps its length in studs), camera, pit, trail (they already used lane coordinates).
- Real numbers on the screen: running metres, next-mark line, progress, speed (real studs per second, shortened from 10,000), mark signs,
  result card, BEST. UIStyle.num / VirtualDistance.fmt: suffixes to Dc (1e33), then 1.59e196; never nan / inf; metres never negative.
- /kk dist <studs>: the server forces the reach of the typer's next kick once (KickSim.resolveKick 5th value); The Wall still stops it.
- Kicks (real D: lane X at the stop / server T / angle / apex): 980: 858.28 / 1.732 / 15.38 / 73.1; 5,000: 1,903.33 / 2.601 / 15.47 / 164.7;
  8,983: 2,308.72 / 2.879 / 15.41 / 201.6; wall (30,000 forced): flies to the wall at 2,892.42 in 3.176 s, apex 252.0 (before the ruler:
  8.754 s, apex 1,875), rebound stop 20,568.6 = server 20,568.5. Stop = server distance on every kick. Brief values for comparison (no
  variation): 16.00 / 76.5 / 1.77; 169.6 / 2.64; 205.7 / 2.91.
- Tests: selftest PASS, fuzz 1000/1000, data test 20/20, ad1test 16/16 (prep: 3 bench cards sold, pitch slot 1 emptied), selene 0 errors,
  no CreatorError. Flag off, 1 kick: stop X 979.86 = real (lane 1 : 1 as before); flag back on (not played again after that).
- Kept / not done: the wall kick still aims 26 studs behind the wall (FlightModel.WallOver; it works on the lane too); zones are still
  the table of 10 (zoneOfMark and Roman club names are there and tested, used once The Wall goes); only 4 kicks instead of the 5 of the
  brief (187, 492, 600 not kicked: they lie in the 1 : 1 part); pictures mark5_join, far_9000_apex, far_9000_side not taken; test profile
  not restored (cards sold by the test prep, Cash and cards from the kicks).
- Pictures concept\el1b\: wall_new_place (ball in flight at real 9,172 m, marks 16 to 19 evenly spaced, The Wall ahead), wall_result_card.

## TX1b part 0 again (03/12, 01:05): why the v2 triple shows wrong
- Fresh clones in Edit, new SurfaceAppearance each, 40 s wait. Studio Output:
  "Failed to load Workspace.KKE_TexTest.T_a.SurfaceAppearance. PBR textures may not be visible in game." and the same for T_c.
  (a) stud v2 124192137178444 + normal v2 114584826127654 + rough 115027790081037: FAILED TO LOAD.
  (c) chk4 v2 82827899277134 + normal v2 + rough: FAILED TO LOAD.
  (b) stud v1 86702431349468 + normal v2 + rough: loads (no error; it was grey in the first test, so that one has cleared).
- So it is not only a stuck first join: colour v2 + normal v2 + rough together still fail, while colour v2 + normal v1 + rough and
  colour v2 + normal v2 without rough load (earlier tests). Source files: kkb2_stud_color and kkb2_chk4_color are 1024 x 1024 RGBA 32 bit
  (alpha channel), kkb2_stud_normal 1024 x 1024 RGB 24 bit.
- Place stays on v1 (0 SurfaceAppearances use a v2 id). Test parts removed. No upload tonight.
- TX1b WAITING_UPLOAD 01:07 (part 3, the one-pixel normal v2b, needs the owner's go-ahead for the upload; not started)
- v1 sources for comparison: kkb_stud_color / kkb_chk4_color 1024 x 1024 RGBA 32 bit, kkb_stud_normal 1024 x 1024 RGB 24 bit (60 KB; v2 normal is 1.4 MB), kkb_rough 16 x 16 RGB 24 bit (the one map that is not 1024; my guess for the next test: a 1024 rough map with the v2 pair).

## EL1a: the sides of the lane stand ready up to The Wall (03/12, about 01:20)
- Tuning.Lane = { ViewAhead = 4000, ViewBehind = 240, FarShadow = 600 } (client/Tuning): one number for stands, crowd, flags, lanterns, zone
  props and clouds. Segments per side = ceil(4240 / 40) = 106 (before: 10). Same rule by position for near and far segments.
- On the lane ruler the whole lane (The Wall at X 2,892) fits in the view, so the conveyor is laid out around the kick spot ONCE and does
  not move during a kick (Stands.viewZ). Nothing stands behind The Wall. Without the ruler the conveyor follows the ball as before.
- Build: first 10 segments at once, the rest in slices of 4 ms per frame; first layout also 4 ms per frame. Measured: 1.22 s from start to
  "everything built and placed" (workspace attribute KKE_StandsBuildMs = 1220). NOT wired: holding the scene transition up to 1.5 s (the
  build ends long before a player can reach the kick ring; Stands.ready is there for it).
- ZoneScenery: no Destroy any more (trimPool and the pool cap removed), props have 3 size classes (0.95 / 1.1 / 1.25) set when cloned, pool
  key = name @ class, no ScaleTo on placement, the list of a slot is reused; all 10 zone gates are built at the start (hidden).
- Far = cheap: stands farther than 600 studs from the camera cast no shadow (property switch only); crowd animation range stays 240.
- Mountain backdrop: stands behind The Wall on the lane ruler. Clouds: 29, laid over the whole view.
- Item 5 (end of view / far haze): NOT done. Atmosphere and Lighting are off limits (standing rule of the owner); no far_before.png
  measurement either. Features.FarHaze does not exist.
- Test (Play, version 182 + this change): selftest PASS (fuzz 1000 / 1000, lane ruler), data test 20 / 20, ad1test 16 / 16 (after the usual
  profile prep), selene 0 errors / 69 warnings.
  kick 100 (T 0.759): stop 100 = server 100; kick 980 (T 1.786): 980 = 980, X 858.28; kick to The Wall (/kk dist 30000, T 3.815):
  20,568.6 vs server 20,568.5, X 2,884.32.
  During each kick: instances added to KKEScenery 0, removed 0, segments switched on inside the view 0 (KKE_StandPopIns never set),
  longest frame 31.9 / 29.7 / 29.7 ms, average 60.0 FPS (Studio, this PC; no before/after FPS comparison was run).
  Stands shown: 144 (72 segments x 2 sides), from X 60 to X 2,900.
- Pictures: concept\el1\spot_view.png, chase_mid.png (ball at X 1,311, paused), far_end.png (camera at X 2,450 while the ball is at 1,311).
  far_before.png was not taken.
- N2b (same Play): BallSim calls power.finish() in the landing hold; ImpactFX pit has a rim of earth bricks and a shorter trench. Ran without
  errors on the three kicks; NOT checked in a picture.
## PK1: private kick scene + notices (03/12, about 01:30)
- Server (server/KickSpots): Player attribute KickScene = true while the player holds a kick spot, false after LEAVE, death, respawn; the
  character is then in collision group "KickScene" (no collision with "KickScene" and with "KKEChar" = every player character). Several
  players may hold the SAME spot: the "This kick spot is taken" check and the workspace attributes KickSpot<i> are gone.
- Server (server/Notices, new): text built on the server; remote "Notice" only goes server -> the OTHER clients, after the ball has landed.
  Every secret shot: "<DisplayName> landed a SECRET SHOT: SKY BICYCLE (1 in 100)!"; else the highest 10th mark or mark 5 reached for the
  first time: "<DisplayName> reached Mark 20 (20.6K studs)!". One notice per player in 20 s. The old tier 3 / 4 chat line (SecretNote) is
  not fired any more.
- Client: client/PrivateScene (new) hides every other player when that player or I have KickScene (LocalTransparencyModifier fade 0.25 s,
  name tag, BillboardGui, particles, trails, beams off, sounds volume 0, later parts too, 3D puff from VfxKit at vanish and return, nothing
  per frame when idle; my own change dips the picture for 0.25 s). client/NoticeCard (new): card at the top for 3 s, at most 3 waiting, and
  a system chat line.
- Tested in Play with ONE player (data read through MCP):
  enter spot: KickScene true, root in group "KickScene"; LEAVE: false / "KKEChar"; death and respawn: false / "KKEChar".
  KickScene set to true by the client: the server still reads false. Groups: KickScene x KickScene and KickScene x KKEChar do not collide.
  Notice fired by the client (FireServer): no card (nothing listens). Server notices to this client: cards shown one after another, the 5th
  of a burst dropped, a number and a 200-character text refused.
  Kick with /kk secret 1: KKE_NoticesSent 1, text "odds_capy landed a SECRET SHOT: SKY BICYCLE (1 in 100)!"; a second secret kick within
  20 s: dropped (KKE_NoticesDropped 1).
  selftest PASS, data test 20 / 20, ad1test 16 / 16 (cases "enter in the ring" and "leave frees it" now check KickScene and the group).
- NOT tested: hiding another player and the puff (needs a second player; a fake rig is not a Player, so it would not run this code), two
  players in one ring, the look of the card (it sits under an open panel: DisplayOrder 40). No pictures in concept\pk1.
## TX1c: brick texture set v2 switched on (03/12, 01:33)
- Owner in the thread (relayed 01:24): "Upload texture moi lun di". Uploaded 1 image: kkb_rough_1024 (1024 x 1024 RGB, value 128 as the
  16 x 16 map) = 80194431513076, Approved. It is NOT used: it made no difference.
- Finding: the "Failed to load ... SurfaceAppearance" of the v2 triple is NOT steady. Test 1 (fresh parts): stud v2 + normal v2 + rough 1024
  failed, chk4 v2 + normal v2 + rough 1024 loaded. Test 2 (six fresh parts, both colour maps, with the 1024 rough and with the old 16 x 16
  rough): all six loaded, no message. So it is not the size of the rough map; the cause is not known (a load that sometimes fails).
- kkb2_stud_color is an OVERLAY map (AlphaMode Overlay, alpha almost 0 on the flat part): it cannot be saved without alpha. Step 2 of the
  brief (RGB re-export) not done; no further upload. Two stray test files are left in roblox_assets (kkb2_stud_color_rgb.png,
  kkb2_stud_normal_rgb.png; deleting was refused): not uploaded, not used.
- Switched: Features.BrickTex = "v2", tools\SwitchBrickTex.lua logic run in Edit: 128 maps changed. 60 s in Edit: 0 "Failed to load".
  Play: 1,618 SurfaceAppearances in workspace, all on the v2 colour ids, 0 on v1; 0 "Failed to load" lines in the Studio log;
  selftest PASS, data test 20 / 20. Picture: concept\tx1\v2b\start_area_v2.png (studs coloured, not grey).
- Risk: because the failure came and went tonight, a client may still get grey bricks now and then. Going back: Features.BrickTex = "v1"
  and tools\SwitchBrickTex.lua with TARGET = "v1".
## H1: the ball flies lower (03/12, about 01:40)
- Owner (relayed 01:24): the ball flies too high, the edge of the map comes into view. shared/FlightModel (server and client, same
  function): NearCap = 60 (was 160), FarCap = 70 (was 280), FarSlope = 0.02 (was 0.07; it only matters beyond X 3,500, the lane ends at
  X 2,892), ImpactSteps = 70 / 130 / 150 / 165 (was 70 / 130 / 200 / 270). No new physics. The distance, the rewards and the server rules
  are not touched; the show time follows from the same function.
- Side blocks (measured): KKB_Stand40 is 40 x 15.5 x 14.25 on a bank 8 studs high: its top is 23.5 studs over the lane. Half lane width to
  the stands about 62.5. The grass tile of a segment is 300 studs wide (150 to each side). The stands were NOT made higher.
- Before -> after (style mid): kick 980 (X 858): apex 76.5 -> 63.0, T 1.77 -> 1.61 s. Kick 5,000 (X 1,903): apex 169.6 -> 63.0,
  T 2.64 -> 1.61 s. The Wall (X 2,892): OK 252 -> 63.0, T 3.22 -> 1.61; Perfect 322 -> 80.5, T 3.63 -> 1.82; special 364 -> 91, T 3.86 -> 1.93.
  A medium kick is unchanged (428: apex 38.1, 187: 19.1). Launch angle at The Wall is now 4 to 6 degrees (was 16 to 22).
  Every kick beyond about X 850 now takes the same 1.6 to 1.9 s in the air.
- Impact level: OK far kick 3, Perfect far kick 4, special / secret 5 (before: by distance, 4 from X 1,900, 5 at The Wall for any timing).
- Chase camera (recorded per frame in Play): highest camera position 67.7 studs on all three kicks (before, at X 1,311 of a wall kick:
  353.7), look angle between 0.5 and 22 degrees down. Camera rules not changed.
- Test: 980 = 980, 5,000 = 5,000, The Wall 20,568.6 vs server 20,568.5 (OK and Perfect); selftest PASS (check values updated; fuzz
  1000 / 1000 three times in Play, 5,000 / 5,000 in Edit), data test 20 / 20, ad1test 16 / 16, 0 errors, 0 "Failed to load".
  First try (FarSlope 0) failed the fuzz 999 / 1000 at D 19,890 (far outside the lane); fixed with FarSlope 0.02 and the same slope on the
  near ceiling.
- Still open: in the picture (concept\h1\wall_approach.png, ball at X 1,900) the outer edge of the grass (150 studs from the lane) is still
  in view on both sides with sky behind it; far haze is not made (Lighting is off limits until the owner says so himself).- Detail check through MCP (03/12, 01:45, short): asset 203785492 ("Asset type does not match requested type") is not referenced by any
  property or script of the place (workspace, ReplicatedStorage, ServerStorage, StarterGui, StarterPlayer, Lighting, SoundService): it
  most likely comes with the avatar of the test account. KKB_ templates: 42 meshes, 2 without SurfaceAppearance and texture (not looked at
  further). Unanchored loose parts in workspace: 0. StreamingEnabled false (nothing at the lane sides can stream out). Flags: BrickTex v2,
  NoBounce, ImpactFrames, LaneRuler, ContactBeat on; SecretShots, Rebirth, GateBoards off. NOT checked: objects off the grid or overlapping,
  colours against the palette, animation keys (KickData, stance), assets "not authorized". Saved as version 190.
## F1 - F4 (03/12, about 01:50 - 02:00)
- F2 far kicks fly longer (shared/FlightModel, server and client): a flight whose apex sits on the far ceiling is played slower by
  1 + 0.45 x (X - 850) / (2,892.42 - 850), clamped (plan.slow; the same arc, speeds divided by the factor). Apex unchanged (63 .. 91).
  Impact level and landing hold stay those of the real arc. Table (style mid, OK timing; T before H / after H / now):
  X 858 (980): 1.77 / 1.61 / 1.61 s; X 1,903 (5,000): 2.64 / 1.61 / 1.98 s; X 2,309 (8,983): 2.91 / 1.61 / 2.13 s;
  The Wall OK: 3.22 / 1.61 / 2.33 s (show to the wall face 2.30); Perfect: 3.63 / 1.82 / 2.64; special: 3.86 / 1.93 / 2.80.
  Play: 980 = 980 (T 1.611), 5,000 = 5,000 (T 1.983), The Wall 20,568.6 vs server 20,568.5 (special, T 2.766, level 5).
  selftest PASS (check values updated, fuzz 1000 / 1000; 2000 / 2000 in Edit), data test 20 / 20, ad1test 16 / 16, 0 errors.
- F1 far haze: client/FarHaze + Features.FarHaze written, flag left OFF. It sets Atmosphere Density and Haze at run time only (the place
  Lighting is unchanged: Density 0.2, Haze 0). Three tries, measured in pictures from the kick spot (average colour R,G,B):
  place values: near grass 123,222,101; far end of the lane 104,212,196; sky at the horizon 64,192,231.
  Density 0.33 Haze 1.5: near grass 118,219,116 (blue +15%), far end 44,178,215, horizon 25,167,230 (a dark blue band).
  Density 0.27 Haze 0: no visible change. Density 0.30 Haze 0.8: near grass 120,221,107 (blue +6%), far end 73,196,207, horizon
  46,182,230 (band still darker than the sky). None meets "sky colour, near scene within 5%", and haze cannot hide the outer grass edge
  150 studs beside the camera. Pictures: concept\el1a\haze_spot.png (0.33 / 1.5), haze_try_d030_h08.png. No backdrop band was built.
- F3 scene transition hold of 1.5 s: dropped. The sides are built 1.22 s after the client starts; a player cannot be on a kick spot
  before that (data load and the walk to the ring take longer). Stands.ready exists if it is ever needed.
- F4 detail check (MCP): the 2 KKB_ meshes without texture are Neon light parts (KKB_MarkPillar__neon_FFFFFF, KKB_Lantern6__neon_FFE14A):
  intended, nothing to fix. Flags as expected except FarHaze (off, see F1). NOT checked: pieces off the stud grid or overlapping (the map
  models in workspace are not named KKB_ / KK2_, the query found none), colours against the palette, animation keys of KickData and the
  stance.
## 03/12 night: batch S1 - S3 (place versions 193 and 196)
- S1 SIDE WALLS (Features.SideWalls, client/Stands): no tall wall mesh exists in the kit, so the wall is the existing piece KKB_LaneFloor2000
  standing on its long edge (quarter turn about the lane axis, not scaled): 120 studs high, inner face at x = +-88 (stands end at 78.25),
  2,000 studs per piece, on the same conveyor as the lane floor (4 pieces per side), tinted darker (150, 170, 205). Rhythm: a pillar of three
  stacked KKB_GatePost pieces (102 studs, club colour of the zone) every 160 studs on both sides. No collision, no shadow, no new upload.
  +880 instances (8 wall models, 168 post models). Numbers of 3 kicks (980, 5,000, wall): camera height at most 68.4 (wall top 120),
  camera |x| at most 25.7 (wall at 88), camera z 3 .. 2,888 (wall from z = 40 on): every sight line to the side meets the wall. Longest frame
  30.6 - 34.7 ms. NOT covered: the start area before z = 40 (kick spot looking sideways still shows the open grass there); no zone colour
  band on the wall face itself (one mesh per 2,000 studs), only the pillars carry the club colour. Pictures: concept\s1\start_view.png,
  landing_side.png (the capture came after the landing, there is no mid-flight chase picture).
- S2 ENDLESS LANE (Features.EndlessLane, EL1b step 3; brief el1/el1b_night.txt, SHA-256 checked). Econ.WallCount is 2,000 with the flag
  (Econ.LastWall = 20 kept for old profiles). Changed from a table to a formula or a round-robin index:
  Econ.recordBig (every 10th mark x5), Econ.gemsOfMark (25 / 60 / 100 / 140 from mark 40 on; normal marks 2 as before), Econ.clubOf and
  Econ.clubOfMark (ten clubs come round again), ZoneData.zoneAt (ten scenery zones come round again) + ZoneData.fullZoneAt, zone gates
  (20 pooled models, model = (zone - 1) mod 20 + 1), the club banner (Econ.clubTitle: "BAMBOO VILLAGE FC II"), HUD pips (the 20 marks
  around the farthest one). KickSim: no "wall" result, distance capped at mark 2,000, Cash capped at 1e300 (never infinite or NaN).
  ProfileSchema: best and card.broke 0 .. 2,000 (through Econ.WallCount), bestM up to 1e200; the v3 migration keeps the literal 20. No
  field added or removed, save version unchanged. FlightModel: time in the air capped at 3.2 s (MaxShow). Rebirth (off): condition is
  always false with the flag ("needs a new condition"). Lane: mark 20 is a normal pair of pillars, marks are looked up by range; Stands:
  no end of the stands, the conveyor follows the ball, mountains behind the far end.
  Strings: "Mark n" instead of "n/20"; "BEST x · NEXT: MARK n  d" instead of "... · The Wall at d"; PowerBar "Mark n in d" for every mark;
  dev text of /kk dist. Left as they are (never shown with the flag): the two THE WALL banners, the Belt Up texts, the coach text at mark 2,000.
  Things that had an end and now have none: stands / crowd / bank edge (shown up to The Wall), mark pillars (20), zone gates (10), mountains.
  Kicks with /kk dist (D, stop X, T, HUD): 980 -> 858.28, 1.61 s; 9,000 -> 2,310.04, 2.12 s; 193,631 -> 4,492.42, 2.64 s, best 30, Gems
  +118 (9 x 2 + 100), the same kick again +0; 1e9 -> 10,621.8, 3.20 s, best 68, "BEST 1.00B m · NEXT: MARK 69  1.17B m", banner
  "ALPINE EAGLES IV". Server and client distance equal in all. selftest PASS (V5 has an endless branch), data test 21/21 (new case:
  best 2,000 kept, 2,001 -> 2,000, -3 -> 0, NaN -> 0, infinity -> 2,000; best 45 / 5.5e6 studs save and load), ad1test 16/16.
  Flag off: selftest PASS, /kk dist 30000 stops at 20,568.6 with The Wall standing, T 2.30 s (as version 191).
  Known limits, only for kicks past about mark 30 (lane X 4,500): the arc rises above 91 (1e9: camera height 196, over the 120 wall),
  marks and zone props are created during the flight (scenery 4,765 -> 5,883 descendants, longest frame 49 ms), the far end of the
  sides (4,000 studs ahead) moves with the ball. Not done from the brief: /kk probe run, pictures mark5_join / gate_round2 / hud_far
  (one picture: concept\el1b\old_wall_gone.png), leaderboard value, tutorial text check beyond a search for "The Wall".
  Test profile after the tests: best back to 20; Gems 290 -> 1,309 (first-time marks 21 - 68, and /kk gems ADDS: my "restore" added 290);
  BestM 1e9; five bench cards sold, pitch slot 1 emptied for ad1test.
- S3 detail check (MCP, numbers only, nothing changed). The map is built by the server at run time (workspace.KKEMap.Brick_StartArea, 73
  pieces; KKEPlots.Plot1-5). Not tilted: all. Floating: only the 7 clouds. Edges off the whole-stud grid: KKB_KickPad (z edge 0.50),
  KKB_Shop (x edge 92.70), KKB_Dojo (x edge -108.70), KKB_Pitch of the 5 plots (z edge -38.50). Overlap: KKB_Dojo and one KKB_Lantern6
  share 1.3 x 10 x 2 studs of bounding box. Animation (KickData, _Perfect, _Weak: 92 samples at 30 fps, sampled, so no key times): all
  quaternions unit length, travel never goes back; the right ankle turns 147 and 159 degrees within one sample at 0.50 s and 0.60 s
  (run-up) in all three takes: looks like a flip of the foot, to be checked in the .blend. Not checked: feet against the pitch surface.

## 03/12 night: batch P1, clean-up after S1 - S3 (place version 199)

- Side walls (client/Stands): a darker base band up to 40 studs (KKB_SideWallBase, tone 95,110,150) in front of the wall body (150,170,205); the white
  trim is the top of the standing floor piece. Tone by club zone: not done (the pillars carry the club colour).
- Start area closed: two outer walls at x = +-172 from z -960 to 1040 and one back wall at z -138 (the back cliff reaches z -136).
- Flight (shared/FlightModel): ApexMax = 100 under EndlessLane; the solved arc is scaled down in height only (plan.yScale), distance and time
  untouched. Measured: kick 1e9 and 1e12 camera max height 105.6 (wall 120). Selftest "one arc" compares against min(old apex, 100).
- Prebuilt: mark records are pooled (client/Lane), zone props prewarmed 6 per kind and size (ZoneScenery.prewarm), spare marks built at begin.
  Instances created in a far flight: 1,118 before, 522 after round 1, 91 - 144 after round 2 (flags, lanterns, some props).
  Longest frame 34.0 - 35.4 ms on far kicks; a normal kick with 0 instances created gave 38.8 ms once, so the rest is not instance creation.
  Limit "under 34 ms" NOT safely met; two rounds used, left as it is.
- Dojo lanterns moved from x -108.5 to -106.5 (out of the Dojo block). Off-grid edges of KickPad, Shop, Dojo, Pitch left as they are
  (trigger zones and neon rims would shift).
- Kick animation, right ankle 147/159 degrees at 0.50/0.60 s: REAL flip in the Blender source (kick_vfx_v4.blend, action Additive_Body_v4,
  RightFoot quaternion w 0.965 -> 0.197/0.072/0.087 -> 0.97 at frames 16 - 18). Not a conversion error; data not changed. Fix belongs in Blender.
- /kk gems n now SETS the amount (help: "cash n (adds) · gems n (sets)"). Test profile back to best 20, Gems 290.
- Tests: selftest PASS, data test 21/21, ad1test 16/16, kicks 1e12 (X 15,574.85 = server) and a normal kick. Picture: concept\p1\start_side_wall.png.

## 03/12 night: batch SH1, the Shop sells the ball and the Chi only, no boots (place version 201)

The owner (02/12, 20:01): buying the ball and the aura is enough, no boots.
- Tables before (shared/Econ): boots x1 / 1.25 / 1.6 / 2.0 / 2.6 / 3.4 / 4.5 for 0 / 500 / 8K / 120K / 1.5M / 20M / 300M;
  balls x1 / 1.2 / 1.45 / 1.75 / 2.1 / 2.6 / 3.2 for 0 / 1K / 15K / 200K / 2.5M / 30M / 400M. Equal to the brief, so the change went ahead.
- Now Econ.Balls = { name, power (old boots), mult (Cash, as before), price (sum) }: 0 / 1.5K / 23K / 320K / 4M / 50M / 700M. Econ.Shoes is gone;
  Econ.power(level, ball) and KickSim read the equipped ball. The brief names shared/ItemData as the source: that file is the generated mesh
  table, the numbers live in shared/Econ.
- Saved form v5 -> v6 (server/ProfileSchema): ownBall = max(ownShoe, ownBall), that ball is equipped, shoe / ownShoe dropped, no Cash back.
  Broken boots values count as 0. Runs once (v6 profiles are not touched again). The real store was not touched from Studio.
- Server: Shop knows "ball" (Cash) and "aura" (Gems); "shoe" or any other kind is refused ("Invalid.", nothing changes) and every request
  now counts for the 0.2 s rate limit; NaN tier refused. /kk shoe removed. Rebirth (still off) has no boots left. Attributes Shoe / OwnShoe gone.
- Client: SHOP panel has two tabs (BALL · Power & Cash, CHI · Luck); ball cards read "Power x1.25 · Cash x1.20"; the hint line counts Gems
  for the Chi; the Coach line says "Buy a better Ball at the Shop"; Kick Power on the HUD and in the Dojo uses the ball. Two pedestals in
  front of the shop (ball z -8, Chi z 0; before: boots -12, ball -4, Chi 4). Feet: everyone wears the tier 0 boots (ItemModels).
- Text changed: "BOOTS · Kick Power" tab removed; "BALL · Cash per kick" -> "BALL · Power & Cash"; "x1.20 Cash / kick" -> "Power x1.25 · Cash x1.20";
  "Go to the Boots & Ball Shop." -> "Go to the Ball Shop."; "Buy better Boots at the Shop, then come back." -> "Buy a better Ball at the Shop, then come back.".
  The tutorial never had a buy-boots step.
- Tests: selftest PASS with the new vector B1 (tier 0..6: E0 = old boots, Cash = old ball, price = sum); V5 uses ball 6 instead of boots 6,
  its checked values are unchanged. Data test 22/22 (new case: boots folded into the ball). ad1test 16/16. selene 0 errors.
  New profile: 13 OK kicks in a row to reach 1,500 Cash without training (253, then 103 each; boots used to cost 500 = 4 kicks). NOT changed, to decide.
  Buy by remote at the shop: far = refused, 1,499 Cash = refused, skip to tier 2 = refused, "shoe" / nil / table / text / NaN / 1.5 / 7 = Invalid,
  1,500 Cash = bought, Cash 0; burst of 5 = 1 done, 4 "Too fast."; Chi with 0 Gems refused, with 30 bought.
  Kicks with ball 1: OK 82.29 studs (70 x 1.25 ^ 0.725), Perfect 110.41, /kk dist 9000 stops at 9,000 (X 2,310.04) = server; LEAVE clicked, Output clean.
- Shop remote review: (1) kind and tier are type-checked, NaN / fraction / out of range refused; (2) price and tier order come from the
  server table x world S, never from the client; (3) distance to the shop checked on the server; (4) spend and grant happen in one step
  with no yield, Cash cannot go below 0; (5) one RemoteFunction, 0.2 s limit per player counting refused requests too.
- Left open: the HUD Kick Power icon is still a boot picture (no new asset tonight); the inactive tab text is pale; pictures concept\sh1\ball_card.png
  and bag.png (no shop_wide: picture limit); tier-growing cinematic VFX for ball and Chi needs new Blender assets (trail / burst meshes per tier).
  The test profile was reset for the test and rebuilt by commands: numbers as before, players re-given by rarity (18 instead of 15, other names).

## 03/12 morning: G1, right ankle of the kick pose

- Source: blender\kick_vfx_v4.blend. The right foot copies the world rotation of the empty IKTarget_Right (baked key per frame). Its keys of
  samples 16 - 18 of all three takes (THUONG, PERFECT, YEU) were turned about 150 degrees. Replaced by a slerp between the keys of samples 15 and 19.
  Saved as blender\kick_vfx_v5_anklefix.blend (v4 untouched); exported with blender\export_v5_lua.py to KickData.lua, KickData_Perfect.lua,
  KickData_Weak.lua (only the RightAnkle line changed in each).
- Numbers: ankle step per sample at 15 - 19 was up to 159 degrees, now 12 / 3 / 11 / 8 / 11; toe height in Blender 0.43 - 0.49 (ground 0.43 - 0.45).
  In game one OK kick: stops at 979.9 = server, largest ankle step per rendered frame 62 degrees.
- Left: samples 28 - 31 (the back swing before the hit) still step 60 - 80 degrees per sample; it was not part of the request.

## G2 (03/12): brick reveal in game
- New `client/RevealBricks.lua` (pool of 74 parts built at start: 46 bricks, core, pillar, 6 bolts, 14 embers, 6 figure blocks; local ColorCorrection under the camera, Lighting untouched). Flag `Features.RevealBricks = true`.
- Kick flow: pit cracks take the rarity colour (`ImpactFX.rarityTone`), bricks leave the pit, orbit the core, lock feet-first, flash, stance; then the Discovery screen (`TeamUI.reveal` with opts.figure / opts.club: no second figure, no second sound, club line, 0.7x time). The cut to the own pitch is replaced by a banner while the flag is on.
- `/kk reveal 1-6` (dev, picture only). Skip by click / tap / key after 0.6 s.
- Test (MCP data): time to stance 1.32 s (Common), 1.88-1.90 s (Rare, two real kicks, stop 979.9 = server), 2.72 s (Legendary, Mythic); skip gives 0.65 s; instances created during the show 0 after the first run (first run grows the VfxKit pool: 18, then 10, then 2 Star3); longest frame 19-20 ms. Picture: `concept/g2/reveal_mythic_orbit.png`.
- Not done: no new sound of its own (the rarity sound of the old reveal is used); placed footballers no longer get the pitch cut scene (banner only).

## G3 (03/12): tier effects, Kick Power icon, shop tab text, Cloud Ball 500
- `Econ.Balls[2].price` 1.5e3 -> 500 (other tiers unchanged); selftest B1 price table follows (tier 1 = 500). Unselected Shop tab text: C.sub -> C.white.
- Blender: `blender/tierfx/build_tierfx.py` (headless) -> `roblox_assets/tierfx/KK_TierFX.fbx` (TFX_Shard 60 tris, TFX_Spiral 216, TFX_Bolt 72, TFX_Halo 192), `ui_assets/icon_kickpower.png` (256, ball + fist), `blender/tierfx/tierfx.blend`. Uploads: Model 130881766920964, Image 125641803015013 (both Approved). `tools/BuildTierFX.lua` -> ReplicatedStorage.KK_TierFX (4 MeshParts, run in Edit).
- New `client/TierFX.lua` (flag `Features.TierFX = true`, pool of 32 parts built in init): charge (shards circle the ball, spirals from tier 4, lightning from tier 5, Chi rings on the ground: one per two Chi tiers), flight (same pieces along the path, Chi ring around the ball), landing (shard burst, block rings, lightning in the pit from tier 5; size by tier and impact level). Colours and mixes in TierFX.Ball / TierFX.Chi. Hooks in init.client (placeTee, contact, land event, finish).
- HUD Kick Power icon: `IconData.Single.kick_power`, PowerBar uses it instead of up_power (the boot). The Coach panel still shows up_power for the Power upgrade row.
- New dev command `/kk own ball|aura n` (sets the owned tier, to test buying again).
- Test (MCP data): selftest PASS (B1 included). Ball 6 + Chi 6: 17 pieces while charging, 17 in flight, 30 at the landing (10 shards, 3 bolts, 2 rings), stop 2915.7 = server. Ball 1 + Chi 0: 2 / 2 / 8, stop 1151.9 = server. Buying: tier 2 before tier 1 refused; tier 1 bought, Cash down by 512 on a balance of 1.37e18 (500 at the float step of that balance). Profile put back to ball 0 / own 0, Chi 0 / own 0.
- Not done / not seen: only one picture (contact frame, tier 6: pieces mostly hidden behind the leg); flight and landing of the tiers not seen by eye; tiers 2-5 not played; no sound of their own; the ball tiers do not change the trail colour (the trail keeps the timing tone).

## G4 (03/12): new power bar
- `client/PowerBar.lua`: pill 64 x 384 with a 6 px ink outline (the outline no longer takes the charge colour), colours green -> yellow -> orange -> red from the bottom, the fill GROWS from the bottom to the needle (clip frame over a full-height gradient pill), Perfect zone = a bright white band with a gold edge at the top + the word PERFECT beside it, light bounce on release (pop 1.1), on Perfect the bar shakes 0.3 s and the band flashes gold. Timing thresholds untouched (Balance.Rhythm).
- Place: anchored to the screen centre (0.5, -182 design px), left of the character; "RELEASE TO KICK!" moved above the bar, the result word and multiplier to the left of the bar.
- Test (MCP data, viewport 2374 x 1112): bar 905..1003 x 173..766; body of the character from x 1009; ball on the tee at (1347, 837): not covered; a 3.5 s hold filled 0.00..1.00 with at most 0.016 per frame; Perfect shake measured 7.8 px; kicks 1314.7 and 2173.1 = server.
- Not seen by eye: both pictures of this part missed the charge (the capture tool only runs after the mouse tool has finished). No flag (the old look is in git 62eea69).
- Seen in passing: the LEAVE button lies over the landing pit during the reveal and over the "HOLD MOUSE" hint (handled in G6).

## G5 (03/12): SKY BICYCLE cutscene in game (AF3b), Features.SecretShots ON
- `client/SecretCutscene.lua` filled in: plays the 125 samples of `client/SecretCutData.lua` (body joints, hip travel, ball on the tee, camera and field of view) on the client, inside the dome of the .blend (3 meshes, `roblox_assets/brick/KKB_SecretDome.fbx` uploaded as Model 78585193979914 -> ReplicatedStorage.KK_SecretFX, `tools/BuildSecretFX.lua`); shell dark in the tier colour, tile rows in the tier colour and its edge colour, turning against each other. Contact flash / rings / stars at the mark `contact`, dust ring at `land`. Tiers 2-4: same motion, own colours.
- `init.client`: a secret shot calls playSecretCut instead of filmKick (HUD hidden, letterbox, white flash on the cut to the flight, then the no-bounce flight as before). Banner: `SecretShotFX.banner(tier, true)` = big (70% x 24% of the screen), bouncing.
- Server: `SecretShot.CutSeconds = 124 / 30`; with `Features.SecretCut` the kick's minShow / showTime grow by CutSeconds - RUNUP (2.93 s). `Features.SecretCut = true`, `Features.SecretShots = true`.
- Test (MCP data): `/kk secret 1`: cutscene 4.13 s, contact at 2.58 s, hip rises 2.56 studs, field of view 32..60, dome at 0.12 transparency, landed, stop 1619.6 = server, Cash paid by the server; `/kk secret 3`: 4.13 s, contact 2.57 s, stop 3147.2 / server 3147.1; selftest PASS. Pictures: `concept/g5/cut_tier1_before_fix.png` (banner under the letterbox bar, HUD still showing: both fixed), `concept/g5/cut_tier3.png`.
- Not done: the ball jumps from its place in the cutscene back to the tee for the flight (covered by the white flash); the trail blocks and other small effect meshes of the .blend are not exported (in-game rings / flash / stars instead); no sound of its own besides the Perfect kick sound and the cheer; tiers 2 and 4 not played; LEAVE during the cutscene not tested.

## G6 (03/12): HUD at UI Scale 100 / 120 / 140%
- Measured through MCP (AbsolutePosition / AbsoluteSize, Device Simulator HD 1080 = 16:9 and Average MacBook 1440 x 900 = 16:10). Before: at 120% the slot bar ran under the Chi bar and KICK; at 140% also Collection x slot bar, Bag x Streak, gear button 7 px off the bottom; Bag / Collection panels 31 px off both sides from 120%; result card off the left and bottom edge.
- `UILayout.root(screen, minHeight, minWidth)`: a root keeps at least that many design units, so UI Scale stops growing it when the room is used up. HUD 1130 x 608, panels 1150 x 650 (was height 610 only), result card root 1040 x 680. Real scale at the 140% setting: HUD 1.13, panels 1.11, result card 1.06 (16:9) / 1.18 (16:10).
- `UILayout.cluster` spec `desk(root)`: desktop position computed from the root frame. Slot bar: centred, pushed left when narrow so it stays 262 units clear of the right edge (Chi + KICK).
- LEAVE: from the middle of the screen (it lay over the power bar and the landing pit) to bottom centre, just above the slot bar captions (`1, -116`). Hint / result line: from `1, -172` to `1, -236` (above the Streak chip).
- Test: lobby and kick spot at 100 / 120 / 140% on both screens: no overflow, no overlap (10 and 6 blocks); 7 panels: smallest margin to the screen edge 18 px; result card margin 21 px (16:10, 140%); real kicks at 140% reach the reveal, stop = server 1314.7; selftest PASS; data test 22/22. Picture: `concept/g6/spot_1610_140.png` (taken before LEAVE went from -92 to -116).
- Not done: 140% is not really 140% (the 1280 x 720 design has no spare room; a bigger HUD needs the flight boxes and the result card redrawn, or lower the slider maximum to 120%); flight HUD boxes checked by rectangles only (noisy), not by picture; phone mode untouched; the last LEAVE position (-116) is checked by numbers, not by picture; AD1 test not re-run after G2-G6 (last 16/16 at 02:30 on 03/12).

## Batch U (03/12): UI Scale 120%, trail colour by ball, cutscene join, own sounds, pitch placement
- U1 (Save 214): UI Scale maximum 1.2 (slider, UILayout, server Settings, ProfileSchema clamp on load; data test case updated). Sent 1.4: stored 1.2. At 120% on 16:9 and 16:10: lobby 10 blocks, kick spot 6 blocks, no overflow / overlap; panels margin 8 / 18 px. Real scale at 120%: HUD 1.13, panels 1.11.
- U2 (Save 216): trail colour = the ball tier colour (`TierFX.Ball[tier].color`, leather cream for tier 0); timing only changes width (`TONE_WIDE`) and dimming (`TONE_DIM`). Read-out `KKE_TrailLast`. Data: ball 1 ddf3ff, ball 3 3ddc84, ball 6 ff4d6d. Chi special stays gold, a secret shot keeps its own colour.
- U3 (Save 216): the cutscene returns at the mark `release` (2.83 s, `SecretShot.CutSeconds = 85 / 30`); the flight starts from `SecretCutscene.endBall`, the offset is blended away in 0.15 s (`plan.joinFrom`, read-out `KKE_Join`). Data: offset 10.7 studs, first frames move 0.10 / 0.53 studs, no jump; stop = server; LEAVE during the cutscene: no error. Trade-off: the camera no longer films the landing and the bow (they play under the flight).
- U4 (Save 218): `audio/gen_fx_u4.py` synthesises pack_fx (8 sounds, 10.8 s, asset 120873918008982): brick_burst / brick_lock / brick_flash, tier_buy / tier_equip, cut_wind / cut_hit / cut_boom. Hooks: RevealBricks (burst on the erupt frame, one lock per figure part with rising pitch, flash by rarity), GameUI shop button (bought / equipped), SecretCutscene (wind from frame 1, hit on the contact frame, boom on the cut). Data (Sound.Playing watcher): reveal rarity 3: burst, 7 locks, flash; cutscene: wind 0 s, hit +2.55 s (contact 2.57 s), boom +2.81 s (cut 2.82 s); `/kk sfx tier_buy`, `tier_equip` play from the pack.
- U5 (Save 218): `PitchCut.play(slot, rarity, bricks)`: after the brick reveal the camera cuts to the own pitch, the footballer is hidden (`PlotView.hide`), 8 + 2 x rarity bricks (VfxKit `Shard_Brick_1..3`, rarity colour) fly in and lock feet first in 0.5 s with lock clicks, flash, then the old pop / ring / stars / pillar. Replaces the banner "On your pitch (slot n)". `/kk reveal n` now also plays it on the first own pad (`PitchCut.demo`). Data: rarity 4: 16 bricks, hidden 0.53 s, shown on the flash frame.
- End: selftest PASS, data test 22/22, no script errors.
- Not done: the shop button sound was not checked by a real click (MCP clicks did not reach the button); U5 was checked with the dev command only (the test profile's new players go to the bench, so no real kick placed one on the pitch); no picture taken of U5; the audio asset was still "Reviewing" at upload time (it loads in Studio).
