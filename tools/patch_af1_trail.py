import io
p = r"F:\KungfuKick\src\client\BallTrail.lua"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)
rep("""-- Returns update(pos, speed, airborne, stage), called every frame (speed = the ball's REAL speed), and clear().
function BallTrail.attach(_ball: BasePart, radius: number, curl: number, perfect: boolean): ((Vector3, number, boolean, number?) -> (), () -> ())""",
"""-- Returns update(pos, speed, airborne, stage, spin), called every frame (speed = the ball's REAL speed), and clear().
-- Batch AF1: a pair of thin ribbons twists around the path and turns with the ball's spin angle (spin, radians); none when spin is not given.
function BallTrail.attach(_ball: BasePart, radius: number, curl: number, perfect: boolean): ((Vector3, number, boolean, number?, number?) -> (), () -> ())""")
rep("""		return function(_pos: Vector3, _speed: number, _airborne: boolean, _stage: number?) end, function() end""",
"""		return function(_pos: Vector3, _speed: number, _airborne: boolean, _stage: number?, _spin: number?) end, function() end""")
rep("""	local hist: { Vector3 } = {}
""", """	local R = Tuning.Flight
	local ribCount: number = R.RibbonCount
	local ribColor = if perfect then Color3.new(1, 1, 1) else color:Lerp(Color3.new(1, 1, 1), 0.45)
	local ribs = table.create(ribCount * 2)
	for i = 1, ribCount * 2 do
		ribs[i] = VfxKit.mesh("TrailSegment", ribColor, Enum.Material.Neon, 1)
	end
	local hist: { Vector3 } = {}
""")
rep("""	local function update(pos: Vector3, speed: number, _airborne: boolean, _stage: number?)
		if released then
			return
		end""", """	local function hideRibs(i: number)
		for j = i, ribCount do
			for r = 0, 1 do
				local part = ribs[j + r * ribCount]
				if part.Transparency < 1 then
					part.Transparency = 1
				end
			end
		end
	end

	-- the two ribbons: a double helix around the past positions, phase = spin angle, so they turn exactly as fast as the ball
	local function ribbons(k: number, spin: number?, airborne: boolean)
		local n = if spin and airborne then math.min(ribCount, #hist - 2) else 0
		if n > 0 and spin then
			local rad = radius * R.RibbonRadius * (0.6 + 0.4 * k)
			for r = 0, 1 do
				local prev: Vector3? = nil
				for i = 1, n + 1 do
					local dir = hist[i] - hist[i + 1]
					local point: Vector3? = nil
					if dir.Magnitude > 0.05 and dir.Magnitude < 400 then
						local a, b = VfxKit.perp(dir)
						local ph = spin * R.RibbonTurn - i * 0.7 + r * math.pi
						local f = 1 - (i - 1) / (ribCount + 1)
						point = hist[i] + (a * math.cos(ph) + b * math.sin(ph)) * rad * (0.55 + 0.45 * f)
					end
					if i > 1 then
						local part = ribs[i - 1 + r * ribCount]
						if prev and point then
							local seg = prev - point
							local f = 1 - (i - 2) / ribCount
							local wide = radius * R.RibbonWidth * (0.5 + 0.5 * f) + 0.03
							part.Size = Vector3.new(wide, seg.Magnitude * 1.05, wide * 0.3)
							part.CFrame = VfxKit.alongY((prev + point) / 2, seg)
							part.Transparency = 0.1 + 0.8 * (1 - f)
						elseif part.Transparency < 1 then
							part.Transparency = 1
						end
					end
					prev = point
				end
			end
		end
		hideRibs(n + 1)
	end

	local function update(pos: Vector3, speed: number, airborne: boolean, _stage: number?, spin: number?)
		if released then
			return
		end""")
rep("""		hideFrom(n + 1)
	end
	-- clear""", """		hideFrom(n + 1)
		ribbons(k, spin, airborne)
	end
	-- clear""")
rep("""		table.clear(hist)
		hideFrom(1)""", """		table.clear(hist)
		hideFrom(1)
		hideRibs(1)""")
rep("""		for _, p in ipairs(segs) do
			VfxKit.free(p)
		end""", """		for _, p in ipairs(segs) do
			VfxKit.free(p)
		end
		for _, p in ipairs(ribs) do
			VfxKit.free(p)
		end""")
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
