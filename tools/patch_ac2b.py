# Batch AC2, fix round 1: one gate per zone (its sign text is written once), instead of two gates whose text was rewritten in flight.
import io, os

path = r"F:\KungfuKick\src\client\ZoneScenery.lua"
with io.open(path, encoding="utf-8", newline="") as fh:
    text = fh.read()


def rep(tag, old, new):
    global text
    if old not in text:
        print("NOT FOUND", tag)
        return
    text = text.replace(old, new)


rep("decl", "local gates: { { model: Model?, zone: number, key: string, labels: { TextLabel } } } = { { model = nil, zone = 0, key = \"\", labels = {} }, { model = nil, zone = 0, key = \"\", labels = {} } }",
    "-- one gate per zone, created the first time it is needed (its colours and sign text never change afterwards: a far SurfaceGui redraws late)\n"
    "local gates: { [number]: { model: Model, key: string } } = {}")
rep("head", "--   * a ZONE GATE spans the lane at the start of each zone, in the two club colours with the club name on its sign board. Only the gate behind\n--     and the gate ahead of the ball exist at any time;",
    "--   * a ZONE GATE spans the lane at the start of each zone, in the two club colours with the club name on its sign board. Only the gate behind\n--     and the gate ahead of the ball are shown at any time;")
a = text.find("local function signLabels(m: Model): { TextLabel }")
b = text.find("function ZoneScenery.init(parent: Instance)")
if a < 0 or b < 0:
    print("NOT FOUND block")
else:
    text = text[:a] + '''local function writeSign(m: Model, name: string)
	for _, p in ipairs(m:GetChildren()) do
		if p:IsA("MeshPart") and p:GetAttribute("Group") == "sign" then
			for _, face in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do
				local gui = Instance.new("SurfaceGui")
				gui.Face = face
				gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
				gui.PixelsPerStud = 20
				gui.LightInfluence = 0
				gui.MaxDistance = 3000
				gui.Parent = p
				local label = UIStyle.text(gui, name, 100, Color3.new(1, 1, 1))
				label.Size = UDim2.fromScale(0.94, 0.8)
				label.Position = UDim2.fromScale(0.03, 0.1)
				label.TextScaled = true
			end
		end
	end
end

local function gateOf(zone: number): { model: Model, key: string }?
	local gate = gates[zone]
	if not gate then
		local folderT = templates()
		local tpl = folderT and folderT:FindFirstChild("KK2_ZoneGate")
		if not tpl or not tpl:IsA("Model") then
			return nil
		end
		local m = tpl:Clone()
		m.Name = "ZoneGate" .. zone
		local main, accent = colors(zone)
		tint(m, main, accent)
		writeSign(m, string.upper(Econ.Clubs[zone].name))
		m:PivotTo(HIDE)
		m.Parent = folder
		gate = { model = m, key = "hidden" }
		gates[zone] = gate
	end
	return gate
end

-- focus = DRAW position of the ball along the lane (0 at the kick zone); originZ = Lane.originZ; world = current world
function ZoneScenery.update(focus: number, originZ: number, world: number)
	local real = focus + originZ
	local zone = ZoneData.zoneAt(real, world)
	if zone > lastZone and ZoneScenery.onEnter then
		ZoneScenery.onEnter(zone)
	end
	lastZone = zone
	-- shown: the gate of the zone the ball is in (behind it) and the gate of the next zone (ahead); the gate after that is built early, hidden
	for z = 1, #ZoneData.Zones do
		local show = z == zone or z == zone + 1
		local gate = if show or z == zone + 2 then gateOf(z) else gates[z]
		if gate then
			local key = if show then ("%d|%d"):format(originZ, world) else "hidden"
			if gate.key ~= key then
				gate.key = key
				gate.model:PivotTo(if show then MapKit.at(0, ZoneData.gateD(z, world) - originZ, 0) else HIDE)
			end
		end
	end
end

''' + text[b:]
with io.open(path, "w", encoding="utf-8", newline="") as fh:
    fh.write(text)
print("patched")
