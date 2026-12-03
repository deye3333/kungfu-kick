--!strict
-- LANE-SIDE SCENERY that follows the ball (client): lane floor, tiered stands, rows of spectators, mountain backdrop; the flags, lamps, big props
-- and gates of each club zone are placed per segment by client/ZoneScenery (batch AC2), which replaced the old shared banners, lamps and trees.
-- Everything is a module made in Blender (through MapKit); nothing is built from Parts. Conveyor style: SLOTS segments of 40 studs per side,
-- a segment behind is moved to the front as the ball (or camera) advances, so however far the ball goes there are only this many meshes.
-- The d < 120 area (plaza, pitches) is static map built by the server (MapBuilder, Plots), so segments there are hidden.
-- Spectators: each row of 9 people is ONE mesh, with 3 pose meshes (standing / hands up / clapping) swapped on a beat, the whole row bobbing in a wave;
-- they cheer hard when a wall breaks (Stands.cheer). Only runs for segments near the camera. No Humanoids, no physics.
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local MapKit = require(KKE:WaitForChild("MapKit"))
local Lane = require(script.Parent.Lane)
local Tuning = require(script.Parent.Tuning)
local LaneRuler = require(KKE:WaitForChild("LaneRuler"))
local UIMotion = require(script.Parent.UIMotion)
local ZoneScenery = require(script.Parent.ZoneScenery)
local MapV2 = require(KKE:WaitForChild("MapV2"))
local BrickLane = require(script.Parent.BrickLane)
local Features = require(KKE:WaitForChild("Features"))

local Stands = {}
Stands.ready = false -- batch EL1a: every segment is built
Stands.buildSeconds = 0
Stands.popIns = 0

local SEG = 40
-- batch EL1a: the sides of the lane stand READY as far as Tuning.Lane.ViewAhead (4,000 studs: the whole lane up to The Wall on the lane
-- ruler), so nothing appears while the ball flies. Near and far segments follow the same rule by position. All of it is built once when
-- the game starts, in slices of at most 4 ms per frame; a segment that leaves the back of the view is moved to the far end (PivotTo only).
local VIEW = Tuning.Lane
local SLOTS = math.ceil((VIEW.ViewAhead + VIEW.ViewBehind) / SEG) -- segments per side
local BEHIND = math.floor(VIEW.ViewBehind / SEG) -- segments kept behind
local BUDGET = 0.004 -- seconds of building or placing per frame
local STANDS_FROM = MapV2.BankFrom + SEG / 2 -- = 60; batch AC3: the pitches moved behind the kick zone, so the stands start right after the Dojo and the Shop (segment d 40..80)
local STATIC_END = 120 -- the server's static map covers up to d = 120
local BANK = MapV2.BankHeight -- stands and spectators stand on the raised earth banks beside the lane (batch AC4)
local ROWS = { 0, 3 } -- tiers that have spectators (batch AD1: two rows instead of three, and only on every second segment)
local POSES = { "Spectator_A", "Spectator_B", "Spectator_C" }
-- batch B2: Brick lane (client/BrickLane): floor, banks, jagged grass edge, stands, spectator rows and clouds are Brick pieces
local BRICK = BrickLane.on()
local BRICK_POSES = { "Crowd_A", "Crowd_B", "Crowd_C" }
local CLOUD_STEP, CLOUDS = 150, math.ceil((Tuning.Lane.ViewAhead + Tuning.Lane.ViewBehind) / 150) -- sparse brick clouds: one every 150 studs or so, 60 to 160 studs up
local ANIM_RANGE = 240
-- SIDE WALLS (batch S1, Features.SideWalls): one closed brick wall behind the stands of each side, so the outer edge of the grass is never
-- seen. The wall is the long lane floor piece standing on its long edge (120 studs high, studs towards the lane, not scaled); in front
-- of it a pillar of three stacked gate posts in the club colour every 160 studs. No collision, no shadows.
local WALLS = BRICK and (Features :: any).SideWalls == true
local WALL_X = 88 -- inner face; the back of the stands is at x = 78.25
local WALL_H = 120 -- width of the floor piece = height of the wall
local PILLAR_STEP = 160
local PILLARS = math.ceil((Tuning.Lane.ViewAhead + Tuning.Lane.ViewBehind) / PILLAR_STEP) + 1
local POST_H = 34
local ENDLESS = (Features :: any).EndlessLane == true -- batch EL1b step 3: no wall at the end; the sides follow the ball
local WALL_TONE = Color3.fromRGB(150, 170, 205)
-- batch P1: the wall face in bands: a darker foot up to BASE_TOP (a second floor piece, sunk, 0.2 in front of the wall; its white touch
-- line is the trim between the bands), the lighter body above it, the white touch line of the body as the top edge.
local BASE_TONE = Color3.fromRGB(95, 110, 150)
local BASE_TOP = 40
-- batch P1: the start area is closed too: an outer wall on each side outside the cliffs (z = -960 .. 1,040, so nothing is seen through the
-- gap between it and the lane wall) and a back wall across, behind the back cliff.
local START_X, BACK_Z = 172, -138

