# Overnight log AC9 to AC12 (2026-12-02)

## AC9 (started 02:14, done about 02:50)
- Style v1.1 in the place: KK3_Town v1.1 138763819622455 (outline by real size, plain windows), KK3_Pitch 85198268474395 (mini pitch, label, player pad, upgrade pad), KK3_Balls 125967429587690 (balls 1-3), KK3_Coach 70785598095379 (orange gi, black belt, headband); Bloom 0.45/24/1.5.
- AC7 leftovers: kick focus (tag HideInKick, PowerBar.setFocus), PitchCut.lua (camera cut + NEW! + pop + puffs, tap skips), bench banner, hand icon on x2 (existing sheet; new render comes with AC12).
- Tests: selftest 8/8, data test 18/18, Play: HUD hides in zone and returns after the kick, pitch cut ran 1.2 s, training starts with hand icon.
- Open: bench message not triggered in test (needs a full pitch); owner board is UI (goes with AC12); Coach first showed black (ItemKit forced DoubleSided) -> fixed in ItemKit, not yet seen in a picture.
- Own choices: streak chip and Chi bar stay in the kick stance (they belong to the kick); full HUD stays after a kick until the player leaves and re-enters the zone.

## AC10 (done about 03:00)
- New packs: KK3_Zones 95865657919200 (33 pieces: cartoon arched gate, flag, lamp, 30 props; kk2 kit + kk3_post.stylize: bevel, vivid colours, ink hull), KK3_LaneBank 78316176303944 (style palette, ink line at the crest), KK3_Lane 85498703090915 (GrassLane striped tile with chalk, Stand, WallPillar mark post, Wall_Brick_Full, Frame_Boss).
- Config: ZoneData (Style3, materials SmoothPlastic + Neon paper), MapV2.Packs.LaneBank, MapKit.Style3Lane + Style3Modules, WallData.Style3Items, BuildPlace style3Replace; ItemKit keeps style items single-sided (Coach was black before).
- Test: Play, power 60 kick passed mark 13 (lane stripes, banks, stands, flags, gate seen), power 400 kick reached The Wall (picture OK), Output clean.
- Not restyled: spectator rows (Spectator_A/B/C), MountainBackdrop, flat mark lines (ground markers). Zone props only seen from far; triangles of the zone pack 64.8k total (max 3,836 per piece, flag 400, lamp 292).

## AC11 (done about 03:15)
- KK3_TrainTiers4to13 rev c 128459437288696 (walls and balls 4-13: kk2 kit + kk3_post; Wall10 scales reduced to stay under 4,000 tris; lantern ball 8 stays plain Neon paper), KK3_Vfx 115575133061263 (Puff3, Star3, WindArc3), KK3_Zones rev c 123252208203179 (palms were black: old kit windings faced inwards -> recalc normals in kk3_post).
- VfxKit style layer: blobs / blobRing / stars / celebrate; puffs, puffRing and dust now use round 3D puffs (flipbook smoke kept behind VfxKit.Style3 = false); wind streaks use WindArc3 three times thicker; stars on Perfect, upgrade, sell, Belt Up.
- Test: Play, tier 10 wall seen while training, perfect kick to mark 4 with gate / flags / props in view, celebrate + dust calls ran clean (67 live effects -> 0), Output clean.
- Not seen in a picture: the star / puff effects themselves in motion (only counted), Belt Up burst in a real Belt Up.

## AC12 (done about 03:10 machine time; the times written above for AC9-AC11 were my estimates and run about 10 to 15 minutes fast)
- client\UITheme.lua: Name = "Cartoon" (default) or "Classic"; UIStyle reads it (colours, LuckiestGuy / FredokaOne, text outline 2-5 px, box outline 4 px, radius 20-24, shadow 6-7, gloss gradient + shine on buttons and coloured boxes, white button labels). KICK button uses C.kick, progress fills use barFill gradient (flight bar, training XP), Chi track uses barBack.
- Icons: blender\build_icons_v3.py re-renders the 20 + 4 icons from kk_icons.blend with a bevel, saturation, vertical gradient and the style ink; images 81524417291490 (20) and 78014174810876 (4), moderation state was "Reviewing" at upload; IconData picks the sheet by theme, old ids kept.
- Tests: Cartoon: HUD, Team, Collection, Settings opened with readable text, Output clean. Classic: Nunito, dark panels, old icons, no gloss, Output clean; switched back to Cartoon (place source == src).
- Not done / not seen: Guide and Upgrades panels did not open from my clicks (no error; not seen in Cartoon), Belt Up Shrine panel and result card not seen in Cartoon, owner board (BillboardGui) not restyled, bench cells keep their dark navy fill.

