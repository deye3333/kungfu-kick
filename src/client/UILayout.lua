-- LAYOUT BY SCREEN SIZE (batch P). Mode decision: "phone" when the viewport height is below 500 px, otherwise "desktop".
-- Desktop is NOT changed: all UI is still laid out on the 1280 x 720 design frame and scaled uniformly (the root UIScale of each ScreenGui).
-- Phone mode: the root frame still scales uniformly by height (so the kick loop's overlay screens keep the desktop layout), while each HUD CLUSTER and each PANEL
-- is wrapped in a frame with its own UIScale and repositioned by the real px of the 812 x 375 mockup (MainPhone.dc.html), times the factor
-- k = clamp(height / 375, 0.85, 1.3), anchored to an edge / corner. Every phone-mode number lives in the UILayout.Phone table.
-- /kk phone on: computes against a mock frame at the top left corner of the screen (UILayout.preview), with the 3D world still visible behind.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local GuiService = game:GetService("GuiService")

local UILayout = {}

UILayout.Phone = {
	MaxHeight = 500, -- a viewport height below this runs phone mode
	RefHeight = 375, KMin = 0.85, KMax = 1.3, -- k = clamp(H / 375, 0.85, 1.3)
	SideMin = 16, SidePad = 8, BottomMin = 21, -- safe area: left / right = max(16, inset) + 8; bottom = max(21, inset)
	MinText = 10, MinButton = 32, MinClose = 36, -- real px
	Jump = { size = 70, right = 95, bottom = 90 }, -- jump button when the real one cannot be read: 70 px at (W - 95, H - 90)
	KickGap = 8, -- the KICK button stays at least this far from the jump button
	Roblox = { { x = 8, y = 5, size = 34 }, { x = 48, y = 5, size = 34 } }, -- the 2 Roblox buttons: offset from the left safe edge (52 - 44, 92 - 44)
	Stick = { x = 30, bottom = 43, size = 120 }, -- thumbstick: 120 px ring, 30 from the left safe edge, 43 from the bottom
	-- HUD (px of the 812 x 375 mockup; x measured from the safe edge + SidePad, i.e. the mockup's "52")
	Belt = { top = 46, height = 30 },
	Power = { top = 84, plus = 34 },
	Progress = { top = 4, width = 340, minPip = 8, pip = 11 },
	Cash = { top = 6, height = 30 },
	Gems = { top = 42, height = 24 },
	Tiles = { top = 76, size = 40, gap = 6 },
	TeamChip = { height = 34, bottom = 4 }, -- 4 px from the safe bottom edge (25 - 21)
	Kick = { size = 100 },
	Chi = { width = 22, height = 92, gap = 8, drop = 4 },
	Streak = { height = 24, gap = 7 },
	PowerBar = { length = 300, top = 8 }, -- power meter while holding the button: at least 300 real px long
	Panel = { side = 16, vertical = 8, welcomeMax = 440 },
	Result = { width = 440, height = 330 },
}

UILayout.mode = "desktop"
UILayout.PhoneEnabled = false -- OFF by default: the phone layout is unfinished, not all 9 states have been checked
local P = UILayout.Phone
local camera = workspace.CurrentCamera
local preview: Vector2? = nil
local roots: { { frame: Frame, scale: UIScale, minHeight: number?, minWidth: number? } } = {}
-- batch AE2: the player's own UI Scale (Settings, 0.6 to 1.2). Final scale of every root = automatic scale x this value.
UILayout.userScale = 1
local clusters: { any } = {}
local listeners: { (string) -> () } = {}
local metrics = { W = 1280, H = 720, X = 0, Y = 0, k = 1, b = 1, auto = 1, M = 24, B = 21, safeLeft = 0, safeRight = 0, safeBottom = 0, jump = { x = 0, y = 0, size = 70 }, topFree0 = 0, topFree1 = 0 }
UILayout.metrics = metrics

---------------------------------------------------------------- screen measurement
local insetGui: ScreenGui? = nil
local insetFrame: Frame? = nil
local function realInsets(): (number, number, number)
	if preview then
		return 44, 44, 21 -- mock frame: fake insets of 44 px on both sides, 21 px at the bottom
	end
	if not insetGui then
		local g = Instance.new("ScreenGui")
		g.Name = "KKESafeProbe"
		g.ResetOnSpawn = false
		g.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
		local f = Instance.new("Frame")
		f.BackgroundTransparency = 1
		f.Size = UDim2.fromScale(1, 1)
		f.Parent = g
		g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
		insetGui, insetFrame = g, f
	end
	local f = insetFrame :: Frame
	local v = camera.ViewportSize
	local pos, size = f.AbsolutePosition, f.AbsoluteSize
	if size.X < 10 then
		return 0, 0, 0
	end
	local top = GuiService:GetGuiInset().Y
	return math.max(pos.X, 0), math.max(v.X - (pos.X + size.X), 0), math.max(v.Y - (pos.Y + top + size.Y), 0)
end

local function jumpRect(W: number, H: number): { x: number, y: number, size: number }
	if not preview then
		local pg = Players.LocalPlayer:FindFirstChild("PlayerGui")
		local touch = pg and pg:FindFirstChild("TouchGui")
		local frame = touch and touch:FindFirstChild("TouchControlFrame")
		local jb = frame and frame:FindFirstChild("JumpButton")
		if jb and jb:IsA("GuiObject") and jb.AbsoluteSize.X > 10 then
			local top = GuiService:GetGuiInset().Y
			return { x = jb.AbsolutePosition.X, y = jb.AbsolutePosition.Y + top, size = jb.AbsoluteSize.X }
		end
	end
	return { x = W - P.Jump.right, y = H - P.Jump.bottom, size = P.Jump.size }
end

local function measure()
	local v = if preview then preview else camera.ViewportSize
	local m = metrics
	m.W, m.H, m.X, m.Y = v.X, v.Y, 0, 0
	-- PHONE MODE IS UNFINISHED (batch P postponed): only on when the PhoneEnabled flag is on, or while previewing with /kk phone on.
	-- With the flag off, short screens still scale uniformly as before batch P.
	local mode = if v.Y < P.MaxHeight and (UILayout.PhoneEnabled or preview ~= nil) then "phone" else "desktop"
	if mode == "phone" then
		m.b = math.max(v.Y / 720, 0.2)
		m.k = math.clamp(v.Y / P.RefHeight, P.KMin, P.KMax)
		local l, r, bottom = realInsets()
		m.safeLeft, m.safeRight, m.safeBottom = math.max(P.SideMin, l), math.max(P.SideMin, r), math.max(P.BottomMin, bottom)
		m.M = math.max(m.safeLeft, m.safeRight) + P.SidePad
		m.B = m.safeBottom
		m.jump = jumpRect(v.X, v.Y)
		local free0, free1 = m.M + 100 * m.k, v.X - m.M
		local okInset, inset = pcall(function()
			return (GuiService :: any).TopbarInset
		end)
		if okInset and typeof(inset) == "Rect" and inset.Width > 50 and not preview then
			free0, free1 = math.max(free0, inset.Min.X), math.min(free1, inset.Max.X)
		end
		m.topFree0, m.topFree1 = free0, free1
	else
		m.auto = math.max(math.min(v.X / 1280, v.Y / 720), 0.35)
		m.b = m.auto * UILayout.userScale -- batch AE2: real px per design unit = automatic scale x the player's UI Scale
		m.k = 1
	end
	return mode
end

---------------------------------------------------------------- root frame of each ScreenGui (replaces UIStyle.autoScale)
local function applyRoots()
	local m = metrics
	for _, r in ipairs(roots) do
		local s = m.b
		if r.minHeight then -- a root that holds panels keeps at least this many design units of height, so a panel always fits
			s = math.min(s, math.max(m.H / r.minHeight, m.auto * 0.6))
		end
		if r.minWidth then -- batch G6: the same for the width (the HUD: slot bar next to the Chi and KICK cluster)
			s = math.min(s, math.max(m.W / r.minWidth, m.auto * 0.6))
		end
		r.scale.Scale = s
		r.frame.Position = UDim2.fromOffset(m.X, m.Y)
		r.frame.Size = UDim2.fromOffset(m.W / s, m.H / s)
		r.frame.ClipsDescendants = preview ~= nil -- mock frame: do not draw outside the frame
	end
end

-- Creates the root frame covering the whole viewport (or the mock frame) inside a ScreenGui; all of a module's UI goes in this frame.
function UILayout.root(screen: ScreenGui, minHeight: number?, minWidth: number?): Frame
	local f = Instance.new("Frame")
	f.Name = "Root"
	f.BackgroundTransparency = 1
	f.BorderSizePixel = 0
	local s = Instance.new("UIScale")
	s.Name = "RootScale"
	s.Parent = f
	f.Parent = screen
	table.insert(roots, { frame = f, scale = s, minHeight = minHeight, minWidth = minWidth })
	applyRoots()
	return f
end

-- batch AE2: sets the player's UI Scale (clamped 0.6 to 1.2) and re-applies every root at once
function UILayout.setUserScale(v: number)
	UILayout.userScale = math.clamp(v, 0.6, 1.2)
	if UILayout.refresh then
		UILayout.refresh(true)
	else
		applyRoots()
	end
end

---------------------------------------------------------------- cluster: a HUD element / panel that is repositioned in phone mode
-- spec = {
--   f = (L) -> number: how many phone-mockup px 1 desktop design unit of the cluster equals (before multiplying by k);
--   at = (L, f) -> AnchorPoint, x, y: the cluster's anchor point and that point's real px position in the frame (from the top left corner);
--   hide = true: hidden in phone mode;  phoneOnly = true: only shown in phone mode;
--   home = (UDim2) -> (): receiver of the new position (for HUD groups with a "home" position to slide in and out); default sets Position directly;
--   desk = (root) -> UDim2: desktop position computed from the root frame (its Size is in design units) instead of the fixed one;
--   apply = (mode, L, f) -> (): the cluster's own work after placement (resize, rearrange children). }
function UILayout.cluster(obj: GuiObject, spec: { [string]: any })
	local wrap = Instance.new("Frame")
	wrap.Name = "L_" .. obj.Name
	wrap.BackgroundTransparency = 1
	wrap.BorderSizePixel = 0
	wrap.Size = UDim2.fromScale(1, 1)
	wrap.ZIndex = obj.ZIndex
	local s = Instance.new("UIScale")
	s.Name = "LScale"
	s.Parent = wrap
	wrap.Parent = obj.Parent
	obj.Parent = wrap
	local c = { obj = obj, wrap = wrap, scale = s, spec = spec, anchor0 = obj.AnchorPoint, pos0 = obj.Position, f = 1 }
	table.insert(clusters, c)
	return c
end

local function applyCluster(c: any)
	local m, spec = metrics, c.spec
	local phone = UILayout.mode == "phone"
	if spec.phoneOnly then
		c.wrap.Visible = phone
	elseif spec.hide then
		c.wrap.Visible = not phone
	end
	local setHome = spec.home or function(pos: UDim2)
		c.obj.Position = pos
	end
	if phone and spec.f then
		local f = spec.f(m)
		c.f = f
		local unit = m.k * f -- real px per 1 unit of the cluster
		local u = unit / m.b
		c.scale.Scale = u
		c.wrap.Size = UDim2.fromScale(1 / u, 1 / u)
		if spec.at then
			local anchor, x, y = spec.at(m, f)
			c.obj.AnchorPoint = anchor
			setHome(UDim2.fromOffset(x / unit, y / unit))
		end
	else
		c.f = 1
		c.scale.Scale = 1
		c.wrap.Size = UDim2.fromScale(1, 1)
		c.obj.AnchorPoint = c.anchor0
		setHome(if spec.desk then spec.desk(c.wrap.Parent) else c.pos0)
	end
	if spec.apply then
		spec.apply(UILayout.mode, m, c.f)
	end
end

---------------------------------------------------------------- enlarge text and buttons that are too small (phone mode only)
local scaleMemo: { [Instance]: number }? = nil -- memo for ONE scan pass (fixAll / audit) so the tree is not climbed repeatedly
local function effScale(obj: Instance): number
	if obj:IsA("LayerCollector") then
		return 1
	end
	local memo = scaleMemo
	if memo and memo[obj] then
		return memo[obj]
	end
	local own = 1
	local a, b = obj:FindFirstChild("RootScale"), obj:FindFirstChild("LScale")
	if a and a:IsA("UIScale") then
		own *= a.Scale
	end
	if b and b:IsA("UIScale") then
		own *= b.Scale
	end
	local s = own * (if obj.Parent then effScale(obj.Parent) else 1)
	if memo then
		memo[obj] = s
	end
	return s
end
UILayout.effScale = effScale

local function fixOne(d: Instance)
	if d:IsA("TextLabel") or d:IsA("TextButton") or d:IsA("TextBox") then
		local t = d :: TextLabel
		local base = t:GetAttribute("TS0")
		if typeof(base) ~= "number" then
			base = t.TextSize
		end
		if UILayout.mode == "phone" and not t.TextScaled then
			local s = effScale(t)
			local need = math.ceil(P.MinText / s)
			if base * s < P.MinText - 0.01 then
				if t:GetAttribute("TS0") == nil then
					t:SetAttribute("TS0", base)
				end
				t.TextSize = need
			elseif t:GetAttribute("TS0") ~= nil then
				t.TextSize = base
				t:SetAttribute("TS0", nil)
			end
		elseif t:GetAttribute("TS0") ~= nil then
			t.TextSize = base
			t:SetAttribute("TS0", nil)
		end
	end
end

-- button shorter or narrower than MinButton real px: grow the button frame (its container if the face fills the container) to the minimum size
local function fixButton(d: Instance)
	if not d:IsA("GuiButton") then
		return
	end
	local target: GuiObject = d
	if d.Size.X.Scale == 1 and d.Size.Y.Scale == 1 and d.Parent and d.Parent:IsA("GuiObject") and not d.Parent:IsA("ScrollingFrame") then
		target = d.Parent :: GuiObject
	end
	if target.Size.X.Scale ~= 0 or target.Size.Y.Scale ~= 0 or target.Name == "Root" then
		return
	end
	local base = target:GetAttribute("SZ0")
	local cur = Vector2.new(target.Size.X.Offset, target.Size.Y.Offset)
	if typeof(base) ~= "Vector2" then
		base = cur
	end
	if UILayout.mode == "phone" then
		local s = effScale(target)
		local need = P.MinButton / s
		if base.X * s < P.MinButton - 0.5 or base.Y * s < P.MinButton - 0.5 then
			if target:GetAttribute("SZ0") == nil then
				target:SetAttribute("SZ0", base)
			end
			target.Size = UDim2.fromOffset(math.max(base.X, need), math.max(base.Y, need))
			return
		end
	end
	if target:GetAttribute("SZ0") ~= nil then
		target.Size = UDim2.fromOffset(base.X, base.Y)
		target:SetAttribute("SZ0", nil)
	end
end

local fixQueued = false
function UILayout.fixAll()
	if fixQueued then
		return
	end
	fixQueued = true
	task.delay(0.15, function() -- merge consecutive bursts of added elements into one scan pass
		fixQueued = false
		scaleMemo = {}
		for _, r in ipairs(roots) do
			for _, d in ipairs(r.frame:GetDescendants()) do
				fixOne(d)
				fixButton(d)
			end
		end
		scaleMemo = nil
	end)
end

---------------------------------------------------------------- /kk phone mock frame
local previewGui: ScreenGui? = nil
local function drawPreview()
	if previewGui then
		previewGui:Destroy()
		previewGui = nil
	end
	if not preview then
		return
	end
	local m = metrics
	local g = Instance.new("ScreenGui")
	g.Name = "KKEPhonePreview"
	g.ResetOnSpawn = false
	g.IgnoreGuiInset = true
	g.DisplayOrder = 50
	local border = Instance.new("Frame")
	border.Name = "Border"
	border.BackgroundTransparency = 1
	border.Size = UDim2.fromOffset(m.W, m.H)
	border.Parent = g
	local st = Instance.new("UIStroke")
	st.Thickness = 2
	st.Color = Color3.new(1, 1, 1)
	st.Parent = border
	local function ghost(name: string, x: number, y: number, size: number)
		local f = Instance.new("Frame")
		f.Name = name
		f.Position = UDim2.fromOffset(x, y)
		f.Size = UDim2.fromOffset(size, size)
		f.BackgroundColor3 = Color3.new(1, 1, 1)
		f.BackgroundTransparency = 0.8
		f.BorderSizePixel = 0
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.new(0.5, 0)
		c.Parent = f
		f.Parent = border
	end
	for i, r in ipairs(UILayout.reserved()) do
		ghost("Ghost" .. i, r.x, r.y, r.w)
	end
	g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	previewGui = g
end

-- Roblox areas that must not be covered (real px in the frame): the 2 Roblox buttons, the thumbstick, the jump button
function UILayout.reserved(): { { name: string, x: number, y: number, w: number, h: number } }
	local m = metrics
	local out = {}
	for i, r in ipairs(P.Roblox) do
		table.insert(out, { name = "Roblox button " .. i, x = m.safeLeft + r.x, y = r.y, w = r.size, h = r.size })
	end
	table.insert(out, { name = "thumbstick", x = m.safeLeft + P.Stick.x, y = m.H - P.Stick.bottom - P.Stick.size, w = P.Stick.size, h = P.Stick.size })
	table.insert(out, { name = "jump button", x = m.jump.x, y = m.jump.y, w = m.jump.size, h = m.jump.size })
	return out
end

---------------------------------------------------------------- apply layout
local lastKey = ""
local function refresh(force: boolean?)
	local mode = measure()
	local m = metrics
	local key = ("%s|%d|%d|%d|%d|%d|%d"):format(mode, m.W, m.H, m.M, m.B, m.jump.x, m.jump.y)
	if key == lastKey and not force then
		return -- screen size and mode unchanged: no re-layout
	end
	local modeChanged = mode ~= UILayout.mode
	lastKey = key
	UILayout.mode = mode
	applyRoots()
	for _, c in ipairs(clusters) do
		applyCluster(c)
	end
	if modeChanged or force then
		for _, fn in ipairs(listeners) do
			fn(mode)
		end
	end
	drawPreview()
	UILayout.fixAll()
end
UILayout.refresh = refresh

-- UI modules register to be told when the MODE changes (device rotation, window resize, /kk phone)
function UILayout.onChange(fn: (string) -> ())
	table.insert(listeners, fn)
end

function UILayout.isPhone(): boolean
	return UILayout.mode == "phone"
end

-- /kk phone on|off|<width>x<height>
function UILayout.setPreview(w: number?, h: number?)
	preview = if w and h then Vector2.new(w, h) else nil
	refresh(true)
end

local started = false
function UILayout.start()
	if started then
		return
	end
	started = true
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(function()
		refresh()
	end)
	task.spawn(function() -- the jump button and real insets only exist after a few frames: re-measure a few times at the start
		for _ = 1, 6 do
			task.wait(0.5)
			refresh()
		end
	end)
	-- elements created during play (result card, Discovery screen, pop-up text) also get their small text enlarged in phone mode
	for _, r in ipairs(roots) do
		r.frame.DescendantAdded:Connect(function(d)
			if UILayout.mode == "phone" and (d:IsA("TextLabel") or d:IsA("TextButton")) then
				UILayout.fixAll()
			end
		end)
	end
	refresh(true)
end

---------------------------------------------------------------- AUTOMATIC AUDIT (Studio only)
-- Scans every visible element in PlayerGui: text under 10 real px, buttons shorter or narrower than 32 real px, outside the safe area,
-- overlapping the 2 Roblox buttons / thumbstick / jump button. Skips full-screen backdrops. Returns a list of description lines (empty = pass).
function UILayout.audit(): { string }
	local out: { string } = {}
	if not RunService:IsStudio() then
		return out
	end
	local m = metrics
	local pg = Players.LocalPlayer:FindFirstChild("PlayerGui")
	if not pg then
		return out
	end
	scaleMemo = {}
	local top = GuiService:GetGuiInset().Y
	local safe = { x0 = m.safeLeft, x1 = m.W - m.safeRight, y0 = 0, y1 = m.H - m.safeBottom }
	local reserved = UILayout.reserved()
	local function shown(o: Instance): boolean
		local p: Instance? = o
		while p and not p:IsA("LayerCollector") do
			if p:IsA("GuiObject") and not p.Visible then
				return false
			end
			p = p.Parent
		end
		return p ~= nil and (p :: ScreenGui).Enabled
	end
	local function path(o: Instance): string
		local parts = {}
		local p: Instance? = o
		while p and not p:IsA("LayerCollector") and #parts < 4 do
			table.insert(parts, 1, p.Name)
			p = p.Parent
		end
		return table.concat(parts, "/")
	end
	for _, screen in ipairs(pg:GetChildren()) do
		if screen:IsA("ScreenGui") and screen.Name:sub(1, 3) == "KKE" and screen.Name ~= "KKEPhonePreview" and screen.Name ~= "KKESafeProbe" and screen.Name ~= "KKETuning" then
			local offY = top -- AbsolutePosition is measured from below the Roblox top bar: add the inset to get real screen coordinates
			for _, d in ipairs(screen:GetDescendants()) do
				if d:IsA("GuiObject") and shown(d) then
					local pos, size = d.AbsolutePosition, d.AbsoluteSize
					local x0, y0, x1, y1 = pos.X, pos.Y + offY, pos.X + size.X, pos.Y + offY + size.Y
					local isText = (d:IsA("TextLabel") or d:IsA("TextButton")) and (d :: TextLabel).Text ~= "" and (d :: TextLabel).TextTransparency < 0.95
					local isButton = d:IsA("GuiButton") and d.Active and not (size.X >= m.W * 0.9 and size.Y >= m.H * 0.9)
					local solid = d.BackgroundTransparency < 0.95 or isText or (d:IsA("ImageLabel") and (d :: ImageLabel).Image ~= "")
					local label = if isText then ("%s \"%s\""):format(path(d), ((d :: TextLabel).Text):sub(1, 24)) else path(d)
					if isText and not (d :: TextLabel).TextScaled then
						local px = (d :: TextLabel).TextSize * effScale(d)
						if px < P.MinText - 0.05 then
							table.insert(out, ("text %.1f px: %s"):format(px, label))
						end
					end
					if isButton and (size.X < P.MinButton - 0.5 or size.Y < P.MinButton - 0.5) then
						table.insert(out, ("button %d x %d px: %s"):format(size.X, size.Y, label))
					end
					-- backdrop: covers nearly the whole screen, or a full-width decorative band (cinematic black bar) with no text
					local full = (size.X >= m.W * 0.9 and size.Y >= m.H * 0.9) or (size.X >= m.W * 0.9 and not isText and not d:IsA("GuiButton"))
					if solid and not full and size.X > 1 and size.Y > 1 then
						-- text: judged by the actual text extent (TextBounds), not the label frame
						if isText then
							local tb = (d :: TextLabel).TextBounds
							local t = d :: TextLabel
							local cx = if t.TextXAlignment == Enum.TextXAlignment.Left then x0 + tb.X / 2 elseif t.TextXAlignment == Enum.TextXAlignment.Right then x1 - tb.X / 2 else (x0 + x1) / 2
							local cy = (y0 + y1) / 2
							x0, x1, y0, y1 = cx - tb.X / 2, cx + tb.X / 2, cy - tb.Y / 2, cy + tb.Y / 2
						end
						if x0 < m.X + safe.x0 - 1 or x1 > m.X + safe.x1 + 1 or y1 > m.Y + safe.y1 + 1 or y0 < m.Y - 1 then
							if x1 > m.X and x0 < m.X + m.W and y1 > m.Y and y0 < m.Y + m.H then -- elements that have slid fully off-screen do not count
								table.insert(out, ("outside safe area (%d..%d, %d..%d): %s"):format(x0, x1, y0, y1, label))
							end
						end
						for _, r in ipairs(reserved) do
							if x0 < r.x + r.w and x1 > r.x and y0 < r.y + r.h and y1 > r.y then
								table.insert(out, ("overlaps %s: %s"):format(r.name, label))
							end
						end
					end
				end
			end
		end
	end
	scaleMemo = nil
	return out
end

return UILayout
