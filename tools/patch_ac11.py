# Batch AC11: training tiers 4-13 in style v1 (ids, materials) and the style v1 effect layer in VfxKit. Prints NOT FOUND for any miss.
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


patch(r"src\shared\TrainingTiers.lua", [
    ("id", '\tTrainTiers4to13 = "76555819861154",\n',
     '\t-- batch AC11 (style v1): tiers 4-13 rebuilt by blender\\build_train_tiers.py with the kk3_post pass (old pack: 76555819861154)\n'
     '\tTrainTiers4to13 = "83181236785501",\n'),
    ("mat", "TrainingTiers.Material = {\n",
     "-- style v1: everything is SmoothPlastic, only glowing paper keeps Neon (the old table is kept as OldMaterial)\n"
     "TrainingTiers.Material = { paper = \"Neon\" }\nTrainingTiers.OldMaterial = {\n"),
    ("single", "TrainingTiers.SingleSided = { TrainWall1 = true, TrainWall2 = true, TrainWall3 = true, TrainBall1 = true, TrainBall2 = true, TrainBall3 = true }\n",
     "TrainingTiers.SingleSided = { TrainWall1 = true, TrainWall2 = true, TrainWall3 = true, TrainBall1 = true, TrainBall2 = true, TrainBall3 = true }\n"
     "for n = 4, 13 do -- batch AC11: tiers 4-13 carry the same kind of outline\n"
     "\tTrainingTiers.SingleSided[\"TrainWall\" .. n] = true\n"
     "\tTrainingTiers.SingleSided[\"TrainBall\" .. n] = n ~= 8 -- the lantern ball is a plain glowing paper mesh (no outline)\n"
     "end\n"),
])

