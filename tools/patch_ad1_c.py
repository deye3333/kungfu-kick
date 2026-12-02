# Batch AD1, part C: Stations (hold F to buy the wall tier) and the main client script (kick spots, mouse hold, LEAVE). Prints NOT FOUND for any miss.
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
    text = load(rel)
    a = text.find(start)
    b = text.find(end, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        print("NOT FOUND", rel, tag)
        return
    save(rel, text[:a] + new + text[b:])


# ---------------------------------------------------------------- Stations
patch(r"src\client\Stations.lua", [
    ("rect", "\tlocal zone = Balance.KickZone\n\tNeonRings.rect(CFrame.new(zone.X, MapKit.GroundY + 0.39, (zone.Back + zone.Front) / 2), zone.HalfWidth * 2, zone.Front - zone.Back, Color3.new(1, 1, 1))\n",
     "\t-- (batch AD1: the kick pad has no neon frame any more; its five spot rings are drawn by the main client script, the pad edge is chalk)\n"),
    ("btn", "\tupgradeButton, upgradeText = button(\"UPGRADE\", UDim2.fromOffset(420, 64), UDim2.new(0.5, 0, 1, -150), PAD_COLOR, function()\n\t\tinvoke(\"upgrade\")\n\tend)\n",
     "\t-- batch AD1: HOLD-TO-BUY prompt of the wall tier. It shows on or near the yellow disc (TrainingTiers.Spot.PadReach); holding F (or holding the\n"
     "\t-- prompt itself on a touch screen) for PadHold seconds sends ONE \"upgrade\" request. Nothing is bought by just standing there.\n"
     "\tupgradeButton, upgradeText = button(\"HOLD F\", UDim2.fromOffset(460, 64), UDim2.new(0.5, 0, 1, -150), PAD_COLOR, function() end)\n"
     "\tlocal padFace = upgradeButton:FindFirstChild(\"Face\") :: GuiObject\n"
     "\tlocal padFill = Instance.new(\"Frame\")\n"
     "\tpadFill.Name = \"HoldFill\"\n\tpadFill.BorderSizePixel = 0\n\tpadFill.BackgroundColor3 = Color3.new(1, 1, 1)\n\tpadFill.BackgroundTransparency = 0.45\n"
     "\tpadFill.Size = UDim2.fromScale(0, 1)\n\tpadFill.Parent = padFace\n\tUIStyle.corner(padFill, 18)\n"
     "\tlocal fDown, padDown, padFired = false, false, false\n"
     "\tlocal padStart: number? = nil\n"
     "\tUserInputService.InputBegan:Connect(function(input, processed)\n\t\tif not processed and input.KeyCode == Enum.KeyCode.F then\n\t\t\tfDown = true\n\t\tend\n\tend)\n"
     "\tpadFace.InputBegan:Connect(function(input)\n\t\tif input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then\n\t\t\tpadDown = true\n\t\tend\n\tend)\n"
     "\tUserInputService.InputEnded:Connect(function(input)\n"
     "\t\tif input.KeyCode == Enum.KeyCode.F then\n\t\t\tfDown = false\n\t\tend\n"
     "\t\tif input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then\n\t\t\tpadDown = false\n\t\tend\n\tend)\n"
     "\tgame:GetService(\"RunService\").Heartbeat:Connect(function()\n"
     "\t\tif not upgradeButton.Visible then\n\t\t\tif padStart then\n\t\t\t\tpadStart = nil\n\t\t\t\tpadFill.Size = UDim2.fromScale(0, 1)\n\t\t\tend\n\t\t\tpadFired = false\n\t\t\treturn\n\t\tend\n"
     "\t\tif fDown or padDown then\n"
     "\t\t\tif padFired then\n\t\t\t\treturn -- one purchase per hold: release and hold again for the next tier\n\t\t\tend\n"
     "\t\t\tpadStart = padStart or os.clock()\n"
     "\t\t\tlocal u = math.clamp((os.clock() - padStart) / st.PadHold, 0, 1)\n"
     "\t\t\tpadFill.Size = UDim2.fromScale(u, 1)\n"
     "\t\t\tif u >= 1 then\n\t\t\t\tpadFired = true\n\t\t\t\tpadStart = nil\n\t\t\t\tpadFill.Size = UDim2.fromScale(0, 1)\n\t\t\t\tinvoke(\"upgrade\")\n\t\t\tend\n"
     "\t\telse\n\t\t\tpadFired = false\n\t\t\tif padStart then\n\t\t\t\tpadStart = nil\n\t\t\t\tpadFill.Size = UDim2.fromScale(0, 1)\n\t\t\tend\n\t\tend\n"
     "\tend)\n"),
    ("near", "\t\t\t\t\tonPad = Vector3.new(pos.X - pad.X, 0, pos.Z - pad.Z).Magnitude <= st.PadRadius\n", "\t\t\t\t\tonPad = Vector3.new(pos.X - pad.X, 0, pos.Z - pad.Z).Magnitude <= st.PadReach -- batch AD1: on or near the disc\n"),
    ("show", "\t\t\tupgradeButton.Visible = false -- batch AA1: the disc buys on step; the button stays only as a fallback handle\n",
     "\t\t\tlocal tierNow = attr(\"GymTier\")\n"
     "\t\t\tlocal canUp = onPad and not training and tierNow < Econ.Train.TierMax\n"
     "\t\t\tupgradeButton.Visible = canUp\n"
     "\t\t\tif canUp then\n"
     "\t\t\t\tlocal price = math.ceil(Econ.trainTierPrice(math.max(tierNow, 1)) * Econ.S(attr(\"Belt\") + 1))\n"
     "\t\t\t\tupgradeText.Text = (\"%s  ·  TIER %d  ·  %s\"):format(if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then \"HOLD HERE\" else \"HOLD F\", math.max(tierNow, 1) + 1, UIStyle.money(price))\n"
     "\t\t\tend\n"),
])
cut(r"src\client\Stations.lua", "autobuy", "\t\t\t-- stepping onto the yellow upgrade disc buys the next tier once", "\t\t\twasOnPad = onPad\n",
    "\t\t\t-- (batch AD1: standing on the disc buys nothing; see the HOLD-TO-BUY prompt above)\n\t\t\tlocal _ = padPending, lastPadTry\n")
t = load(r"src\client\Stations.lua")
if "local UserInputService" not in t:
    a = t.find("local Stations = {}")
    if a < 0:
        print("NOT FOUND Stations header")
    else:
        save(r"src\client\Stations.lua", t[:a] + "local UserInputService = game:GetService(\"UserInputService\")\n" + t[a:])

# ---------------------------------------------------------------- main client script
patch(r"src\client\KKEClient.client.lua", [
    ("req", "local PitchCut = require(script.PitchCut)\n", "local PitchCut = require(script.PitchCut)\nlocal NeonRings = require(script.NeonRings)\nlocal MapKit = require(KKE.MapKit)\nlocal VfxKit = require(script.VfxKit)\nlocal Features = require(KKE.Features)\nlocal UserInputService = game:GetService(\"UserInputService\")\n"),
    ("walk", "\thum.WalkSpeed = savedSpeed or 16\n", "\thum.WalkSpeed = if savedSpeed and savedSpeed > 0 then savedSpeed else 16 -- batch AD1: on a kick spot the saved speed is 0 (locked): walk back at normal speed\n"),
    ("onspot", "\tlocal p = rootPos()\n\treturn Balance.inKickZone(p.X, p.Z)\n", "\treturn typeof(player:GetAttribute(\"KickSpot\")) == \"number\" -- batch AD1: holding one of the kick spots (server/KickSpots)\n"),
    ("msg", "\t\tPowerBar.setResult(\"Step onto the kick zone to kick\")\n\t\treturn\n", "\t\treturn -- batch AD1: a mouse press anywhere else on the map is not a kick\n"),
    ("start", "\tlocal pos = rootPos()\n\tlocal halfW = Balance.Wall.Width / 2\n\tlocal zone = Balance.KickZone\n",
     "\tlocal spotAt = Balance.kickSpot(player:GetAttribute(\"KickSpot\") :: number) or rootPos()\n\tlocal pos = Vector3.new(spotAt.X, 0, spotAt.Z) -- batch AD1: the kick starts from the centre of the held spot\n\tlocal halfW = Balance.Wall.Width / 2\n\tlocal zone = Balance.KickZone\n"),
    ("color", "\tfilmKick(if o.special then \"PERFECT\" else res.tier, o.special) -- Special Move uses the PERFECT pose\n",
     "\tKickVFX.color = PowerBar.chargeColor -- batch AD1: the contact shock ring takes the colour the meter had on release\n\tfilmKick(if o.special then \"PERFECT\" else res.tier, o.special) -- Special Move uses the PERFECT pose\n"),
    ("temple", "\t\t\tGameUI.guide(\"temple\")\n", "\t\t\tif Features.Rebirth then\n\t\t\t\tGameUI.guide(\"temple\")\n\t\t\tend\n"),
])
NEW = r'''-- KICK SPOTS (batch AD1): the kick pad has five rings. Stepping into a free ring asks the server for that spot; on success the character
-- glides to its centre facing the lane and stays there (the server stops and holds it) until LEAVE. While a spot is held: close kick camera,
-- reduced HUD, hold the mouse (or the screen) anywhere to charge, release to kick.
do
	local kickSpotAction = remotes:WaitForChild("KickSpotAction") :: RemoteFunction
	local Z = Balance.KickZone
	for i = 1, #Z.Spots do
		local at = Balance.kickSpot(i) :: Vector3
		NeonRings.circle(Vector3.new(at.X, MapKit.GroundY + 0.39, at.Z), Z.SpotRadius, Color3.new(1, 1, 1))
	end
	local noEnterUntil, lastTry = 0, 0
	local leaveHolder = UIStyle.button(PowerBar.gui :: any, "LEAVE", 24, { size = UDim2.fromOffset(300, 64), pos = UDim2.new(0.5, 0, 1, -204), anchor = Vector2.new(0.5, 1), color = UIStyle.C.pink, radius = 18, stroke = 5, shadow = 6 }, function()
		noEnterUntil = os.clock() + 1.5
		task.spawn(function()
			local ok, okFlag, msg = pcall(function()
				return kickSpotAction:InvokeServer("leave")
			end)
			if ok and not okFlag and typeof(msg) == "string" and msg ~= "" then
				PowerBar.setResult(msg)
			end
		end)
	end)
	leaveHolder.Visible = false
	local function glideTo(at: Vector3)
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		if not root or not root:IsA("BasePart") then
			return
		end
		local from = root.CFrame
		local p = Vector3.new(at.X, from.Position.Y, at.Z)
		local to = CFrame.lookAt(p, p + Vector3.zAxis)
		local a = 0
		while a < 1 and root.Parent do
			a = math.min(a + RunService.RenderStepped:Wait() / 0.25, 1)
			root.AssemblyLinearVelocity = Vector3.zero
			root.CFrame = from:Lerp(to, a * a * (3 - 2 * a))
		end
	end
	local was: boolean? = nil
	-- KICK STANCE CAMERA: while a spot is held (and no kick is playing) the camera blends to the close kick framing; LEAVE gives the normal camera back.
	local stanceConn: RBXScriptConnection? = nil
	local function stance(on: boolean)
		local camera = workspace.CurrentCamera
		if on and not stanceConn then
			stanceConn = RunService.RenderStepped:Connect(function(dt: number)
				if busy or kickPlaying then
					return -- the kick film and the ball chase own the camera
				end
				local p = rootPos()
				local T = Tuning.values
				local ang = math.rad(T.KickCamAngle)
				local base = CFrame.lookAt(p, p + Vector3.zAxis)
				local camPos = base * Vector3.new(math.cos(ang) * T.KickCamDist * 1.3, T.KickCamHeight + 2, -math.sin(ang) * T.KickCamDist * 1.3)
				camera.CameraType = Enum.CameraType.Scriptable
				camera.CFrame = camera.CFrame:Lerp(CFrame.lookAt(camPos, p + Vector3.new(0, 0.5, 4)), math.clamp(dt * 4, 0, 1))
			end)
		elseif not on and stanceConn then
			stanceConn:Disconnect()
			stanceConn = nil
			if not busy and not kickPlaying then
				camera.CameraType = Enum.CameraType.Custom
			end
		end
	end
	local lastAura = 0
	task.spawn(function()
		while true do
			task.wait(0.15)
			local p = rootPos()
			local mine = player:GetAttribute("KickSpot")
			local on = typeof(mine) == "number"
			local now = os.clock()
			if not on and not busy and now > noEnterUntil and now - lastTry > 0.6 and player:GetAttribute("Training") ~= true and player:GetAttribute("DataState") == "ready" then
				for i = 1, #Z.Spots do
					local at = Balance.kickSpot(i) :: Vector3
					if workspace:GetAttribute("KickSpot" .. i) == nil and Vector3.new(p.X - at.X, 0, p.Z - at.Z).Magnitude <= Z.SpotRadius then
						lastTry = now
						task.spawn(function()
							local ok, okFlag = pcall(function()
								return kickSpotAction:InvokeServer("enter", i)
							end)
							if ok and okFlag then
								glideTo(at)
							end
						end)
						break
					end
				end
			end
			if charging and now - lastAura > 0.28 and not UIMotion.reduced then -- 3D charge aura around the kicker, in the colour of the power meter
				lastAura = now
				VfxKit.ring(Vector3.new(p.X, MapKit.GroundY + 0.5, p.Z), Vector3.yAxis, 1.1, 2.7, 0.42, PowerBar.chargeColor, 0.12, 14)
			end
			leaveHolder.Visible = on and not busy
			if not busy then
				stance(on)
			end
			if not on then
				hudAfterKick = false
			end
			if not busy then
				PowerBar.setFocus(on and not hudAfterKick) -- reduced HUD in the kick stance (batch AC9)
			end
			if not busy and on ~= was then
				was = on
				PowerBar.setButtonEnabled(on)
				PowerBar.setResult(if not on then "" elseif UserInputService.TouchEnabled and not UserInputService.MouseEnabled then "HOLD THE SCREEN, RELEASE NEAR THE TOP" else "HOLD MOUSE, RELEASE NEAR THE TOP")
			elseif busy then
				was = nil
			end
		end
	end)
end
'''
cut(r"src\client\KKEClient.client.lua", "watcher", "-- KICK ZONE watcher: the KICK button is only live while standing on the tiled strip", "PlotView.init()\n", NEW + "PlotView.init()\n")
print("patched C")
