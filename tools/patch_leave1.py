import io


def patch(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:70])
        s = s.replace(a, b)
    return p, s.replace("\n", nl)


SRC = "F:\\KungfuKick\\src\\"
out = [
    # ---------------------------------------------------------------- SERVER
    patch(SRC + "server\\init.server.lua", [
        ("\tshowTime: number,\n",
         "\tshowTime: number,\n"
         "\tminShow: number, -- batch LV1: shortest honest show of the kick in flight (a kick into The Wall is shown faster than the model)\n"
         "\tsettleAt: number, -- batch LV1: a report came before the earliest time: the kick is settled at this time instead (0 = none)\n"
         "\tgate: number, -- batch LV1: no new kick before this time (a kick settled early by LEAVE keeps its place in the rhythm)\n"),
        ("lockUntil = 0, showTime = 0, pending = nil,", "lockUntil = 0, showTime = 0, minShow = 0, settleAt = 0, gate = 0, pending = nil,"),
        ("\tlocal pend = s.pending\n\ts.pending = nil\n\ts.phase = \"idle\"\n",
         "\tlocal pend = s.pending\n\ts.pending = nil\n\ts.phase = \"idle\"\n\ts.settleAt = 0\n"),
        ("\tif now - s.phaseAt < Balance.Kick.Cooldown then\n\t\treturn nil\n\tend\n",
         "\tif now - s.phaseAt < Balance.Kick.Cooldown or now < s.gate then\n\t\treturn nil\n\tend\n"),
        ("\ts.showTime = res.time / res.scale\n",
         "\ts.showTime = res.time / res.scale\n"
         "\t-- batch LV1: the client shows a kick into The Wall at 60% of the launch speed or more (it never crawls up to the wall), so that show can\n"
         "\t-- be as short as half the model time. The earliest honest report is measured against this, not against the full model time.\n"
         "\ts.minShow = if res.wall then 0.5 * s.showTime else s.showTime\n"
         "\ts.settleAt = 0\n"),
        ("\tlocal now = workspace:GetServerTimeNow()\n\tif now < s.phaseAt + RUNUP + 0.85 * s.showTime - 0.2 then\n\t\ts.flags += 1\n\t\treturn\n\tend\n\tfinish(player, s)\nend)\n",
         "\tlocal now = workspace:GetServerTimeNow()\n"
         "\tlocal earliest = earliestSettle(s)\n"
         "\tif now < earliest then -- too early: not dropped any more (the player stayed \"busy\" until the next kick), settled when the time has come\n"
         "\t\tif s.settleAt == 0 then\n\t\t\ts.flags += 1\n\t\t\ts.settleAt = earliest\n\t\tend\n"
         "\t\treturn\n\tend\n\tfinish(player, s)\nend)\n"
         "\n"
         "-- batch LV1 safety nets. (1) A kick whose report came early is settled at its earliest time. (2) A kick in flight EXPIRES 3 seconds after\n"
         "-- its show time even if the client never reports: the reward computed at release is paid, the player is free again.\n"
         "task.spawn(function()\n"
         "\twhile true do\n"
         "\t\ttask.wait(0.25)\n"
         "\t\tlocal now = workspace:GetServerTimeNow()\n"
         "\t\tfor player, s in pairs(states) do\n"
         "\t\t\tif s.phase == \"flying\" and ((s.settleAt > 0 and now >= s.settleAt) or now >= s.lockUntil + 3) then\n"
         "\t\t\t\tfinish(player, s)\n"
         "\t\t\tend\n"
         "\t\tend\n"
         "\tend\n"
         "end)\n"
         "-- LEAVE while the kick is still playing (server/KickSpots): the kick is settled NOW (paid once, with the numbers computed at release) and\n"
         "-- the spot is given up; the next kick still has to wait until this one could have been reported honestly.\n"
         "KickSpots.onLeaveBusy = function(player: Player)\n"
         "\tlocal s = states[player]\n"
         "\tif s and s.phase == \"flying\" then\n"
         "\t\ts.gate = math.max(s.gate, earliestSettle(s))\n"
         "\t\tfinish(player, s)\n"
         "\tend\n"
         "end\n"),
        ("RequestKick.OnServerInvoke = function(player)\n",
         "-- earliest server time an honest client can have finished showing the kick in flight\n"
         "local function earliestSettle(s: State): number\n"
         "\treturn s.phaseAt + RUNUP + 0.85 * s.minShow - 0.2\n"
         "end\n\n"
         "RequestKick.OnServerInvoke = function(player)\n"),
    ]),
    patch(SRC + "server\\KickSpots.lua", [
        ("local function bodyOf(player: Player)",
         "-- batch LV1: set by server/init. Called when a player leaves while the kick is still playing: the kick is settled there, LEAVE always works.\n"
         "KickSpots.onLeaveBusy = nil :: ((Player) -> ())?\n\n"
         "local function bodyOf(player: Player)"),
        ("\t\tif isBusy(player) then\n\t\t\treturn false, \"Wait for the kick to finish.\"\n\t\tend\n\t\tKickSpots.release(player, true)\n",
         "\t\tif isBusy(player) then\n"
         "\t\t\tif not KickSpots.onLeaveBusy then\n\t\t\t\treturn false, \"Wait for the kick to finish.\"\n\t\t\tend\n"
         "\t\t\tKickSpots.onLeaveBusy(player)\n"
         "\t\tend\n\t\tKickSpots.release(player, true)\n"),
    ]),
    # ---------------------------------------------------------------- CLIENT
    patch(SRC + "client\\BallSim.lua", [
        ("local camKick = { shake = 0, fov = 0, stop = 0, linger = 0 }\n",
         "local camKick = { shake = 0, fov = 0, stop = 0, linger = 0 }\n"
         "-- batch LV1: ends the show of the kick in flight on its next frame (LEAVE, or the flight ran 3 s over its time). Picture only: the\n"
         "-- result is the server's.\n"
         "local aborted = false\n"
         "function BallSim.abort()\n\taborted = true\nend\n"),
        ("\tlocal fovKick, lingerT, camLag = 0, 0, 0\n",
         "\tlocal fovKick, lingerT, camLag = 0, 0, 0\n\taborted = false\n"),
        ("\twhile ball.Parent and not done do\n", "\twhile ball.Parent and not done and not aborted do\n"),
    ]),
    patch(SRC + "client\\GateSmash.lua", [
        ("-- dev (/kk gate <height>): a picture-only ball flies through the nearest gate at this height above the ground. Not a kick.\n",
         "-- batch LV1: the kick show was ended (LEAVE): every hidden board / beam is back on the next frame, the flying bricks are put away\n"
         "function GateSmash.restore()\n"
         "\tfor _, h in ipairs(hidden) do\n\t\th.back = math.min(h.back, clock - POP)\n\tend\n"
         "\tfor _, it in ipairs(pieces) do\n\t\tif it.on then\n\t\t\tit.t = LIFE\n\t\tend\n\tend\n"
         "\tGateBurst.clear()\n"
         "end\n\n"
         "-- dev (/kk gate <height>): a picture-only ball flies through the nearest gate at this height above the ground. Not a kick.\n"),
    ]),
    patch(SRC + "client\\GateBurst.lua", [
        ("-- builds the pools once. Returns false if a template is missing (GateSmash then keeps its first look).\n",
         "-- puts every flying or crooked brick away on the next frame (the kick show was ended)\n"
         "function GateBurst.clear()\n"
         "\tfor pass = 1, 2 do\n\t\tfor _, it in ipairs(if pass == 1 then big else small) do\n\t\t\tif it.on then\n\t\t\t\tit.t = it.life\n\t\t\tend\n\t\tend\n\tend\n"
         "end\n\n"
         "-- builds the pools once. Returns false if a template is missing (GateSmash then keeps its first look).\n"),
    ]),
    patch(SRC + "client\\init.client.lua", [
        # state
        ("local kickPlaying = false -- kick motion (including recovery and walking back to the spot) still playing\n",
         "local kickPlaying = false -- kick motion (including recovery and walking back to the spot) still playing\n"
         "-- batch LV1: LEAVE works during a kick too. leavable = the ball has left the foot (flight, discovery scene, result card);\n"
         "-- leaving = LEAVE was pressed in that time: the rest of the show is cut short, the result and the Cash are the server's.\n"
         "local leavable, leaving = false, false\n"
         "local kickSerial = 0\n"),
        # walk back stops when leaving
        ("\twhile char.Parent and os.clock() - t0 < 4 do\n", "\twhile char.Parent and os.clock() - t0 < 4 and not leaving do\n"),
        ("\twhile a < 1 and char.Parent do\n\t\ta = math.min(a + RunService.RenderStepped:Wait() / 0.25, 1)\n\t\troot.CFrame = from:Lerp(to, a)\n\tend\n",
         "\twhile a < 1 and char.Parent and not leaving do\n\t\ta = math.min(a + RunService.RenderStepped:Wait() / 0.25, 1)\n\t\troot.CFrame = from:Lerp(to, a)\n\tend\n"),
        ("\t\twhile t < KickAnim.duration and char.Parent do\n\t\t\tadvance(RunService.RenderStepped:Wait())\n\t\tend\n\t\tfx.stop()\n\t\tstop()\n\t\troot.Anchored = false\n\t\twalkBack(char, root, startPos)\n",
         "\t\twhile t < KickAnim.duration and char.Parent and not leaving do\n\t\t\tadvance(RunService.RenderStepped:Wait())\n\t\tend\n\t\tfx.stop()\n\t\tstop()\n\t\troot.Anchored = false\n"
         "\t\tif not leaving then -- LEAVE: the server has put the character behind the pad\n\t\t\twalkBack(char, root, startPos)\n\t\tend\n"),
        ("local function finish()\n\tbusy = false\n", "local function finish()\n\tbusy = false\n\tleavable, leaving = false, false\n"),
        # release: watchdog + leave checks
        ("\tPowerBar.setMove(if o.special then PowerFX.Moves[attrNum(\"Aura\")] else nil) -- top left: name of the Special Move in flight\n",
         "\tPowerBar.setMove(if o.special then PowerFX.Moves[attrNum(\"Aura\")] else nil) -- top left: name of the Special Move in flight\n"
         "\t-- batch LV1: from here LEAVE cuts the show short; and a flight that runs 3 s over its show time is ended (safety net)\n"
         "\tkickSerial += 1\n"
         "\tlocal serial = kickSerial\n"
         "\tlocal flying = true\n"
         "\tleavable = true\n"
         "\ttask.delay((tonumber(o.time) or 0) / math.max(tonumber(o.scale) or 1, 1) + 3, function()\n"
         "\t\tif flying and serial == kickSerial then\n\t\t\tBallSim.abort()\n\t\tend\n"
         "\tend)\n"),
        ("\tlocal result = BallSim.run(ballStart() + Vector3.new(0, 0.1, 0), res.outcome, plan, onBallEvent)\n",
         "\tlocal result = BallSim.run(ballStart() + Vector3.new(0, 0.1, 0), res.outcome, plan, onBallEvent)\n\tflying = false\n"),
        ("\tReportKick:FireServer(result.wallHit) -- includes",
         "\tif leaving then -- LEAVE during the flight: no result scenes; the server has settled the kick already\n"
         "\t\tPowerBar.setMove(nil)\n"
         "\t\twhile kickPlaying do\n\t\t\ttask.wait()\n\t\tend\n"
         "\t\tfinish()\n"
         "\t\treturn\n"
         "\tend\n"
         "\tReportKick:FireServer(result.wallHit) -- includes"),
        ("\tif res.recruit then\n\t\t-- ball blocked by the wall",
         "\tif res.recruit and not leaving then\n\t\t-- ball blocked by the wall"),
        ("\tPowerBar.setMode(\"hidden\") -- hide the HUD so the result card is not covered\n\tGameUI.result(o, world, res.tier, { recruit = res.recruit, gems = res.gems, incomeBefore = incomeBefore })\n",
         "\tif not leaving then\n"
         "\t\tPowerBar.setMode(\"hidden\") -- hide the HUD so the result card is not covered\n"
         "\t\tGameUI.result(o, world, res.tier, { recruit = res.recruit, gems = res.gems, incomeBefore = incomeBefore })\n"
         "\tend\n"),
        # request refused
        ("\tlocal res = RequestKick:InvokeServer()\n\tif not res then\n\t\tfinish()\n\t\treturn\n\tend\n",
         "\tlocal res = RequestKick:InvokeServer()\n\tif not res then\n\t\tfinish()\n"
         "\t\tPowerBar.setResult(\"Not ready yet. Try again in a moment.\") -- batch LV1: e.g. right after leaving a kick in flight\n"
         "\t\treturn\n\tend\n"),
        # LEAVE button
        ("\t\tnoEnterUntil = os.clock() + 1.5\n\t\ttask.spawn(function()\n",
         "\t\tnoEnterUntil = os.clock() + 1.5\n"
         "\t\tif busy and leavable and not leaving then -- batch LV1: a kick is still playing: end its show now\n"
         "\t\t\tleaving = true\n"
         "\t\t\tBallSim.abort()\n"
         "\t\t\tGateSmash.restore()\n"
         "\t\t\tGameUI.skip()\n"
         "\t\tend\n"
         "\t\ttask.spawn(function()\n"),
        ("\t\t\tleaveHolder.Visible = on and not busy\n", "\t\t\tleaveHolder.Visible = on and (not busy or leavable)\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
