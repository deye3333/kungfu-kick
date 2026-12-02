--!strict
-- DISPLAY PEDESTALS in front of the Shop: three pedestals (placed by the server in workspace.KKEMap: Pedestal_shoe / _ball / _aura, with Tag_* price boards)
-- each pedestal spins this player's own NEXT TIER item (if everything is owned, it shows the top tier). Since every player is on a different tier,
-- the displayed items are built on the client. Meshes made in Blender (ItemKit); nothing built from parts.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local KKE = ReplicatedStorage:WaitForChild("KKE")
local ItemKit = require(KKE:WaitForChild("ItemKit"))
local ItemData = require(KKE:WaitForChild("ItemData"))
local Econ = require(KKE:WaitForChild("Econ"))
local KickSim = require(KKE:WaitForChild("KickSim"))

local ShopDisplay = {}

local player = Players.LocalPlayer
local KINDS = {
	{ key = "shoe", list = Econ.Shoes, own = "OwnShoe", gems = false, lift = 0.25, scale = 1.25 },
	{ key = "ball", list = Econ.Balls, own = "OwnBall", gems = false, lift = 1.05, scale = 1 },
	{ key = "aura", list = Econ.Auras, own = "OwnAura", gems = true, lift = 0.15, scale = 0.42 },
}
type Shown = { parts: { { part: BasePart, name: string } }, top: CFrame, scale: number, lift: number }
local shown: { [string]: Shown } = {}

local function attr(name: string): number
	local v = player:GetAttribute(name)
	return if typeof(v) == "number" then v else 0
end

local function refresh(map: Instance, folder: Folder)
	for _, kind in ipairs(KINDS) do
		local pedestal = map:FindFirstChild("Pedestal_" .. kind.key)
		local tag = map:FindFirstChild("Tag_" .. kind.key)
		if not pedestal or not pedestal:IsA("BasePart") then
			continue
		end
		local old = shown[kind.key]
		if old then
			for _, e in ipairs(old.parts) do
				e.part:Destroy()
			end
		end
		local tier = math.min(attr(kind.own) + 1, #kind.list - 1)
		local names = if kind.key == "shoe" then { ("Shoe_%d_R"):format(tier) } elseif kind.key == "ball" then { ("Ball_%d"):format(tier) } else ItemKit.group("aura_" .. tier)
		local entry: Shown = { parts = {}, top = CFrame.new(pedestal.Position + Vector3.new(0, pedestal.Size.Y / 2, 0)), scale = kind.scale, lift = kind.lift }
		for _, name in ipairs(names) do
			table.insert(entry.parts, { part = ItemKit.clone(name, folder, kind.scale), name = name })
		end
		shown[kind.key] = entry
		local label = tag and tag:FindFirstChild("Label", true)
		if label and label:IsA("TextLabel") then
			local item = kind.list[tier + 1]
			local owned = attr(kind.own) >= tier
			local price = if kind.gems then ("%d Gems"):format(item.price) else "$" .. KickSim.fmt(math.ceil(item.price * Econ.S(attr("Belt") + 1)))
			label.Text = ("%s\n%s"):format(item.name, if owned then "OWNED" else price)
		end
	end
end

function ShopDisplay.init()
	task.spawn(function()
		local map = workspace:WaitForChild("KKEMap", 30)
		if not map or not map:WaitForChild("Pedestal_aura", 30) then
			return
		end
		local folder = Instance.new("Folder")
		folder.Name = "KKEShopDisplay"
		folder.Parent = workspace
		local function update()
			refresh(map :: Instance, folder)
		end
		for _, name in ipairs({ "OwnShoe", "OwnBall", "OwnAura", "Belt" }) do
			player:GetAttributeChangedSignal(name):Connect(update)
		end
		update()
		RunService.RenderStepped:Connect(function()
			local now = os.clock()
			for _, entry in pairs(shown) do
				local origin = entry.top * CFrame.new(0, entry.lift + math.sin(now * 1.8) * 0.08, 0) * CFrame.Angles(0, now * 0.9, 0)
				for _, e in ipairs(entry.parts) do
					e.part.CFrame = origin * CFrame.new(ItemData.Items[e.name].centre * entry.scale)
				end
			end
		end)
	end)
end

return ShopDisplay