VFX = r'''
---------------------------------------------------------------- STYLE v1 effect layer (batch AC11)
-- Dust, smoke and sparkles are chunky 3D meshes made with blender\kk3_kit.py (pack VfxKit.Style3Asset: Puff3, Star3, WindArc3; white, tinted
-- through Color, ink outline as an inverted hull -> single-sided, SmoothPlastic). They pop out, hold and SHRINK away instead of fading, so
-- nothing flat or see-through is left in the scene. VfxKit.Style3 = false gives the old flipbook smoke back.
VfxKit.Style3 = true
VfxKit.Style3Asset = "115575133061263"
local UIMotion = require(script.Parent.UIMotion)
local CREAM, STAR_GOLD = Color3.fromHex("FFF8EA"), Color3.fromHex("FFC83D")

local function style3(): boolean
	return VfxKit.Style3 and Meshes:FindFirstChild("Puff3") ~= nil
end

-- round dust puffs bursting along dir: pop to full size in the first fifth of their life, drift, then shrink to nothing
function VfxKit.blobs(pos: Vector3, dir: Vector3, count: number, speed: number, size: number, life: number, color: Color3, spread: number?)
	local d = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis
	local a, b = VfxKit.perp(d)
	local n = math.clamp(math.round(count * 0.45), 3, if UIMotion.reduced then 4 else 9)
	local sp = math.tan(math.rad(spread or 32))
	for _ = 1, n do
		local p = VfxKit.mesh("Puff3", color:Lerp(CREAM, 0.35), Enum.Material.SmoothPlastic, 0)
		local way = (d + (a * (math.random() * 2 - 1) + b * (math.random() * 2 - 1)) * sp).Unit
		local reach = speed * life * 0.26 * (0.4 + 0.6 * math.random())
		local sz = size * (0.75 + 0.6 * math.random())
		local lf = life * (0.7 + 0.35 * math.random())
		local rot = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		local t = -math.random() * 0.05
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / lf, 0, 1)
			local g = if u < 0.2 then 0.3 + 3.5 * u else 1 - ((u - 0.2) / 0.8) ^ 2
			local s = math.max(sz * g, 0.02)
			p.Size = Vector3.new(s, s * 0.74, s)
			p.CFrame = CFrame.new(pos + way * (reach * (1 - (1 - u) ^ 3)) + Vector3.new(0, 0.6 * u, 0)) * rot
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- ring of puffs spreading sideways around normal
function VfxKit.blobRing(pos: Vector3, normal: Vector3, radius: number, speed: number, size: number, life: number, color: Color3)
	local a, b = VfxKit.perp(normal)
	local n = if UIMotion.reduced then 5 else 9
	for i = 1, n do
		local ang = (i + math.random() * 0.4) / n * math.pi * 2
		local way = a * math.cos(ang) + b * math.sin(ang)
		local p = VfxKit.mesh("Puff3", color:Lerp(CREAM, 0.35), Enum.Material.SmoothPlastic, 0)
		local reach = radius + speed * life * 0.22
		local sz = size * (0.8 + 0.4 * math.random())
		local rot = CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / life, 0, 1)
			local g = if u < 0.2 then 0.3 + 3.5 * u else 1 - ((u - 0.2) / 0.8) ^ 2
			local s = math.max(sz * g, 0.02)
			p.Size = Vector3.new(s, s * 0.74, s)
			p.CFrame = CFrame.new(pos + way * (radius + (reach - radius) * (1 - (1 - u) ^ 3))) * rot
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- chunky five-point stars thrown up and outwards, spinning, falling a little, shrinking away
function VfxKit.stars(pos: Vector3, count: number, speed: number, size: number, life: number, color: Color3?)
	if not style3() then
		return
	end
	local n = if UIMotion.reduced then math.min(count, 3) else count
	for i = 1, n do
		local p = VfxKit.mesh("Star3", color or STAR_GOLD, Enum.Material.SmoothPlastic, 0)
		local ang = (i + math.random() * 0.5) / n * math.pi * 2
		local vel = Vector3.new(math.cos(ang) * 0.75, 0.9 + math.random() * 0.6, math.sin(ang) * 0.75) * speed * (0.7 + 0.3 * math.random())
		local spin = (math.random() - 0.5) * 10
		local sz = size * (0.8 + 0.4 * math.random())
		local lf = life * (0.8 + 0.3 * math.random())
		local t = 0
		VfxKit.run(function(dt)
			t += dt
			local u = math.clamp(t / lf, 0, 1)
			local g = if u < 0.15 then u / 0.15 * 1.2 elseif u < 0.65 then 1 else 1 - ((u - 0.65) / 0.35) ^ 2
			local s = math.max(sz * g, 0.02)
			p.Size = Vector3.new(s, s * 0.45, s)
			local at = pos + vel * t * (1 - 0.35 * u) + Vector3.new(0, -14 * t * t, 0)
			local cam = workspace.CurrentCamera
			p.CFrame = CFrame.lookAt(at, at + (if cam then cam.CFrame.LookVector else Vector3.zAxis)) * CFrame.Angles(math.pi / 2, 0, 0) * CFrame.Angles(0, spin * t, 0)
			if u >= 1 then
				VfxKit.free(p)
				return true
			end
			return false
		end)
	end
end

-- small celebration around the local character: "upgrade" (gold stars + dust ring), "sell" (green stars), "belt" (two waves, gold and red)
function VfxKit.celebrate(kind: string)
	if not style3() then
		return
	end
	local char = game:GetService("Players").LocalPlayer.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	local feet = root.Position - Vector3.new(0, 2.6, 0)
	if kind == "sell" then
		VfxKit.stars(root.Position, 6, 13, 0.9, 0.8, Color3.fromHex("7CF29A"))
	elseif kind == "belt" then
		VfxKit.blobRing(feet, Vector3.yAxis, 1.5, 16, 1.6, 0.8, CREAM)
		VfxKit.stars(root.Position, 10, 20, 1.2, 1.1, STAR_GOLD)
		task.delay(0.25, function()
			VfxKit.stars(root.Position + Vector3.new(0, 1, 0), 8, 15, 1.0, 1.0, Color3.fromHex("FF5A4E"))
		end)
	else
		VfxKit.blobRing(feet, Vector3.yAxis, 1.0, 10, 1.1, 0.6, CREAM)
		VfxKit.stars(root.Position, 7, 15, 0.9, 0.85, STAR_GOLD)
	end
end

return VfxKit
'''

