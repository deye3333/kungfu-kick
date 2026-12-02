--!strict
-- STROBE (batch AF4, dev check /kk strobe on|off, place owner only): while it is on, a faint ghost ball is left on the flight path
-- every 0.1 s, so the whole path of a kick can be read in one picture. The ghosts stay after the kick and are cleared by the next one.
-- All ghosts are made when the strobe is switched on (none during a flight). Positions are kept in real lane coordinates and
-- drawn at z - Lane.originZ, also after the lane goes back to the kick spot.
local RunService = game:GetService("RunService")
local Lane = require(script.Parent.Lane)

local Strobe = {}

Strobe.on = false
local COUNT = 110
local STEP = 0.1
local FAR = CFrame.new(0, -500, 0)
local parts: { BasePart } = {}
local px, py, pz = table.create(COUNT, 0), table.create(COUNT, 0), table.create(COUNT, 0)
local used = 0
local acc = 0
local drawnOrigin = 0
local conn: RBXScriptConnection? = nil
local folder: Folder? = nil

local function redraw()
	drawnOrigin = Lane.originZ
	for i = 1, used do
		parts[i].CFrame = CFrame.new(px[i], py[i], pz[i] - drawnOrigin)
	end
end

function Strobe.set(on: boolean)
	Strobe.on = on
	if on and not folder then
		local f = Instance.new("Folder")
		f.Name = "KKE_Strobe"
		for i = 1, COUNT do
			local p = Instance.new("Part")
			p.Shape = Enum.PartType.Ball
			p.Size = Vector3.new(2.2, 2.2, 2.2)
			p.Anchored = true
			p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
			p.Material = Enum.Material.SmoothPlastic
			p.Color = if i % 5 == 1 then Color3.fromRGB(255, 120, 40) else Color3.new(1, 1, 1) -- every half second in orange
			p.Transparency = 0.35
			p.CFrame = FAR
			p.Parent = f
			parts[i] = p
		end
		f.Parent = workspace
		folder = f
		conn = RunService.Heartbeat:Connect(function()
			if used > 0 and drawnOrigin ~= Lane.originZ then
				redraw()
			end
		end)
	elseif not on and folder then
		if conn then
			conn:Disconnect()
			conn = nil
		end
		folder:Destroy()
		folder = nil
		table.clear(parts)
		used = 0
	end
end

-- a new kick: the ghosts of the last one go away
function Strobe.begin()
	if not Strobe.on then
		return
	end
	for i = 1, used do
		parts[i].CFrame = FAR
	end
	used = 0
	acc = STEP -- the first ghost at once
end

-- x, y: as drawn; zr: real lane z
function Strobe.step(x: number, y: number, zr: number, dt: number)
	acc += dt
	if acc < STEP or used >= COUNT or #parts < COUNT then
		return
	end
	acc -= STEP
	if drawnOrigin ~= Lane.originZ then
		redraw()
	end
	used += 1
	px[used], py[used], pz[used] = x, y, zr
	parts[used].CFrame = CFrame.new(x, y, zr - drawnOrigin)
end

return Strobe
