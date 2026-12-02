# One-off patch for batch AC2 (club zone scenery). Exact-string replacements; prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


patch(r"src\shared\TrainingTiers.lua", [("pack", "TrainTiers4to13 = \"90831049339175\"", "TrainTiers4to13 = \"76555819861154\"")])

patch(r"src\client\Stands.lua", [
    ("head", "-- LANE-SIDE SCENERY that follows the ball (client): lane floor, tiered stands, rows of spectators, banners, lamps, trees, mountain backdrop.",
     "-- LANE-SIDE SCENERY that follows the ball (client): lane floor, tiered stands, rows of spectators, mountain backdrop; the flags, lamps, big props\n"
     "-- and gates of each club zone are placed per segment by client/ZoneScenery (batch AC2), which replaced the old shared banners, lamps and trees."),
    ("req", "local UIMotion = require(script.Parent.UIMotion)\n", "local UIMotion = require(script.Parent.UIMotion)\nlocal ZoneScenery = require(script.Parent.ZoneScenery)\n"),
    ("type", "type Slot = { index: number, shown: boolean, z: number, tile: BasePart, stands: { BasePart }, rows: { Row }, deco: { { part: BasePart, name: string, x: number, dz: number, rot: number } } }",
     "type Slot = { id: number, index: number, shown: boolean, z: number, tile: BasePart, stands: { BasePart }, rows: { Row } }"),
    ("new", "local slot: Slot = { index = -9999, shown = false, z = 0, tile = MapKit.place(\"GrassLane\", HIDE, parent), stands = {}, rows = {}, deco = {} }",
     "local slot: Slot = { id = i, index = -9999, shown = false, z = 0, tile = MapKit.place(\"GrassLane\", HIDE, parent), stands = {}, rows = {} }"),
    ("deco", "\t\t-- decoration outside the lane edge: even segments get a banner + lantern, odd segments a low lamp post; trees behind the stands\n"
             "\t\tif i % 2 == 0 then\n"
             "\t\t\ttable.insert(slot.deco, { part = MapKit.place(\"Banner\", HIDE, parent), name = \"Banner\", x = side * 62.5, dz = 20, rot = 0 })\n"
             "\t\t\ttable.insert(slot.deco, { part = MapKit.place(\"Lantern\", HIDE, parent), name = \"Lantern\", x = side * 62.5, dz = -20, rot = if side == 1 then 0 else 180 })\n"
             "\t\telse\n"
             "\t\t\ttable.insert(slot.deco, { part = MapKit.place(\"LampPost\", HIDE, parent), name = \"LampPost\", x = side * 62.5, dz = 20, rot = 0 })\n"
             "\t\tend\n"
             "\t\ttable.insert(slot.deco, { part = MapKit.place(\"Tree\", HIDE, parent), name = \"Tree\", x = side * (86 + (i % 3) * 4), dz = 6, rot = i * 40 })\n", ""),
    ("hide", "\t\tfor _, dc in ipairs(slot.deco) do\n\t\t\tdc.part.CFrame = HIDE\n\t\tend\n\t\treturn\n",
     "\t\tZoneScenery.segment(slot.id, z, real, false, Lane.world)\n\t\treturn\n"),
    ("tile", "\tif tileOn then\n\t\tMapKit.move(slot.tile, \"GrassLane\", MapKit.at(0, z))\n",
     "\tif tileOn then\n\t\tMapKit.move(slot.tile, \"GrassLane\", MapKit.at(0, z))\n\t\tslot.tile.Color = ZoneScenery.groundTint(real, Lane.world) -- light ground tone of the club zone\n"),
    ("show", "\tfor _, dc in ipairs(slot.deco) do\n\t\tMapKit.move(dc.part, dc.name, MapKit.at(dc.x, z + dc.dz, dc.rot))\n\tend\n",
     "\tZoneScenery.segment(slot.id, z, real, true, Lane.world) -- flags, lamps and the big props of the club zone this segment lies in\n"),
    ("init", "\tfolder = f\n\tfor i = 1, SLOTS do", "\tfolder = f\n\tZoneScenery.init(f)\n\tfor i = 1, SLOTS do"),
    ("upd", "\t\tlayout()\n\t\tlocal phase = Lane.originZ % SEG\n", "\t\tlayout()\n\t\tZoneScenery.update(focusZ, Lane.originZ, Lane.world) -- zone gates + \"entered a new zone\"\n\t\tlocal phase = Lane.originZ % SEG\n"),
])

