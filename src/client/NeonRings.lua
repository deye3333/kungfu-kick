--!strict
-- NEON MARKERS of every "stand here" interaction spot (batch AC7 supplement). Every spot that works by standing in it gets one:
-- a steady neon line on the ground that follows the EXACT trigger area (the same radius / rectangle the code checks), plus a bright piece
-- that runs around it (one lap in about 3 seconds). While the local player stands inside, the line is brighter and runs faster.
--   NeonRings.circle(centre, radius, color)                -> marker   (round spots)
--   NeonRings.rect(centreCF, sizeX, sizeZ, color)          -> marker   (the kick zone)
--   marker:destroy()
-- All shapes are Blender-made meshes (ReplicatedStorage.KK_MapV2: KK2_NeonRing, KK2_NeonArc, KK2_NeonBar), material Neon, 0.05 above the ground.
-- ONE RenderStepped loop moves every marker; only markers within 150 studs of the camera and on screen are updated.
-- With Reduce motion the bright piece stands still.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIMotion = require(script.Parent.UIMotion)

local Features = require(ReplicatedStorage:WaitForChild("KKE"):WaitForChild("Features"))

local NeonRings = {}

-- height of a marker above MapKit.GroundY: `up` on the Cartoon paving, `brickUp` in the Brick start area (bare ground or a brick pad)
function NeonRings.up(up: number, brickUp: number): number
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	return if Features.MapStyle == "Brick" and kit and kit:FindFirstChild("KKB_UpgradePad") then brickUp else up
end

local RANGE = 150
local LAP = 3 -- seconds per lap
local LIFT = 0.05
local REF = 2 -- the ring meshes are modelled at radius 2

type Marker = { kind: string, centre: Vector3, cf: CFrame, radius: number, sx: number, sz: number, color: Color3, base: { BasePart }, run: { BasePart }, phase: number, inside: boolean, alive: boolean, destroy: (Marker) -> () }
local markers: { Marker } = {}
local folder: Folder? = nil
local started = false

local function mesh(name: string): MeshPart?
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local model = kit and kit:FindFirstChild("KK2_" .. name)
	local part = model and model:FindFirstChildWhichIsA("MeshPart", true)
	if not part then
		return nil
	end
	local p = part:Clone()
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
	p.Material = Enum.Material.Neon
	if not folder then
		local f = Instance.new("Folder")
		f.Name = "KKENeon"
		f.Parent = workspace
		folder = f
	end
	p.Parent = folder
	return p
end

local function look(m: Marker)
	local dim = m.color:Lerp(Color3.new(0, 0, 0), 0.25)
	for _, p in ipairs(m.base) do
		p.Color = if m.inside then m.color else dim
		p.Transparency = if m.inside then 0.15 else 0.45
	end
	for _, p in ipairs(m.run) do
		p.Color = if m.inside then m.color:Lerp(Color3.new(1, 1, 1), 0.45) else m.color:Lerp(Color3.new(1, 1, 1), 0.15)
		p.Transparency = 0
	end
end

-- position on the outline of a rectangle (half sizes hx, hz) at distance s along it, and the direction of travel
local function onRect(hx: number, hz: number, s: number): (number, number, boolean)
	local w, d = hx * 2, hz * 2
	s %= (w + d) * 2
	if s < w then
		return -hx + s, hz, true
	elseif s < w + d then
		return hx, hz - (s - w), false
	elseif s < w * 2 + d then
		return hx - (s - w - d), -hz, true
	end
	return -hx, -hz + (s - w * 2 - d), false
end

