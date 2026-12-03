--!strict
-- TRAIN FEEL (batch AE1): the "feel" of the wall drill, client-side visuals only (the server state is never touched).
--   TrainFeel.view(spot, ignore)      three-quarter side camera of the drill: goal CFrame, field of view, the side chosen
--   TrainFeel.wallHit(...)            the wall gives on impact (recoil + small tilt, one damped overshoot, back at rest within 0.30 s),
--                                     one Neon ring opens flat on the wall face and a few chunks in the wall's colour pop out and drop
--   TrainFeel.settle(model, rest)     puts a wall back on its rest pivot at once (STOP, tier change, respawn, leaving)
--   TrainFeel.xpPop(at, text, bonus)  "+N XP" beside the wall impact: soft bounce, drifts up, fades (pooled BillboardGuis)
--   TrainFeel.growth(feet, bonus)     a few Neon chunks rise from around the feet while shrinking + one thin ring pulses on the ground
-- Everything is pivot based: no part names, mesh ids or part counts of the wall are assumed, so any wall model works.
-- Meshes come from the Blender-made pools of client/VfxKit (ShockRing, Shard_Brick_2); nothing is created per hit.
local Players = game:GetService("Players")
local VfxKit = require(script.Parent.VfxKit)
local UIMotion = require(script.Parent.UIMotion)

local TrainFeel = {}

-- CAMERA: position = M - a*R*cos(t) + s*R*sin(t) + up*H, looking at M (a = player to wall, M = midpoint 2 studs above the ground)
TrainFeel.View = { Angle = math.rad(66), Extra = 7, Height = 2, Fov = 58, Ease = 0.35 }
-- WALL: recoil distance (studs), tilt (degrees), time to the deepest point, time until it is at rest again
TrainFeel.Wall = { Recoil = 0.25, Tilt = 2.5, In = 0.06, Total = 0.30, Bonus = 1.3 }

local CYAN = Color3.fromHex("39D8FF")
local YELLOW = Color3.fromHex("FFE14A")
local CHUNK = "Shard_Brick_2" -- nearly cubic Blender chunk

function TrainFeel.view(spot: CFrame, wallAhead: number, ignore: { Instance }): (CFrame, number, string)
	local V = TrainFeel.View
	local a = spot.LookVector
	local ground = spot.Position
	local mid = ground + a * (wallAhead / 2) + Vector3.new(0, 2, 0)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	local targets = {
		ground + Vector3.new(0, 0.6, 0),
		ground + a * 1.6 + Vector3.new(0, 0.8, 0),
		ground + a * (wallAhead - 0.3) + Vector3.new(0, 3, 0),
	}
	local best: CFrame? = nil
	local bestBlocked, bestSide = math.huge, "right"
	for _, try in ipairs({ { 1, 1 }, { -1, 1 }, { 1, 0.8 }, { -1, 0.8 } }) do
		local r = (wallAhead + V.Extra) * try[2]
		local pos = mid
			- a * r * math.cos(V.Angle)
			+ spot.RightVector * try[1] * r * math.sin(V.Angle)
			+ Vector3.new(0, V.Height, 0)
		local blocked = 0
		for _, target in ipairs(targets) do
			if workspace:Raycast(pos, target - pos, params) then
				blocked += 1
			end
		end
		if blocked < bestBlocked then
			best, bestBlocked, bestSide =
				CFrame.lookAt(pos, mid),
				blocked,
				(if try[1] > 0 then "right" else "left") .. (if try[2] < 1 then " near" else "")
		end
		if blocked == 0 then
			break
		end
	end
	return best :: CFrame, V.Fov, bestSide
end

-- WALL RECOIL -------------------------------------------------------------------------------------------------------------------
local moving: { [Instance]: number } = {} -- wall model -> generation of its running recoil

function TrainFeel.settle(model: Instance?, rest: CFrame)
	if model and model:IsA("Model") and model.Parent then
		moving[model] = nil
		model:PivotTo(rest)
	end
