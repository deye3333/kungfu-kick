--!strict
-- SOUND (batch R). Every sound plays on the CLIENT, heard only on the kicker's machine; the server plays nothing, there is no remote for sound.
-- Data (ids, time marks, volumes) lives in SoundData, generated from audio/manifest.json by tools/build_sounddata.py: never typed by hand.
--   * 57 sounds live in 5 combined PACKS (pack_kick / wall / reveal / ui / impact); each sound is a [start, stop] segment of its pack.
--   * pack_impact (batch AF2s: ground impact levels 3, 4, 5) is OPTIONAL: while it is not loaded (audio still in review) SFX.ground
--     plays the three wall sounds it replaced, and the game does not wait for it to become Ready.
--   * Pre-built Sound pool (kick 4, wall 8, reveal 4, ui 5), nothing created at play time: SFX.play takes an idle one, otherwise the one closest to finishing.
--   * Playback: PlaybackRegion (SFX.UseRegion = true). Fallback (false): TimePosition = start, Play(), scheduled stop after dur / speed, 15 ms fade-out.
--   * 3 separate loops: wind (loop_ballwind), stands (loop_crowd), village (loop_village); properties are only written when the value changes noticeably.
--   * Groups: KK_SFX (effects), KK_Ambient (ambience), KK_Music (reserved). Sounds sit in a Folder under SoundService (2D playback).
--   * Limits: the same sound does not replay within 60 ms; at most 8 wall sounds per kick (coin sounds do not count).
--   * Until the 7 assets are loaded SFX.play skips silently.
local SoundService = game:GetService("SoundService")
local ContentProvider = game:GetService("ContentProvider")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local SoundData = require(script.Parent.SoundData)

local SFX = {}

SFX.UseRegion = true -- false = fallback playback (TimePosition + scheduled stop)
SFX.Enabled = true -- /kk sfx on|off
SFX.Ready = false -- the 7 assets have finished loading
SFX.Defaults = { sfx = 0.7, amb = 0.7 }
local POOL = { pack_kick = 4, pack_wall = 8, pack_reveal = 4, pack_ui = 5, pack_impact = 3, pack_fx = 6 } -- batch U4: pack_fx (brick reveal, tier effects, secret cutscene)
local OPTIONAL = { pack_impact = true, pack_fx = true } -- packs the game does not wait for; their sounds have a fallback
-- ground impact by level: { the sound of pack_impact, the wall sound used while pack_impact is not loaded }
local GROUND = { [3] = { "impact_l3", "crack_brick" }, [4] = { "impact_l4", "break_brick" }, [5] = { "impact_l5", "boss_break" } }
local REPEAT_GAP = 0.06 -- seconds: the same sound does not replay within this gap
local WALL_MAX = 8 -- maximum wall sounds per kick
local AMBIENT_CAT = "Ambience"
local WALL_CAT = "Wall"

type Voice = { sound: Sound, stopAt: number, token: number, name: string }
local pools: { [string]: { Voice } } = {}
local loops: { [string]: { sound: Sound, vol: number, speed: number, on: boolean } } = {}
local groups: { [string]: SoundGroup } = {}
local lastPlay: { [string]: number } = {}
local folder: Folder
local wallCount = 0
local userVol = { sfx = 0.7, amb = 0.7 }
local duck = 1
local rng = Random.new()
local frame = 0 -- frame counter (to check "same frame" between the event and the Play call)
SFX.lastImpact = { event = -1, play = -1, name = "" }

local function applyGroups()
	groups.sfx.Volume = userVol.sfx
	groups.amb.Volume = userVol.amb * duck
end

-- group volume (Settings panel): "sfx" | "amb", 0..1
function SFX.setVolume(which: string, v: number)
	if userVol[which] ~= nil and v == v then
		userVol[which] = math.clamp(v, 0, 1)
		if groups.sfx then
			applyGroups()
		end
	end
end

