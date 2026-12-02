-- In-game tuning panel: "Tune" button in the top-left corner, each row has - and + buttons
local Tuning = require(script.Parent.Tuning)

local TuningPanel = {}

local function fmt(v: number): string
	if v >= 1000 then
		return string.format("%.1fK", v / 1000)
	end
	return (string.format("%.2f", v):gsub("%.?0+$", ""))
end

function TuningPanel.init(playerGui: Instance, onChanged: (string, number) -> ())
	local gui = Instance.new("ScreenGui")
	gui.Name = "KKETuning"
	gui.ResetOnSpawn = false
	gui.Parent = playerGui

	local toggle = Instance.new("TextButton")
	toggle.Position = UDim2.fromOffset(10, 10)
	toggle.Size = UDim2.fromOffset(110, 32)
	toggle.BackgroundColor3 = Color3.fromRGB(40, 40, 50)
	toggle.TextColor3 = Color3.new(1, 1, 1)
	toggle.Font = Enum.Font.GothamBold
	toggle.TextSize = 14
	toggle.Text = "Tune ragdoll"
	toggle.Parent = gui

	local rowH = 30
	local panel = Instance.new("Frame")
	panel.Position = UDim2.fromOffset(10, 48)
	panel.Size = UDim2.fromOffset(300, #Tuning.defs * rowH + 8)
	panel.BackgroundColor3 = Color3.fromRGB(25, 25, 32)
	panel.BackgroundTransparency = 0.15
	panel.Visible = true
	panel.Parent = gui
	toggle.Activated:Connect(function()
		panel.Visible = not panel.Visible
	end)

	for i, def in ipairs(Tuning.defs) do
		local y = 4 + (i - 1) * rowH
		local name = Instance.new("TextLabel")
		name.Position = UDim2.fromOffset(8, y)
		name.Size = UDim2.fromOffset(150, rowH - 4)
		name.BackgroundTransparency = 1
		name.Font = Enum.Font.Gotham
		name.TextSize = 14
		name.TextXAlignment = Enum.TextXAlignment.Left
		name.TextColor3 = Color3.new(1, 1, 1)
		name.Text = def.label
		name.Parent = panel

		local value = Instance.new("TextLabel")
		value.Position = UDim2.fromOffset(196, y)
		value.Size = UDim2.fromOffset(60, rowH - 4)
		value.BackgroundTransparency = 1
		value.Font = Enum.Font.GothamBold
		value.TextSize = 14
		value.TextColor3 = Color3.fromRGB(255, 220, 90)
		value.Text = fmt(Tuning.values[def.key])
		value.Parent = panel

		local function nudge(sign: number)
			local v = Tuning.values[def.key]
			if def.mul then
				v = if sign > 0 then v * def.mul else v / def.mul
			else
				v += sign * def.step
			end
			v = math.clamp(v, def.min, def.max)
			Tuning.values[def.key] = v
			value.Text = fmt(v)
			onChanged(def.key, v)
		end
		for _, b in ipairs({ { "-", 164, -1 }, { "+", 262, 1 } }) do
			local btn = Instance.new("TextButton")
			btn.Position = UDim2.fromOffset(b[2], y)
			btn.Size = UDim2.fromOffset(30, rowH - 4)
			btn.BackgroundColor3 = Color3.fromRGB(70, 70, 90)
			btn.TextColor3 = Color3.new(1, 1, 1)
			btn.Font = Enum.Font.GothamBold
			btn.TextSize = 18
			btn.Text = b[1]
			btn.Parent = panel
			btn.Activated:Connect(function()
				nudge(b[3])
			end)
		end
	end
end

return TuningPanel