patch(r"src\client\KKEClient.client.lua", [
    ("enter", "PlotView.init()\nStands.init()\n",
     "PlotView.init()\nStands.init()\n-- the ball flew through a zone gate: show the club name of the zone (batch AC2)\n"
     "require(script.ZoneScenery).onEnter = function(zone: number)\n"
     "\tlocal club = Econ.Clubs[zone]\n"
     "\tif club and kickPlaying then\n"
     "\t\tGameUI.banner(string.upper(club.name), Color3.fromHex(club.colors[2]):Lerp(Color3.new(1, 1, 1), 0.35), 1.8)\n"
     "\tend\nend\n"),
])

BUILD = '''-- 7. CLUB ZONES (batch AC2): ReplicatedStorage.KK_Zones holds the zone gate, flag, lamp and the big props of the 10 club zones,
--    all split from ONE asset by mesh name "KK2_<piece>__<group>" (id and materials: src\\shared\\ZoneData.lua; FBX from blender\\build_zones.py).
--    Pivot of every piece = centre of the base; nothing collides; glowing and soft groups cast no shadow.
local function buildZones()
	local ZoneData = require(KKE:WaitForChild("ZoneData"))
	local RS = game:GetService("ReplicatedStorage")
	local folder = Instance.new("Folder")
	folder.Name = "KK_Zones"
	local m = load(tonumber(ZoneData.AssetId) :: number)
	local pieces: { [string]: { MeshPart } } = {}
	for _, p in ipairs(m:GetDescendants()) do
		if p:IsA("MeshPart") then
			local piece, group = p.Name:match("^KK2_(%w+)__(%w+)$")
			if piece then
				p.Anchored = true
				p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
				p.Color = Color3.new(1, 1, 1)
				p.TextureID = ""
				p.CastShadow = not ZoneData.NoShadow[group]
				p.Material = (Enum.Material :: any)[ZoneData.Material[group] or "SmoothPlastic"]
				pcall(function()
					p.CollisionFidelity = Enum.CollisionFidelity.Box
				end)
				pcall(function()
					p.RenderFidelity = Enum.RenderFidelity.Automatic
				end)
				pcall(function()
					(p :: any).DoubleSided = true
				end)
				p:SetAttribute("Group", group)
				pieces[piece] = pieces[piece] or {}
				table.insert(pieces[piece], p)
			end
		end
	end
	for piece, parts in pairs(pieces) do
		local model = Instance.new("Model")
		model.Name = "KK2_" .. piece
		for _, p in ipairs(parts) do
			p:Clone().Parent = model
		end
		local cf, size = model:GetBoundingBox()
		model.WorldPivot = CFrame.new(cf.Position.X, cf.Position.Y - size.Y / 2, cf.Position.Z)
		model:PivotTo(CFrame.new())
		model.Parent = folder
	end
	m:Destroy()
	local old = RS:FindFirstChild("KK_Zones")
	local line = ("KK_Zones: %d templates, had %d"):format(#folder:GetChildren(), if old then #old:GetChildren() else 0)
	if DRY then
		folder:Destroy()
	else
		if old then
			old:Destroy()
		end
		folder.Parent = RS
	end
	return line
end

local function buildMapV2()
'''
patch(r"tools\BuildPlace.lua", [("fn", "local function buildMapV2()\n", BUILD), ("call", "table.insert(report, buildTraining())", "table.insert(report, buildTraining())\ntable.insert(report, buildZones())")])
print("patched")