patch(r"src\client\VfxKit.lua", [
    ("tail", "\nreturn VfxKit\n", VFX),
    ("mesh", "function VfxKit.mesh(name: string, color: Color3, material: Enum.Material?, transparency: number?): BasePart\n",
     "function VfxKit.mesh(name: string, color: Color3, material: Enum.Material?, transparency: number?): BasePart\n"
     "\tif name == \"WindStreak\" and VfxKit.Style3 and Meshes:FindFirstChild(\"WindArc3\") then\n"
     "\t\tname = \"WindArc3\" -- style v1: curved chunky wind streak instead of the thin cone (same size convention)\n"
     "\t\tmaterial = Enum.Material.SmoothPlastic\n"
     "\tend\n"),
    ("dust", "\tlocal d = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis\n\tlocal a, b = VfxKit.perp(d)\n\tVfxKit.puffs(pos, d, count, speed, size, life, color, spread) -- soft layer",
     "\tlocal d = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis\n\tlocal a, b = VfxKit.perp(d)\n"
     "\tif VfxKit.Style3 and Meshes:FindFirstChild(\"Puff3\") then -- style v1: round 3D puffs only\n\t\tVfxKit.blobs(pos, d, count, speed, size, life, color, spread)\n\t\treturn\n\tend\n"
     "\tVfxKit.puffs(pos, d, count, speed, size, life, color, spread) -- soft layer"),
    ("puffs", "\tif Assets.SmokeFlipbook == \"\" then\n\t\treturn\n\tend\n\tlocal holder = holderPart(Vector3.one * math.max(size * 1.2, 0.5), CFrame.lookAt(pos, pos + dir))",
     "\tif VfxKit.Style3 and Meshes:FindFirstChild(\"Puff3\") then -- style v1: round 3D puffs instead of flipbook particles\n\t\tVfxKit.blobs(pos, dir, count, speed, size, life, color, spread)\n\t\treturn\n\tend\n"
     "\tif Assets.SmokeFlipbook == \"\" then\n\t\treturn\n\tend\n\tlocal holder = holderPart(Vector3.one * math.max(size * 1.2, 0.5), CFrame.lookAt(pos, pos + dir))"),
    ("ring", "\t-- thin disc perpendicular to normal: particles spawn on the disc's rim and fly outward\n",
     "\tif VfxKit.Style3 and Meshes:FindFirstChild(\"Puff3\") then\n\t\tVfxKit.blobRing(pos, normal, radius, speed, size, life, color)\n\t\treturn\n\tend\n"
     "\t-- thin disc perpendicular to normal: particles spawn on the disc's rim and fly outward\n"),
])
patch(r"src\client\KickVFX.lua", [
    ("stars", "\t\t\tVfxKit.puffRing(ballPos + dir * 0.4, dir, 0.6, 12, 1.0, 0.85, smoke) -- smoke ring spreading sideways (Blender SmokeRing mesh)\n",
     "\t\t\tVfxKit.puffRing(ballPos + dir * 0.4, dir, 0.6, 12, 1.0, 0.85, smoke) -- smoke ring spreading sideways (Blender SmokeRing mesh)\n"
     "\t\t\tVfxKit.stars(ballPos, 6, 16, 0.8, 0.8) -- style v1: golden stars pop out of a Perfect kick\n"),
])
patch(r"src\client\TeamUI.lua", [
    ("sell", "\t\t\tSFX.play(\"coins\") -- player sold\n", "\t\t\tSFX.play(\"coins\") -- player sold\n\t\t\trequire(script.Parent.VfxKit).celebrate(\"sell\") -- style v1 stars (batch AC11)\n"),
    ("up", "\t\t\tworkspace:SetAttribute(\"KKE_CoachCheer\", os.clock()) -- the Coach nods / bobs (read by CoachNPC)\n",
     "\t\t\tworkspace:SetAttribute(\"KKE_CoachCheer\", os.clock()) -- the Coach nods / bobs (read by CoachNPC)\n\t\t\trequire(script.Parent.VfxKit).celebrate(\"upgrade\") -- style v1 stars and dust ring (batch AC11)\n"),
])
patch(r"src\client\Stations.lua", [
    ("up1", "\t\tif ok and okFlag and what == \"upgrade\" then\n\t\t\tSFX.play(\"buy\")\n", "\t\tif ok and okFlag and what == \"upgrade\" then\n\t\t\tSFX.play(\"buy\")\n\t\t\trequire(script.Parent.VfxKit).celebrate(\"upgrade\")\n"),
    ("up2", "\t\t\t\t\t\tpadPending = false\n\t\t\t\t\t\tSFX.play(\"buy\")\n", "\t\t\t\t\t\tpadPending = false\n\t\t\t\t\t\tSFX.play(\"buy\")\n\t\t\t\t\t\trequire(script.Parent.VfxKit).celebrate(\"upgrade\")\n"),
])
patch(r"src\client\GameUI.lua", [
    ("belt", "\t\t\t\tSFX.play(\"rebirth\")\n", "\t\t\t\tSFX.play(\"rebirth\")\n\t\t\t\trequire(script.Parent.VfxKit).celebrate(\"belt\") -- style v1 Belt Up burst (batch AC11)\n"),
])
patch(r"src\client\KickVFX.lua", [
    ("w1", "\t\tp.Size = Vector3.new(0.12, length, 0.12)\n", "\t\tp.Size = Vector3.new(0.12 * W3, length, 0.12 * W3)\n"),
    ("w2", "\t\t\t\t\tp.Size = Vector3.new(0.09, len, 0.09)\n", "\t\t\t\t\tp.Size = Vector3.new(0.09 * W3, len, 0.09 * W3)\n"),
    ("w0", "local function speedLines(", "local W3 = if VfxKit.Style3 then 3 else 1 -- style v1: the wind streaks are chunky curved meshes, three times as thick\nlocal function speedLines("),
])
patch(r"tools\BuildPlace.lua", [
    ("vfx", "\tfolder:SetAttribute(\"AssetId2\", \"113536826472600\")\n",
     "\tfolder:SetAttribute(\"AssetId2\", \"113536826472600\")\n"
     "\t-- STYLE v1 effect meshes (batch AC11, blender\\build_vfx3.py): Puff3, Star3, WindArc3: white, single-sided (ink hull), true size\n"
     "\tlocal m3 = load(115575133061263)\n"
     "\tfor _, d in ipairs(m3:GetDescendants()) do\n"
     "\t\tif d:IsA(\"MeshPart\") then\n"
     "\t\t\tlocal name = d.Name:match(\"^KK2_(%w+)__all$\")\n"
     "\t\t\tif name then\n"
     "\t\t\t\tlocal c = d:Clone()\n"
     "\t\t\t\tc.Name = name\n"
     "\t\t\t\tc.Anchored = true\n"
     "\t\t\t\tc.CanCollide, c.CanQuery, c.CanTouch, c.CastShadow = false, false, false, false\n"
     "\t\t\t\tc.Color = Color3.new(1, 1, 1)\n"
     "\t\t\t\tc.Material = Enum.Material.SmoothPlastic\n"
     "\t\t\t\tpcall(function()\n\t\t\t\t\t(c :: any).DoubleSided = false\n\t\t\t\tend)\n"
     "\t\t\t\tc:SetAttribute(\"OffX\", 0)\n\t\t\t\tc:SetAttribute(\"OffY\", 0)\n"
     "\t\t\t\tc.CFrame = CFrame.new()\n"
     "\t\t\t\tc.Parent = folder\n"
     "\t\t\tend\n\t\tend\n\tend\n\tm3:Destroy()\n"),
])
print("patched")
