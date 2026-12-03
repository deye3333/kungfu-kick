--!strict
-- CHI (aura) around the character: built and animated on the CLIENT from each player's "Aura" Attribute (the server only changes the number,
-- no part is replicated over the network). Meshes made in Blender (ItemKit, groups aura_1 .. aura_6), origin on the ground under the character's feet.
-- Each Chi has 1 to 3 meshes: counter-rotating, blinking alternately or bobbing.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local ItemKit = require(KKE:WaitForChild("ItemKit"))
local ItemData = require(KKE:WaitForChild("ItemData"))

local AuraView = {}
AuraView.Boost = 1 -- Special Move: THIS player's own Chi scales up (1.6) and spins faster during charge-up (set by PowerFX)

-- spin: rotation around the vertical axis (rad/s); blink: blink phase 0 / 1; bob: bobbing (studs); neon: self-lit; alpha: transparency
type PartSpec = { name: string, spin: number?, blink: number?, bob: number?, neon: boolean?, alpha: number?, pulse: number?, up: number? }
local SPEC: { { PartSpec } } = {
	{ { name = "Aura_1_A", spin = 2.2, alpha = 0.25 }, { name = "Aura_1_B", spin = -2.2, alpha = 0.25 } },
	{ { name = "Aura_2_A", spin = 0.6, neon = true, pulse = 0.08 }, { name = "Aura_2_B", spin = -0.8, neon = true, pulse = 0.12 }, { name = "Aura_2_C", neon = true } },
	{ { name = "Aura_3_A", spin = 0.4, blink = 0, neon = true }, { name = "Aura_3_B", spin = 0.4, blink = 1, neon = true } },
	{ { name = "Aura_4_Head", bob = 0.18, up = 2.6, alpha = 0.35 }, { name = "Aura_4_Claws", spin = 1.6, neon = true } },
	{ { name = "Aura_5", spin = 0.5, bob = 0.1 } },
	{ { name = "Aura_6_Halo", neon = true, pulse = 0.04 }, { name = "Aura_6_Lotus", spin = 0.3 }, { name = "Aura_6_Crystals", spin = -1.1, bob = 0.2, neon = true } },
}
local RANGE = 160 -- beyond this distance, no updates (to save performance)

type Record = { tier: number, parts: { { part: BasePart, spec: PartSpec, size: Vector3, k: number? } } }
local records: { [Player]: Record } = {}
local folder: Folder

local function clear(player: Player)
	local r = records[player]
	if r then
		for _, e in ipairs(r.parts) do
			e.part:Destroy()
		end
		records[player] = nil
	end
end

local function build(player: Player, tier: number): Record
	local r: Record = { tier = tier, parts = {} }
	for _, spec in ipairs(SPEC[tier]) do
		local p = ItemKit.clone(spec.name, folder)
		p.Material = if spec.neon then Enum.Material.Neon else Enum.Material.SmoothPlastic
		p.Transparency = spec.alpha or 0
		table.insert(r.parts, { part = p :: BasePart, spec = spec, size = p.Size })
	end
	records[player] = r
	return r
end

function AuraView.init()
	folder = Instance.new("Folder")
	folder.Name = "KKEAuras"
	folder.Parent = workspace
	Players.PlayerRemoving:Connect(clear)
	RunService.RenderStepped:Connect(function()
		local now = os.clock()
		local camPos = workspace.CurrentCamera.CFrame.Position
		for _, player in ipairs(Players:GetPlayers()) do
			local tier = player:GetAttribute("Aura")
			tier = if typeof(tier) == "number" then math.clamp(math.floor(tier), 0, #SPEC) else 0
			local char = player.Character
			local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
			local hum = char and char:FindFirstChildOfClass("Humanoid")
			local r = records[player]
			if tier == 0 or not root or not hum then
				if r then
					clear(player)
				end
				continue
			end
			if not r or r.tier ~= tier then
				clear(player)
				r = build(player, tier)
			end
			if (root.Position - camPos).Magnitude > RANGE then
				continue
			end
			-- origin: the ground under the feet, using only the character's horizontal facing
			local look = root.CFrame.LookVector
			local feet = root.Position - Vector3.new(0, root.Size.Y / 2 + hum.HipHeight, 0)
			local origin = CFrame.lookAt(feet, feet + Vector3.new(look.X, 0, look.Z)) * ItemKit.FLIP
			local boost = if player == Players.LocalPlayer then AuraView.Boost else 1
			for i, e in ipairs((r :: Record).parts) do
				local s = e.spec
				local lift = (if s.bob then math.sin(now * 2.2 + i) * s.bob else 0) + (s.up or 0) -- up: lifts the tiger head above the character's head so it does not block the view from behind
				local k = (if s.pulse then 1 + math.sin(now * 9 + i * 2) * s.pulse else 1) * boost
				if k ~= e.k then -- only write Size when the factor changes (most Chi pieces do not pulse)
					e.k = k
					e.part.Size = e.size * k
				end
				e.part.CFrame = origin * CFrame.new(0, lift, 0) * CFrame.Angles(0, (s.spin or 0) * now * (if boost > 1 then 2.5 else 1), 0) * CFrame.new(ItemData.Items[s.name].centre * k)
				if s.blink then -- two groups of sparks switch on and off alternately, occasionally both lit
					local phase = math.floor(now * 7) % 4
					e.part.Transparency = if phase == 3 or phase % 2 == s.blink then 0 else 1
				end
			end
		end
	end)
end

return AuraView
