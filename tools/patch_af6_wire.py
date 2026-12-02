# batch AF6: the launch angle style is kept by the server per player (states[player].flightStyle, not saved), sent with the kick
# result and drawn by the client; owner command /kk flight cur|mid|high
import io

ROOT = "F:\\KungfuKick\\src\\"


def patch(rel, pairs):
    p = ROOT + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:70])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


patch("server\\init.server.lua", [
    ("""		local T, flown = FlightModel.show(res.d, res.reach, res.wall, q, s.seed)
""", """		-- batch AF6: the launch angle style of this player (server side only, never taken from the client; unknown = the default)
		local style = FlightModel.style(s.flightStyle)
		local T, flown = FlightModel.show(res.d, res.reach, res.wall, q, s.seed, nil, style)
"""),
    ("""		res.flight = { T = T, q = q, seed = s.seed, delay = delay }
""", """		res.flight = { T = T, q = q, seed = s.seed, delay = delay, style = style }
		if game:GetService("RunService"):IsStudio() then -- [DEV] compared with the client's own plan (workspace.KKE_LastModel)
			print(("[KKE] flight %s: T %.3f delay %.3f v0 %.1f angle %.2f apex %.1f"):format(style, T, delay, flown.v0, flown.angle, flown.apex))
		end
"""),
])

patch("server\\DevCommands.lua", [
    ("""		elseif cmd == "selftest" then
""", """		elseif cmd == "flight" then -- batch AF6: launch angle style of the typer's own following kicks (kept on the server, not saved)
			local FlightModel = require(KKE.FlightModel)
			if a == nil or a == "" then
				msg = "Flight style: " .. FlightModel.style(s.flightStyle)
			elseif FlightModel.Styles[a] then
				s.flightStyle = a
				msg = "Flight style: " .. a
			else
				msg = ("Flight style stays %s. Valid styles: %s"):format(FlightModel.style(s.flightStyle), table.concat(FlightModel.StyleNames, ", "))
			end
			print("[KKE] " .. msg)
		elseif cmd == "selftest" then
"""),
    ("""			all = all and flightOk
""", """			all = all and flightOk
			-- batch AF6: 1,000 random kicks of every style (yields while it runs)
			local fuzzPass, fuzzN, fuzzBad = require(KKE.FlightModel).fuzz(1000, 20261202, task.wait)
			table.insert(parts, ("flight fuzz %d/%d"):format(fuzzPass, fuzzN) .. (if fuzzPass == fuzzN then " PASS" else " FAIL (" .. fuzzBad .. ")"))
			all = all and fuzzPass == fuzzN
			if flightOk then
				for line in string.gmatch(flightText, "[^\\n]+") do
					if string.find(line, "^styles") or string.find(line, "^cur =") then
						table.insert(parts, line)
					end
				end
			end
"""),
    ("""· selftest · vfx""", """· selftest · flight cur|mid|high · vfx"""),
])

patch("client\\BallSim.lua", [
    ("""		fmT, plan2 = FlightModel.show(total, outcome.reach, leg.result == "wall", q, tonumber(outcome.flight.seed), { side = spinSide, roomSide = room, roomBack = roomBack })
""", """		local style = FlightModel.style(outcome.flight.style) -- batch AF6: the style the server used for this kick (unknown = the default)
		fmT, plan2 = FlightModel.show(total, outcome.reach, leg.result == "wall", q, tonumber(outcome.flight.seed), { side = spinSide, roomSide = room, roomBack = roomBack }, style)
"""),
    ("""		workspace:SetAttribute("KKE_LastModel", ("v0 %.1f angle %.1f first %.1f in %.2f apex %.1f total %.2f show %.2f hops %d swerve %.1f level %d"):format(
			plan2.v0, plan2.angle, plan2.r1, plan2.hops[1].T, plan2.apex, plan2.total, fmT, #plan2.hops, plan2.swerve * plan2.side, level))""",
     """		workspace:SetAttribute("KKE_LastModel", ("v0 %.1f angle %.2f first %.1f in %.2f apex %.1f total %.2f show %.3f hops %d swerve %.1f level %d style %s"):format(
			plan2.v0, plan2.angle, plan2.r1, plan2.hops[1].T, plan2.apex, plan2.total, fmT, #plan2.hops, plan2.swerve * plan2.side, level, style))"""),
])
print("ok")