end

-- model: the wall (any Model); rest: its rest pivot, whose local +Z points away from the player; at: contact point on the front face;
-- normal: unit vector from the wall towards the player; color: the wall's colour; bonus: x2 tap bonus (about 30% stronger)
function TrainFeel.wallHit(model: Instance?, rest: CFrame, at: Vector3, normal: Vector3, color: Color3, bonus: boolean)
	local W = TrainFeel.Wall
	local k = if bonus then W.Bonus else 1
	if model and model:IsA("Model") and model.Parent and not UIMotion.reduced then
		local gen = (moving[model] or 0) + 1
		moving[model] = gen
		local wall = model
		local t = 0
		VfxKit.run(function(dt)
			if moving[wall] ~= gen or not wall.Parent then
				return true -- a newer hit (or settle) took over
			end
			t += dt
			if t >= W.Total then
				moving[wall] = nil
				wall:PivotTo(rest) -- always exactly the rest pivot: no drift
				return true
			end
			local x
			if t < W.In then
				local u = t / W.In
				x = 1 - (1 - u) * (1 - u)
			else
				local tau = t - W.In
				x = math.exp(-tau / 0.05) * math.cos(tau * math.pi * 2 / 0.16) -- one damped overshoot
			end
			wall:PivotTo(rest * CFrame.new(0, 0, W.Recoil * k * x) * CFrame.Angles(math.rad(W.Tilt) * k * x, 0, 0))
			return false
		end)
	end
	-- one Neon ring opening flat on the wall face: 0.6 to 1.8 studs across in 0.2 s
	VfxKit.ring(at + normal * 0.06, normal, 0.3 * k, 0.9 * k, 0.2, if bonus then YELLOW else CYAN, 0.12)
	-- chunks in the wall's colour pop out and drop (0.3 s)
	local side, up = VfxKit.perp(normal)
	local count = if UIMotion.reduced then 3 else 5
	for i = 1, count do
		local p = VfxKit.mesh(CHUNK, color:Lerp(Color3.new(1, 1, 1), 0.3), Enum.Material.SmoothPlastic, 0)
		local ang = (i / count) * math.pi * 2 + math.random() * 0.8
		local vel = normal * (3 + 3 * math.random()) * k + side * math.cos(ang) * 4 + up * (math.sin(ang) * 4 + 2.5)
		local size = (0.2 + 0.12 * math.random()) * k
		local pos = at + normal * 0.15
		local rot = CFrame.Angles(math.random() * 6, math.random() * 6, 0)
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			local u = t / 0.3
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			vel += Vector3.new(0, -32 * dt, 0)
			pos += vel * dt
			rot *= CFrame.Angles(7 * dt, 5 * dt, 0)
			p.Size = Vector3.one * size * (1 - u * u * 0.8)
			p.CFrame = rot + pos
			return false
		end)
	end
end

-- XP POP ------------------------------------------------------------------------------------------------------------------------
type Pop = { anchor: Part, gui: BillboardGui, label: TextLabel, glow: TextLabel, scale: UIScale, busy: boolean }
local pops: { Pop } = {}

local function newPop(): Pop
	local anchor = Instance.new("Part")
	anchor.Name = "XpPopAnchor"
	anchor.Anchored = true
	anchor.CanCollide, anchor.CanQuery, anchor.CanTouch, anchor.CastShadow = false, false, false, false
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Parent = workspace.CurrentCamera
	local gui = Instance.new("BillboardGui")
	gui.Name = "XpPop"
	gui.Size = UDim2.fromOffset(260, 70)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.Enabled = false
	gui.Adornee = anchor
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	local function text(z: number): TextLabel
		local l = Instance.new("TextLabel")
		l.BackgroundTransparency = 1
		l.AnchorPoint = Vector2.new(0.5, 0.5)
		l.Position = UDim2.fromScale(0.5, 0.5)
		l.Size = UDim2.fromScale(1, 0.62)
		l.Font = Enum.Font.FredokaOne
		l.TextScaled = true
		l.ZIndex = z
		l.Parent = gui
		return l
	end
	local glow = text(1) -- soft glow: the same text with a wide, mostly transparent stroke in its own colour
	local glowStroke = Instance.new("UIStroke")
	glowStroke.Name = "Glow"
	glowStroke.Thickness = 7
	glowStroke.Transparency = 0.72
	glowStroke.Parent = glow
	local label = text(2)
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.new(0, 0, 0)
	stroke.Thickness = 2.5
	stroke.Parent = label
	local scale = Instance.new("UIScale")
	scale.Parent = gui
	return { anchor = anchor, gui = gui, label = label, glow = glow, scale = scale, busy = false }
