--!strict
-- 5 pitches in one row behind the kick zone, gates facing it, scaled by TeamConfig.PitchScale (TeamConfig.PlotCenters / pitchCFrame, batch AC6). The pitch model is the "MiniPitch" module made in Blender (via MapKit),
-- all six pitches share one module and differ only in accent colour. The server assigns an empty pitch to a player on join and takes it back on leave.
-- Display state (pitch owner, locked slots, player on a slot) is set with Attributes so every client builds the player models itself.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Conns = require(script.Parent.Conns)
local KKE = ReplicatedStorage:WaitForChild("KKE")
local TeamConfig = require(KKE:WaitForChild("TeamConfig"))
local MapKit = require(KKE:WaitForChild("MapKit"))
local MapData = require(KKE:WaitForChild("MapData"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local Econ = require(KKE:WaitForChild("Econ"))
local BrickStart = require(script.Parent.BrickStart)

local Plots = {}

export type Plot = { index: number, model: Model, pads: { BasePart }, sign: TextLabel, owner: Player? }
local plots: { Plot } = {}

local PAD_OPEN = Color3.fromRGB(255, 197, 49)
local PAD_LOCKED = Color3.fromRGB(110, 116, 132)
local SCALE = TeamConfig.PitchScale
local PITCH_OFFSET = TeamConfig.GateOffset -- the grass centre is this far from the gate (module origin)

-- a map module placed at `origin` and scaled about that origin (the module mesh is authored at full size)
local function placeScaled(name: string, origin: CFrame, parent: Instance, scale: number, color: Color3?): MeshPart
	local part = MapKit.place(name, origin, parent, color)
	local offset = origin:ToObjectSpace(part.CFrame)
	part.Size = part.Size * scale
	part.CFrame = origin * (offset.Rotation + offset.Position * scale)
	return part
end

local function buildPlot(index: number, center: Vector3, folder: Instance): Plot
	local model = Instance.new("Model")
	model.Name = "Plot" .. index
	model:SetAttribute("Index", index)
	-- the module origin is at the gate and the module extends towards its own -X, so it is placed in the pitch frame, GateOffset along local +X
	local pitch = (TeamConfig.pitchCFrame(index, MapKit.GroundY) or CFrame.new(center.X, MapKit.GroundY, center.Z)) :: CFrame
	local origin = pitch * CFrame.new(PITCH_OFFSET, 0, 0)
	local base = placeScaled("MiniPitch", origin, model, SCALE)
	model.PrimaryPart = base
	local accent = placeScaled("MiniPitchLabel", origin, model, SCALE, MapData.Accent[(index - 1) % #MapData.Accent + 1])
	-- batch B1b (art style v2 "Brick"): the Brick pitch is the visual; the Cartoon module stays as the invisible PrimaryPart and collider
	local brickAt = if BrickStart.on() then BrickStart.pitchOrigin(index) else nil
	if brickAt and BrickStart.place("Pitch", brickAt, model) then
		for _, p in ipairs({ base, accent }) do
			p.Transparency = 1
			p.CastShadow = false
		end
	else
		brickAt = nil
	end

	-- 11 position slots (the marker disc is a Blender mesh); slot coordinates are relative to the grass centre
	local pads = {}
	for i, pos in ipairs(TeamConfig.Pads) do
		local padAt = pitch * CFrame.new(pos.x * SCALE, 0.1, pos.z * SCALE)
		if brickAt then -- batch B2: Brick: the formation is turned a quarter turn, so the keeper stands in front of the brick goal (back of the pitch, world -Z) and the strikers by the gate
			padAt = CFrame.new(brickAt.Position.X + pos.x, padAt.Y, brickAt.Position.Z + pos.z * BrickStart.FormationDepth)
		end
		local pad: BasePart? = nil
		if brickAt then -- a 2 x 2 slot tile on the pitch slab, on whole studs (at most half a stud from the slot position)
			pad = BrickStart.part("SlotTile", BrickStart.at(math.round(padAt.X), math.round(padAt.Z), 0, BrickStart.SlabTop), model)
			if pad then
				pad.Color = PAD_LOCKED
			end
		end
		if not pad then
			pad = placeScaled("PlayerPad", padAt, model, 0.85, PAD_LOCKED)
		end
		assert(pad, "pad template missing")
		pad.Name = "Pad" .. i
		pad:SetAttribute("Slot", i)
		pad:SetAttribute("Locked", true)
		pads[i] = pad
	end
	-- owner name sign on the gate, facing the kick zone
	local label: TextLabel
	if brickAt then -- on the dark board above the gate (the board front is 19.8 studs in front of the pitch centre)
		label = MapKit.sign(CFrame.new(brickAt.Position + Vector3.new(0, 13.5, 19.73)), CFrame.identity, Vector2.new(9.6, 2.3), Enum.NormalId.Back, "Empty pitch", model, Color3.new(1, 1, 1))
		label.Font = Enum.Font.FredokaOne
		label.TextStrokeColor3 = Color3.new(0, 0, 0)
		label.TextStrokeTransparency = 0
	else
		label = MapKit.sign(origin, CFrame.new(0.05, 7.0 * SCALE, 0) * CFrame.Angles(0, math.rad(90), 0), Vector2.new(10.6 * SCALE, 2.4 * SCALE), Enum.NormalId.Back, "Empty pitch", model, Color3.new(1, 1, 1))
	end

	model.Parent = folder
	return { index = index, model = model, pads = pads, sign = label, owner = nil }
end

function Plots.build()
	local old = workspace:FindFirstChild("KKEPlots")
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = "KKEPlots"
	for i, center in ipairs(TeamConfig.PlotCenters) do
		plots[i] = buildPlot(i, center, folder)
	end
	folder.Parent = workspace
end

function Plots.all(): { Plot }
	return plots
end

function Plots.of(player: Player): Plot?
	for _, p in ipairs(plots) do
		if p.owner == player then
			return p
		end
	end
	return nil
end

function Plots.assign(player: Player): Plot?
	for _, p in ipairs(plots) do
		if not p.owner then
			p.owner = player
			p.model:SetAttribute("Owner", player.UserId)
			p.sign.Text = player.DisplayName .. "'s pitch"
			-- second line on the sign: the pitch's total Cash per second, updated when the team changes (Team sets Attribute CashPerSec)
			local function show()
				if p.owner ~= player then
					return
				end
				local per = player:GetAttribute("CashPerSec")
				per = if typeof(per) == "number" then per else 0
				local belt = player:GetAttribute("Belt")
				belt = if typeof(belt) == "number" then belt else 0
				p.sign.Text = ("%s · %s Belt\n+$%s/s"):format(player.DisplayName, Econ.Belts[(belt :: number) + 1] or "?", KickSim.fmt(per :: number))
			end
			Conns.on(player, player:GetAttributeChangedSignal("CashPerSec"), show)
			Conns.on(player, player:GetAttributeChangedSignal("Belt"), show)
			show()
			return p
		end
	end
	return nil -- no pitch left (server has more than 6 players)
end

-- puts the owner's character just outside the gate of their own pitch, facing the kick zone (on spawn and when the pitch is assigned)
function Plots.sendHome(player: Player)
	local p = Plots.of(player)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local home = p and TeamConfig.homeCFrame(p.index, MapKit.GroundY + 3)
	if home and char and root and root:IsA("BasePart") then
		char:PivotTo(home)
	end
end

function Plots.release(player: Player)
	local p = Plots.of(player)
	if not p then
		return
	end
	p.owner = nil
	p.model:SetAttribute("Owner", nil)
	p.sign.Text = "Empty pitch"
	for _, pad in ipairs(p.pads) do
		pad:SetAttribute("Card", nil)
		pad:SetAttribute("Locked", true)
		pad.Color = PAD_LOCKED
	end
end

-- update one slot's visuals: open/locked and the player standing on it (card = a TeamConfig.encode string or nil)
function Plots.setPad(p: Plot, slot: number, locked: boolean, card: string?)
	local pad = p.pads[slot]
	pad:SetAttribute("Locked", locked)
	pad:SetAttribute("Card", card)
	pad.Color = if locked then PAD_LOCKED else PAD_OPEN
end

return Plots