type Row = { parts: { BasePart }, origin: CFrame, phase: number, pose: number, offs: { CFrame }? }
type Slot = { id: number, index: number, shown: boolean, far: boolean, shade: { BasePart }, z: number, tile: BasePart, bank: Model?, stands: { BasePart }, bstands: { Model }, rows: { Row } }
local slots: { Slot } = {}
local hills: { { part: BasePart, x: number, dz: number, rot: number } } = {}
local folder: Folder? = nil
local focusZ = 0
local cheer = 0
local HIDE = CFrame.new(0, -900, 0)

-- fixed pseudo-random number in [0, 1) from two integers
local function hash(a: number, b: number): number
	local x = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
	return x - math.floor(x)
end

local function buildSlot(i: number, parent: Instance): Slot
	local slot: Slot = { id = i, index = -9999, shown = false, far = false, shade = {}, z = 0, tile = MapKit.place("GrassLane", HIDE, parent), bank = nil, stands = {}, bstands = {}, rows = {} }
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	-- batch AD1: the banks are long pieces now (see Stands.init), not one segment per slot. batch B2: Brick: the jagged grass edge of both banks
	local bankTpl: any = if BRICK and kit then kit:FindFirstChild("KKB_BankEdge40") else nil
	local _ = kit
	if bankTpl and bankTpl:IsA("Model") then
		local bank = bankTpl:Clone()
		bank:PivotTo(HIDE)
		bank.Parent = parent
		slot.bank = bank
	end
	for _, side in ipairs({ 1, -1 }) do
		if BRICK then
			local stand = BrickLane.model("Stand40", parent)
			if stand then
				table.insert(slot.bstands, stand)
				for _, d in ipairs(stand:GetDescendants()) do -- the parts that cast a shadow while the stand is near
					if d:IsA("BasePart") and d.CastShadow then
						table.insert(slot.shade, d)
					end
				end
			end
		else
			table.insert(slot.stands, MapKit.place("Stand", HIDE, parent))
		end
		for k, _tier in ipairs(if i % 2 == 1 then ROWS else {}) do -- batch AD1: spectators on every second segment only (half as many)
			local parts = {}
			local offs: { CFrame }? = if BRICK then {} else nil
			for _, name in ipairs(if BRICK then BRICK_POSES else POSES) do
				local p: BasePart
				if offs then
					local row, off = BrickLane.part(name, parent)
					p = row
					table.insert(offs, off)
				else
					p = MapKit.place(name, HIDE, parent)
				end
				p.CastShadow = false -- spectators in the stands (far away, very many): no shadows; the stands themselves cast them
				table.insert(parts, p)
			end
			table.insert(slot.rows, { parts = parts, origin = HIDE, phase = i * 1.3 + k * 0.7 + side, pose = 1, offs = offs })
		end
	end
	return slot
end

