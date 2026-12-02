--!strict
-- IMPACT FRAMES (batch NB2, Features.ImpactFrames): the screen beat of a strong landing (impact level 4 and 5). ONE white frame, then ONE
-- dark frame with rays that spread from the landing point, and speed lines around the edge of the screen for 0.2 s. Never more than these
-- two flash frames per kick; nothing at all with reduced motion. The 3D part of the beat (shock ring, floor bricks, dust) is
-- client/ImpactFX. Every Frame is made once, on the first use; a play only moves and shows them.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local ImpactFrames = {}

local RAYS = 16
local LINES = 22
local LINE_TIME = 0.2

local gui: ScreenGui? = nil
local flash: Frame
local dark: Frame
local rays: { Frame } = {}
local lines: { Frame } = {}
local lineDir: { Vector2 } = {}
local lineAt: { Vector2 } = {}
local conn: RBXScriptConnection? = nil
local rng = Random.new()
ImpactFrames.plays = 0

local function bar(parent: Instance, color: Color3, z: number): Frame
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.BorderSizePixel = 0
	f.BackgroundColor3 = color
	f.ZIndex = z
	f.Visible = false
	f.Parent = parent
	return f
end

local function build()
	local g = Instance.new("ScreenGui")
	g.Name = "KKE_ImpactFrames"
	g.IgnoreGuiInset = true
	g.ResetOnSpawn = false
	g.DisplayOrder = 40
	g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	gui = g
	flash = bar(g, Color3.new(1, 1, 1), 1)
	flash.AnchorPoint = Vector2.zero
	flash.Size = UDim2.fromScale(1, 1)
	dark = bar(g, Color3.fromRGB(8, 8, 14), 1)
	dark.AnchorPoint = Vector2.zero
	dark.Size = UDim2.fromScale(1, 1)
	dark.BackgroundTransparency = 0.12
	dark.ClipsDescendants = true
	for i = 1, RAYS do
		rays[i] = bar(dark, Color3.new(1, 1, 1), 2)
		rays[i].Visible = true
	end
	for i = 1, LINES do
		lines[i] = bar(g, Color3.new(1, 1, 1), 3)
	end
end

local function hideAll()
	flash.Visible = false
	dark.Visible = false
	for _, l in ipairs(lines) do
		l.Visible = false
	end
end

-- at: the landing point on the screen (pixels); level 4 or 5; tone: colour of the kick (every second ray)
function ImpactFrames.play(at: Vector2, level: number, tone: Color3)
	if not gui then
		build()
	end
	local g = gui :: ScreenGui
	local view = g.AbsoluteSize
	if view.X < 10 then
		return
	end
	ImpactFrames.plays += 1
	local reach = view.Magnitude
	local turn = rng:NextNumber(0, math.pi * 2)
	for i, r in ipairs(rays) do
		local a = turn + (i + rng:NextNumber(-0.3, 0.3)) / RAYS * math.pi * 2
		local inner = (0.05 + rng:NextNumber(0, 0.05)) * view.Y
		local len = reach
		local c = at + Vector2.new(math.cos(a), math.sin(a)) * (inner + len / 2)
		r.Position = UDim2.fromOffset(c.X, c.Y)
		r.Size = UDim2.fromOffset(len, (if i % 2 == 0 then 0.012 else 0.005) * view.Y * (0.8 + 0.2 * level))
		r.Rotation = math.deg(a)
		r.BackgroundColor3 = if i % 4 == 0 then tone else Color3.new(1, 1, 1)
	end
	local mid = view / 2
	for i, l in ipairs(lines) do
		local a = (i + rng:NextNumber(-0.4, 0.4)) / LINES * math.pi * 2
		local dir = Vector2.new(math.cos(a), math.sin(a))
		-- on an ellipse close to the edge of the screen, pointing at the middle
		lineAt[i] = mid + Vector2.new(dir.X * view.X * 0.47, dir.Y * view.Y * 0.47)
		lineDir[i] = dir
		l.Size = UDim2.fromOffset(rng:NextNumber(0.08, 0.2) * view.Y, rng:NextNumber(0.003, 0.007) * view.Y)
		l.Rotation = math.deg(a)
		l.BackgroundTransparency = 0.1
		l.Position = UDim2.fromOffset(lineAt[i].X, lineAt[i].Y)
		l.Visible = true
	end
	flash.BackgroundTransparency = 0.05
	flash.Visible = true
	dark.Visible = false
	local frame, t = 0, 0
	if conn then
		conn:Disconnect()
	end
	conn = RunService.RenderStepped:Connect(function(dt)
		if workspace:GetAttribute("KKE_Pause") == true then -- [DEV] frozen for a picture
			return
		end
		frame += 1
		t += dt
		if frame == 1 then
			flash.Visible = false
			dark.Visible = true
		elseif frame == 2 then
			dark.Visible = false
		end
		local u = math.clamp(t / LINE_TIME, 0, 1)
		for i, l in ipairs(lines) do
			local p = lineAt[i] + lineDir[i] * (u * 0.06 * view.Y)
			l.Position = UDim2.fromOffset(p.X, p.Y)
			l.BackgroundTransparency = 0.1 + 0.9 * u * u
		end
		if frame >= 2 and u >= 1 then
			hideAll()
			if conn then
				conn:Disconnect()
				conn = nil
			end
		end
	end)
end

function ImpactFrames.stop()
	if conn then
		conn:Disconnect()
		conn = nil
	end
	if gui then
		hideAll()
	end
end

return ImpactFrames
