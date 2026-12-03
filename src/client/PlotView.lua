--!strict
-- Player figures on the pitches, built on the client from each pad's "Card" Attribute (set by the server).
-- Each player is 6 anchored blocks, no collision; the moves (running in place, juggling, push-ups) are computed by formula
-- and moved in bulk with BulkMoveTo, so 66 players stay cheap. No Humanoids.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local TeamConfig = require(KKE:WaitForChild("TeamConfig"))
local KickSim = require(KKE:WaitForChild("KickSim"))
local UIStyle = require(script.Parent.UIStyle)
local MapKit = require(KKE:WaitForChild("MapKit"))
local Econ = require(KKE:WaitForChild("Econ"))

local PlotView = {}

type Figure = { model: Model, parts: { BasePart }, base: CFrame, kind: number, phase: number, ball: BasePart?, rainbow: boolean, popT: number?, popK: number?, sizes: { Vector3 }? }
local figures: { [BasePart]: Figure } = {}
local SKIN = Color3.fromRGB(235, 200, 160)
local ANIM_RANGE = 260 -- farther than this they stand still to save performance

-- one piece of a block player: mesh made in Blender (PlayerHead, PlayerTorso, PlayerArm*, PlayerLeg*, PitchBall); the shirt colour is set through Color
local function piece(model: Model, name: string, color: Color3, material: Enum.Material, scale: number?): BasePart
	local p = MapKit.clone(name, model)
	if scale then
		p.Size = p.Size * scale
	end
	p.Color = color
	p.Material = material
	return p
end

local POSE: { CFrame } = table.create(6)
local DOWN = CFrame.new(0, -1, 0)
-- positions of the 6 blocks (torso, head, left arm, right arm, left leg, right leg) and the ball at time t
local function pose(f: Figure, t: number): ({ CFrame }, CFrame?)
	local s = math.sin(t)
	local body: CFrame
	local armL, armR, legL, legR = 0, 0, 0, 0
	local ballCF: CFrame? = nil
	if f.kind == 0 then -- running in place
		local a = math.sin(t * 8)
		body = f.base * CFrame.new(0, 2 + math.abs(a) * 0.15, 0)
		legL, legR, armL, armR = a * 0.9, -a * 0.9, -a * 0.8, a * 0.8
	elseif f.kind == 1 then -- juggling
		local k = math.abs(math.sin(t * 2.6))
		body = f.base * CFrame.new(0, 2, 0)
		legR = math.max(0, math.cos(t * 5.2)) * 0.9
		armL, armR = -0.3, 0.3
		ballCF = f.base * CFrame.new(0.5, 1.3 + k * 2.2, -1.3) * CFrame.Angles(t * 6, 0, 0)
	else -- push-ups
		local tilt = math.rad(-80)
		body = f.base * CFrame.new(0, 0.75 + 0.3 * (s * 0.5 + 0.5), 1.4) * CFrame.Angles(tilt, 0, 0)
		armL, armR = -tilt, -tilt
	end
	-- write into ONE reused table (no new table or closure per frame per player); the caller finishes reading it within that same frame
	local out = POSE
	out[1] = body * CFrame.new(0, 1, 0)
	out[2] = body * CFrame.new(0, 2.6, 0)
	out[3] = body * CFrame.new(-1.5, 2, 0) * CFrame.Angles(armL, 0, 0) * DOWN
	out[4] = body * CFrame.new(1.5, 2, 0) * CFrame.Angles(armR, 0, 0) * DOWN
	out[5] = body * CFrame.new(-0.5, 0, 0) * CFrame.Angles(legL, 0, 0) * DOWN
	out[6] = body * CFrame.new(0.5, 0, 0) * CFrame.Angles(legR, 0, 0) * DOWN
	return out, ballCF
end

local function clear(pad: BasePart)
	local f = figures[pad]
	if f then
		f.model:Destroy()
		figures[pad] = nil
	end
end

