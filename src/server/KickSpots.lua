--!strict
-- KICK SPOTS (batch AD1). The kick pad at the start of the lane has Balance.KickZone.Spots places. A player must OCCUPY one to kick:
-- the server keeps who holds which spot, stops the character there (WalkSpeed and jump 0, put back when it drifts while no kick is playing)
-- and frees the spot on "leave", death, respawn or leaving the game. The client only asks ("enter", index) / ("leave").
-- Every request is checked: types, range of the index, distance to the spot, spot free, not training, at most 4 requests a second.
-- Attributes: Player.KickSpot = index (nil when none).
-- batch PK1 (private kick scene): several players may stand on the SAME spot (nobody sees the others there). Player.KickScene = true while
-- the player holds a spot (false after leave, death, respawn); the character is then in collision group "KickScene", which does not
-- collide with other characters (group "KKEChar", every player character). Only the server sets these; the client just reads KickScene.
local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local Balance = require(KKE:WaitForChild("Balance"))

local KickSpots = {}

type Hold = { index: number, lockAt: number, walk: number, jumpH: number, jumpP: number }
local Z = Balance.KickZone
local holds: { [Player]: Hold } = {}
local lastAction: { [Player]: number } = {}
local charConns: { [Player]: RBXScriptConnection } = {}
local isBusy: (Player) -> boolean = function(_player: Player)
	return false
end

-- batch LV1: set by server/init. Called when a player leaves while the kick is still playing: the kick is settled there, LEAVE always works.
KickSpots.onLeaveBusy = nil :: ((Player) -> ())?

local function setGroup(player: Player, group: string)
	local char = player.Character
	if not char then
		return
	end
	for _, d in ipairs(char:GetDescendants()) do
		if d:IsA("BasePart") then
			d.CollisionGroup = group
		end
	end
end

local function bodyOf(player: Player): (Humanoid?, BasePart?)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return hum, if root and root:IsA("BasePart") then root else nil
end

function KickSpots.of(player: Player): number?
	local h = holds[player]
	return if h then h.index else nil
end

-- frees the player's spot; place = put the character just behind the pad (used by "leave")
function KickSpots.release(player: Player, place: boolean)
	local h = holds[player]
	if not h then
		return
	end
	holds[player] = nil
	player:SetAttribute("KickSpot", nil)
	player:SetAttribute("KickScene", false)
	setGroup(player, "KKEChar")
	local hum, root = bodyOf(player)
	if hum then
		hum.WalkSpeed, hum.JumpHeight, hum.JumpPower = h.walk, h.jumpH, h.jumpP
	end
	local at = Balance.kickSpot(h.index)
	if place and root and hum and hum.Health > 0 and at then
		local out = Vector3.new(at.X, root.Position.Y, at.Z - Z.ExitBack)
		root.AssemblyLinearVelocity = Vector3.zero
		root.CFrame = CFrame.lookAt(out, out + Vector3.zAxis)
	end
end

local function act(player: Player, what: any, arg: any): (boolean, string)
	if typeof(what) ~= "string" then
		return false, "Invalid."
	end
	local now = os.clock()
	if now - (lastAction[player] or 0) < 0.25 then
		return false, "Too fast."
	end
	lastAction[player] = now
	if what == "enter" then
		if typeof(arg) ~= "number" or arg ~= arg or math.floor(arg) ~= arg or arg < 1 or arg > #Z.Spots then
			return false, "Invalid."
		end
		if holds[player] then
			return false, "You already hold a kick spot."
		end
		if player:GetAttribute("Training") == true or player:GetAttribute("DataState") ~= "ready" then
			return false, ""
		end
		local hum, root = bodyOf(player)
		local at = Balance.kickSpot(arg)
		if not hum or not root or not at or hum.Health <= 0 then
			return false, ""
		end
		if Vector3.new(root.Position.X - at.X, 0, root.Position.Z - at.Z).Magnitude > Z.SpotRadius + Z.SpotSlack then
			return false, "Step into a white ring on the kick pad."
		end
		local h: Hold = { index = arg, lockAt = now + 0.45, walk = 16, jumpH = 7.2, jumpP = 50 }
		if hum.WalkSpeed > 0 then
			h.walk, h.jumpH, h.jumpP = hum.WalkSpeed, hum.JumpHeight, hum.JumpPower
		end
		hum.WalkSpeed, hum.JumpHeight, hum.JumpPower = 0, 0, 0
		holds[player] = h
		player:SetAttribute("KickSpot", arg)
		player:SetAttribute("KickScene", true)
		setGroup(player, "KickScene")
		return true, ""
	elseif what == "leave" then
		if not holds[player] then
			return true, ""
		end
		if isBusy(player) then
			if not KickSpots.onLeaveBusy then
				return false, "Wait for the kick to finish."
			end
			KickSpots.onLeaveBusy(player)
		end
		KickSpots.release(player, true)
		return true, ""
	end
	return false, "Invalid."
end
KickSpots.act = act -- for the self test

local function step()
	local now = os.clock()
	for player, h in pairs(holds) do
		local hum, root = bodyOf(player)
		if not hum or not root or hum.Health <= 0 then
			KickSpots.release(player, false)
			continue
		end
		if hum.WalkSpeed ~= 0 then
			hum.WalkSpeed, hum.JumpHeight, hum.JumpPower = 0, 0, 0
		end
		local at = Balance.kickSpot(h.index)
		if at and now >= h.lockAt and not isBusy(player) then -- during a kick the client plays the run-up: no correction then
			if Vector3.new(root.Position.X - at.X, 0, root.Position.Z - at.Z).Magnitude > 1.5 then
				root.AssemblyLinearVelocity = Vector3.zero
				local p = Vector3.new(at.X, root.Position.Y, at.Z)
				root.CFrame = CFrame.lookAt(p, p + Vector3.zAxis)
			end
		end
	end
end

local function watch(player: Player)
	local function onChar(char: Model)
		player:SetAttribute("KickScene", false)
		setGroup(player, "KKEChar")
		char.DescendantAdded:Connect(function(d: Instance) -- parts that load later (accessories, tools)
			if d:IsA("BasePart") then
				d.CollisionGroup = if holds[player] then "KickScene" else "KKEChar"
			end
		end)
	end
	player.CharacterAdded:Connect(onChar)
	if player.Character then
		onChar(player.Character)
	end
	charConns[player] = player.CharacterRemoving:Connect(function()
		KickSpots.release(player, false)
	end)
end

-- busy(player): true while that player's kick is being played (the server's own kick state)
function KickSpots.init(remotes: Instance, busy: (Player) -> boolean)
	isBusy = busy
	for _, name in ipairs({ "KKEChar", "KickScene" }) do
		PhysicsService:RegisterCollisionGroup(name)
	end
	PhysicsService:CollisionGroupSetCollidable("KickScene", "KickScene", false)
	PhysicsService:CollisionGroupSetCollidable("KickScene", "KKEChar", false)
	local action = Instance.new("RemoteFunction")
	action.Name = "KickSpotAction"
	action.Parent = remotes
	action.OnServerInvoke = function(player: Player, what: any, arg: any)
		return act(player, what, arg)
	end
	Players.PlayerAdded:Connect(watch)
	for _, p in ipairs(Players:GetPlayers()) do
		watch(p)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		KickSpots.release(player, false)
		lastAction[player] = nil
		local c = charConns[player]
		if c then
			c:Disconnect()
			charConns[player] = nil
		end
	end)
	local acc = 0
	RunService.Heartbeat:Connect(function(dt: number)
		acc += dt
		if acc >= 0.1 then
			acc = 0
			step()
		end
	end)
end

return KickSpots
