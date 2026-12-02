--!strict
-- ITEM MODELS on the server: boots of the equipped tier attached to LeftFoot / RightFoot (everyone sees them).
-- On a tier change (buy, swap, Belt Up, dev command) the old pair is removed and the new pair attached. Boots are Blender meshes (ItemKit), scaled to the avatar's foot size.
-- Ball and Chi are built by the client from the "Ball" / "Aura" Attributes (no network load); see client/AuraView, BallSim.
local Players = game:GetService("Players")
local Conns = require(script.Parent.Conns)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local ItemKit = require(KKE:WaitForChild("ItemKit"))

local ItemModels = {}

local SIDES = { { foot = "LeftFoot", tag = "L" }, { foot = "RightFoot", tag = "R" } }

function ItemModels.shoes(player: Player)
	local char = player.Character
	if not char then
		return
	end
	local tier = player:GetAttribute("Shoe")
	tier = if typeof(tier) == "number" then math.clamp(math.floor(tier), 0, 6) else 0
	for _, side in ipairs(SIDES) do
		local foot = char:FindFirstChild(side.foot)
		if foot and foot:IsA("BasePart") then
			local old = foot:FindFirstChild("KKEShoe")
			if old then
				old:Destroy()
			end
			local name = ("Shoe_%d_%s"):format(tier, side.tag)
			local scale = math.clamp(foot.Size.X, 0.5, 2) -- mesh is made for a foot 1 stud wide
			local shoe = ItemKit.clone(name, nil, scale)
			shoe.Name = "KKEShoe"
			shoe.CFrame = ItemKit.cf(name, foot.CFrame * CFrame.new(0, -foot.Size.Y / 2, 0) * ItemKit.FLIP, scale)
			shoe.Anchored = false
			shoe.Massless = true
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = foot
			weld.Part1 = shoe
			weld.Parent = shoe
			shoe.Parent = foot
		end
	end
end

function ItemModels.init()
	local function onPlayer(player: Player)
		Conns.on(player, player.CharacterAdded, function(char)
			char:WaitForChild("RightFoot", 10)
			char:WaitForChild("LeftFoot", 10)
			task.wait(0.2) -- wait for the avatar to finish sizing
			ItemModels.shoes(player)
		end)
		Conns.on(player, player:GetAttributeChangedSignal("Shoe"), function()
			ItemModels.shoes(player)
		end)
		if player.Character then
			ItemModels.shoes(player)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, p in ipairs(Players:GetPlayers()) do
		onPlayer(p)
	end
end

return ItemModels
