# Batch AD2: one press of F on the yellow disc buys the wall tier through a small 3D prompt (client/WorldPrompt). Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def load(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as fh:
        return fh.read()


def save(rel, text):
    with io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def patch(rel, pairs):
    text = load(rel)
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new, 1)
    save(rel, text)


def cut(rel, tag, start, end, new):
    """replaces text from `start` up to (not including) `end`"""
    text = load(rel)
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    save(rel, text[:a] + new + text[b:])


# ---------------------------------------------------------------- WorldPrompt lives in PlayerGui so its button takes taps
patch(r"src\client\WorldPrompt.lua", [
    ("parent", "\tgui.Enabled = false\n\tgui.Parent = anchor\n", "\tgui.Enabled = false\n\tgui.ResetOnSpawn = false\n\tgui.Adornee = anchor\n\tgui.Parent = game:GetService(\"Players\").LocalPlayer:WaitForChild(\"PlayerGui\") -- a BillboardGui only takes clicks / taps from PlayerGui\n"),
    ("destroy", "\t\tstopWobble()\n\t\tanchor:Destroy()\n", "\t\tstopWobble()\n\t\tgui:Destroy()\n\t\tanchor:Destroy()\n"),
])

# ---------------------------------------------------------------- TrainingSpot: the price line gives way to the prompt
patch(r"src\client\TrainingSpot.lua", [
    ("max", "\t\t\tspot.padLabel.Text = \"MAX\"\n", "\t\t\tspot.padLabel.Text = if padPromptOn and owner == player then \"MAX\\n \\n \" else \"MAX\"\n"),
    ("price", "\t\t\tspot.padLabel.Text = (\"TIER %d\\n+%s XP\\n<font color=\\\"%s\\\">%s</font>\"):format(tier + 1, UIStyle.num(Econ.trainRepXp(tier + 1)), if can then \"#5CFF7A\" else \"#FF4B4B\", UIStyle.money(price))\n",
     "\t\t\tif padPromptOn and owner == player then -- batch AD2: standing on the disc, the price line is the [F] button of client/WorldPrompt\n"
     "\t\t\t\tspot.padLabel.Text = (\"TIER %d\\n+%s XP\\n \"):format(tier + 1, UIStyle.num(Econ.trainRepXp(tier + 1)))\n"
     "\t\t\telse\n"
     "\t\t\t\tspot.padLabel.Text = (\"TIER %d\\n+%s XP\\n<font color=\\\"%s\\\">%s</font>\"):format(tier + 1, UIStyle.num(Econ.trainRepXp(tier + 1)), if can then \"#5CFF7A\" else \"#FF4B4B\", UIStyle.money(price))\n"
     "\t\t\tend\n"),
    ("flag", "local function refreshLabels(spot: Spot)\n", "local padPromptOn = false -- batch AD2: the local player stands on the own disc (set by client/Stations)\n\nlocal function refreshLabels(spot: Spot)\n"),
    ("api", "function TrainingSpot.mine(): (CFrame?, number?)\n",
     "-- batch AD2: client/Stations tells when its [F] prompt is showing on the local player's disc\n"
     "function TrainingSpot.setPadPrompt(on: boolean)\n"
     "\tif padPromptOn == on then\n\t\treturn\n\tend\n"
     "\tpadPromptOn = on\n"
     "\tfor _, spot in pairs(spots) do\n\t\tif spot.owner == player then\n\t\t\trefreshLabels(spot)\n\t\tend\n\tend\n"
     "end\n\n"
     "function TrainingSpot.mine(): (CFrame?, number?)\n"),
])

