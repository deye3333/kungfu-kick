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
local Features = require(KKE.Features)
local MapKit = require(KKE.MapKit)
local ZoneData = require(KKE.ZoneData)
local MapV2 = require(KKE.MapV2)
local UIStyle = require(script.Parent.UIStyle)
local BrickLane = require(script.Parent.BrickLane)

local ZoneScenery = {}
ZoneScenery.made = 0 -- [DEV] models cloned so far (must not grow while the ball flies)

local SEG = 40
local HIDE = CFrame.new(0, -900, 0)
local BANK = MapV2.BankHeight -- everything except the gates stands on the raised banks beside the lane (batch AC4)
local EDGE_X = 62.5 -- flags and lamps stand on the crest of the bank, in front of the stands
local PROP_X = 96 -- big props stand behind the stands (the stands end at about x = 78)
-- batch B2: Brick lane (client/BrickLane): zone gate, flags and lanterns are Brick pieces (pool names "B:<piece>"); the big zone props stay Cartoon
local BRICK = BrickLane.on()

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

-- batch EL1a: a prop has one of three sizes, set ONCE when it is made (pool key = name @ size class); nothing is scaled, cloned or
-- destroyed while the ball flies once the lane has been laid out.
local SIZES = { 0.95, 1.1, 1.25 }
local function take(key: string, name: string, class: number): Model?
	local list = pool[key]
	local m = list and table.remove(list)
	if not m then
		local folderT = templates()
		local tpl = if string.sub(name, 1, 2) == "B:" then BrickLane.template(string.sub(name, 3)) else folderT and folderT:FindFirstChild("KK2_" .. name)
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		local made = tpl:Clone()
		if class > 0 then
			made:ScaleTo(SIZES[class])
		end
		made:PivotTo(HIDE)
		made.Parent = folder
		m = made
		ZoneScenery.made += 1
	end
	return m
end

-- POOL CAP (batch AC5): a returned prop is kept only while its pool is short; when the ball enters a new zone the props of zones that are
-- not the current one or its neighbours are destroyed. Flags and lamps are shared by every zone and always stay.

local function give(name: string, m: Model)
	local list = pool[name]
	if not list then
		list = {}
		pool[name] = list
	end
	m:PivotTo(HIDE)
	table.insert(list, m)
end

-- batch P1: makes one spare of every big prop of every zone in every size (at most 4 ms per frame). With the endless lane the ball
-- can reach zones whose props were never needed near the kick spot; they must not be made while it flies.
function ZoneScenery.prewarm()
	local t0 = os.clock()
	for _, info in ipairs(ZoneData.Zones) do
		for _, name in ipairs(info.props) do
			for class = 1, #SIZES do
				local key = name .. "@" .. class
				for _ = 1, 6 do
					local list = pool[key]
					if not list or #list < 6 then
						local folderT = templates()
						local tpl = folderT and folderT:FindFirstChild("KK2_" .. name)
						if tpl and tpl:IsA("Model") then
							local made = tpl:Clone()
							made:ScaleTo(SIZES[class])
							give(key, made)
							made.Parent = folder
							ZoneScenery.made += 1
						end
					end
				end
				if os.clock() - t0 > 0.004 then
					task.wait()
					t0 = os.clock()
				end
			end
		end
	end
end

local function tint(m: Model, main: Color3, accent: Color3)
	for _, p in ipairs(m:GetChildren()) do
		if p:IsA("MeshPart") then
			local group = p:GetAttribute("Group")
			if group == "main" or group == "tint" then -- "tint": the club-coloured meshes of the Brick pieces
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

