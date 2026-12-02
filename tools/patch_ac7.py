# One-off patch for batch AC7: training + sell cluster in front of each pitch's front fence, owner boards, capacity signs,
# the x2 tap bonus while training, the glowing kick zone edge. Usage: python patch_ac7.py <StartArea asset id>. Prints NOT FOUND for any miss.
import io, os, sys

ROOT = r"F:\KungfuKick"
PLAZA_ID = sys.argv[1]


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
        text = text.replace(old, new)
    save(rel, text)


def cut(rel, tag, start, end, new):
    text = load(rel)
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    save(rel, text[:a] + new + text[b:])


# ---------------------------------------------------------------- TeamConfig: row moved back, pads spread over the whole pitch
cut(r"src\shared\TeamConfig.lua", "pads", "TeamConfig.Pads = {", "-- START AREA (batch AC6)",
    "-- batch AC7: the training spot and the sell kiosk moved out in front of the fence, so the 11 pads use the whole pitch\n"
    "TeamConfig.Pads = {\n"
    "\t{ x = -4, z = 14 }, -- striker\n\t{ x = 3.5, z = 2 }, -- midfielder\n\t{ x = 0, z = -19.5 }, -- keeper\n\t{ x = 4, z = 14 },\n\t{ x = -3.5, z = 2 },\n"
    "\t{ x = -3.5, z = -10 }, -- defender\n\t{ x = 3.5, z = -10 },\n\t{ x = -10.5, z = 2 },\n\t{ x = 10.5, z = 2 },\n\t{ x = -10.5, z = -10 },\n\t{ x = 10.5, z = -10 },\n}\n")
patch(r"src\shared\TeamConfig.lua", [
    ("centres", "\tVector3.new(0, 0.2, -42), Vector3.new(-50.8, 0.2, -42), Vector3.new(50.8, 0.2, -42), Vector3.new(-101.6, 0.2, -42), Vector3.new(101.6, 0.2, -42),",
     "\tVector3.new(0, 0.2, -56), Vector3.new(-50.8, 0.2, -56), Vector3.new(50.8, 0.2, -56), Vector3.new(-101.6, 0.2, -56), Vector3.new(101.6, 0.2, -56),"),
    ("cm", "-- owner sees the kick zone from the gate and the strip in front of the gates (16 studs deep) stays open.",
     "-- owner sees the kick zone from the gate. Batch AC7: in front of each front fence (d = -40) stands that pitch's own cluster, 13.4 deep\n"
     "-- (training wall against the fence on the right of the gate, sell kiosk on the left); from there to the kick zone a 16-stud strip stays open."),
])

# ---------------------------------------------------------------- TrainingTiers: the cluster in front of the fence
cut(r"src\shared\TrainingTiers.lua", "spot", "TrainingTiers.Spot = {", "-- SELL SPOT of every pitch",
    "-- batch AC7: the spot is OUTSIDE the front fence, on the right of the gate (seen from the kick zone): the wall leans against the fence,\n"
    "-- the player stands 7 studs in front of it and kicks towards the own pitch, the upgrade disc lies right behind the ring (towards the kick zone).\n"
    "-- The fence is at pitch x = 16 (TeamConfig.GateOffset); the whole cluster reaches x = 29.4 and stays inside the pitch width (z within +-22.4).\n"
    "TrainingTiers.Spot = {\n"
    "\tStanceX = 24.1, -- stance: wall front face (17.1) + 7\n"
    "\tStanceZ = -11.5, -- right of the gate\n"
    "\tUp = 0, -- the ground is at MapKit.GroundY\n"
    "\tRadius = 2.4, -- dashed ring around the stance\n"
    "\tSlack = 2.5, -- extra distance the server allows (lag)\n"
    "\tWallAhead = 7, -- stance to the front face of the wall (the distance approved in train_v2.blend)\n"
    "\tWallThick = 0.9,\n"
    "\tPadBack = 3.8, -- upgrade disc centre behind the player's back (towards the kick zone), right in front of the ring\n"
    "\tPadRadius = 1.5,\n"
    "}\n"
    "-- owner board floating above the back half of the pitch, and the capacity sign on the front fence left of the gate (pitch frame)\n"
    "TrainingTiers.Board = { X = -8, Height = 16 }\n"
    "TrainingTiers.Sign = { X = 16.6, Z = 6.4 }\n\n")