-- the ambient group ducks by `factor` for `seconds` seconds (Special Move kick)
function SFX.duckAmbient(factor: number, seconds: number)
	duck = factor
	applyGroups()
	task.delay(seconds, function()
		duck = 1
		applyGroups()
	end)
end

local function pick(list: { Voice }): Voice
	local best, bestLeft = list[1], math.huge
	local now = os.clock()
	for _, v in ipairs(list) do
		if not v.sound.IsPlaying then
			return v
		end
		local left = v.stopAt - now
		if left < bestLeft then
			best, bestLeft = v, left
		end
	end
	return best
end

-- Play one sound. opts = { gain = volume factor, rate = speed factor, delay = seconds to wait, wallFree = does not count toward the wall sound limit }.
-- Returns the playing Sound (so it can be stopped early with SFX.stop) or nil if skipped.
function SFX.play(name: string, opts: { gain: number?, rate: number?, delay: number?, wallFree: boolean?, skip: number? }?): Sound?
	if not SFX.Enabled or not SFX.Ready then
		return nil
	end
	local data = SoundData.Sounds[name]
	if not data then
		return nil
	end
	local delay = if opts and opts.delay then opts.delay else 0
	if delay > 0 then
		local o = table.clone(opts :: any)
		o.delay = 0
		task.delay(delay, SFX.play, name, o)
		return nil
	end
	local now = os.clock()
	if now - (lastPlay[name] or 0) < REPEAT_GAP then
		return nil
	end
	if data.cat == WALL_CAT and name ~= "coin" and not (opts and opts.wallFree) then
		if wallCount >= WALL_MAX then
			return nil -- kick fast-forwarding through many walls: merge
		end
		wallCount += 1
	end
	lastPlay[name] = now
	local list = pools[data.pack]
	if not list then
		return nil
	end
	local v = pick(list)
	local s = v.sound
	local rate = (if opts and opts.rate then opts.rate else 1) * (if data.pitchVar > 0 then 1 + rng:NextNumber(-data.pitchVar, data.pitchVar) else 1) -- pitchVar = 0: the sound has a musical note, no pitch variation
	v.token += 1
	local token = v.token
	v.name = name
	local skip = math.clamp(if opts and opts.skip then opts.skip else 0, 0, math.max(data.dur - 0.05, 0)) -- skip the beginning of the sound (seconds)
	local dur = data.dur - skip
	v.stopAt = now + dur / rate
	s:Stop()
	s.SoundGroup = if data.cat == AMBIENT_CAT then groups.amb else groups.sfx
	s.Looped = false
	s.Volume = data.vol * (if opts and opts.gain then opts.gain else 1)
	s.PlaybackSpeed = rate
	if SFX.UseRegion then
		s.PlaybackRegionsEnabled = true
		s.PlaybackRegion = NumberRange.new(data.start + skip, data.stop)
		s:Play()
	else
		s.PlaybackRegionsEnabled = false
		s.TimePosition = data.start + skip
		s:Play()
		task.delay(math.max(dur / rate - 0.015, 0), function()
			if v.token == token then
				local vol0 = s.Volume
				for i = 1, 3 do
					s.Volume = vol0 * (1 - i / 3)
					task.wait(0.005)
				end
				if v.token == token then
					s:Stop()
				end
			end
		end)
	end
	return s
end

-- fade out a playing sound over `fade` seconds (e.g. `charge` at ball contact)
function SFX.stop(s: Sound?, fade: number?)
	if not s or not s.IsPlaying then
		return
	end
	local sound = s :: Sound
	local t = fade or 0.03
	local vol0 = sound.Volume
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < t and sound.IsPlaying do
			sound.Volume = vol0 * (1 - (os.clock() - t0) / t)
			task.wait()
		end
		sound:Stop()
	end)
end

-- a kick begins: reset the wall sound counter
function SFX.kickBegin()
	wallCount = 0
end

