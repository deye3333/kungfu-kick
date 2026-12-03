--!strict
-- The Coach's motion (blocky NPC, 3 meshes made in Blender: legs "Coach_Legs", body "Coach", head "Coach_Head"; placed by the server in workspace.KKEMap,
-- each part has an "Origin" Attribute = the Coach's shared origin on the ground). Done in code, no uploaded animation:
-- light breathing, foot tapping, slight body turn, and the HEAD turns to watch the player when within 20 studs; when far away it looks at the UPGRADE pad.
-- When the player has just bought an upgrade (Attribute KKE_CoachCheer on workspace): the Coach nods and bounces.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local CoachNPC = {}

local LOOK_RANGE = 20
local NECK = CFrame.new(0, 4.0, 0) -- neck relative to the Coach's origin

function CoachNPC.init()
	task.spawn(function()
		local map = workspace:WaitForChild("KKEMap", 30)
		local body = map and map:WaitForChild("Coach", 30) :: BasePart?
		local legs = map and map:WaitForChild("Coach_Legs", 10) :: BasePart?
		local head = map and map:WaitForChild("Coach_Head", 10) :: BasePart?
		if not body or not legs or not head then
			return
		end
		local home = body:GetAttribute("Origin") :: CFrame
		if typeof(home) ~= "CFrame" then
			return
		end
		local relBody, relLegs = home:ToObjectSpace(body.CFrame), home:ToObjectSpace(legs.CFrame)
		local relHead = (home * NECK):ToObjectSpace(head.CFrame)
		local yaw = 0
		RunService.RenderStepped:Connect(function(dt: number)
			if not body.Parent then
				return
			end
			local now = os.clock()
			local want = 0
			local char = Players.LocalPlayer.Character
			local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root then
				local to = home:PointToObjectSpace(root.Position)
				if Vector3.new(to.X, 0, to.Z).Magnitude < LOOK_RANGE then
					want = math.clamp(math.atan2(-to.X, -to.Z), -1.5, 1.5) -- the Coach's face points along its own -Z
				end
			end
			yaw += (want - yaw) * math.clamp(dt * 5, 0, 1)
			local breathe = math.sin(now * 1.7) * 0.035
			local tap = math.max(0, math.sin(now * 5.2)) ^ 6 * 0.05 -- foot tap
			local sway = math.sin(now * 0.8) * math.rad(1.5)
			local cheerAt = workspace:GetAttribute("KKE_CoachCheer")
			local nod, hop = 0, 0
			if typeof(cheerAt) == "number" and now - cheerAt < 0.7 then
				local u = (now - cheerAt) / 0.7
				nod = math.sin(u * math.pi * 3) * math.rad(20) * (1 - u)
				hop = math.abs(math.sin(u * math.pi * 2)) * 0.45 * (1 - u)
			end
			-- the body turns 35% of the angle, the head turns the rest (the head turns more than the body)
			local base = home * CFrame.new(0, hop, 0)
			local torso = base * CFrame.new(0, breathe + tap, 0) * CFrame.Angles(0, yaw * 0.35, sway)
			legs.CFrame = base * CFrame.Angles(0, yaw * 0.15, 0) * relLegs
			body.CFrame = torso * relBody
			head.CFrame = torso * NECK * CFrame.Angles(nod, yaw * 0.65, 0) * relHead
		end)
	end)
end

return CoachNPC