patch(r"src\shared\TrainingTiers.lua", [
    ("sellc", "-- SELL SPOT of every pitch (batch AC3): a small red ring in the gate-side corner, mirrored from the upgrade disc across the entrance,\n-- with a small kiosk (Blender mesh KK2_SellKiosk) beside it. Pitch-frame coordinates.",
     "-- SELL SPOT of every pitch (batch AC7): outside the front fence on the LEFT of the gate: a small kiosk (Blender mesh KK2_SellKiosk, scaled)\n-- against the fence and a small red ring in front of it. Pitch-frame coordinates."),
    ("sell", "TrainingTiers.Sell = { X = 9.8, Z = -13.4, Radius = 2.2, Slack = 2.5, KioskX = 9.8, KioskZ = -16.3 }",
     "TrainingTiers.Sell = { X = 21.4, Z = 11.5, Radius = 1.8, Slack = 2.5, KioskX = 17.6, KioskZ = 11.5, KioskScale = 0.8 }"),
    ("kcm", "-- the kiosk stands at the end of the pitch behind the sell ring, its counter facing the ring", "-- the kiosk stands against the front fence, its counter facing the ring (towards the kick zone)"),
    ("krot", "CFrame.new(TrainingTiers.Sell.KioskX, 0, TrainingTiers.Sell.KioskZ) * CFrame.Angles(0, math.pi, 0) else nil",
     "CFrame.new(TrainingTiers.Sell.KioskX, 0, TrainingTiers.Sell.KioskZ) * CFrame.Angles(0, -math.pi / 2, 0) else nil"),
    ("signfn", "function TrainingTiers.padPosition",
     "-- capacity sign: on the front fence beside the gate, its board facing the kick zone\n"
     "function TrainingTiers.signCFrame(index: number): CFrame?\n"
     "\tlocal pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)\n"
     "\treturn if pitch then pitch * CFrame.new(TrainingTiers.Sign.X, 0, TrainingTiers.Sign.Z) * CFrame.Angles(0, -math.pi / 2, 0) else nil\n"
     "end\n\n"
     "function TrainingTiers.boardPosition(index: number): Vector3?\n"
     "\tlocal pitch = TeamConfig.pitchCFrame(index, MapKit.GroundY)\n"
     "\treturn if pitch then (pitch * CFrame.new(TrainingTiers.Board.X, TrainingTiers.Board.Height, 0)).Position else nil\n"
     "end\n\n"
     "function TrainingTiers.padPosition"),
])