-- main colour of the club whose zone lies at distance `real` (batch S1: the pillars of the side walls)
function ZoneScenery.clubColor(real: number, world: number): Color3
	local main = colors(math.clamp(ZoneData.zoneAt(real, world), 1, #Econ.Clubs))
	return main
end

-- (re)places the scenery of conveyor slot `slot` whose segment centre is drawn at z; real = true distance along the lane of that centre
function ZoneScenery.segment(slot: number, z: number, real: number, shown: boolean, world: number)
	local list = used[slot]
	if list then
		for _, item in ipairs(list) do
			give(item.name, item.model)
		end
	end
	if list then
		table.clear(list)
	else
		list = {}
		used[slot] = list
	end
	if not shown then
		return
	end
	local zone = ZoneData.zoneAt(real, world)
	local info = ZoneData.Zones[zone]
	local main, accent = colors(zone)
	local seg = math.floor(real / SEG)
	local function put(name: string, cf: CFrame, class: number, tinted: boolean)
		local key = if class > 0 then name .. "@" .. class else name
		local m = take(key, name, class)
		if m then
			if tinted then
				tint(m, main, accent)
			end
			m:PivotTo(cf)
			table.insert(list, { name = key, model = m })
		end
	end
	for _, side in ipairs({ 1, -1 }) do
		if seg % 2 == 0 then -- batch AD1 (about 12 pieces per view): a flag on every second segment, a lamp on every fourth, alternating sides
			-- (the cloth of the Brick flag hangs to the other side of its pole than the Cartoon one: turned half a turn)
			put(if BRICK then "B:ZoneFlag" else "ZoneFlag", MapKit.at(side * EDGE_X, z + 20, if (side == 1) ~= BRICK then 0 else 180, BANK), 0, true)
		end
		if (seg + (if side == 1 then 0 else 2)) % 4 == 1 then
			put(if BRICK then "B:Lantern6" else "ZoneLamp", MapKit.at(side * EDGE_X, z - 20, 0, BANK), 0, not BRICK)
		end
		local offset = if side == 1 then 0 else math.floor(info.every / 2)
		if (seg + offset) % info.every == 0 then
			local pick = info.props[1 + math.floor(hash(seg, side) * #info.props)]
			local x = side * (PROP_X + hash(seg, side * 7) * 8)
			local rot = (if side == 1 then 90 else -90) + (hash(seg, side * 13) - 0.5) * 40 -- the front faces the lane, turned a little
			put(pick, MapKit.at(x, z + (hash(seg, side * 3) - 0.5) * 14, rot, BANK), 1 + math.floor(hash(seg, side * 5) * #SIZES), false)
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

local GATES = 20 -- endless lane: gate models (two rounds of the ten clubs)
local gateKey = ""
local function gateOf(slot: number): { model: Model, key: string }?
	local gate = gates[slot]
	local zone = (slot - 1) % #Econ.Clubs + 1 -- the club whose colours and name the gate carries
	if not gate then
		local folderT = templates()
		local tpl = if BRICK then BrickLane.template("ZoneGate") else folderT and folderT:FindFirstChild("KK2_ZoneGate")
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		local m: Model
		local boards = Features.GateBoards
		local postL, postR = BrickLane.template("GatePostL"), BrickLane.template("GatePostR")
		if not boards and BRICK and postL and postR then
			-- batch AF4: gate boards off: only the two posts (tools\BuildGatePosts.lua), each its own meshes: nothing above the lane
			m = Instance.new("Model")
			for _, post in ipairs({ postL, postR }) do
				for _, p in ipairs(post:GetChildren()) do
					p:Clone().Parent = m
				end
			end
			m.WorldPivot = postL:GetPivot()
		else
			m = tpl:Clone()
			if not boards then -- no post templates: the old gate without the meshes that can be taken out
				for _, p in ipairs(m:GetChildren()) do
					if p.Name:match("__beam") or p.Name:match("__board") then
						p:Destroy()
					end
				end
			end
		end
		m.Name = "ZoneGate" .. slot
		local main, accent = colors(zone)
		tint(m, main, accent)
		-- gate boards off: no sign, the club name shows on the HUD when the ball enters the zone
		if boards and BRICK then -- the club name on the dark board of the Brick gate (40 x 6, its front 3.5 studs in front of the gate centre, 25 up)
			-- batch B2c: the name fills about 80% of the board width. TextScaled stops at 100 px, so the canvas is 16 px per stud (not 40):
			-- one line is 5.4 studs high; a name too long for one line wraps to two.
			local label = MapKit.sign(m:GetPivot(), CFrame.new(0, 25, -3.62), Vector2.new(39, 5.8), Enum.NormalId.Front, string.upper(Econ.Clubs[zone].name), m, Color3.new(1, 1, 1))
			label.Font = Enum.Font.FredokaOne
			label.TextWrapped = true
			local pad = label:FindFirstChildOfClass("UIPadding")
			if pad then
				pad.PaddingTop, pad.PaddingBottom = UDim.new(0.03, 0), UDim.new(0.03, 0)
				pad.PaddingLeft, pad.PaddingRight = UDim.new(0.02, 0), UDim.new(0.02, 0)
			end
			local gui = label.Parent
			if gui and gui:IsA("SurfaceGui") then
				gui.CanvasSize = Vector2.new(39 * 16, 5.8 * 16)
				gui.MaxDistance = 3000
			end
		elseif boards then
			writeSign(m, string.upper(Econ.Clubs[zone].name))
		end
		m:PivotTo(HIDE)
		m.Parent = folder
		gate = { model = m, key = "hidden" }
		gates[slot] = gate
	end
	return gate
end

-- the gate of a zone if it has been built (batch GS1: client/GateSmash hides its board / beam for a moment)
function ZoneScenery.gateModel(zone: number): Model?
	local gate = gates[zone]
	return if gate and gate.key ~= "hidden" then gate.model else nil
end

-- focus = DRAW position of the ball along the lane (0 at the kick zone); originZ = Lane.originZ; world = current world
function ZoneScenery.update(focus: number, originZ: number, world: number)
	local real = focus + originZ
	local zone = ZoneData.fullZoneAt(real, world)
	if zone > lastZone and ZoneScenery.onEnter then
		ZoneScenery.onEnter(zone)
	end
	lastZone = zone
	if Econ.Endless then
		-- batch EL1b step 3: the zones have no end. GATES gate models; the gate of zone z uses model (z - 1) mod GATES + 1, which has the
		-- colours of the club of that zone (GATES is a multiple of the ten clubs). Zones lie 320 studs apart, so 20 models cover the view.
		local zLo = math.max(ZoneData.fullZoneAt(math.max(real - 600, 0), world), 1)
		local zHi = ZoneData.fullZoneAt(real + 4500, world) + 1
		local key0 = ("%d|%d|%d|%d"):format(zLo, zHi, originZ, world)
		if key0 ~= gateKey then
			gateKey = key0
			local taken: { [number]: boolean } = {}
			for z = zLo, math.min(zHi, zLo + GATES - 1) do
				local gd = ZoneData.gateD(z, world)
				if gd > real - 600 and gd < real + 4500 then
					local slot = (z - 1) % GATES + 1
					local gate = gateOf(slot)
					if gate then
						taken[slot] = true
						gate.key = "shown"
						gate.model:PivotTo(MapKit.at(0, gd - originZ, 0))
					end
				end
			end
			for slot, gate in pairs(gates) do
				if not taken[slot] and gate.key ~= "hidden" then
					gate.key = "hidden"
					gate.model:PivotTo(HIDE)
				end
			end
		end
		return
	end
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
	task.spawn(function() -- batch EL1a: every zone gate is built at the start (hidden), one per frame
		for z = 1, if Econ.Endless then GATES else #ZoneData.Zones do
			gateOf(z)
			task.wait()
		end
	end)
end

return ZoneScenery