local function build(pad: BasePart)
	clear(pad)
	local card = pad:GetAttribute("Card")
	if typeof(card) ~= "string" then
		return
	end
	local name, rarity, variant, perSec = TeamConfig.decode(card)
	local R = TeamConfig.Rarities[rarity] or TeamConfig.Rarities[1]
	local V = TeamConfig.Variants[variant]
	local gold = variant == 1
	-- CLUB KIT (batch W2): shirt = the club's primary colour, shorts / trim = its secondary colour. No crest, no number.
	local playerId = Econ.PlayerIdOf[name]
	local playerInfo = playerId and Econ.PlayerById[playerId]
	local club = playerInfo and Econ.Clubs[playerInfo.club]
	local primary = if club then Color3.fromHex(club.colors[1]) else R.color
	local secondary = if club then Color3.fromHex(club.colors[2]) else Color3.new(1, 1, 1)
	local jersey = if gold then V.color else primary
	local skin = if gold then V.color else SKIN
	local mat = if gold then Enum.Material.Metal else Enum.Material.SmoothPlastic

	local model = Instance.new("Model")
	model.Name = "Player"
	-- the mesh already has skin, shorts, socks and boots as vertex colours; white Color = keep those colours, the shirt is tinted by rarity
	local tint = if gold then skin else Color3.new(1, 1, 1)
	local legTint = Color3.new(1, 1, 1):Lerp(secondary, 0.6) -- the legs carry shorts and socks as vertex colours: tint them towards the secondary colour
	local parts: { BasePart } = {
		piece(model, "PlayerTorso", jersey, mat),
		piece(model, "PlayerHead", tint, mat),
		piece(model, "PlayerArmLeft", if gold then jersey else Color3.new(1, 1, 1), mat),
		piece(model, "PlayerArmRight", if gold then jersey else Color3.new(1, 1, 1), mat),
		piece(model, "PlayerLegLeft", if gold then tint else legTint, mat),
		piece(model, "PlayerLegRight", if gold then tint else legTint, mat),
	}
	local slot = (pad:GetAttribute("Slot") or 1) :: number
	local kind = slot % 3
	local ball: BasePart? = nil
	if kind == 1 then
		ball = piece(model, "PitchBall", Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, 0.45)
	end
	-- facing the Kick Spot (+z)
	local base = CFrame.new(pad.Position.X, pad.Position.Y, pad.Position.Z) * CFrame.Angles(0, math.pi, 0)

	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(260, 54)
	bb.StudsOffset = Vector3.new(0, 2.2, 0)
	bb.MaxDistance = 120
	bb.Adornee = parts[2]
	-- name coloured by rarity at size 18, income in green at size 20, ink-outlined text
	local title = UIStyle.text(bb, if V then ("%s [%s]"):format(name, V.name) else name, 18, R.color)
	title.Size = UDim2.new(1, 0, 0, 24)
	local income = UIStyle.text(bb, "+" .. UIStyle.money(perSec) .. "/s", 20, UIStyle.C.green)
	income.Position = UDim2.fromOffset(0, 26)
	income.Size = UDim2.new(1, 0, 0, 26)
	if not pad:GetAttribute("NoLabel") then -- the "player discovery" scene shows the name itself, no name tag needed
		bb.Parent = parts[2]
	end

	local f: Figure = { model = model, parts = parts, base = base, kind = kind, phase = slot * 1.7, ball = ball, rainbow = variant == 2 }
	local cfs, ballCF = pose(f, f.phase)
	for i, p in ipairs(parts) do
		p.CFrame = cfs[i]
	end
	if ball and ballCF then
		ball.CFrame = ballCF
	end
	model.Parent = pad
	figures[pad] = f
end

local function watch(pad: Instance)
	if not pad:IsA("BasePart") or pad:GetAttribute("Slot") == nil then
		return
	end
	pad:GetAttributeChangedSignal("Card"):Connect(function()
		build(pad)
	end)
	pad.Destroying:Connect(function()
		clear(pad)
	end)
	build(pad)
end

-- the figure on this pad jumps once (batch AC9: the new footballer pops up during the pitch cut)
-- strength (batch AD1): 1 = Common ... bigger for rarer players; the figure also stretches and squashes while it jumps
function PlotView.pop(pad: BasePart, strength: number?)
	local f = figures[pad]
	if f then
		f.popT = os.clock()
		f.popK = strength or 1
		if not f.sizes then
			local sizes = {}
			for i, p in ipairs(f.parts) do
				sizes[i] = p.Size
			end
			f.sizes = sizes
		end
	end
end

-- batch U5: hides or shows the figure on this pad for the local player (the bricks of the pitch cut assemble it first)
function PlotView.hide(pad: BasePart, hidden: boolean)
	local f = figures[pad]
	if f then
		for _, d in ipairs(f.model:GetDescendants()) do
			if d:IsA("BasePart") then
				d.LocalTransparencyModifier = if hidden then 1 else 0
			end
		end
	end
end

function PlotView.init()
	task.spawn(function()
		local folder = workspace:WaitForChild("KKEPlots")
		folder.DescendantAdded:Connect(watch)
		for _, d in ipairs(folder:GetDescendants()) do
			watch(d)
		end
	end)
	local moveParts: { BasePart } = {}
	local moveCFs: { CFrame } = {}
	RunService.RenderStepped:Connect(function()
		local now = os.clock()
		local camPos = workspace.CurrentCamera.CFrame.Position
		table.clear(moveParts)
		table.clear(moveCFs)
		for _, f in pairs(figures) do
			if (f.base.Position - camPos).Magnitude < ANIM_RANGE then
				local cfs, ballCF = pose(f, now * 1 + f.phase)
				local popT = f.popT
				if popT then
					local k = (now - popT) / 0.5
					local sizes = f.sizes
					if k >= 1 then
						f.popT = nil
						if sizes then
							for i, p in ipairs(f.parts) do
								p.Size = sizes[i]
							end
						end
					else
						local up = Vector3.new(0, math.sin(k * math.pi) * 2.4 * (f.popK or 1), 0)
						if sizes then -- stretch on the way up, squash on landing
							local s = 1 + 0.22 * math.sin(k * math.pi * 2) * (1 - k)
							for i, p in ipairs(f.parts) do
								p.Size = sizes[i] * Vector3.new(2 - s, s, 2 - s)
							end
						end
						for i = 1, #cfs do
							cfs[i] += up
						end
						if ballCF then
							ballCF += up
						end
					end
				end
				for i, p in ipairs(f.parts) do
					table.insert(moveParts, p)
					table.insert(moveCFs, cfs[i])
				end
				if f.ball and ballCF then
					table.insert(moveParts, f.ball)
					table.insert(moveCFs, ballCF)
				end
				if f.rainbow then -- Rainbow: the shirt keeps changing colour
					f.parts[1].Color = Color3.fromHSV((now * 0.35 + f.phase) % 1, 0.8, 1)
				end
			end
		end
		if #moveParts > 0 then
			workspace:BulkMoveTo(moveParts, moveCFs, Enum.BulkMoveMode.FireCFrameChanged)
		end
	end)
end

return PlotView