---------------------------------------------------------------- loops
-- vol = 0..1 (fraction of the base volume in the manifest), speed = PlaybackSpeed. Only written on a noticeable change.
function SFX.loop(name: string, vol: number, speed: number?)
	local l = loops[name]
	if not l or not SFX.Ready then
		return
	end
	local on = vol > 0.005 and SFX.Enabled
	if on ~= l.on then
		l.on = on
		if on then
			l.sound:Play()
		else
			l.sound:Stop()
		end
	end
	if not on then
		l.vol = 0
		return
	end
	local base = SoundData.Loops[name].vol
	if math.abs(vol - l.vol) > 0.02 then
		l.vol = vol
		l.sound.Volume = base * vol
	end
	local sp = speed or 1
	if math.abs(sp - l.speed) > 0.01 then
		l.speed = sp
		l.sound.PlaybackSpeed = sp
	end
end

-- fade out a loop over `seconds` seconds
function SFX.loopFade(name: string, seconds: number)
	local l = loops[name]
	if not l or not l.on then
		return
	end
	local from = l.vol
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < seconds do
			SFX.loop(name, math.max(from * (1 - (os.clock() - t0) / seconds), 0.01), l.speed)
			task.wait()
		end
		SFX.loop(name, 0)
	end)
end

-- wind while HOLDING the button: 30% volume, speed 0.8 up to 1.3 with hold time; on release it fades out in 50 ms
local holding = false
function SFX.holdStart()
	if holding then
		return
	end
	holding = true
	local t0 = os.clock()
	task.spawn(function()
		while holding do
			SFX.loop("loop_ballwind", 0.3, 0.8 + 0.5 * math.clamp((os.clock() - t0) / 2, 0, 1))
			task.wait(0.05)
		end
	end)
end
function SFX.holdStop()
	if holding then
		holding = false
		SFX.loopFade("loop_ballwind", 0.05)
	end
end

-- wind while the BALL FLIES: speed 0.7..1.7 and volume 25%..100% by ball speed on a log scale of 50..2000 studs/s
function SFX.wind(speed: number)
	local k = math.clamp(math.log(math.max(speed, 1) / 50) / math.log(2000 / 50), 0, 1)
	SFX.loop("loop_ballwind", 0.25 + 0.75 * k, 0.7 + k)
end
function SFX.windStop()
	SFX.loopFade("loop_ballwind", 0.15)
end

-- true when the pack of this sound has loaded (TimeLength known)
function SFX.loaded(name: string): boolean
	local data = SoundData.Sounds[name]
	local list = if data then pools[data.pack] else nil
	return list ~= nil and list[1].sound.TimeLength > 0
end

-- ground impact of level 3, 4 or 5 (called by ImpactFX on the frame the ball touches the ground): volume and pitch variation come from
-- the manifest. pack_impact not loaded: the old wall sound instead, never silence. Records event frame and Play frame like SFX.impact.
function SFX.ground(level: number): Sound?
	local pair = GROUND[math.clamp(math.floor(level), 3, 5)]
	local eventFrame = frame
	local fallback = not SFX.loaded(pair[1])
	local name = if fallback then pair[2] else pair[1]
	local s = SFX.play(name, if fallback then { gain = 0.9, wallFree = true } else nil) -- wallFree: never dropped by the wall sound limit
	Players.LocalPlayer:SetAttribute("KKE_SfxGround", ("%d|%s|%d|%d|%s"):format(level, name, eventFrame, if s then frame else -1, if fallback then "fallback" else "pack"))
	return s
end

-- record the frame of the ball-contact event and of the kick sound's Play call ("same frame" check)
function SFX.impact(name: string, opts: any)
	local eventFrame = frame
	local s = SFX.play(name, opts)
	SFX.lastImpact = { event = eventFrame, play = if s then frame else -1, name = name }
	Players.LocalPlayer:SetAttribute("KKE_SfxImpact", ("%s|%d|%d"):format(name, eventFrame, if s then frame else -1))
	return s
end