end

function TrainFeel.xpPop(at: Vector3, text: string, bonus: boolean)
	local pop: Pop? = nil
	for _, p in ipairs(pops) do
		if not p.busy and p.gui.Parent and p.anchor.Parent then
			pop = p
			break
		end
	end
	if not pop then
		if #pops >= 4 then
			return
		end
		local fresh = newPop()
		pop = fresh
		table.insert(pops, fresh)
	end
	local p = pop :: Pop
	p.busy = true
	local color = if bonus then YELLOW else CYAN
	local big = if bonus then 1.25 else 1
	p.label.Text, p.glow.Text = text, text
	p.label.TextColor3, p.glow.TextColor3 = color, color
	local glowStroke = p.glow:FindFirstChild("Glow") :: UIStroke
	glowStroke.Color = color
	local stroke = p.label:FindFirstChildOfClass("UIStroke") :: UIStroke
	p.anchor.Position = at
	p.gui.Enabled = true
	local t = 0
	VfxKit.run(function(dt)
		t += dt
		local u = t / 0.7
		if u >= 1 or not p.gui.Parent then
			p.gui.Enabled = false
			p.busy = false
			return true
		end
		-- soft bounce 0.5 -> 1.2 -> 1.0 in about 0.18 s
		local s = 1
		if not UIMotion.reduced then
			if t < 0.1 then
				s = 0.5 + 0.7 * (t / 0.1)
			elseif t < 0.18 then
				s = 1.2 - 0.2 * ((t - 0.1) / 0.08)
			end
		end
		p.scale.Scale = s * big
		p.anchor.Position = at + Vector3.new(0, 1.5 * u, 0)
		local fade = math.clamp((u - 0.55) / 0.45, 0, 1)
		p.label.TextTransparency, p.glow.TextTransparency = fade, 1
		stroke.Transparency = fade
		glowStroke.Transparency = 0.72 + 0.28 * fade
		return false
	end)
end

-- GROWTH BURST ------------------------------------------------------------------------------------------------------------------
function TrainFeel.growth(feet: Vector3, bonus: boolean)
	local color = if bonus then YELLOW else CYAN
	VfxKit.ring(feet + Vector3.new(0, 0.12, 0), Vector3.yAxis, 1.5, 3, 0.35, color, 0.09)
	if UIMotion.reduced then
		return
	end
	for i = 1, 5 do
		local p = VfxKit.mesh(CHUNK, color, Enum.Material.Neon, 0)
		local ang = (i / 5) * math.pi * 2 + math.random() * 0.7
		local base = feet + Vector3.new(math.cos(ang) * 1.5, 0.2, math.sin(ang) * 1.5)
		local rise = 2 + math.random()
		local size = 0.26 + 0.1 * math.random()
		local spin = CFrame.Angles(math.random() * 6, math.random() * 6, 0)
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			local u = t / 0.55
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			local e = 1 - (1 - u) * (1 - u)
			spin *= CFrame.Angles(3 * dt, 4 * dt, 0)
			p.Size = Vector3.one * size * (1 - u)
			p.CFrame = spin + (base + Vector3.new(0, rise * e, 0))
			p.Transparency = 0.1 + 0.5 * u
			return false
		end)
	end
end

return TrainFeel