-- place a segment at draw position z (segment centre); real = true distance along the lane of the segment centre
local function placeSlot(slot: Slot, z: number, real: number)
	slot.z = z
	-- batch EL1a: on the lane ruler the lane ends at The Wall; nothing stands behind it
	local wall = if LaneRuler.on and not ENDLESS then Lane.marks[#Lane.marks] else nil
	slot.shown = real >= STANDS_FROM and (wall == nil or real <= wall.z + SEG)
	if slot.shown and focusZ > 100 and z > focusZ and z - focusZ < VIEW.ViewAhead - 2 * SEG then -- [DEV] a segment switched on INSIDE the view
		Stands.popIns += 1
		workspace:SetAttribute("KKE_StandPopIns", Stands.popIns)
	end
	local tileOn = real >= STATIC_END + SEG / 2 -- the floor of the d < 120 stretch already exists in the static map
	if not slot.shown then
		slot.tile.CFrame = HIDE
		if slot.bank then
			slot.bank:PivotTo(HIDE)
		end
		for _, p in ipairs(slot.stands) do
			p.CFrame = HIDE
		end
		for _, m in ipairs(slot.bstands) do
			m:PivotTo(HIDE)
		end
		for _, row in ipairs(slot.rows) do
			for _, p in ipairs(row.parts) do
				p.CFrame = HIDE
			end
		end
		ZoneScenery.segment(slot.id, z, real, false, Lane.world)
		return
	end
	local _ = tileOn
	slot.tile.CFrame = HIDE -- batch AD1: the floor is drawn by the long LaneFloor pieces
	if slot.bank then -- the banks carry the light ground tone of the club zone on their grass
		slot.bank:PivotTo(MapKit.at(0, z))
		local tone = ZoneScenery.groundTint(real, Lane.world)
		for _, p in ipairs(slot.bank:GetChildren()) do
			if p:IsA("BasePart") and p:GetAttribute("Group") == "leaf" then
				p.Color = tone
			end
		end
	end
	local r = 0
	for s, side in ipairs({ 1, -1 }) do
		local rot = if side == 1 then 90 else -90 -- the stands face the lane
		if BRICK then -- Brick stand: front bottom edge at x = 64, six steps of 2 x 2; a row stands in the middle of its step
			if slot.bstands[s] then
				slot.bstands[s]:PivotTo(BrickLane.at(side * 64, z, side, BANK))
			end
		else
			MapKit.move(slot.stands[s], "Stand", MapKit.at(side * 64, z, rot, BANK))
		end
		for _, tier in ipairs(ROWS) do
			r += 1
			local row = slot.rows[r]
			if not row then
				continue
			end
			row.origin = if BRICK then BrickLane.at(side * (65 + tier * 2), z, side, BANK + 2 + tier * 2) else MapKit.at(side * (64 + 1.2 + tier * 2.4), z, rot, BANK + 1.93 + tier * 1.8)
		end
	end
	ZoneScenery.segment(slot.id, z, real, true, Lane.world) -- flags, lamps and the big props of the club zone this segment lies in
end

-- batch EL1a: on the lane ruler the whole lane (to The Wall) fits in the view, so the sides stay where they are for the whole kick: the
-- conveyor is laid out around the kick spot and never moves. Without the ruler it follows the ball as before.
local function viewZ(): number
	local wall = if LaneRuler.on and not ENDLESS then Lane.marks[#Lane.marks] else nil
	if wall and Lane.originZ == 0 and wall.z + 2 * SEG <= VIEW.ViewAhead then
		return 0
	end
	return focusZ
end

local laidOut = false
local function layout()
	local t0 = os.clock()
	local phase = Lane.originZ % SEG -- the floating origin shifts in steps of 2048 (not divisible by 40): compensate the phase so the scenery does not jump
	local first = math.floor((viewZ() + phase) / SEG) - BEHIND
	laidOut = true
	for i, slot in ipairs(slots) do
		-- each slot holds the segment index ≡ i (mod SLOTS) nearest the ball
		local idx = first + ((i - 1 - first) % SLOTS)
		local z = idx * SEG + SEG / 2 - phase
		if idx ~= slot.index or math.abs(z - slot.z) > 0.01 then
			if os.clock() - t0 > BUDGET then -- the rest in the next frame
				laidOut = false
				break
			end
			slot.index = idx
			placeSlot(slot, z, z + Lane.originZ)
		end
	end
end

function Stands.init()
	if folder then
		return
	end
	local f = Instance.new("Folder")
	f.Name = "KKEScenery"
	folder = f
	ZoneScenery.init(f)
	local buildT0 = os.clock()
	for i = 1, math.min(SLOTS, 10) do -- the first ten at once (as before); the rest in slices, see the end of this function
		slots[i] = buildSlot(i, f)
	end
	for _, h in ipairs({ { x = 0, dz = 640, rot = 0 }, { x = -230, dz = 380, rot = 70 }, { x = 230, dz = 380, rot = -70 } }) do
		table.insert(hills, { part = MapKit.place("MountainBackdrop", HIDE, f) :: BasePart, x = h.x, dz = h.dz, rot = h.rot })
	end
	local clouds: { { model: Model, key: string } } = {}
	if BRICK then
		for i = 1, CLOUDS do
			local m = BrickLane.model(if i % 3 == 0 then "CloudB30" else "CloudB16", f)
			if m then
				table.insert(clouds, { model = m, key = "" })
			end
		end
	end
	-- LONG LANE (batch AD1): four LaneFloor pieces and four long bank pieces of 2,000 studs each. Piece n covers d = 40 + 2000 n .. 2040 + 2000 n;
	-- the pieces under the ball, one behind and two ahead are shown, so the lane is closed 4,000 to 6,000 studs ahead and has no gaps behind.
	local LONG, LONG_FROM = 2000, MapV2.BankFrom
	local floors: { BasePart } = {}
	local longBanks: { Model } = {}
	local kitV2 = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local longTpl = if BRICK then nil else kitV2 and kitV2:FindFirstChild("KK2_LaneBankLong")
	local brickFloors: { Model } = {}
	local brickBanks: { Model } = {}
	local bankBlocks: { BasePart } = {}
	local sideWalls: { Model } = {}
	local baseWalls: { Model } = {}
	local startWalls: { { model: Model, at: CFrame } } = {}
	local function wallPiece(name: string, tone: Color3): Model
		local w = BrickLane.model("LaneFloor2000", f) :: Model
		w.Name = name
		for _, d in ipairs(w:GetDescendants()) do
			if d:IsA("BasePart") then
				d.CastShadow, d.CanCollide, d.CanQuery, d.CanTouch = false, false, false, false
				if d:GetAttribute("Group") == "chk4" then
					d.Color = tone
				end
			end
		end
		return w
	end
	if WALLS then
		for _, side in ipairs({ 1, -1 }) do
			table.insert(startWalls, { model = wallPiece("KKB_StartWall", WALL_TONE), at = BrickLane.at(side * START_X, -960, 0, WALL_H / 2) * CFrame.Angles(0, 0, side * math.pi / 2) })
		end
		table.insert(startWalls, { model = wallPiece("KKB_StartWall", WALL_TONE), at = BrickLane.at(0, BACK_Z, 1, WALL_H / 2) * CFrame.Angles(0, 0, math.pi / 2) * CFrame.new(0, 0, -1000) })
	end
	local pillars: { { posts: { Model }, side: number, key: string } } = {}
	if WALLS then
		for _ = 1, PILLARS do
			for _, side in ipairs({ 1, -1 }) do
				local posts: { Model } = {}
				for _ = 1, 3 do
					local m = BrickLane.model(if side == 1 then "GatePostL" else "GatePostR", f)
					if m then
						m.Name = "KKB_WallPillar"
						for _, d in ipairs(m:GetDescendants()) do
							if d:IsA("BasePart") then
								d.CastShadow = false
							end
						end
						table.insert(posts, m)
					end
				end
				table.insert(pillars, { posts = posts, side = side, key = "" })
			end
		end
	end
	for k = 1, 4 do
		floors[k] = MapKit.place("LaneFloor", HIDE, f)
		if BRICK then -- batch B2: the Cartoon floor stays as the invisible walking surface; the look is the Brick floor and the Brick banks
			floors[k].Transparency = 1
			brickFloors[k] = BrickLane.model("LaneFloor2000", f) :: Model
			brickBanks[k] = BrickLane.model("LaneBank2000", f) :: Model
			for s = 1, 2 do
				bankBlocks[(k - 1) * 2 + s] = BrickLane.block(Vector3.new(108, BANK, LONG), f)
				if WALLS then
					sideWalls[(k - 1) * 2 + s] = wallPiece("KKB_SideWall2000", WALL_TONE) -- darker than the grass, so the stands and the ball stand out
					baseWalls[(k - 1) * 2 + s] = wallPiece("KKB_SideWallBase", BASE_TONE)
				end
			end
		end
		if longTpl and longTpl:IsA("Model") then
			local b = longTpl:Clone()
			b:PivotTo(HIDE)
			b.Parent = f
			longBanks[k] = b
		end
	end
	local longKey = ""
	f.Parent = workspace
	layout()
	task.spawn(function() -- batch EL1a: the other segments, at most 4 ms of building per frame
		local t0 = os.clock()
		for i = 11, SLOTS do
			slots[i] = buildSlot(i, f)
			if os.clock() - t0 > BUDGET then
				task.wait()
				t0 = os.clock()
			end
		end
		repeat
			task.wait()
		until laidOut
		ZoneScenery.prewarm() -- batch P1: one spare of every zone prop, made now, so a far kick finds them ready
		Stands.ready = true
		Stands.buildSeconds = os.clock() - buildT0
		workspace:SetAttribute("KKE_StandsBuildMs", math.floor(Stands.buildSeconds * 1000))
	end)
	local inStudio = RunService:IsStudio()
	RunService.RenderStepped:Connect(function(dt: number)
		if inStudio then -- Studio-only review aid: workspace attribute KKPreviewD (distance along the lane) parks the scenery there
			local preview = workspace:GetAttribute("KKPreviewD")
			if typeof(preview) == "number" then
				focusZ = preview - Lane.originZ
			end
		end
		layout()
		ZoneScenery.update(focusZ, Lane.originZ, Lane.world) -- zone gates + "entered a new zone"
		local baseN = math.floor((focusZ + Lane.originZ - LONG_FROM) / LONG)
		local key = ("%d|%d"):format(baseN, Lane.originZ)
		if key ~= longKey then -- only moved when the ball enters another piece or the floating origin shifts
			longKey = key
			for _, sw in ipairs(startWalls) do
				sw.model:PivotTo(sw.at - Vector3.new(0, 0, Lane.originZ))
			end
			for k = 1, 4 do
				local n = baseN - 2 + k
				local at = if n >= 0 then MapKit.at(0, LONG_FROM + n * LONG + LONG / 2 - Lane.originZ) else HIDE
				if n >= 0 then
					MapKit.move(floors[k], "LaneFloor", at * CFrame.new(0, 0, -20)) -- the floor starts at d = 20, right after the static tiles; the banks start at d = 40
				else
					floors[k].CFrame = HIDE
				end
				if longBanks[k] then
					longBanks[k]:PivotTo(at)
				end
				if BRICK then -- Brick piece n: floor d = 2000 n .. 2000 (n + 1) from the kick line; banks (and their colliders) d = 40 + 2000 n ..
					local d0 = n * LONG - Lane.originZ
					brickFloors[k]:PivotTo(if n >= 0 then BrickLane.at(0, d0) else HIDE)
					brickBanks[k]:PivotTo(if n >= 0 then BrickLane.at(0, d0 + LONG_FROM) else HIDE)
					for s, side in ipairs({ 1, -1 }) do
						bankBlocks[(k - 1) * 2 + s].CFrame = if n >= 0 then BrickLane.at(side * 114, d0 + LONG_FROM + LONG / 2, 0, BANK / 2) else HIDE
						local w = sideWalls[(k - 1) * 2 + s]
						if w then -- the piece lies along +z from its origin; a quarter turn about the lane axis stands it up, top face to the lane
							w:PivotTo(if n >= 0 then BrickLane.at(side * WALL_X, d0 + LONG_FROM, 0, WALL_H / 2) * CFrame.Angles(0, 0, side * math.pi / 2) else HIDE)
							baseWalls[(k - 1) * 2 + s]:PivotTo(if n >= 0 then BrickLane.at(side * (WALL_X - 0.2), d0 + LONG_FROM, 0, BASE_TOP - WALL_H / 2) * CFrame.Angles(0, 0, side * math.pi / 2) else HIDE)
						end
					end
				end
			end
		end
		for _, h in ipairs(hills) do -- the mountain backdrop always stays far ahead
			local wall = if LaneRuler.on and not ENDLESS then Lane.marks[#Lane.marks] else nil -- batch EL1a: on the lane ruler the mountains stand behind The Wall
			MapKit.move(h.part, "MountainBackdrop", MapKit.at(h.x, (if wall then wall.z - Lane.originZ elseif ENDLESS then focusZ + VIEW.ViewAhead - 2 * SEG else focusZ) + h.dz, h.rot, -2)) -- endless lane: behind the far end of the sides
		end
		if #pillars > 0 then -- wall pillars: pair i carries the pillar numbers = i (mod PILLARS) nearest the view; moved only when its number changes
			local pBase = math.floor((viewZ() + Lane.originZ) / PILLAR_STEP) - math.floor(VIEW.ViewBehind / PILLAR_STEP) - 1
			for i, p in ipairs(pillars) do
				local slotN = math.floor((i - 1) / 2)
				local idx = pBase + ((slotN - pBase) % PILLARS)
				local pKey = ("%d|%d"):format(idx, Lane.originZ)
				if pKey ~= p.key then
					p.key = pKey
					local d = idx * PILLAR_STEP + PILLAR_STEP / 2
					local color = ZoneScenery.clubColor(math.max(d, 0), Lane.world)
					for j, m in ipairs(p.posts) do -- the post meshes sit 55 studs beside the origin of the gate piece
						m:PivotTo(if d < STANDS_FROM then HIDE else BrickLane.at(p.side * (WALL_X - 4 - 55), d - Lane.originZ, 0, BANK + (j - 1) * POST_H))
						BrickLane.tint(m, color)
					end
				end
			end
		end
		if #clouds > 0 then -- Brick clouds: cloud i carries the cloud numbers = i (mod CLOUDS) nearest the ball; moved only when its number changes
			local cBase = math.floor((viewZ() + Lane.originZ) / CLOUD_STEP) - 2
			for i, c in ipairs(clouds) do
				local idx = cBase + ((i - 1 - cBase) % #clouds)
				local cloudKey = ("%d|%d"):format(idx, Lane.originZ)
				if cloudKey ~= c.key then
					c.key = cloudKey
					local d = idx * CLOUD_STEP + hash(idx, 1) * 80
					local side = if idx % 2 == 0 then 1 else -1
					c.model:PivotTo(if d < 160 then HIDE else BrickLane.at(side * (50 + hash(idx, 2) * 100), d - Lane.originZ, if hash(idx, 3) > 0.5 then 1 else 0, 60 + hash(idx, 4) * 100))
				end
			end
		end
		cheer = math.max(cheer - dt * 0.6, 0)
		local now = os.clock()
		local camZ = workspace.CurrentCamera.CFrame.Position.Z
		local beat = math.floor(now * (1.6 + cheer * 2.4))
		for _, slot in ipairs(slots) do
			local far = math.abs(slot.z - camZ) > VIEW.FarShadow -- batch EL1a: far stands cast no shadow
			if far ~= slot.far then
				slot.far = far
				for _, p in ipairs(slot.shade) do
					p.CastShadow = not far
				end
			end
			if slot.shown and math.abs(slot.z - camZ) < ANIM_RANGE then
				for _, row in ipairs(slot.rows) do
					-- pose changes on the beat; while cheering most have their hands up
					local h = (beat + math.floor(row.phase * 3)) % 4
					local pose = if cheer > 0.3 then (if h == 0 then 3 else 2) else (if h == 0 then 2 elseif h == 1 then 3 else 1)
					local bob = if UIMotion.reduced then 0 else math.abs(math.sin(now * (2.2 + cheer * 4) + row.phase + slot.z * 0.05)) * (0.18 + cheer * 0.9) -- respects the Reduce motion flag
					for k, p in ipairs(row.parts) do
						if k == pose then
							if row.offs then
								p.CFrame = row.origin * CFrame.new(0, bob, 0) * row.offs[k]
							else
								MapKit.move(p, POSES[k], row.origin * CFrame.new(0, bob, 0))
							end
						elseif row.pose ~= pose then
							p.CFrame = HIDE
						end
					end
					row.pose = pose
				end
			end
		end
	end)
end

-- z = DRAW position of the ball (or 0 when standing at the Kick Spot)
function Stands.focus(z: number)
	focusZ = z
end

-- spectators jump and raise their hands (~1.2 s strongly, then easing off): on a wall break, a Perfect kick, a Special Move, a boss defeat
function Stands.cheer()
	cheer = 1
end

return Stands
