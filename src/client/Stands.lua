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
local UIMotion = require(script.Parent.UIMotion)
local ZoneScenery = require(script.Parent.ZoneScenery)
local MapV2 = require(KKE:WaitForChild("MapV2"))

local Stands = {}

local SEG = 40
local SLOTS = 10 -- segments per side (covering 400 studs around the ball)
local BEHIND = 3 -- segments kept behind
local STANDS_FROM = MapV2.BankFrom + SEG / 2 -- = 60; batch AC3: the pitches moved behind the kick zone, so the stands start right after the Dojo and the Shop (segment d 40..80)
local STATIC_END = 120 -- the server's static map covers up to d = 120
local BANK = MapV2.BankHeight -- stands and spectators stand on the raised earth banks beside the lane (batch AC4)
local ROWS = { 0, 3 } -- tiers that have spectators (batch AD1: two rows instead of three, and only on every second segment)
local POSES = { "Spectator_A", "Spectator_B", "Spectator_C" }
local ANIM_RANGE = 240

type Row = { parts: { BasePart }, origin: CFrame, phase: number, pose: number }
type Slot = { id: number, index: number, shown: boolean, z: number, tile: BasePart, bank: Model?, stands: { BasePart }, rows: { Row } }
local slots: { Slot } = {}
local hills: { { part: BasePart, x: number, dz: number, rot: number } } = {}
local folder: Folder? = nil
local focusZ = 0
local cheer = 0
local HIDE = CFrame.new(0, -900, 0)

local function buildSlot(i: number, parent: Instance): Slot
	local slot: Slot = { id = i, index = -9999, shown = false, z = 0, tile = MapKit.place("GrassLane", HIDE, parent), bank = nil, stands = {}, rows = {} }
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local bankTpl = nil :: any -- batch AD1: the banks are long pieces now (see Stands.init), not one segment per slot
	local _ = kit
	if bankTpl and bankTpl:IsA("Model") then
		local bank = bankTpl:Clone()
		bank:PivotTo(HIDE)
		bank.Parent = parent
		slot.bank = bank
	end
	for _, side in ipairs({ 1, -1 }) do
		table.insert(slot.stands, MapKit.place("Stand", HIDE, parent))
		for k, _tier in ipairs(if i % 2 == 1 then ROWS else {}) do -- batch AD1: spectators on every second segment only (half as many)
			local parts = {}
			for _, name in ipairs(POSES) do
				local p = MapKit.place(name, HIDE, parent)
				p.CastShadow = false -- spectators in the stands (far away, very many): no shadows; the stands themselves cast them
				table.insert(parts, p)
			end
			table.insert(slot.rows, { parts = parts, origin = HIDE, phase = i * 1.3 + k * 0.7 + side, pose = 1 })
		end
	end
	return slot
end

-- place a segment at draw position z (segment centre); real = true distance along the lane of the segment centre
local function placeSlot(slot: Slot, z: number, real: number)
	slot.z = z
	slot.shown = real >= STANDS_FROM
	local tileOn = real >= STATIC_END + SEG / 2 -- the floor of the d < 120 stretch already exists in the static map
	if not slot.shown then
		slot.tile.CFrame = HIDE
		if slot.bank then
			slot.bank:PivotTo(HIDE)
		end
		for _, p in ipairs(slot.stands) do
			p.CFrame = HIDE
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
		MapKit.move(slot.stands[s], "Stand", MapKit.at(side * 64, z, rot, BANK))
		for _, tier in ipairs(ROWS) do
			r += 1
			local row = slot.rows[r]
			if not row then
				continue
			end
			row.origin = MapKit.at(side * (64 + 1.2 + tier * 2.4), z, rot, BANK + 1.93 + tier * 1.8)
		end
	end
	ZoneScenery.segment(slot.id, z, real, true, Lane.world) -- flags, lamps and the big props of the club zone this segment lies in
end

local function layout()
	local phase = Lane.originZ % SEG -- the floating origin shifts in steps of 2048 (not divisible by 40): compensate the phase so the scenery does not jump
	local first = math.floor((focusZ + phase) / SEG) - BEHIND
	for i, slot in ipairs(slots) do
		-- each slot holds the segment index ≡ i (mod SLOTS) nearest the ball
		local idx = first + ((i - 1 - first) % SLOTS)
		local z = idx * SEG + SEG / 2 - phase
		if idx ~= slot.index or math.abs(z - slot.z) > 0.01 then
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
	for i = 1, SLOTS do
		slots[i] = buildSlot(i, f)
	end
	for _, h in ipairs({ { x = 0, dz = 640, rot = 0 }, { x = -230, dz = 380, rot = 70 }, { x = 230, dz = 380, rot = -70 } }) do
		table.insert(hills, { part = MapKit.place("MountainBackdrop", HIDE, f), x = h.x, dz = h.dz, rot = h.rot })
	end
	-- LONG LANE (batch AD1): four LaneFloor pieces and four long bank pieces of 2,000 studs each. Piece n covers d = 40 + 2000 n .. 2040 + 2000 n;
	-- the pieces under the ball, one behind and two ahead are shown, so the lane is closed 4,000 to 6,000 studs ahead and has no gaps behind.
	local LONG, LONG_FROM = 2000, MapV2.BankFrom
	local floors: { BasePart } = {}
	local longBanks: { Model } = {}
	local kitV2 = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local longTpl = kitV2 and kitV2:FindFirstChild("KK2_LaneBankLong")
	for k = 1, 4 do
		floors[k] = MapKit.place("LaneFloor", HIDE, f)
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
	local inStudio = RunService:IsStudio()
	RunService.RenderStepped:Connect(function(dt)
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
			end
		end
		for _, h in ipairs(hills) do -- the mountain backdrop always stays far ahead
			MapKit.move(h.part, "MountainBackdrop", MapKit.at(h.x, focusZ + h.dz, h.rot, -2))
		end
		cheer = math.max(cheer - dt * 0.6, 0)
		local now = os.clock()
		local camZ = workspace.CurrentCamera.CFrame.Position.Z
		local beat = math.floor(now * (1.6 + cheer * 2.4))
		for _, slot in ipairs(slots) do
			if slot.shown and math.abs(slot.z - camZ) < ANIM_RANGE then
				for _, row in ipairs(slot.rows) do
					-- pose changes on the beat; while cheering most have their hands up
					local h = (beat + math.floor(row.phase * 3)) % 4
					local pose = if cheer > 0.3 then (if h == 0 then 3 else 2) else (if h == 0 then 2 elseif h == 1 then 3 else 1)
					local bob = if UIMotion.reduced then 0 else math.abs(math.sin(now * (2.2 + cheer * 4) + row.phase + slot.z * 0.05)) * (0.18 + cheer * 0.9) -- respects the Reduce motion flag
					for k, p in ipairs(row.parts) do
						if k == pose then
							MapKit.move(p, POSES[k], row.origin * CFrame.new(0, bob, 0))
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