# ---------------------------------------------------------------- Balance + server Training: the x2 tap bonus
patch(r"src\shared\Balance.lua", [
    ("tap", "-- TRAINING: since batch AA1 every mini pitch has its own training spot; its layout lives in shared/TrainingTiers (Spot).\n",
     "-- TRAINING: since batch AA1 every mini pitch has its own training spot; its layout lives in shared/TrainingTiers (Spot).\n"
     "-- TapBonus (batch AC7): while training, every intervalMin..intervalMax seconds the server offers a tap prompt that lives `window` seconds;\n"
     "-- tapping it in time makes the next `reps` reps worth `mult` times the XP.\n"
     "Balance.Training = { TapBonus = { intervalMin = 8, intervalMax = 12, window = 1.5, grace = 0.3, reps = 3, mult = 2 } }\n"),
])
patch(r"src\server\Training.lua", [
    ("req", "local TrainingTiers = require(KKE:WaitForChild(\"TrainingTiers\"))", "local TrainingTiers = require(KKE:WaitForChild(\"TrainingTiers\"))\nlocal Balance = require(KKE:WaitForChild(\"Balance\"))"),
    ("type", "type Session = { active: boolean, lastRep: number, lastAction: number, reps: number }\n",
     "-- tap bonus: nextTap = server time of the next prompt; tapId / tapUntil = the prompt on offer (0 = none); bonus = x2 reps left\n"
     "type Session = { active: boolean, lastRep: number, lastAction: number, reps: number, nextTap: number, tapId: number, tapUntil: number, tapSeq: number, bonus: number }\n"
     "local TAP = Balance.Training.TapBonus\n"
     "local rng = Random.new()\n"
     "local tapEvent: RemoteEvent\n"),
    ("new", "s = { active = false, lastRep = 0, lastAction = 0, reps = 0 }", "s = { active = false, lastRep = 0, lastAction = 0, reps = 0, nextTap = 0, tapId = 0, tapUntil = 0, tapSeq = 0, bonus = 0 }"),
    ("stop", "\tif s.active then\n\t\ts.active = false\n\t\tplayer:SetAttribute(\"Training\", false)\n\tend\n",
     "\tif s.active then\n\t\ts.active = false\n\t\tplayer:SetAttribute(\"Training\", false)\n\tend\n"
     "\tif s.tapId ~= 0 or s.bonus ~= 0 then -- stopping cancels the prompt and any x2 reps left\n"
     "\t\ts.tapId, s.tapUntil, s.bonus = 0, 0, 0\n\t\tplayer:SetAttribute(\"TrainBonus\", 0)\n\tend\n"),
    ("prompt", "\t\tlocal reps = math.floor((now - s.lastRep) / Econ.Train.RepSeconds)\n\t\tif reps <= 0 then\n\t\t\tcontinue\n\t\tend\n",
     "\t\tif now >= s.nextTap then -- offer a tap prompt (the client shows a button for TAP.window seconds)\n"
     "\t\t\ts.tapSeq += 1\n"
     "\t\t\ts.tapId, s.tapUntil = s.tapSeq, now + TAP.window\n"
     "\t\t\ts.nextTap = now + rng:NextNumber(TAP.intervalMin, TAP.intervalMax)\n"
     "\t\t\ttapEvent:FireClient(player, s.tapId, TAP.window)\n"
     "\t\tend\n"
     "\t\tlocal reps = math.floor((now - s.lastRep) / Econ.Train.RepSeconds)\n\t\tif reps <= 0 then\n\t\t\tcontinue\n\t\tend\n"),
    ("grant", "\t\tlocal gained = Training.addXp(player, reps * Econ.trainRepXp(p.gymTier or 1))\n",
     "\t\tlocal repXp, xp = Econ.trainRepXp(p.gymTier or 1), 0\n"
     "\t\tfor _ = 1, reps do\n"
     "\t\t\tif s.bonus > 0 then\n"
     "\t\t\t\ts.bonus -= 1\n"
     "\t\t\t\txp += repXp * TAP.mult\n"
     "\t\t\t\tplayer:SetAttribute(\"TrainBonus\", s.bonus)\n"
     "\t\t\telse\n"
     "\t\t\t\txp += repXp\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\t\tlocal gained = Training.addXp(player, xp)\n"),
    ("sig", "local function act(player: Player, what: any): (boolean, string)", "local function act(player: Player, what: any, arg: any): (boolean, string)"),
    ("start", "\t\tplayer:SetAttribute(\"TrainT0\", s.lastRep)\n\t\tplayer:SetAttribute(\"Training\", true)\n\t\treturn true, \"\"\n",
     "\t\ts.nextTap = s.lastRep + rng:NextNumber(TAP.intervalMin, TAP.intervalMax)\n"
     "\t\ts.tapId, s.tapUntil, s.bonus = 0, 0, 0\n"
     "\t\tplayer:SetAttribute(\"TrainBonus\", 0)\n"
     "\t\tplayer:SetAttribute(\"TrainT0\", s.lastRep)\n\t\tplayer:SetAttribute(\"Training\", true)\n\t\treturn true, \"\"\n"
     "\telseif what == \"tap\" then\n"
     "\t\t-- the tap answers ONE prompt: right id, still training, inside the window (+ grace for lag), once\n"
     "\t\tlocal t = workspace:GetServerTimeNow()\n"
     "\t\tif typeof(arg) ~= \"number\" or arg ~= arg or not s.active or s.tapId == 0 or arg ~= s.tapId or t > s.tapUntil + TAP.grace then\n"
     "\t\t\treturn false, \"\"\n"
     "\t\tend\n"
     "\t\ts.tapId, s.tapUntil = 0, 0\n"
     "\t\ts.bonus = TAP.reps\n"
     "\t\tplayer:SetAttribute(\"TrainBonus\", s.bonus)\n"
     "\t\treturn true, \"\"\n"),
    ("invoke", "\taction.OnServerInvoke = function(player: Player, what: any)\n\t\treturn act(player, what)\n\tend\n",
     "\taction.OnServerInvoke = function(player: Player, what: any, arg: any)\n\t\treturn act(player, what, arg)\n\tend\n"
     "\ttapEvent = Instance.new(\"RemoteEvent\")\n\ttapEvent.Name = \"TrainingTap\"\n\ttapEvent.Parent = remotes\n"),
    ("hdr", "-- Attributes pushed to the clients:", "-- Batch AC7: TAP BONUS, see Balance.Training.TapBonus (remote event TrainingTap -> client, action \"tap\" <- client, attribute TrainBonus).\n-- Attributes pushed to the clients:"),
])

