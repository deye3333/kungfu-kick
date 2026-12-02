-- CLUB ZONE SCENERY along the lane (batch AC2), driven by the scenery conveyor of client/Stands:
--   * every conveyor segment (40 studs) gets, per side: a club-coloured flag and lamp at the lane edge, and on some segments one big
--     zone prop behind the stands (which prop, its turn and its size come from a fixed hash of the segment number, so the lane always looks the same);
--   * a ZONE GATE spans the lane at the start of each zone, in the two club colours with the club name on its sign board. Only the gate behind
--     and the gate ahead of the ball are shown at any time;
--   * when the ball passes into a new zone, ZoneScenery.onEnter(zone) fires (the client shows the club name).
-- Everything is a clone of a Blender-made template (ReplicatedStorage.KK_Zones) taken from a small pool; nothing collides, nothing is built from Parts.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Econ = require(KKE.Econ)
local MapKit = require(KKE.MapKit)
local ZoneData = require(KKE.ZoneData)
local MapV2 = require(KKE.MapV2)
local UIStyle = require(script.Parent.UIStyle)

local ZoneScenery = {}

local SEG = 40
local HIDE = CFrame.new(0, -900, 0)
local BANK = MapV2.BankHeight -- everything except the gates stands on the raised banks beside the lane (batch AC4)
local EDGE_X = 62.5 -- flags and lamps stand on the crest of the bank, in front of the stands
local PROP_X = 96 -- big props stand behind the stands (the stands end at about x = 78)

local folder: Folder
local pool: { [string]: { Model } } = {}
local used: { [number]: { { name: string, model: Model } } } = {}
-- one gate per zone, created the first time it is needed (its colours and sign text never change afterwards: a far SurfaceGui redraws late)
local gates: { [number]: { model: Model, key: string } } = {}
local lastZone = 1
-- called with the zone number (2..10) when the ball flies into a new zone
ZoneScenery.onEnter = nil :: ((number) -> ())?

local function templates(): Instance?
	return ReplicatedStorage:FindFirstChild("KK_Zones")
end

local function take(name: string): Model?
	local list = pool[name]
	local m = list and table.remove(list)
	if not m then
		local folderT = templates()
		local tpl = folderT and folderT:FindFirstChild("KK2_" .. name)
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		m = tpl:Clone()
		m.Parent = folder
	end
	return m
end

-- POOL CAP (batch AC5): a returned prop is kept only while its pool is short; when the ball enters a new zone the props of zones that are
-- not the current one or its neighbours are destroyed. Flags and lamps are shared by every zone and always stay.
local KEEP_PER_PROP = 2
local function isProp(name: string): boolean
	return string.match(name, "^Z%d") ~= nil
end

local function give(name: string, m: Model)
	local list = pool[name]
	if not list then
		list = {}
		pool[name] = list
	end
	if isProp(name) and #list >= KEEP_PER_PROP then
		m:Destroy()
		return
	end
	m:PivotTo(HIDE)
	table.insert(list, m)
end

local function trimPool(zone: number)
	local keep: { [string]: boolean } = {}
	for z = zone - 1, zone + 1 do
		local info = ZoneData.Zones[z]
		if info then
			for _, name in ipairs(info.props) do
				keep[name] = true
			end
		end
	end
	for name, list in pairs(pool) do
		if isProp(name) and not keep[name] then
			for _, m in ipairs(list) do
				m:Destroy()
			end
			table.clear(list)
		end
	end
end

local function tint(m: Model, main: Color3, accent: Color3)
	for _, p in ipairs(m:GetChildren()) do
		if p:IsA("MeshPart") then
			local group = p:GetAttribute("Group")
			if group == "main" then
				p.Color = main
			elseif group == "accent" then
				p.Color = accent
			end
		end
	end
end

-- fixed pseudo-random number in [0, 1) from two integers
local function hash(a: number, b: number): number
	local x = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
	return x - math.floor(x)
end

local function colors(zone: number): (Color3, Color3)
	local club = Econ.Clubs[zone]
	return Color3.fromHex(club.colors[1]), Color3.fromHex(club.colors[2])
end

-- light ground tone of the zone at distance `real`
function ZoneScenery.groundTint(real: number, world: number): Color3
	return ZoneData.Zones[ZoneData.zoneAt(real, world)].ground
end

