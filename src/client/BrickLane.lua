--!strict
-- BRICK LANE (batch B2, art style v2 "Brick"): helpers for the Brick pieces of the kick lane. The pieces are templates "KKB_<piece>" in
-- ReplicatedStorage.KK_MapV2 (tools\BuildBrick.lua; meshes from blender\brick\build_b2.py). Used by client/Stands (floor, banks, stands,
-- spectator rows, clouds), client/ZoneScenery (zone gates, flags, lanterns) and client/Lane (mark pillars) while BrickLane.on() is true:
-- Features.BrickLane and Features.MapStyle == "Brick" and the templates exist (shared/MapV2.brickLane). Otherwise the Cartoon lane is drawn.
-- Rules of the style: a brick mesh is never scaled and only turned in quarter turns. Brick meshes never collide.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local MapKit = require(KKE:WaitForChild("MapKit"))
local MapV2 = require(KKE:WaitForChild("MapV2"))

local BrickLane = {}

BrickLane.HIDE = CFrame.new(0, -900, 0)

local state: boolean? = nil
function BrickLane.on(): boolean
	if state == nil then
		state = MapV2.brickLane()
	end
	return state == true
end

function BrickLane.template(name: string): Model?
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local tpl = kit and kit:FindFirstChild("KKB_" .. name)
	return if tpl and tpl:IsA("Model") then tpl else nil
end

-- origin of a piece at lane position (x, z), `up` studs above the ground, turned `turns` quarter turns
function BrickLane.at(x: number, z: number, turns: number?, up: number?): CFrame
	return CFrame.new(x, MapKit.GroundY + (up or 0), z) * CFrame.Angles(0, math.rad(90 * (turns or 0)), 0)
end

-- a clone of the piece, parked out of sight
function BrickLane.model(name: string, parent: Instance): Model?
	local tpl = BrickLane.template(name)
	if not tpl then
		return nil
	end
	local m = tpl:Clone()
	m:PivotTo(BrickLane.HIDE)
	m.Parent = parent
	return m
end

-- a single-mesh piece as one MeshPart (spectator rows: moved every frame) and its offset from the piece origin
function BrickLane.part(name: string, parent: Instance): (MeshPart, CFrame)
	local tpl = BrickLane.template(name)
	local src = if tpl then tpl:FindFirstChildWhichIsA("MeshPart") else nil
	if not tpl or not src then
		error("Brick lane template missing: " .. name)
	end
	local p = src:Clone()
	p.CFrame = BrickLane.HIDE
	p.Parent = parent
	return p, tpl:GetPivot():ToObjectSpace(src.CFrame)
end

-- the white meshes of group "tint" take the club colour
function BrickLane.tint(m: Model, color: Color3)
	for _, p in ipairs(m:GetChildren()) do
		if p:IsA("MeshPart") and p:GetAttribute("Group") == "tint" then
			p.Color = color
		end
	end
end

-- invisible collision block
function BrickLane.block(size: Vector3, parent: Instance): Part
	local c = Instance.new("Part")
	c.Name = "Collide"
	c.Anchored = true
	c.Transparency = 1
	c.CastShadow = false
	c.CanQuery, c.CanTouch = false, false
	c.Size = size
	c.CFrame = BrickLane.HIDE
	c.Parent = parent
	return c
end

return BrickLane
