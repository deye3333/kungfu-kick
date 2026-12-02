--!strict
-- PRIVATE KICK SCENE (batch PK1). A kick is a show for the kicker alone: while a player stands on a kick spot the server marks them with the
-- attribute KickScene (server/KickSpots). On this device every OTHER player is hidden when that player is in a kick scene, or when I am:
-- body and decals fade out in 0.25 s, name tags, particles, trails, beams and their sounds are switched off, and a small puff of brick smoke
-- marks the place where they vanish or come back. Only local properties are touched; nothing runs per frame while nobody is fading.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local VfxKit = require(script.Parent.VfxKit)

local PrivateScene = {}

local FADE = 0.25
local PUFF_RANGE, PUFF_MAX = 160, 4 -- puffs only near the camera, at most this many for one change
local PUFF_COLOR = Color3.fromRGB(236, 228, 210)
local me = Players.LocalPlayer

type Rec = {
	hidden: boolean,
	alpha: number, -- 0 = shown, 1 = hidden
	saved: { [Instance]: any },
	conns: { RBXScriptConnection },
	charConn: RBXScriptConnection?,
}
local recs: { [Player]: Rec } = {}
local stepConn: RBXScriptConnection? = nil
local puffsLeft = PUFF_MAX
PrivateScene.hiddenCount = 0 -- [DEV] other players hidden right now

local function inScene(p: Player): boolean
	return p:GetAttribute("KickScene") == true
end

-- switches one instance of a hidden character off (remembering what it was)
local function quiet(rec: Rec, d: Instance)
	if rec.saved[d] ~= nil then
		return
	end
	if d:IsA("BillboardGui") or d:IsA("ParticleEmitter") or d:IsA("Trail") or d:IsA("Beam") then
		local any: any = d
		rec.saved[d] = any.Enabled
		any.Enabled = false
	elseif d:IsA("Sound") then
		rec.saved[d] = d.Volume
		d.Volume = 0
	elseif d:IsA("Humanoid") then
		rec.saved[d] = d.DisplayDistanceType
		d.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	end
end

local function restore(rec: Rec)
	for d, old in pairs(rec.saved) do
		if d.Parent then
			if d:IsA("Sound") then
				d.Volume = old
			elseif d:IsA("Humanoid") then
				d.DisplayDistanceType = old
			else
				local any: any = d
				any.Enabled = old
			end
		end
	end
	table.clear(rec.saved)
end

local function paint(char: Model?, alpha: number)
	if not char then
		return
	end
	for _, d in ipairs(char:GetDescendants()) do
		if d:IsA("BasePart") or d:IsA("Decal") then -- Texture is a Decal
			local any: any = d
			any.LocalTransparencyModifier = alpha
		end
	end
end

local function puff(char: Model?)
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local cam = workspace.CurrentCamera
	if puffsLeft <= 0 or not root or not root:IsA("BasePart") or not cam then
		return
	end
	if (root.Position - cam.CFrame.Position).Magnitude > PUFF_RANGE then
		return
	end
	puffsLeft -= 1
	VfxKit.puffs(root.Position - Vector3.new(0, 1.2, 0), Vector3.yAxis, 7, 7, 1.7, 0.45, PUFF_COLOR, 70)
end

local function step(dt: number)
	local busy = false
	for p, rec in pairs(recs) do
		local goal = if rec.hidden then 1 else 0
		if rec.alpha ~= goal then
			local d = dt / FADE
			rec.alpha = if goal > rec.alpha then math.min(goal, rec.alpha + d) else math.max(goal, rec.alpha - d)
			paint(p.Character, rec.alpha)
			busy = busy or rec.alpha ~= goal
		end
	end
	if not busy and stepConn then
		stepConn:Disconnect()
		stepConn = nil
		puffsLeft = PUFF_MAX
	end
end

local function wake()
	if not stepConn then
		stepConn = RunService.RenderStepped:Connect(step)
	end
end

local function count()
	local n = 0
	for _, rec in pairs(recs) do
		if rec.hidden then
			n += 1
		end
	end
	PrivateScene.hiddenCount = n
	workspace:SetAttribute("KKE_HiddenPlayers", n) -- [DEV]
end

-- decides again whether player p is hidden on this device; instant = no fade and no puff (a character that has just appeared)
local function refresh(p: Player, instant: boolean?)
	local rec = recs[p]
	if not rec then
		return
	end
	local hide = inScene(p) or inScene(me)
	local char = p.Character
	if hide and char then
		for _, d in ipairs(char:GetDescendants()) do
			quiet(rec, d)
		end
	end
	if hide ~= rec.hidden then
		rec.hidden = hide
		if not hide then
			restore(rec)
		end
		if not instant then
			puff(char)
		end
		count()
	end
	if instant then
		rec.alpha = if hide then 1 else 0
		paint(char, rec.alpha)
	else
		wake()
	end
end

local function watchCharacter(p: Player, rec: Rec, char: Model)
	if rec.charConn then
		rec.charConn:Disconnect()
	end
	table.clear(rec.saved)
	rec.charConn = char.DescendantAdded:Connect(function(d: Instance) -- parts that arrive later (accessories, tools, effects)
		if rec.hidden then
			quiet(rec, d)
			if d:IsA("BasePart") or d:IsA("Decal") then
				local any: any = d
				any.LocalTransparencyModifier = rec.alpha
			end
		end
	end)
	refresh(p, true)
end

local function add(p: Player)
	if p == me or recs[p] then
		return
	end
	local rec: Rec = { hidden = false, alpha = 0, saved = {}, conns = {}, charConn = nil }
	recs[p] = rec
	table.insert(rec.conns, p:GetAttributeChangedSignal("KickScene"):Connect(function()
		refresh(p)
	end))
	table.insert(rec.conns, p.CharacterAdded:Connect(function(char: Model)
		watchCharacter(p, rec, char)
	end))
	table.insert(rec.conns, p.CharacterRemoving:Connect(function()
		table.clear(rec.saved)
	end))
	if p.Character then
		watchCharacter(p, rec, p.Character)
	end
end

local function remove(p: Player)
	local rec = recs[p]
	if not rec then
		return
	end
	recs[p] = nil
	for _, c in ipairs(rec.conns) do
		c:Disconnect()
	end
	if rec.charConn then
		rec.charConn:Disconnect()
	end
	count()
end

function PrivateScene.init()
	Players.PlayerAdded:Connect(add)
	Players.PlayerRemoving:Connect(remove)
	for _, p in ipairs(Players:GetPlayers()) do
		add(p)
	end
	me:GetAttributeChangedSignal("KickScene"):Connect(function() -- I step into or out of my own kick scene: a short dip of the picture
		VfxKit.dim(0.3, FADE)
		for p in pairs(recs) do
			refresh(p)
		end
	end)
end

return PrivateScene
