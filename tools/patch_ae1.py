import io
P = r"F:\KungfuKick\src\client\TrainingSpot.lua"
t = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in t else "\n"
t = t.replace("\r\n", "\n")
def rep(tag, old, new, count=1):
    global t
    if old not in t:
        print("NOT FOUND", tag); return
    t = t.replace(old, new, count)
rep("req", 'local SFX = require(script.Parent.SFX)\n', 'local SFX = require(script.Parent.SFX)\nlocal TrainFeel = require(script.Parent.TrainFeel)\n')
rep("type", "hits: number, stopAt", "hits: number, pending: number, squashUntil: number, stopAt")
rep("init", "\t\thits = 0,\n", "\t\thits = 0,\n\t\tpending = 0,\n\t\tsquashUntil = 0,\n")
rep("stop", "\tspot.drill = nil\n\tif drill.ball then\n\t\tdrill.ball:Destroy()\n\t\tdrill.ball = nil\n\tend\n\tdrill.stopAt = os.clock()",
    "\tspot.drill = nil\n\tTrainFeel.settle(spot.look, wallCFrame(spot)) -- batch AE1: the wall is back on its rest pivot at once\n\tif drill.ball then\n\t\tdrill.ball:Destroy()\n\t\tdrill.ball = nil\n\tend\n\tdrill.stopAt = os.clock()")
rep("squash", "\t\t\tif sq < 0.995 then -- flattened against the wall\n\t\t\t\tlocal wide = 1 + (1 - sq) * 0.5\n",
    "\t\t\tlocal hard = os.clock() < drill.squashUntil -- batch AE1: 2 to 3 frames flat against the wall (0.7 along, 1.15 across)\n\t\t\tif hard then\n\t\t\t\tsq = math.min(sq, 0.7)\n\t\t\tend\n\t\t\tif sq < 0.995 then -- flattened against the wall\n\t\t\t\tlocal wide = if hard then 1.15 else 1 + (1 - sq) * 0.5\n")
rep("hit", "\t\t\t\tdrill.hits += 1\n", "\t\t\t\tdrill.hits += 1\n\t\t\t\tif drill.player:GetAttribute(\"Training\") == true then\n\t\t\t\t\tdrill.pending = math.min(drill.pending + 1, 2)\n\t\t\t\tend\n")
rep("wall", "\t\t\t\tdust(spot, at, TrainingTiers.of(math.max(spot.tier, 1)).color)\n",
    "\t\t\t\t-- batch AE1: the wall gives, a ring opens on its face, chunks pop out; the local player's \"+XP\" and growth burst land on the same beat\n"
    "\t\t\t\tlocal bonus = attr(drill.player, \"TrainBonus\") > 0\n"
    "\t\t\t\tlocal normal = -spot.cf.LookVector\n"
    "\t\t\t\tdrill.squashUntil = os.clock() + 0.085\n"
    "\t\t\t\tif vol > 0 then\n"
    "\t\t\t\t\tTrainFeel.wallHit(spot.look, wallCFrame(spot), at, normal, TrainingTiers.of(math.max(spot.tier, 1)).color, bonus)\n"
    "\t\t\t\tend\n"
    "\t\t\t\tif drill.pending > 0 then\n"
    "\t\t\t\t\tdrill.pending -= 1\n"
    "\t\t\t\t\tif drill.player == player then\n"
    "\t\t\t\t\t\tlocal xp = Econ.trainRepXp(math.max(spot.tier, 1)) * (if bonus then 2 else 1)\n"
    "\t\t\t\t\t\tTrainFeel.xpPop(at + Vector3.new(0, 2.6, 0) - normal * 0.3, (\"+%s XP\"):format(UIStyle.num(xp)), bonus)\n"
    "\t\t\t\t\t\tTrainFeel.growth(spot.cf.Position, bonus)\n"
    "\t\t\t\t\tend\n"
    "\t\t\t\tend\n")
# remove the old per-hit dust function (Instance clones per hit)
a = t.find("-- small 3D dust chunks thrown off the wall")
b = t.find("local function audible(")
if a < 0 or b < 0: print("NOT FOUND dust")
else: t = t[:a] + t[b:]
io.open(P, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))