## Final check (done about 03:20 machine time)
- Found and fixed: the new GrassLane tile was 0.5 too high (grass surface must be at the module origin) and hid the paving, kick zone and ground rings -> KK3_Lane rev b 77912792079644; gear button stayed visible in the kick stance (SettingsUI re-showed it) -> SettingsUI now asks PowerBar.focused(); flight progress track and XP track use barBack in the Cartoon theme.
- Tests on the final state: selftest 8/8, data test 18/18, Play: train (tier 2 bought on the disc), sell (remote from the sell ring, +3 Cash), kick to mark 13-14 with Discovery, bench banner "Added to bench (1/16)", Team / Collection / Settings panels, Output clean. src (78 files) == place, no TMP models, theme Cartoon. Place NOT saved (last save v80).
- Numbers at the start area (Studio Play, 1 player): 1,495 Instances in workspace, 669 MeshParts, 60 collidable parts, 33k to 56k triangles on screen (Stats.SceneTriangleCount, depends on the view), 40 to 78 draw calls, 2,567 MB total memory of the Studio process. No trusted pre-AC8 numbers to compare with.
- Still in the old look: spectator rows, MountainBackdrop, shop pedestals and the boots / balls / auras on them, guide arrows, blocky footballers on the pitches, owner board (BillboardGui), dark bench cells in the Team panel.
- Not seen / not tested: Guide and Upgrades panels and the Belt Up Shrine panel and result card in the Cartoon theme, a real Belt Up, 6th player, FPS, the star / puff effects in a picture.

## AC13 (second fix round, brief received 2026-12-01T20:13:51Z, backup src_v3s_20261202, stop by 06:00 machine time)
- 1 Icons: IconData remembers every icon ImageLabel and preloads the Cartoon sheets through an ImageLabel probe (a bare id string always reports Failure); failure or 5 s without success -> old sheet, late success -> new sheet. Tested with a wrong id (fell back to 140308232756643), restored.
- 2 HUD: "+" follows the end of the Power text (gap 20 px at "Power 10", "927K", "361Qa"); every kick starts with the reduced HUD (two kicks in a row logged: reduced at start, full after each).
- 3 Panels: Upgrades, Shop, Belt Up Shrine, Team checked by a text-overflow scan in the Cartoon theme (only "Bounce & Roll" title is 13 px wider than its box); owner board gets a cream plate, empty bench cells cream. Guide tile = guide arrows, not a panel. Result card not scanned.
- 4 x2 button: purple #9B4DFF, new white hand image 89861523207907 (blender\build_hand3.py; shown once loaded, sheet hand before), yellow "x2" lower right. Applies to both themes.
- 5 / 6 New packs: KK3_Items rev b 112285023324811 (26 meshes: boots, balls, pedestal, shelf, tag, gold arrows; kk3_post), KK3_People 76974448886735 (footballer parts 1,456 tris per player with outline, pitch ball, 3 spectator rows without outline, soft hills). Arrow bob slowed, arrows SmoothPlastic.
- 7 Zone props and walls 4-13: no separate review pass (image budget); nothing broken seen in this batch's pictures.
- 8 Tests: selftest 8/8, data test 18/18, real Belt Up through the hold button (belt 0 -> 1), Classic and back to Cartoon clean, src (78 files) == place, not saved.
- Not achieved: a picture of the kick effects in flight (capture came 10 km late), result card look in Cartoon, 1280 x 720 check of the Power row (only measured at the Studio viewport 2090 x 1112).
