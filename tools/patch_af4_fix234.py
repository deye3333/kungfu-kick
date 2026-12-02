# batch AF4, corrections 2-4 (owner, 02/12 21:04-21:08): gate boards off, no fake ball shadow, landing squash by impact speed.
import io

ROOT = "F:\\KungfuKick\\src\\"


class F:
    def __init__(s, rel):
        s.p = ROOT + rel
        s.s = io.open(s.p, encoding="utf-8").read()

    def rep(s, a, b):
        assert s.s.count(a) == 1, (s.p, s.s.count(a), a[:60])
        s.s = s.s.replace(a, b)

    def save(s):
        io.open(s.p, "w", encoding="utf-8", newline="\n").write(s.s)


# ---------------------------------------------------------------- Features
f = F("shared\\Features.lua")
f.rep("Features.GateSmash = true\n", "Features.GateSmash = false\n")
f.rep("-- GATE SMASH (batch GS1)", """-- GATE BOARDS (batch AF4): false = a zone gate is only its two posts beside the lane (club colours on the posts); the sign board, the
-- beam and the slab across the lane are not built, so nothing stands above the lane. The club name of a new zone shows on the HUD
-- instead. Also switches off the gate smash and the "under or over the bar" rule of the AF1 flight. true = the full gate as before.
Features.GateBoards = false
-- GATE SMASH (batch GS1)""")
f.rep("false = the ball passes through the gate as before.", "false = the ball passes through the gate as before. Needs GateBoards.")
f.save()

# ---------------------------------------------------------------- ZoneScenery: posts only
f = F("client\\ZoneScenery.lua")
f.rep("local Econ = require(KKE.Econ)\n", "local Econ = require(KKE.Econ)\nlocal Features = require(KKE.Features)\n")
f.rep("""		local tpl = if BRICK then BrickLane.template("ZoneGate") else folderT and folderT:FindFirstChild("KK2_ZoneGate")
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		local m = tpl:Clone()
		m.Name = "ZoneGate" .. zone
		local main, accent = colors(zone)
		tint(m, main, accent)
		if BRICK then""", """		local tpl = if BRICK then BrickLane.template("ZoneGate") else folderT and folderT:FindFirstChild("KK2_ZoneGate")
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		local m: Model
		local boards = Features.GateBoards
		local postL, postR = BrickLane.template("GatePostL"), BrickLane.template("GatePostR")
		if not boards and BRICK and postL and postR then
			-- batch AF4: gate boards off: only the two posts (tools\\BuildGatePosts.lua), each its own meshes: nothing above the lane
			m = Instance.new("Model")
			for _, post in ipairs({ postL, postR }) do
				for _, p in ipairs(post:GetChildren()) do
					p:Clone().Parent = m
				end
			end
			m.WorldPivot = postL:GetPivot()
		else
			m = tpl:Clone()
			if not boards then -- no post templates: the old gate without the meshes that can be taken out
				for _, p in ipairs(m:GetChildren()) do
					if p.Name:match("__beam") or p.Name:match("__board") then
						p:Destroy()
					end
				end
			end
		end
		m.Name = "ZoneGate" .. zone
		local main, accent = colors(zone)
		tint(m, main, accent)
		if not boards then
			-- no sign: the club name shows on the HUD when the ball enters the zone
		elseif BRICK then""")
f.save()

# ---------------------------------------------------------------- GateSmash: nothing without boards
f = F("client\\GateSmash.lua")
f.rep("""function GateSmash.demo(height: number): string
	if not ready then""", """function GateSmash.demo(height: number): string
	if not Features.GateBoards then
		return "Gate boards are off"
	end
	if not ready then""")
f.rep("""function GateSmash.init()
	if not Features.GateSmash then""", """function GateSmash.init()
	if not Features.GateSmash or not Features.GateBoards then""")
f.save()

# ---------------------------------------------------------------- FlightPath (AF1): no gate rule without boards
f = F("client\\FlightPath.lua")
f.rep("local Tuning = require(script.Parent.Tuning)\n", "local Tuning = require(script.Parent.Tuning)\nlocal Features = require(game:GetService(\"ReplicatedStorage\"):WaitForChild(\"KKE\"):WaitForChild(\"Features\"))\n")
f.rep("		if not (hitsWall and i == #arcs) then\n			for _, g in ipairs(gates) do",
      "		if Features.GateBoards and not (hitsWall and i == #arcs) then -- batch AF4: no bar across the lane, nothing to avoid\n			for _, g in ipairs(gates) do")
f.save()

# ---------------------------------------------------------------- client: club name on the HUD
f = F("client\\init.client.lua")
f.rep("""			GameUI.banner(string.upper(club.name), Color3.fromHex(club.colors[2]):Lerp(Color3.new(1, 1, 1), 0.35), 1.8, 0.42) -- below the "Marks passed" box""",
      """			-- batch AF4 (gate boards off): the club name in the main club colour (lightened when too dark to read on the ink outline),
			-- top centre under the Luck number, 1.2 s, pops in
			local main = Color3.fromHex(club.colors[1])
			local lum = 0.299 * main.R + 0.587 * main.G + 0.114 * main.B
			if lum < 0.45 then
				main = main:Lerp(Color3.new(1, 1, 1), 0.45)
			end
			GameUI.banner(string.upper(club.name), main, 1.2, 0.25)
			workspace:SetAttribute("KKE_LastZoneBanner", ("%d %s"):format(zone, club.name)) -- dev check""")