-- (re)places the scenery of conveyor slot `slot` whose segment centre is drawn at z; real = true distance along the lane of that centre
function ZoneScenery.segment(slot: number, z: number, real: number, shown: boolean, world: number)
	local list = used[slot]
	if list then
		for _, item in ipairs(list) do
			give(item.name, item.model)
		end
	end
	list = {}
	used[slot] = list
	if not shown then
		return
	end
	local zone = ZoneData.zoneAt(real, world)
	local info = ZoneData.Zones[zone]
	local main, accent = colors(zone)
	local seg = math.floor(real / SEG)
	local function put(name: string, cf: CFrame, scale: number, tinted: boolean)
		local m = take(name)
		if m then
			if tinted then
				tint(m, main, accent)
			end
			m:ScaleTo(scale)
			m:PivotTo(cf)
			table.insert(list, { name = name, model = m })
		end
	end
	for _, side in ipairs({ 1, -1 }) do
		if seg % 2 == 0 then -- batch AD1 (about 12 pieces per view): a flag on every second segment, a lamp on every fourth, alternating sides
			put("ZoneFlag", MapKit.at(side * EDGE_X, z + 20, if side == 1 then 0 else 180, BANK), 1, true)
		end
		if (seg + (if side == 1 then 0 else 2)) % 4 == 1 then
			put("ZoneLamp", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 1, true)
		end
		local offset = if side == 1 then 0 else math.floor(info.every / 2)
		if (seg + offset) % info.every == 0 then
			local pick = info.props[1 + math.floor(hash(seg, side) * #info.props)]
			local x = side * (PROP_X + hash(seg, side * 7) * 8)
			local rot = (if side == 1 then 90 else -90) + (hash(seg, side * 13) - 0.5) * 40 -- the front faces the lane, turned a little
			put(pick, MapKit.at(x, z + (hash(seg, side * 3) - 0.5) * 14, rot, BANK), 0.9 + hash(seg, side * 5) * 0.4, false)
		end
	end
end

local function writeSign(m: Model, name: string)
	for _, p in ipairs(m:GetChildren()) do
		if p:IsA("MeshPart") and p:GetAttribute("Group") == "sign" then
			for _, face in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do
				local gui = Instance.new("SurfaceGui")
				gui.Face = face
				gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
				gui.PixelsPerStud = 20
				gui.LightInfluence = 0
				gui.MaxDistance = 3000
				gui.Parent = p
				local label = UIStyle.text(gui, name, 100, Color3.new(1, 1, 1))
				label.Size = UDim2.fromScale(0.94, 0.8)
				label.Position = UDim2.fromScale(0.03, 0.1)
				label.TextScaled = true
			end
		end
	end
end

local function gateOf(zone: number): { model: Model, key: string }?
	local gate = gates[zone]
	if not gate then
		local folderT = templates()
		local tpl = folderT and folderT:FindFirstChild("KK2_ZoneGate")
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		local m = tpl:Clone()
		m.Name = "ZoneGate" .. zone
		local main, accent = colors(zone)
		tint(m, main, accent)
		writeSign(m, string.upper(Econ.Clubs[zone].name))
		m:PivotTo(HIDE)
		m.Parent = folder
		gate = { model = m, key = "hidden" }
		gates[zone] = gate
	end
	return gate
end

-- focus = DRAW position of the ball along the lane (0 at the kick zone); originZ = Lane.originZ; world = current world
function ZoneScenery.update(focus: number, originZ: number, world: number)
	local real = focus + originZ
	local zone = ZoneData.zoneAt(real, world)
	if zone > lastZone and ZoneScenery.onEnter then
		ZoneScenery.onEnter(zone)
	end
	if zone ~= lastZone then
		trimPool(zone)
	end
	lastZone = zone
	-- shown: the gate of the zone the ball is in (behind it) and the gate of the next zone (ahead); the gate after that is built early, hidden
	for z = 1, #ZoneData.Zones do
		local gd = ZoneData.gateD(z, world)
		local show = gd > real - 600 and gd < real + 4500 -- batch AD1: every gate up to 4,500 studs ahead is standing (was: this zone and the next)
		local gate = if show then gateOf(z) else gates[z]
		if gate then
			local key = if show then ("%d|%d"):format(originZ, world) else "hidden"
			if gate.key ~= key then
				gate.key = key
				gate.model:PivotTo(if show then MapKit.at(0, ZoneData.gateD(z, world) - originZ, 0) else HIDE)
			end
		end
	end
end

function ZoneScenery.init(parent: Instance)
	folder = Instance.new("Folder")
	folder.Name = "Zones"
	folder.Parent = parent
end

return ZoneScenery