# ---------------------------------------------------------------- client Stations: the x2 button and the doubled "+XP"
patch(r"src\client\Stations.lua", [
    ("onhit", "\tTrainingSpot.onHit = function()\n\t\tfloatText((\"+%s XP\"):format(UIStyle.num(Econ.trainRepXp(math.max(attr(\"GymTier\"), 1)))), TRAIN_COLOR)\n\tend\n",
     "\tTrainingSpot.onHit = function()\n"
     "\t\tlocal text = (\"+%s XP\"):format(UIStyle.num(Econ.trainRepXp(math.max(attr(\"GymTier\"), 1))))\n"
     "\t\tfloatText(text, TRAIN_COLOR)\n"
     "\t\tif attr(\"TrainBonus\") > 0 then -- x2 reps: a second \"+XP\" in pink-purple, a little later\n"
     "\t\t\ttask.delay(0.08, floatText, text, TAP_COLOR)\n"
     "\t\tend\n"
     "\tend\n"
     "\t-- TAP BONUS (batch AC7): the server offers a prompt (id, seconds); a big round purple button shows beside the character.\n"
     "\t-- Tapping it sends the id back; the server decides. Reduce motion: the button does not bounce.\n"
     "\tlocal tapHolder, _, tapLabel = UIStyle.button(PowerBar.gui :: any, \"x2\", 44, { size = UDim2.fromOffset(132, 132), pos = UDim2.new(0.5, 230, 0.56, 0), anchor = Vector2.new(0.5, 0.5), color = TAP_COLOR, radius = 66, stroke = 6, shadow = 7 }, function()\n"
     "\t\tlocal id = currentTap\n"
     "\t\tif not id then\n\t\t\treturn\n\t\tend\n"
     "\t\tcurrentTap = nil\n"
     "\t\ttapHolder.Visible = false\n"
     "\t\ttask.spawn(function()\n"
     "\t\t\tlocal ok, okFlag = pcall(function()\n\t\t\t\treturn trainingAction:InvokeServer(\"tap\", id)\n\t\t\tend)\n"
     "\t\t\tif ok and okFlag then\n"
     "\t\t\t\tfloatText(\"x2!\", TAP_COLOR)\n"
     "\t\t\t\tSFX.play(\"upgrade\")\n"
     "\t\t\tend\n"
     "\t\tend)\n"
     "\tend)\n"
     "\ttapHolder.Visible = false\n"
     "\ttapLabel.Text = \"x2\\nTAP\"\n"
     "\tlocal tapEvent = remotes:WaitForChild(\"TrainingTap\") :: RemoteEvent\n"
     "\ttapEvent.OnClientEvent:Connect(function(id: any, window: any)\n"
     "\t\tif typeof(id) ~= \"number\" or typeof(window) ~= \"number\" then\n\t\t\treturn\n\t\tend\n"
     "\t\tcurrentTap = id\n"
     "\t\ttapHolder.Visible = true\n"
     "\t\tSFX.play(\"tut_pop\")\n"
     "\t\ttask.spawn(function()\n"
     "\t\t\tlocal t0 = os.clock()\n"
     "\t\t\twhile currentTap == id and os.clock() - t0 < window do\n"
     "\t\t\t\tif not UIMotion.reduced then\n\t\t\t\t\tUIMotion.pop(tapHolder, 1.14, 0.3)\n\t\t\t\tend\n"
     "\t\t\t\ttask.wait(0.36)\n"
     "\t\t\tend\n"
     "\t\t\tif currentTap == id then\n\t\t\t\tcurrentTap = nil\n\t\t\t\ttapHolder.Visible = false\n\t\t\tend\n"
     "\t\tend)\n"
     "\tend)\n"
     "\tplayer:GetAttributeChangedSignal(\"Training\"):Connect(function()\n"
     "\t\tif player:GetAttribute(\"Training\") ~= true then -- stopping cancels the prompt\n\t\t\tcurrentTap = nil\n\t\t\ttapHolder.Visible = false\n\t\tend\n"
     "\tend)\n"),
    ("col", "local SELL_COLOR = Color3.fromHex(\"E5383B\")\n", "local SELL_COLOR = Color3.fromHex(\"E5383B\")\nlocal TAP_COLOR = Color3.fromHex(\"B45CFF\") -- purple of the x2 tap bonus\nlocal currentTap: number? = nil -- id of the tap prompt on offer\n"),
])