P = r"F:\KungfuKick\src\client\Stations.lua"
t = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in t else "\n"
t = t.replace("\r\n", "\n")
rep("req2", "local WorldPrompt = require(script.Parent.WorldPrompt)\n", "local WorldPrompt = require(script.Parent.WorldPrompt)\nlocal TrainFeel = require(script.Parent.TrainFeel)\n")
# camera
a = t.find("local camConn: RBXScriptConnection? = nil")
b = t.find("-- big \"LEVEL UP!\" burst")
NEW = '''local camConn: RBXScriptConnection? = nil
local camOffset: CFrame? = nil -- the normal camera relative to the character's position when training started
local camFov: number? = nil -- field of view before training
Stations.viewSide = "" -- side chosen by TrainFeel.view for the running drill (read by tests)
-- batch AE1: a scripted three-quarter side view (client/TrainFeel.view): the kicking leg, the ball path and the wall's front face are all in
-- frame. Eases in over 0.35 s; on STOP it eases back and restores CameraType, CameraSubject and FieldOfView exactly.
local function trainingCamera(spot: CFrame?)
	local camera = workspace.CurrentCamera
	if camConn then
		camConn:Disconnect()
		camConn = nil
	end
	if spot then
		local at = rootPos()
		if camOffset == nil and at then
			camOffset = camera.CFrame.Rotation + (camera.CFrame.Position - at)
			camFov = camera.FieldOfView
		end
		local ignore: { Instance } = { workspace:FindFirstChild("KKETraining") :: Instance, folder }
		if player.Character then
			table.insert(ignore, player.Character)
		end
		local goal, fov, side = TrainFeel.view(spot, TrainingTiers.Spot.WallAhead, ignore)
		Stations.viewSide = side
		local from, fromFov, t0 = camera.CFrame, camera.FieldOfView, os.clock()
		camera.CameraType = Enum.CameraType.Scriptable
		camConn = RunService.RenderStepped:Connect(function()
			local u = if UIMotion.reduced then 1 else math.clamp((os.clock() - t0) / TrainFeel.View.Ease, 0, 1)
			local e = u * u * (3 - 2 * u)
			camera.CameraType = Enum.CameraType.Scriptable
			camera.CFrame = from:Lerp(goal, e)
			camera.FieldOfView = fromFov + (fov - fromFov) * e
		end)
	elseif camOffset then
		local offset, from, t0 = camOffset, camera.CFrame, os.clock()
		local fromFov, backFov = camera.FieldOfView, camFov or 70
		camOffset, camFov = nil, nil
		camConn = RunService.RenderStepped:Connect(function()
			local u = math.clamp((os.clock() - t0) / 0.3, 0, 1)
			local at = rootPos()
			if at and not busyKick then
				local e = u * u * (3 - 2 * u)
				camera.CFrame = from:Lerp(offset.Rotation + (at + offset.Position), e)
				camera.FieldOfView = fromFov + (backFov - fromFov) * e
			end
			if u >= 1 or not at or busyKick then
				if camConn then
					camConn:Disconnect()
					camConn = nil
				end
				if not busyKick then
					camera.FieldOfView = backFov
					camera.CameraType = Enum.CameraType.Custom
					local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
					if hum then
						camera.CameraSubject = hum
					end
				end
			end
		end)
	end
end

'''
if a < 0 or b < 0: print("NOT FOUND cam")
else: t = t[:a] + NEW + t[b:]
# bar answers each gain
rep("fill", "\txpFill.Size = UDim2.fromScale(math.clamp(have / math.max(need, 1), 0, 1), 1)\n",
    "\tlocal goal = UDim2.fromScale(math.clamp(have / math.max(need, 1), 0, 1), 1)\n"
    "\tif xpHolder.Visible and not UIMotion.reduced and goal.X.Scale > xpFill.Size.X.Scale then -- batch AE1: the fill tweens to the new value, a flash runs along it, the bar bumps\n"
    "\t\tTweenService:Create(xpFill, TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = goal }):Play()\n"
    "\t\tif xpFlash then\n"
    "\t\t\txpFlash.Position = UDim2.fromScale(-0.3, 0)\n"
    "\t\t\txpFlash.BackgroundTransparency = 0.35\n"
    "\t\t\tTweenService:Create(xpFlash, TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.fromScale(1, 0), BackgroundTransparency = 1 }):Play()\n"
    "\t\tend\n"
    "\t\tUIMotion.pop(xpHolder, 1.05, 0.2)\n"
    "\telse\n"
    "\t\txpFill.Size = goal\n"
    "\tend\n")
rep("decl", "local floatLayer: Frame\n", "local floatLayer: Frame\nlocal xpFlash: Frame? = nil\n")
rep("flash", "\txpFill.Size = UDim2.fromScale(0, 1)\n\txpFill.Parent = clip\n",
    "\txpFill.Size = UDim2.fromScale(0, 1)\n\txpFill.Parent = clip\n"
    "\tlocal flash = Instance.new(\"Frame\") -- batch AE1: short bright flash that runs along the fill on each gain\n"
    "\tflash.Name = \"Flash\"\n\tflash.BorderSizePixel = 0\n\tflash.BackgroundColor3 = Color3.new(1, 1, 1)\n\tflash.BackgroundTransparency = 1\n"
    "\tflash.Size = UDim2.fromScale(0.3, 1)\n\tflash.ZIndex = 2\n\tflash.Parent = xpFill\n\txpFlash = flash\n")
rep("onhit", "\t\tlocal text = (\"+%s XP\"):format(UIStyle.num(Econ.trainRepXp(math.max(attr(\"GymTier\"), 1))))\n\t\tfloatText(text, TRAIN_COLOR)\n\t\tif attr(\"TrainBonus\") > 0 then -- x2 reps: a second \"+XP\" in pink-purple, a little later\n\t\t\ttask.delay(0.08, floatText, text, TAP_COLOR)\n\t\tend\n",
    "\t\t-- batch AE1: the \"+XP\" text is now a 3D pop beside the wall impact (client/TrainFeel.xpPop, fired by client/TrainingSpot on the Wall frame)\n")
if "TweenService" not in t.split("local Stations = {}")[0]:
    t = t.replace("local Stations = {}", "local TweenService = game:GetService(\"TweenService\")\nlocal Stations = {}", 1)
io.open(P, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))
print("done")