# ---------------------------------------------------------------- Stations: press F once
NEW = r'''	-- batch AD2: PRESS F ONCE on the yellow disc to buy the next wall tier. The big bar at the bottom is gone; a small 3D prompt
	-- (client/WorldPrompt: key cap "F" + price) sits where the price line of the disc label was. Green = enough Cash: F buys, the button
	-- bounces. Red = not enough: F only makes the button wobble with the "deny" sound, nothing is sent. Grey "MAX" = top tier.
	-- The server still decides (own pitch, distance, Cash, 0.25 s between requests); a refusal from it wobbles the button too.
	upgradeButton, upgradeText = button("UPGRADE", UDim2.fromOffset(420, 64), UDim2.new(0.5, 0, 1, -150), PAD_COLOR, function() end) -- kept hidden (old handle)
	local padPrompt: any = nil
	local padPromptAt: Vector3? = nil
	local padState, lastPadBuy = "ok", 0
	local function padPress()
		if not padPrompt or not padPrompt.shown or padState == "max" then
			return
		end
		if padState == "no" then
			padPrompt.refuse()
			SFX.play("deny")
			return
		end
		local now = os.clock()
		if now - lastPadBuy < 0.3 then
			return -- short rest between purchases: no accidental double buy
		end
		lastPadBuy = now
		task.spawn(function()
			local ok, okFlag, msg = pcall(function()
				return trainingAction:InvokeServer("upgrade")
			end)
			if not ok or not padPrompt then
				return
			end
			if okFlag then
				padPrompt.accept()
				SFX.play("buy")
				require(script.Parent.VfxKit).celebrate("upgrade")
			else
				padPrompt.refuse()
				SFX.play("deny")
			end
			if typeof(msg) == "string" and msg ~= "" and msg ~= "Too fast." then
				TeamUI.say(msg)
			end
		end)
	end
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and input.KeyCode == Enum.KeyCode.F then
			padPress()
		end
	end)
'''
cut(r"src\client\Stations.lua", "hold", "\t-- batch AD1: HOLD-TO-BUY prompt of the wall tier.", "\tsellAllButton = button(", NEW)
SHOW = r'''			-- batch AD2: the [F] prompt above the disc: shown while standing on it, colour by Cash, updated every tick
			local tierNow = math.max(attr("GymTier"), 1)
			local showPad = onPad and not training and spot ~= nil
			if showPad and spot then
				local at = (spot * CFrame.new(0, 0, st.PadBack)).Position + Vector3.new(0, 4.6, 0)
				if not padPrompt or padPromptAt ~= at then
					if padPrompt then
						padPrompt.destroy()
					end
					padPrompt = WorldPrompt.new(folder, at, { key = "F", size = Vector2.new(300, 96), button = UDim2.fromOffset(150, 38) })
					padPrompt.onTap = padPress
					padPromptAt = at
				end
				if tierNow >= Econ.Train.TierMax then
					padState = "max"
					padPrompt.set("MAX", "max")
				else
					local price = math.ceil(Econ.trainTierPrice(tierNow) * Econ.S(attr("Belt") + 1))
					local stats = player:FindFirstChild("leaderstats")
					local cash = stats and stats:FindFirstChild("Cash")
					padState = if cash and cash:IsA("NumberValue") and cash.Value >= price then "ok" else "no"
					padPrompt.set(UIStyle.money(price), padState)
				end
			end
			if padPrompt then
				padPrompt.show(showPad)
			end
			TrainingSpot.setPadPrompt(showPad)
			upgradeButton.Visible = false
'''
cut(r"src\client\Stations.lua", "show", "\t\t\tlocal tierNow = attr(\"GymTier\")\n\t\t\tlocal canUp = onPad and not training", "\t\t\tsellAllButton.Visible = inSell\n", SHOW)
patch(r"src\client\Stations.lua", [
    ("near", "<= st.PadReach -- batch AD1: on or near the disc\n", "<= st.PadRadius + 0.8 -- batch AD2: standing on the disc (the server allows PadReach + 1.5)\n"),
])
t = load(r"src\client\Stations.lua")
if "local WorldPrompt" not in t:
    a = t.find("local Stations = {}")
    save(r"src\client\Stations.lua", t[:a] + "local WorldPrompt = require(script.Parent.WorldPrompt)\n" + t[a:])

# ---------------------------------------------------------------- /kk ad1test: one request buys, no Cash refused, no double buy
patch(r"src\server\DevCommands.lua", [
    ("cases", "\t\t\t\t\tcase(\"pad: 3 studs away buys\", Training.act(player, \"upgrade\") == true and p.gymTier == tier0 + 1)\n",
     "\t\t\t\t\tcase(\"pad: 3 studs away buys\", Training.act(player, \"upgrade\") == true and p.gymTier == tier0 + 1)\n"
     "\t\t\t\t\t-- batch AD2: a second request right away is refused (no double buy); without Cash the request is refused and nothing is taken\n"
     "\t\t\t\t\tcase(\"pad: second request within 0.25 s refused\", not Training.act(player, \"upgrade\") and p.gymTier == tier0 + 1)\n"
     "\t\t\t\t\ttask.wait(0.3)\n"
     "\t\t\t\t\tlocal value = Profile.cashValue(player)\n"
     "\t\t\t\t\tlocal had = if value then value.Value else 0\n"
     "\t\t\t\t\tProfile.spend(player, had)\n"
     "\t\t\t\t\tlocal tier1 = p.gymTier\n"
     "\t\t\t\t\tlocal okBuy, why = Training.act(player, \"upgrade\")\n"
     "\t\t\t\t\tcase(\"pad: no Cash refused, nothing taken\", okBuy == false and typeof(why) == \"string\" and why:find(\"Not enough\") ~= nil and p.gymTier == tier1 and (value == nil or value.Value == 0))\n"
     "\t\t\t\t\tProfile.addCash(player, had)\n"),
])
print("patched AD2")