# ---------------------------------------------------------------- client TrainingSpot: kiosk scale, owner board, capacity sign, x2 highlight
BOARD = '''-- OWNER BOARD and CAPACITY SIGN of every pitch (batch AC7), built once per pitch from replicated state:
--   board: head shot, display name and the team's Cash per second of the owner (Player attribute CashPerSec, written by the server);
--          "FREE PITCH" while nobody owns the pitch. Refreshed when the owner or the income changes, at most once a second.
--   sign:  Blender mesh KK2_PitchSign on the front fence: "n/11" players on the pitch (pads carrying a Card attribute), an orange MAX band at 11.
local headshots: { [number]: string } = {}
local function headshot(userId: number, image: ImageLabel)
	local cached = headshots[userId]
	if cached then
		image.Image = cached
		return
	end
	task.spawn(function()
		local ok, url = pcall(function()
			return Players:GetUserThumbnailAsync(userId, Enum.ThumbnailType.HeadShot, Enum.ThumbnailSize.Size150x150)
		end)
		if ok and typeof(url) == "string" then
			headshots[userId] = url
			if image.Parent then
				image.Image = url
			end
		end
	end)
end

local function buildFixed(index: number, plot: Model)
	local at = TrainingTiers.boardPosition(index)
	if not at then
		return
	end
	local holder = Instance.new("Folder")
	holder.Name = "Pitch" .. index
	holder.Parent = root
	local anchor = Instance.new("Part")
	flat(anchor)
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = at
	anchor.Parent = holder
	local bb = Instance.new("BillboardGui")
	bb.Name = "OwnerBoard"
	bb.Size = UDim2.fromScale(17, 5.4) -- studs
	bb.MaxDistance = 300
	bb.LightInfluence = 0
	bb.Parent = anchor
	local face = Instance.new("ImageLabel")
	face.BackgroundColor3 = UIStyle.C.panel
	face.BorderSizePixel = 0
	face.SizeConstraint = Enum.SizeConstraint.RelativeYY
	face.Size = UDim2.fromScale(0.92, 0.92)
	face.Position = UDim2.fromScale(0.01, 0.04)
	face.Parent = bb
	local round = Instance.new("UICorner")
	round.CornerRadius = UDim.new(1, 0)
	round.Parent = face
	local name = UIStyle.text(bb, "FREE PITCH", 40, Color3.new(1, 1, 1))
	name.Position = UDim2.fromScale(0.32, 0.04)
	name.Size = UDim2.fromScale(0.67, 0.48)
	name.TextScaled = true
	name.TextXAlignment = Enum.TextXAlignment.Left
	local income = UIStyle.text(bb, "", 40, Color3.fromHex("4BE36A"))
	income.Position = UDim2.fromScale(0.32, 0.52)
	income.Size = UDim2.fromScale(0.67, 0.44)
	income.TextScaled = true
	income.TextXAlignment = Enum.TextXAlignment.Left
	local ownerConn: RBXScriptConnection? = nil
	local lastDraw, pending = 0, false
	local function draw()
		lastDraw, pending = os.clock(), false
		local id = plot:GetAttribute("Owner")
		local owner = if typeof(id) == "number" then Players:GetPlayerByUserId(id) else nil
		if owner then
			face.Visible = true
			headshot(owner.UserId, face)
			name.Text = owner.DisplayName
			name.Position = UDim2.fromScale(0.32, 0.04)
			income.Text = UIStyle.money(attr(owner, "CashPerSec")) .. "/s"
		else
			face.Visible = false
			name.Text = "FREE PITCH"
			name.Position = UDim2.fromScale(0.16, 0.26)
			income.Text = ""
		end
	end
	local function later() -- at most one redraw a second
		if pending then
			return
		end
		pending = true
		task.delay(math.max(1 - (os.clock() - lastDraw), 0), draw)
	end
	local function ownerChanged()
		if ownerConn then
			ownerConn:Disconnect()
			ownerConn = nil
		end
		local id = plot:GetAttribute("Owner")
		local owner = if typeof(id) == "number" then Players:GetPlayerByUserId(id) else nil
		if owner then
			ownerConn = owner:GetAttributeChangedSignal("CashPerSec"):Connect(later)
		end
		draw()
	end
	plot:GetAttributeChangedSignal("Owner"):Connect(ownerChanged)
	Players.PlayerAdded:Connect(function()
		task.defer(ownerChanged)
	end)
	ownerChanged()
	-- capacity sign
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	local tpl = kit and kit:FindFirstChild("KK2_PitchSign")
	local signAt = TrainingTiers.signCFrame(index)
	if tpl and tpl:IsA("Model") and signAt then
		local sign = tpl:Clone()
		sign.Name = "PitchSign"
		sign:PivotTo(signAt)
		sign.Parent = holder
		local labels: { TextLabel } = {}
		local bands: { TextLabel } = {}
		for _, p in ipairs(sign:GetChildren()) do
			if p:IsA("MeshPart") and p:GetAttribute("Group") == "sign" then
				for _, faceId in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do
					local gui = Instance.new("SurfaceGui")
					gui.Face = faceId
					gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
					gui.PixelsPerStud = 60
					gui.LightInfluence = 0
					gui.Parent = p
					local label = UIStyle.text(gui, "0/11", 60, Color3.new(1, 1, 1))
					label.Size = UDim2.fromScale(0.94, 0.9)
					label.Position = UDim2.fromScale(0.03, 0.05)
					label.TextScaled = true
					table.insert(labels, label)
					local band = UIStyle.text(gui, "MAX", 40, Color3.new(1, 1, 1))
					band.BackgroundTransparency = 0
					band.BackgroundColor3 = Color3.fromHex("FF8A2A")
					band.Size = UDim2.fromScale(1, 0.34)
					band.Position = UDim2.fromScale(0, 0.66)
					band.TextScaled = true
					band.Visible = false
					table.insert(bands, band)
				end
			end
		end
		local function count()
			local n = 0
			for _, pad in ipairs(plot:GetChildren()) do
				if pad:GetAttribute("Slot") ~= nil and pad:GetAttribute("Card") ~= nil then
					n += 1
				end
			end
			for _, label in ipairs(labels) do
				label.Text = ("%d/%d"):format(n, #TeamConfig.Pads)
				label.Size = if n >= #TeamConfig.Pads then UDim2.fromScale(0.94, 0.62) else UDim2.fromScale(0.94, 0.9)
			end
			for _, band in ipairs(bands) do
				band.Visible = n >= #TeamConfig.Pads
			end
		end
		local function hook(pad: Instance)
			if pad:GetAttribute("Slot") ~= nil then
				pad:GetAttributeChangedSignal("Card"):Connect(count)
			end
		end
		plot.ChildAdded:Connect(function(pad)
			task.defer(function()
				hook(pad)
				count()
			end)
		end)
		for _, pad in ipairs(plot:GetChildren()) do
			hook(pad)
		end
		count()
	end
end

-- the spot of the local player's own pitch (nil until the server has assigned a pitch)
'''
patch(r"src\client\TrainingSpot.lua", [
    ("fixed", "-- the spot of the local player's own pitch (nil until the server has assigned a pitch)\n", BOARD),
    ("call", "\t\tspots[index] = spot\n", "\t\tspots[index] = spot\n\t\tbuildFixed(index, model :: Model)\n"),
    ("req", "local TrainingTiers = require(KKE.TrainingTiers)\n", "local TrainingTiers = require(KKE.TrainingTiers)\nlocal TeamConfig = require(KKE.TeamConfig)\n"),
    ("kscale", "\t\tkiosk.Name = \"SellKiosk\"\n\t\tkiosk:PivotTo(kioskAt)\n", "\t\tkiosk.Name = \"SellKiosk\"\n\t\tkiosk:ScaleTo(TrainingTiers.Sell.KioskScale)\n\t\tkiosk:PivotTo(kioskAt)\n"),
    ("selllabel", "local sellLabel = billboard(sellAt + Vector3.new(0, 6.6, 0), 220, 48, Color3.fromHex(\"FF9A8F\"), spot.folder)\n\t\tsellLabel.Text = \"SELL\\nbenched players\"",
     "local sellLabel = billboard(sellAt + Vector3.new(0, 5.6, 0), 200, 30, Color3.fromHex(\"FF9A8F\"), spot.folder)\n\t\tsellLabel.Text = \"SELL\""),
    ("bonus", "\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"TrainT0\"):Connect(function()",
     "\t-- x2 tap bonus: a purple Highlight covers the trainer while x2 reps are left (every client sees it)\n"
     "\tlocal function bonusLook()\n"
     "\t\tlocal char = owner.Character\n"
     "\t\tlocal old = char and char:FindFirstChild(\"TrainBonusGlow\")\n"
     "\t\tif attr(owner, \"TrainBonus\") > 0 and char then\n"
     "\t\t\tif not old then\n"
     "\t\t\t\tlocal glow = Instance.new(\"Highlight\")\n"
     "\t\t\t\tglow.Name = \"TrainBonusGlow\"\n"
     "\t\t\t\tglow.FillColor = Color3.fromHex(\"B45CFF\")\n"
     "\t\t\t\tglow.FillTransparency = 0.55\n"
     "\t\t\t\tglow.OutlineColor = Color3.fromHex(\"E0B8FF\")\n"
     "\t\t\t\tglow.DepthMode = Enum.HighlightDepthMode.Occluded\n"
     "\t\t\t\tglow.Parent = char\n"
     "\t\t\tend\n"
     "\t\telseif old then\n"
     "\t\t\told:Destroy()\n"
     "\t\tend\n"
     "\tend\n"
     "\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"TrainBonus\"):Connect(bonusLook))\n"
     "\ttable.insert(spot.conns, owner:GetAttributeChangedSignal(\"TrainT0\"):Connect(function()"),
])