---------------------------------------------------------------- init, preload, ambience
local function ambience()
	-- village: always playing; stands: by distance to the stands (full within 60 studs, fading out by 160), 4 times per second
	task.spawn(function()
		while true do
			SFX.loop("loop_village", 1, 1)
			local cam = workspace.CurrentCamera
			local p = if cam then cam.Focus.Position else Vector3.zero
			local d = math.sqrt((math.abs(p.X) - 64) ^ 2 + math.max(100 - p.Z, 0) ^ 2) -- stands: two rows at x = ±64, from d = 100 onward
			SFX.loop("loop_crowd", math.clamp((160 - d) / 100, 0, 1), 1)
			task.wait(0.25)
		end
	end)
	task.spawn(function() -- birds: every 6 to 18 seconds
		local birds = { "bird_a", "bird_b", "bird_c" }
		while true do
			task.wait(rng:NextNumber(6, 18))
			SFX.play(birds[rng:NextInteger(1, #birds)])
		end
	end)
	task.spawn(function() -- wind chimes: every 10 to 25 seconds, 1 to 3 pentatonic notes 0.2 to 0.3 s apart
		while true do
			task.wait(rng:NextNumber(10, 25))
			for _ = 1, rng:NextInteger(1, 3) do
				local n = SoundData.ChimeSteps[rng:NextInteger(1, #SoundData.ChimeSteps)]
				lastPlay.chime = 0
				SFX.play("chime", { rate = 2 ^ (n / 12) })
				task.wait(rng:NextNumber(0.2, 0.3))
			end
		end
	end)
end

function SFX.init()
	if folder then
		return
	end
	local function group(name: string, vol: number): SoundGroup
		local g = SoundService:FindFirstChild(name)
		if not g or not g:IsA("SoundGroup") then
			g = Instance.new("SoundGroup")
			g.Name = name
			g.Parent = SoundService
		end
		(g :: SoundGroup).Volume = vol
		return g :: SoundGroup
	end
	groups.sfx = group("KK_SFX", userVol.sfx)
	groups.amb = group("KK_Ambient", userVol.amb)
	groups.music = group("KK_Music", 0.7) -- reserved, not used yet
	folder = Instance.new("Folder")
	folder.Name = "KKSounds"
	folder.Parent = SoundService
	local all: { Instance } = {}
	local need: { Sound } = {} -- the ones Ready waits for
	for pack, count in pairs(POOL) do
		local list = {}
		for i = 1, count do
			local s = Instance.new("Sound")
			s.Name = ("%s_%d"):format(pack, i)
			s.SoundId = "rbxassetid://" .. SoundData.Packs[pack].id
			s.SoundGroup = groups.sfx
			s.Parent = folder
			list[i] = { sound = s, stopAt = 0, token = 0, name = "" }
			table.insert(all, s)
			if not OPTIONAL[pack] then
				table.insert(need, s)
			end
		end
		pools[pack] = list
	end
	for name, info in pairs(SoundData.Loops) do
		local s = Instance.new("Sound")
		s.Name = name
		s.SoundId = "rbxassetid://" .. info.id
		s.Looped = true
		s.Volume = 0
		s.SoundGroup = if name == "loop_ballwind" then groups.sfx else groups.amb
		s.Parent = folder
		loops[name] = { sound = s, vol = 0, speed = 1, on = false }
		table.insert(all, s)
		table.insert(need, s)
	end
	RunService.RenderStepped:Connect(function()
		frame += 1
	end)
	task.spawn(function() -- preload the 8 assets on a separate thread, without blocking gameplay
		pcall(function()
			ContentProvider:PreloadAsync(all)
		end)
		local t0 = os.clock()
		while os.clock() - t0 < 20 do -- wait for TimeLength to have a value
			local ok = true
			for _, s in ipairs(need) do
				if s.TimeLength <= 0 then
					ok = false
				end
			end
			if ok then
				break
			end
			task.wait(0.25)
		end
		for _, line in ipairs(SFX.status()) do
			if line:find("NOT LOADED") and not line:find("optional") then
				warn("[KKE] SFX: " .. line)
			end
		end
		SFX.Ready = true
		ambience()
	end)
end

-- status of the 8 assets: name, id, measured TimeLength versus the manifest
function SFX.status(): { string }
	local out = {}
	local function line(name: string, s: Sound, want: number, id: number)
		local len = s.TimeLength
		local state = if len <= 0 then (if OPTIONAL[name] then "NOT LOADED (optional: fallback sounds in use)" else "NOT LOADED") elseif math.abs(len - want) > 0.06 then ("OFF BY %.3f"):format(len - want) else "ok"
		table.insert(out, ("%s id %d TimeLength %.3f (manifest %.3f) %s"):format(name, id, len, want, state))
	end
	for pack, list in pairs(pools) do
		line(pack, list[1].sound, SoundData.Packs[pack].dur, SoundData.Packs[pack].id)
	end
	for name, l in pairs(loops) do
		line(name, l.sound, SoundData.Loops[name].dur, SoundData.Loops[name].id)
	end
	table.sort(out)
	return out
end

-- /kk sfx test: plays every sound one by one (the sounds of an optional pack that is not loaded are skipped and counted as passed); each must have a peak PlaybackLoudness > 0 and a stop position inside its own segment
function SFX.selfTest(): (number, { string })
	local bad = {}
	local pass = 0
	for _, name in ipairs(SoundData.Order) do
		local data = SoundData.Sounds[name]
		if OPTIONAL[data.pack] and not SFX.loaded(name) then
			pass += 1
			continue
		end
		lastPlay[name] = 0
		wallCount = 0
		local s = SFX.play(name, { wallFree = true })
		if not s then
			table.insert(bad, name .. ": could not play")
			continue
		end
		local maxLoud, lastPos, firstPos = 0, s.TimePosition, s.TimePosition
		local t0 = os.clock()
		local limit = math.min(data.dur / s.PlaybackSpeed, 0.7) -- long sound: listen for 0.7 s then cut (only need to know it is audible and in the right segment)
		-- measure for at least 0.12 s even if IsPlaying is not yet on in the first frame (sounds shorter than a few frames)
		while (s.IsPlaying or os.clock() - t0 < 0.12) and os.clock() - t0 < data.dur / s.PlaybackSpeed + 0.4 do
			maxLoud = math.max(maxLoud, s.PlaybackLoudness)
			if s.IsPlaying then
				lastPos = s.TimePosition -- once the sound has stopped TimePosition returns to 0: only record while playing
			end
			if os.clock() - t0 > limit and data.dur > 0.7 then
				break
			end
			RunService.RenderStepped:Wait()
		end
		local ended = not s.IsPlaying
		s:Stop()
		-- very short sound (under 0.06 s, shorter than a few frames): PlaybackLoudness may not update in time on the first play, replay up to 10 times to measure
		local tries = 0
		while maxLoud <= 0 and data.dur < 0.06 and tries < 10 do
			tries += 1
			task.wait(0.08)
			lastPlay[name] = 0
			local again = SFX.play(name, { wallFree = true })
			local t1 = os.clock()
			while again and os.clock() - t1 < 0.15 do
				maxLoud = math.max(maxLoud, again.PlaybackLoudness)
				RunService.RenderStepped:Wait()
			end
		end
		local okPos = lastPos >= data.start - 0.06 and lastPos <= data.stop + 0.06 and firstPos >= data.start - 0.06 and firstPos <= data.stop + 0.06
		local okStop = data.dur > 0.7 or ended -- a short sound must stop BY ITSELF at the end of its segment (no bleeding into the next sound)
		if maxLoud > 0 and okPos and okStop then
			pass += 1
		else
			table.insert(bad, ("%s: peak loudness %.0f, first position %.3f last %.3f (segment %.3f..%.3f), self-stopped=%s"):format(name, maxLoud, firstPos, lastPos, data.start, data.stop, tostring(ended)))
		end
		task.wait(0.08)
	end
	return pass, bad
end

return SFX
