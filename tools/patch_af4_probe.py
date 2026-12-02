# batch AF4: dev helpers for pictures and measurements (workspace attributes, like KKE_Slow): KKE_Pause freezes the flight show,
# KKE_Probe makes the flight write the ball position (x, y, real lane z) to KKE_P every frame.
import io

ROOT = "F:\\KungfuKick\\src\\"


def patch(rel, pairs):
    p = ROOT + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:60])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


patch("client\\BallSim.lua", [
    ("""		local rdt = RunService.RenderStepped:Wait() * slowRate() -- /kk slow: slows the show down to inspect effects
""", """		local rdt = RunService.RenderStepped:Wait() * slowRate() -- /kk slow: slows the show down to inspect effects
		while workspace:GetAttribute("KKE_Pause") == true and ball.Parent and not aborted do -- [DEV] freeze the show (pictures); the camera is free meanwhile
			RunService.RenderStepped:Wait()
		end
"""),
    ("""	ball.CastShadow = true

	while ball.Parent and not done and not aborted do""", """	ball.CastShadow = true
	local probe = workspace:GetAttribute("KKE_Probe") == true -- [DEV] measurements: ball position (x, y, real lane z) every frame

	while ball.Parent and not done and not aborted do"""),
    ("""		flightUpdate(renderPos, flyDir, v * scale, rdt)
""", """		if probe then
			workspace:SetAttribute("KKE_P", Vector3.new(x, y, z))
		end
		flightUpdate(renderPos, flyDir, v * scale, rdt)
"""),
])
patch("client\\init.client.lua", [
    ("""	task.delay(showTime / (if typeof(devSlow) == "number" then math.clamp(devSlow, 0.1, 1) else 1) + 3, function()
		if flying and serial == kickSerial then
			BallSim.abort()
		end
	end)""", """	task.spawn(function()
		local left = showTime / (if typeof(devSlow) == "number" then math.clamp(devSlow, 0.1, 1) else 1) + 3
		while left > 0 do
			local dt = task.wait(0.1)
			if workspace:GetAttribute("KKE_Pause") ~= true then -- [DEV] a frozen show does not run the clock down
				left -= dt
			end
		end
		if flying and serial == kickSerial then
			BallSim.abort()
		end
	end)"""),
])
print("ok")