# ---------------------------------------------------------------- MapV2: new paving pack, glowing kick zone edge, trees moved back
patch(r"src\shared\MapV2.lua", [
    ("pack", "StartArea = \"130227929093962\"", "StartArea = \"%s\"" % PLAZA_ID),
    ("pivot", "MapV2.BoxPivot = { KickZone = true, StartPlaza = true, SellKiosk = true, LaneBank = true, LaneBankEnd = true }",
     "MapV2.BoxPivot = { KickZone = true, StartPlaza = true, SellKiosk = true, PitchSign = true, KickZoneEdge = true, LaneBank = true, LaneBankEnd = true }"),
    ("plaza", "\t-- paving (one thin mesh in lane coordinates): its bounding box runs d = -72 .. 22, so its pivot sits at d = -25\n\t{ \"StartPlaza\", 0, -25, 0, 1, 0.02 },",
     "\t-- paving (one thin mesh in lane coordinates): its bounding box runs d = -86 .. 22, so its pivot sits at d = -32\n\t{ \"StartPlaza\", 0, -32, 0, 1, 0.02 },"),
    ("edge", "\t{ \"KickZone\", 0, -5, 0, 1, PLAZA + 0.05 },", "\t{ \"KickZone\", 0, -5, 0, 1, PLAZA + 0.05 },\n\t-- glowing white bar along the front edge of the kick zone (Neon)\n\t{ \"KickZoneEdge\", 0, -0.25, 0, 1, PLAZA + 0.26 },"),
    ("t1", "{ \"PineTree\", -92, -90, 20, 1.1, 0 }, { \"RoundTree\", -60, -92, 75, 0.95, 0 }, { \"BlossomTree\", -28, -90, 210, 1.15, 0 },",
     "{ \"PineTree\", -92, -104, 20, 1.1, 0 }, { \"RoundTree\", -60, -106, 75, 0.95, 0 }, { \"BlossomTree\", -28, -104, 210, 1.15, 0 },"),
    ("t2", "{ \"BlossomTree\", 28, -90, 35, 1.05, 0 }, { \"RoundTree\", 60, -92, 250, 1.2, 0 }, { \"PineTree\", 92, -90, 95, 1.0, 0 },",
     "{ \"BlossomTree\", 28, -104, 35, 1.05, 0 }, { \"RoundTree\", 60, -106, 250, 1.2, 0 }, { \"PineTree\", 92, -104, 95, 1.0, 0 },"),
    ("t3", "{ \"BlossomTree\", -134, -80, 30, 0.85, 0 }, { \"BlossomTree\", 134, -80, 200, 0.9, 0 },", "{ \"BlossomTree\", -134, -94, 30, 0.85, 0 }, { \"BlossomTree\", 134, -94, 200, 0.9, 0 },"),
    ("t4", "{ \"BambooClump\", -122, -98, 10, 1.0, 0 }, { \"BambooClump\", 122, -98, 190, 1.0, 0 },", "{ \"BambooClump\", -122, -112, 10, 1.0, 0 }, { \"BambooClump\", 122, -112, 190, 1.0, 0 },"),
    ("t5", "{ \"PineTree\", -142, -104, 220, 1.2, 0 }, { \"PineTree\", 142, -104, 15, 1.1, 0 },", "{ \"PineTree\", -142, -118, 220, 1.2, 0 }, { \"PineTree\", 142, -118, 15, 1.1, 0 },"),
    ("r1", "{ \"Rock\", -44, -82, 130, 1.2, 0 }, { \"Rock\", 44, -82, 290, 1.1, 0 }, { \"Rock\", -110, -84, 40, 1.0, 0 }, { \"Rock\", 110, -84, 220, 0.9, 0 },",
     "{ \"Rock\", -44, -96, 130, 1.2, 0 }, { \"Rock\", 44, -96, 290, 1.1, 0 }, { \"Rock\", -110, -98, 40, 1.0, 0 }, { \"Rock\", 110, -98, 220, 0.9, 0 },"),
    ("r2", "{ \"Rock\", -76, -86, 10, 0.85, 0 }, { \"Rock\", 76, -86, 170, 1.0, 0 },", "{ \"Rock\", -76, -100, 10, 0.85, 0 }, { \"Rock\", 76, -100, 170, 1.0, 0 },"),
    ("h", "{ \"House2\", -140, -58, 90, 0.55, 0 }, { \"House2\", 140, -58, -90, 0.55, 0 },", "{ \"House2\", -140, -72, 90, 0.55, 0 }, { \"House2\", 140, -72, -90, 0.55, 0 },"),
])
print("patched")