local function place(m: Marker)
	if m.kind == "circle" then
		for _, p in ipairs(m.run) do
			p.CFrame = CFrame.new(m.centre) * CFrame.Angles(0, m.phase * math.pi * 2, 0)
		end
	else
		local perimeter = (m.sx + m.sz) * 2
		for i, p in ipairs(m.run) do
			local x, z, alongX = onRect(m.sx / 2, m.sz / 2, (m.phase + (i - 1) / #m.run) * perimeter)
			p.CFrame = m.cf * CFrame.new(x, 0, z) * CFrame.Angles(0, if alongX then 0 else math.pi / 2, 0)
		end
	end
end

local function start()
	if started then
		return
	end
	started = true
	RunService.RenderStepped:Connect(function(dt: number)
		local camera = workspace.CurrentCamera
		local char = Players.LocalPlayer.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		local pos = if root and root:IsA("BasePart") then root.Position else nil
		for i = #markers, 1, -1 do
			local m = markers[i]
			if not m.alive then
				table.remove(markers, i)
				continue
			end
			local inside = false
			if pos then
				if m.kind == "circle" then
					inside = Vector3.new(pos.X - m.centre.X, 0, pos.Z - m.centre.Z).Magnitude <= m.radius
				else
					local l = m.cf:PointToObjectSpace(pos)
					inside = math.abs(l.X) <= m.sx / 2 and math.abs(l.Z) <= m.sz / 2
				end
			end
			if inside ~= m.inside then
				m.inside = inside
				look(m)
			end
			if UIMotion.reduced or (camera.CFrame.Position - m.centre).Magnitude > RANGE then
				continue
			end
			local _, onScreen = camera:WorldToViewportPoint(m.centre)
			if not onScreen and not inside and m.kind == "circle" then
				continue
			end
			m.phase = (m.phase + dt / LAP * (if inside then 2 else 1)) % 1
			place(m)
		end
	end)
end

local function destroy(m: Marker)
	m.alive = false
	for _, p in ipairs(m.base) do
		p:Destroy()
	end
	for _, p in ipairs(m.run) do
		p:Destroy()
	end
end

-- round spot: centre on the ground, radius = the radius the code checks
function NeonRings.circle(centre: Vector3, radius: number, color: Color3): Marker
	local at = centre + Vector3.new(0, LIFT, 0)
	local m: Marker = { kind = "circle", centre = at, cf = CFrame.new(at), radius = radius, sx = 0, sz = 0, color = color, base = {}, run = {}, phase = math.random(), inside = false, alive = true, destroy = destroy }
	local k = radius / REF
	local ring = mesh("NeonRing")
	if ring then
		ring.Size = Vector3.new(ring.Size.X * k, ring.Size.Y * 1.25, ring.Size.Z * k)
		ring.CFrame = CFrame.new(at)
		table.insert(m.base, ring)
	end
	local arc = mesh("NeonArc")
	if arc then
		arc.Size = Vector3.new(arc.Size.X * k, arc.Size.Y, arc.Size.Z * k)
		table.insert(m.run, arc)
	end
	look(m)
	place(m)
	table.insert(markers, m)
	start()
	return m
end

-- rectangular zone: cf = centre on the ground (its X and Z axes are the sides), the line runs along the four edges
function NeonRings.rect(cf: CFrame, sizeX: number, sizeZ: number, color: Color3): Marker
	local at = cf + Vector3.new(0, LIFT, 0)
	local m: Marker = { kind = "rect", centre = at.Position, cf = at, radius = 0, sx = sizeX, sz = sizeZ, color = color, base = {}, run = {}, phase = 0, inside = false, alive = true, destroy = destroy }
	for _, e in ipairs({ { 0, sizeZ / 2, sizeX, 0 }, { 0, -sizeZ / 2, sizeX, 0 }, { sizeX / 2, 0, sizeZ, 90 }, { -sizeX / 2, 0, sizeZ, 90 } }) do
		local bar = mesh("NeonBar")
		if bar then
			bar.Size = Vector3.new(e[3], bar.Size.Y, bar.Size.Z)
			bar.CFrame = at * CFrame.new(e[1], 0, e[2]) * CFrame.Angles(0, math.rad(e[4]), 0)
			table.insert(m.base, bar)
		end
	end
	for _ = 1, 4 do -- four bright runners, evenly spaced around the outline
		local bar = mesh("NeonBar")
		if bar then
			bar.Size = Vector3.new(6, bar.Size.Y * 1.5, bar.Size.Z * 1.6)
			table.insert(m.run, bar)
		end
	end
	look(m)
	place(m)
	table.insert(markers, m)
	start()
	return m
end

return NeonRings
