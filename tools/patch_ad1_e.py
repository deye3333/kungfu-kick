# Batch AD1, part E: reward effect by rarity (PitchCut, PlotView), lighter upgrade / sell bursts, /kk ad1test. Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def patch(rel, pairs):
    p = os.path.join(ROOT, rel)
    with io.open(p, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new, 1)
    with io.open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


patch(r"src\client\PlotView.lua", [
    ("type", "rainbow: boolean, popT: number? }", "rainbow: boolean, popT: number?, popK: number?, sizes: { Vector3 }? }"),
    ("pop", "function PlotView.pop(pad: BasePart)\n\tlocal f = figures[pad]\n\tif f then\n\t\tf.popT = os.clock()\n\tend\nend\n",
     "-- strength (batch AD1): 1 = Common ... bigger for rarer players; the figure also stretches and squashes while it jumps\n"
     "function PlotView.pop(pad: BasePart, strength: number?)\n\tlocal f = figures[pad]\n\tif f then\n\t\tf.popT = os.clock()\n\t\tf.popK = strength or 1\n"
     "\t\tif not f.sizes then\n\t\t\tlocal sizes = {}\n\t\t\tfor i, p in ipairs(f.parts) do\n\t\t\t\tsizes[i] = p.Size\n\t\t\tend\n\t\t\tf.sizes = sizes\n\t\tend\n"
     "\tend\nend\n"),
    ("loop", "\t\t\t\t\tlocal k = (now - popT) / 0.42\n\t\t\t\t\tif k >= 1 then\n\t\t\t\t\t\tf.popT = nil\n\t\t\t\t\telse\n\t\t\t\t\t\tlocal up = Vector3.new(0, math.sin(k * math.pi) * 2.4, 0)\n",
     "\t\t\t\t\tlocal k = (now - popT) / 0.5\n\t\t\t\t\tlocal sizes = f.sizes\n"
     "\t\t\t\t\tif k >= 1 then\n\t\t\t\t\t\tf.popT = nil\n"
     "\t\t\t\t\t\tif sizes then\n\t\t\t\t\t\t\tfor i, p in ipairs(f.parts) do\n\t\t\t\t\t\t\t\tp.Size = sizes[i]\n\t\t\t\t\t\t\tend\n\t\t\t\t\t\tend\n"
     "\t\t\t\t\telse\n"
     "\t\t\t\t\t\tlocal up = Vector3.new(0, math.sin(k * math.pi) * 2.4 * (f.popK or 1), 0)\n"
     "\t\t\t\t\t\tif sizes then -- stretch on the way up, squash on landing\n"
     "\t\t\t\t\t\t\tlocal s = 1 + 0.22 * math.sin(k * math.pi * 2) * (1 - k)\n"
     "\t\t\t\t\t\t\tfor i, p in ipairs(f.parts) do\n\t\t\t\t\t\t\t\tp.Size = sizes[i] * Vector3.new(2 - s, s, 2 - s)\n\t\t\t\t\t\t\tend\n"
     "\t\t\t\t\t\tend\n"),
])
patch(r"src\client\PitchCut.lua", [
    ("sig", "function PitchCut.play(slot: number)\n", "function PitchCut.play(slot: number, rarity: number?)\n"),
    ("fx", "\tPlotView.pop(pad)\n\tVfxKit.puffRing(at + Vector3.new(0, 0.4, 0), Vector3.yAxis, 1.2, if UIMotion.reduced then 5 else 9, 1.5, 0.7, DUST)\n"
           "\tif not UIMotion.reduced then\n\t\tVfxKit.puffs(at + Vector3.new(0, 0.6, 0), Vector3.yAxis, 6, 9, 1.3, 0.8, DUST, 0.8)\n\tend\n",
     "\t-- batch AD1: the reward effect grows with the rarity: a 3D light pillar in the rarity colour, a ring spreading over the grass, chunky stars,\n"
     "\t-- and the footballer pops up with a stretch and squash\n"
     "\tlocal r = math.clamp(math.floor(rarity or 1), 1, #TeamConfig.Rarities)\n"
     "\tlocal color = TeamConfig.Rarities[r].color\n"
     "\tlocal k = 1 + 0.2 * (r - 1)\n"
     "\tPlotView.pop(pad, k)\n"
     "\tVfxKit.puffRing(at + Vector3.new(0, 0.4, 0), Vector3.yAxis, 1.2, if UIMotion.reduced then 5 else 9, 1.2 * k, 0.7, DUST)\n"
     "\tVfxKit.ring(at + Vector3.new(0, 0.35, 0), Vector3.yAxis, 1, 4.5 * k, 0.6, color, 0.22, 16)\n"
     "\tVfxKit.stars(at + Vector3.new(0, 2.5, 0), 4 + r * 2, 13 + 2 * r, 0.8 * k, 1.0, color:Lerp(Color3.fromHex(\"FFC83D\"), 0.4))\n"
     "\tif VfxKit.Meshes:FindFirstChild(\"Pillar3\") and not UIMotion.reduced then\n"
     "\t\tlocal pillar = VfxKit.mesh(\"Pillar3\", color, Enum.Material.Neon, 0.35)\n"
     "\t\tlocal tall, wide, t = 22 * k, 2.4 * k, 0\n"
     "\t\tVfxKit.run(function(dt)\n"
     "\t\t\tt += dt\n\t\t\tlocal u = math.clamp(t / 0.9, 0, 1)\n"
     "\t\t\tlocal w = wide * (if u < 0.15 then u / 0.15 else 1 - ((u - 0.15) / 0.85) ^ 2)\n"
     "\t\t\tpillar.Size = Vector3.new(math.max(w, 0.02), tall, math.max(w, 0.02))\n"
     "\t\t\tpillar.CFrame = CFrame.new(at + Vector3.new(0, tall / 2, 0))\n"
     "\t\t\tpillar.Transparency = 0.35 + 0.5 * u\n"
     "\t\t\tif u >= 1 then\n\t\t\t\tVfxKit.free(pillar)\n\t\t\t\treturn true\n\t\t\tend\n\t\t\treturn false\n\t\tend)\n"
     "\tend\n"),
    ("req", "local UIMotion = require(script.Parent.UIMotion)\n", "local UIMotion = require(script.Parent.UIMotion)\nlocal TeamConfig = require(game:GetService(\"ReplicatedStorage\"):WaitForChild(\"KKE\"):WaitForChild(\"TeamConfig\"))\n"),
])
patch(r"src\client\KKEClient.client.lua", [
    ("cut", "\t\t\tPitchCut.play(rec.slot) -- camera cut to the own pitch: the new footballer pops up on its pad (batch AC9)\n", "\t\t\tPitchCut.play(rec.slot, rec.rarity) -- camera cut to the own pitch: the new footballer pops up on its pad (batch AC9; AD1: effect by rarity)\n"),
])
patch(r"src\client\VfxKit.lua", [
    ("sell", "\t\tVfxKit.stars(root.Position, 6, 13, 0.9, 0.8, Color3.fromHex(\"7CF29A\"))\n", "\t\tVfxKit.stars(root.Position, 3, 11, 0.7, 0.7, Color3.fromHex(\"7CF29A\")) -- batch AD1: lighter (the big effects belong to kicks and new players)\n"),
    ("up", "\t\tVfxKit.blobRing(feet, Vector3.yAxis, 1.0, 10, 1.1, 0.6, CREAM)\n\t\tVfxKit.stars(root.Position, 7, 15, 0.9, 0.85, STAR_GOLD)\n", "\t\tVfxKit.stars(root.Position, 4, 12, 0.7, 0.7, STAR_GOLD) -- batch AD1: lighter\n"),
])
TEST = r'''		elseif cmd == "ad1test" then -- [Studio only] server checks of the batch AD1 requests: kick spots, hold-to-buy distance, BAG equip / unequip / swap, Belt Up switch
			if not RunService:IsStudio() then
				msg = "this command only works in Studio"
			else
				local KickSpots = require(script.Parent.KickSpots)
				local Training = require(script.Parent.Training)
				local Balance = require(KKE.Balance)
				local TrainingTiers = require(KKE.TrainingTiers)
				local Plots = require(script.Parent.Plots)
				local results = {}
				local pass = 0
				local function case(name: string, ok: boolean)
					table.insert(results, name .. (if ok then " PASS" else " FAIL"))
					if ok then
						pass += 1
					end
				end
				local char = player.Character
				local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart
				local hum = char and char:FindFirstChildOfClass("Humanoid") :: Humanoid
				local home = root.CFrame
				KickSpots.release(player, false)
				task.wait(0.3)
				root.CFrame = CFrame.new(-30, home.Position.Y, -30)
				case("spot: text index refused", not KickSpots.act(player, "enter", "2"))
				task.wait(0.3)
				case("spot: index 9 refused", not KickSpots.act(player, "enter", 9))
				task.wait(0.3)
				case("spot: too far refused", not KickSpots.act(player, "enter", 3))
				task.wait(0.3)
				local at = Balance.kickSpot(3) :: Vector3
				root.CFrame = CFrame.new(at.X, home.Position.Y, at.Z)
				task.wait(0.3)
				case("spot: enter in the ring", KickSpots.act(player, "enter", 3) == true and KickSpots.of(player) == 3 and hum.WalkSpeed == 0 and workspace:GetAttribute("KickSpot3") == player.UserId)
				task.wait(0.3)
				case("spot: second enter refused", not KickSpots.act(player, "enter", 4))
				task.wait(0.3)
				case("spot: leave frees it", KickSpots.act(player, "leave") == true and KickSpots.of(player) == nil and hum.WalkSpeed > 0 and workspace:GetAttribute("KickSpot3") == nil and (root.Position - at).Magnitude > Balance.KickZone.SpotRadius)
				-- hold-to-buy: far from the disc refused, next to it accepted (Cash added for the test)
				local plot = Plots.of(player)
				local pad = plot and TrainingTiers.padPosition(plot.index)
				if pad then
					local tier0 = p.gymTier or 1
					Profile.addCash(player, 1e9)
					task.wait(0.3)
					root.CFrame = CFrame.new(pad.X + 12, home.Position.Y, pad.Z)
					task.wait(0.3)
					case("pad: 12 studs away refused", not Training.act(player, "upgrade"))
					root.CFrame = CFrame.new(pad.X + 3, home.Position.Y, pad.Z)
					task.wait(0.3)
					case("pad: 3 studs away buys", Training.act(player, "upgrade") == true and p.gymTier == tier0 + 1)
				end
				-- BAG: equip, unequip, swap
				local team = p.team
				local got1 = Team.grant(player, 1, 0, 0, 1)
				local id1 = team.nextId - 1
				task.wait(0.35)
				local slotA: number? = nil
				for s, cid in pairs(team.slots) do
					if cid == id1 then
						slotA = s
					end
				end
				if got1 and slotA then
					case("bag: unequip", Team.handle(player, "remove", slotA) == true and team.slots[slotA] == nil)
					task.wait(0.35)
					case("bag: equip", Team.handle(player, "place", id1, slotA) == true and team.slots[slotA] == id1)
					task.wait(0.35)
					Team.grant(player, 1, 0, 0, 1)
					local id2 = team.nextId - 1
					for s, cid in pairs(team.slots) do
						if cid == id2 then
							team.slots[s] = nil -- make sure the second one is spare
						end
					end
					case("bag: swap", Team.handle(player, "swap", id2, slotA) == true and team.slots[slotA] == id2)
					task.wait(0.35)
					case("bag: swap of an equipped player refused", not Team.handle(player, "swap", id2, slotA))
					task.wait(0.35)
					case("bag: swap with text refused", not Team.handle(player, "swap", "x", slotA))
				else
					case("bag: test player on the pitch", false)
				end
				task.wait(0.35)
				local ok, why = Rebirth.tryAscend(player)
				case("belt up: refused while switched off", ok == false and typeof(why) == "string" and why:find("switched off") ~= nil)
				root.CFrame = home
				Profile.push(player)
				Team.refresh(player)
				msg = ("AD1 TEST %d/%d: %s"):format(pass, #results, table.concat(results, " · "))
				print("[KKE] " .. msg)
			end
'''
patch(r"src\server\DevCommands.lua", [
    ("test", "\t\telseif cmd == \"tut\" then -- tutorial: reset", TEST + "\t\telseif cmd == \"tut\" then -- tutorial: reset"),
])
print("patched E")
