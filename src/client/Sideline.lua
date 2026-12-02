--!strict
-- SPECTATORS NEAR THE KICK SPOT (batch M): low-poly onlookers standing behind a low rope fence on both sides of the lane, from the Kick Spot to ~100 studs.
-- Every shape is a mesh made in Blender (blender/build_crowd_v1.py, ReplicatedStorage.KKE.CrowdMeshes): 3 poses x 5 shirt colours + a rope fence section.
-- Each person gets 1 of 5 shirt colours, stands in pose A (arms down) or B (hands clasped), bobbing gently when idle; on a Perfect kick, a Special Move
-- or a boss defeat they switch to pose C (arms up in a V) and jump for 1.2 s. With Reduce motion on they stand still. Only runs while the camera is within 150 studs.
-- Motion is client-side, no Humanoids, no physics. Gaps are left in front of the pitch gates (d = 0 and d = 60).
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local CrowdData = require(KKE:WaitForChild("CrowdData"))
local MapKit = require(KKE:WaitForChild("MapKit"))
local Lane = require(script.Parent.Lane)
local UIMotion = require(script.Parent.UIMotion)

local Sideline = {}

local FENCE_X = 52.6 -- lane edge at 50, wall frame posts reach 51.8
local CROWD_X = 55.2
local SPOTS = { 11, 17, 23, 29, 35, 41, 47, 52.5, 69, 77, 85, 93 } -- 12 people per side = 24 people (cap per lane)
local FENCES = { { 8, 53 }, { 67, 99 } } -- two fence sections, leaving a gap in front of the pitch gates
local RANGE = 150
local CHEER_TIME = 1.2
local COLORS = { "Red", "Blue", "Yellow", "Green", "Purple" }
local HIDE = CFrame.new(0, -900, 0)

type Person = { idle: BasePart, up: BasePart, idleName: string, upName: string, x: number, d: number, rot: number, phase: number, shown: number }
local people: { Person } = {}
local fences: { { part: BasePart, x: number, d: number } } = {}
local cheerAt = -10
local lastOrigin = math.huge
local still = false

local function clone(name: string, parent: Instance): BasePart
	local p = ((KKE:WaitForChild("CrowdMeshes") :: Instance):WaitForChild(name) :: BasePart):Clone()
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	p.CastShadow = true -- spectator row and fence next to the lane: cast shadows
	p.CFrame = HIDE
	p.Parent = parent
	return p
end

local function cf(name: string, x: number, d: number, rot: number, up: number): CFrame
	return CFrame.new(x, MapKit.GroundY + up, d - Lane.originZ) * CFrame.Angles(0, rot, 0) * CFrame.new(CrowdData.Items[name].centre)
end

function Sideline.init()
	if #people > 0 then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "KKESideline"
	local rng = Random.new(2026)
	for _, side in ipairs({ 1, -1 }) do
		local rot = side * math.pi / 2 -- facing the lane
		for _, d in ipairs(SPOTS) do
			local color = COLORS[rng:NextInteger(1, #COLORS)]
			local idleName = ("Fan_%s_%s"):format(if rng:NextNumber() < 0.5 then "A" else "B", color)
			local upName = "Fan_C_" .. color
			table.insert(people, { idle = clone(idleName, folder), up = clone(upName, folder), idleName = idleName, upName = upName,
				x = side * (CROWD_X + rng:NextNumber(-0.5, 0.7)), d = d + rng:NextNumber(-0.8, 0.8), rot = rot + rng:NextNumber(-0.25, 0.25), phase = rng:NextNumber(0, 6.28), shown = 0 })
		end
		for _, span in ipairs(FENCES) do
			local n = math.max(1, math.floor((span[2] - span[1]) / 12 + 0.5))
			local len = (span[2] - span[1]) / n
			for k = 1, n do
				local p = clone("RopeFence", folder)
				local size = CrowdData.Items.RopeFence.size
				p.Size = Vector3.new(size.X * len / 12, size.Y, size.Z)
				table.insert(fences, { part = p, x = side * FENCE_X, d = span[1] + (k - 0.5) * len })
			end
		end
	end
	folder.Parent = workspace
	RunService.RenderStepped:Connect(function()
		local moved = Lane.originZ ~= lastOrigin
		if moved then -- floating origin shifted: move the fences and people along
			lastOrigin = Lane.originZ
			for _, f in ipairs(fences) do
				f.part.CFrame = CFrame.new(f.x, MapKit.GroundY + CrowdData.Items.RopeFence.centre.Y, f.d - Lane.originZ) * CFrame.Angles(0, math.pi / 2, 0)
			end
		end
		local camZ = workspace.CurrentCamera.CFrame.Position.Z + Lane.originZ
		local near = camZ > -RANGE and camZ < 100 + RANGE
		local now = os.clock()
		local cheering = now - cheerAt < CHEER_TIME and not UIMotion.reduced
		if not near or UIMotion.reduced then -- out of range or Reduce motion: stand still in the idle pose (set once)
			if still and not moved then
				return
			end
			still = true
			for _, p in ipairs(people) do
				p.idle.CFrame = cf(p.idleName, p.x, p.d, p.rot, 0)
				p.up.CFrame = HIDE
				p.shown = 1
			end
			return
		end
		still = false
		for _, p in ipairs(people) do
			if cheering then
				local k = (now - cheerAt) / CHEER_TIME
				local jump = math.abs(math.sin(k * math.pi * 3 + p.phase * 0.15)) * 1.5 * (1 - k * 0.4)
				p.up.CFrame = cf(p.upName, p.x, p.d, p.rot, jump)
				if p.shown ~= 2 then
					p.idle.CFrame = HIDE
					p.shown = 2
				end
			else
				p.idle.CFrame = cf(p.idleName, p.x, p.d, p.rot, math.abs(math.sin(now * 2.1 + p.phase)) * 0.14)
				if p.shown ~= 1 then
					p.up.CFrame = HIDE
					p.shown = 1
				end
			end
		end
	end)
end

-- jump and raise hands for 1.2 s: Perfect kick, Special Move, boss defeat
function Sideline.cheer()
	cheerAt = os.clock()
end

return Sideline
