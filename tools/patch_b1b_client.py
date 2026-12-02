import io

p = "F:\\KungfuKick\\src\\client\\TrainingSpot.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80])
    s = s.replace(a, b)


rep("local TeamConfig = require(KKE.TeamConfig)\n", "local TeamConfig = require(KKE.TeamConfig)\nlocal Features = require(KKE.Features)\n")
rep("""local function wallCFrame(spot: Spot): CFrame
	-- the wall template's target face looks along its own -Z; turned to face the player
	return spot.cf * CFrame.new(0, 0, -(S.WallAhead + S.WallThick / 2)) * CFrame.Angles(0, math.pi, 0)
end
""", """local function wallCFrame(spot: Spot): CFrame
	-- the wall template's target face looks along its own -Z; turned to face the player
	return spot.cf * CFrame.new(0, 0, -(S.WallAhead + S.WallThick / 2)) * CFrame.Angles(0, math.pi, 0)
end

-- ART STYLE v2 "Brick" (batch B1b): Brick templates built by tools\\BuildBrick.lua, used while Features.MapStyle == "Brick" (nil = use Cartoon)
local function brickWall(name: string): Instance?
	local folder = templates()
	return if Features.MapStyle == "Brick" and folder then folder:FindFirstChild("KKB_" .. name) else nil
end

local function brickKit(name: string): Instance?
	local kit = ReplicatedStorage:FindFirstChild("KK_MapV2")
	return if Features.MapStyle == "Brick" and kit then kit:FindFirstChild("KKB_" .. name) else nil
end

-- rest pivot of the wall MODEL. Cartoon: wallCFrame. Brick: the wall stands on the ground (there is no paving) and on whole studs across,
-- at most half a stud from the spot; the collider and the ball contact plane stay where they are (bullseye face 0.05 in front of it).
local function lookCFrame(spot: Spot): CFrame
	local cf = wallCFrame(spot)
	if brickWall("TrainWall1") then
		return cf.Rotation + Vector3.new(math.round(cf.X), MapKit.GroundY, cf.Z)
	end
	return cf
end
""")
rep("""	local tpl = folder and folder:FindFirstChild("KK2_" .. info.wall)
	if tpl and tpl:IsA("Model") then
		local m = tpl:Clone()
		m.Name = "TrainingWall"
		m:PivotTo(wallCFrame(spot))
""", """	local tpl = brickWall(info.wall) or (folder and folder:FindFirstChild("KK2_" .. info.wall))
	if tpl and tpl:IsA("Model") then
		local m = tpl:Clone()
		m.Name = "TrainingWall"
		m:PivotTo(lookCFrame(spot))
""")
rep("TrainFeel.settle(spot.look, wallCFrame(spot))", "TrainFeel.settle(spot.look, lookCFrame(spot))")
rep("TrainFeel.wallHit(spot.look, wallCFrame(spot), at,", "TrainFeel.wallHit(spot.look, lookCFrame(spot), at,")
rep("""		local disc = MapKit.place("PlayerPad", CFrame.new(pad) * CFrame.new(0, 0.08, 0), spot.folder, DISC_COLOR)
		disc.Name = "UpgradeDisc"
		flat(disc)
		local k = S.PadRadius * 2 / math.max(disc.Size.X, disc.Size.Z)
		disc.Size = Vector3.new(disc.Size.X * k, disc.Size.Y, disc.Size.Z * k)
		table.insert(neon[spot.index], NeonRings.circle(Vector3.new(pad.X, ground.Y, pad.Z), S.PadRadius, NEON_UPGRADE))
""", """		local brickPad = brickKit("UpgradePad")
		local ringUp = 0
		if brickPad and brickPad:IsA("Model") then -- Brick: a round brick pad on whole studs; the neon ring lies on top of it
			local disc = brickPad:Clone()
			disc.Name = "UpgradeDisc"
			disc:PivotTo(CFrame.new(math.round(pad.X), MapKit.GroundY, math.round(pad.Z)))
			disc.Parent = spot.folder
			ringUp = 0.3
		else
			local disc = MapKit.place("PlayerPad", CFrame.new(pad) * CFrame.new(0, 0.08, 0), spot.folder, DISC_COLOR)
			disc.Name = "UpgradeDisc"
			flat(disc)
			local k = S.PadRadius * 2 / math.max(disc.Size.X, disc.Size.Z)
			disc.Size = Vector3.new(disc.Size.X * k, disc.Size.Y, disc.Size.Z * k)
		end
		table.insert(neon[spot.index], NeonRings.circle(Vector3.new(pad.X, ground.Y + ringUp, pad.Z), S.PadRadius, NEON_UPGRADE))
""")
rep("""	if kioskTpl and kioskTpl:IsA("Model") and kioskAt then
		local kiosk = kioskTpl:Clone()
""", """	local stallTpl = brickKit("SellStall")
	if stallTpl and stallTpl:IsA("Model") and kioskAt then
		-- Brick: the stall stands on whole studs in front of the fence row, counter towards the ring; an invisible block stops walking through it
		local at = CFrame.new(math.round(kioskAt.X), MapKit.GroundY, math.round(kioskAt.Z) + 1) * CFrame.Angles(0, math.pi, 0)
		local stall = stallTpl:Clone()
		stall.Name = "SellKiosk"
		stall:PivotTo(at)
		local block = Instance.new("Part")
		block.Name = "Collide"
		block.Anchored = true
		block.Transparency = 1
		block.CanQuery, block.CanTouch, block.CastShadow = false, false, false
		block.Size = Vector3.new(6, 5, 4)
		block.CFrame = at * CFrame.new(0, 2.5, 0)
		block.Parent = stall
		stall.Parent = spot.folder
	elseif kioskTpl and kioskTpl:IsA("Model") and kioskAt then
		local kiosk = kioskTpl:Clone()
""")
rep("""		local sign = tpl:Clone()
		sign.Name = "PitchSign"
		sign:PivotTo(signAt)
""", """		local sign: Model
		local brickPitch = plot:FindFirstChild("KKB_Pitch")
		if brickPitch and brickPitch:IsA("Model") then
			-- Brick: the text lies on the dark board over the gate of the Brick pitch (an invisible carrier Part just in front of it)
			sign = Instance.new("Model")
			local board = Instance.new("Part")
			board.Name = "Board"
			flat(board)
			board.Transparency = 1
			board.Size = Vector3.new(5.4, 2.4, 0.1)
			board.CFrame = brickPitch:GetPivot() * CFrame.new(0, 10.5, -19.96)
			board:SetAttribute("Group", "sign")
			board.Parent = sign
		else
			sign = tpl:Clone()
			sign:PivotTo(signAt)
		end
		sign.Name = "PitchSign"
""")
rep("""			if p:IsA("MeshPart") and p:GetAttribute("Group") == "sign" then
				for _, faceId in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do""",
    """			if p:IsA("BasePart") and p:GetAttribute("Group") == "sign" then
				for _, faceId in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do""")
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok TrainingSpot")