f.save()

# ---------------------------------------------------------------- BallSim: no blob shadow, squash by impact speed
f = F("client\\BallSim.lua")
f.rep("""	-- BLOB SHADOW (batch AD3): a dark disc (the Blender-made pad disc) on the lane right under the ball, so its height always reads, also on
	-- devices without real shadows: 1.6 ball diameters wide on the ground, shrinking to 0.7 and fading from 0.5 to 0.75 by 60 studs up.
	local blob = MapKit.clone("PlayerPad", Lane.root)
	blob.Name = "KKEBallShadow"
	blob.Anchored = true
	blob.CanCollide, blob.CanQuery, blob.CanTouch, blob.CastShadow = false, false, false, false
	blob.Material = Enum.Material.SmoothPlastic
	blob.Color = Color3.fromHex("14112B")
	blob.Transparency = 0.5
	local blobThick = blob.Size.Y
	ball.CastShadow = true
""", """	-- batch AF4: the dark disc under the ball (batch AD3) is gone: the only shadow is the real one the ball casts. Nothing that travels
	-- with the ball (trail, strobe ghosts, wind cone, rings, aura) casts a shadow.
	ball.CastShadow = true
""")
f.rep("""		do
			local up = math.clamp((y - groundY) / 60, 0, 1)
			local wide = F.BallRadius * 2 * (1.6 - 0.9 * up)
			blob.Size = Vector3.new(wide, blobThick, wide)
			blob.Transparency = 0.5 + 0.25 * up
			blob.CFrame = CFrame.new(renderPos.X, groundY - F.BallRadius + 0.09, renderPos.Z)
		end
""", "")
f.rep("		blob:Destroy()\n", "")
f.rep("	local landAt = -1\n", """	local landAt = -1
	-- batch AF4: the landing squash follows the vertical speed of the touchdown (s = |w| / 120, none under 12 studs/s, none while rolling)
	local landS, landHold = 0, 0
	local squashLog: { { w: number, s: number, y: number } } = {}
""")
f.rep("""				landAt = elapsed
				onEvent("bounce", { n = arcIndex - 1 })""", """				if land.w >= 12 then
					landAt = elapsed
					landS = math.clamp(land.w / 120, 0, 1)
					landHold = 0.02 + 0.05 * landS
				else
					landAt, landS = -1, 0 -- a soft touch: round ball (also cuts what is left of the squash before it)
				end
				table.insert(squashLog, { w = land.w, s = landS, y = 1 })
				onEvent("bounce", { n = arcIndex - 1 })""")
f.rep("""			elseif landAt >= 0 and elapsed - landAt < 0.08 then
				local sq = 1 - 0.3 * math.sin((elapsed - landAt) / 0.08 * math.pi)
				ball.CFrame = CFrame.new(renderPos - Vector3.new(0, F.BallRadius * (1 - sq), 0))
				ballMesh.Scale = Vector3.new(1 + (1 - sq) * 0.5, sq, 1 + (1 - sq) * 0.5)
				shaped = true
""", """			elseif landAt >= 0 and elapsed - landAt < 0.03 + landHold + 0.14 then
				-- down in 0.03 s to 1 - 0.32 s^0.8, held 0.02 + 0.05 s, back in 0.06 s overshooting to 1 + 0.10 s, round again 0.08 s later.
				-- The sides bulge 1 / sqrt(scaleY) (same volume). While flat the ball sits on the lane (its bottom on the ground), then it
				-- joins the flight path again as it springs back.
				local ts = elapsed - landAt
				local low, high = 1 - 0.32 * landS ^ 0.8, 1 + 0.10 * landS
				local sy, pin: number
				if ts < 0.03 then
					sy, pin = 1 + (low - 1) * (ts / 0.03), 1
				elseif ts < 0.03 + landHold then
					sy, pin = low, 1
				elseif ts < 0.09 + landHold then
					local u = (ts - 0.03 - landHold) / 0.06
					u = u * u * (3 - 2 * u)
					sy, pin = low + (high - low) * u, 1 - u
				else
					sy, pin = high + (1 - high) * ((ts - 0.09 - landHold) / 0.08), 0
				end
				local wide = 1 / math.sqrt(sy)
				local restY = groundY - F.BallRadius * (1 - sy) -- centre of the flattened ball standing on the lane
				ball.CFrame = CFrame.new(renderPos.X, restY * pin + renderPos.Y * (1 - pin), renderPos.Z)
				ballMesh.Scale = Vector3.new(wide, sy, wide)
				local log = squashLog[#squashLog]
				if log then
					log.y = math.min(log.y, sy)
				end
				shaped = true
""")
f.rep("""	workspace:SetAttribute("KKE_LastMaxY", math.floor(peakY * 10) / 10)""", """	do -- dev check (batch AF4): every landing of the last kick: vertical speed, s, lowest scaleY shown on the ball
		local parts = {}
		for i, l in ipairs(squashLog) do
			parts[i] = ("%.0f/%.2f/%.3f"):format(l.w, l.s, l.y)
		end
		workspace:SetAttribute("KKE_LastSquash", table.concat(parts, " "))
	end
	workspace:SetAttribute("KKE_LastMaxY", math.floor(peakY * 10) / 10)""")
f.save()
print("ok")
