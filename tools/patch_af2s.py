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
    patch(SRC + "client\\SFX.lua", [
        ("--   * 54 sounds live in 4 combined PACKS (pack_kick / wall / reveal / ui); each sound is a [start, stop] segment of its pack.\n",
         "--   * 57 sounds live in 5 combined PACKS (pack_kick / wall / reveal / ui / impact); each sound is a [start, stop] segment of its pack.\n"
         "--   * pack_impact (batch AF2s: ground impact levels 3, 4, 5) is OPTIONAL: while it is not loaded (audio still in review) SFX.ground\n"
         "--     plays the three wall sounds it replaced, and the game does not wait for it to become Ready.\n"),
        ("local POOL = { pack_kick = 4, pack_wall = 8, pack_reveal = 4, pack_ui = 5 }\n",
         "local POOL = { pack_kick = 4, pack_wall = 8, pack_reveal = 4, pack_ui = 5, pack_impact = 3 }\n"
         "local OPTIONAL = { pack_impact = true } -- packs the game does not wait for; their sounds have a fallback\n"
         "-- ground impact by level: { the sound of pack_impact, the wall sound used while pack_impact is not loaded }\n"
         "local GROUND = { [3] = { \"impact_l3\", \"crack_brick\" }, [4] = { \"impact_l4\", \"break_brick\" }, [5] = { \"impact_l5\", \"boss_break\" } }\n"),
        ("-- record the frame of the ball-contact event and of the kick sound's Play call (\"same frame\" check)\n",
         "-- true when the pack of this sound has loaded (TimeLength known)\n"
         "function SFX.loaded(name: string): boolean\n"
         "\tlocal data = SoundData.Sounds[name]\n"
         "\tlocal list = if data then pools[data.pack] else nil\n"
         "\treturn list ~= nil and list[1].sound.TimeLength > 0\n"
         "end\n\n"
         "-- ground impact of level 3, 4 or 5 (called by ImpactFX on the frame the ball touches the ground): volume and pitch variation come from\n"
         "-- the manifest. pack_impact not loaded: the old wall sound instead, never silence. Records event frame and Play frame like SFX.impact.\n"
         "function SFX.ground(level: number): Sound?\n"
         "\tlocal pair = GROUND[math.clamp(math.floor(level), 3, 5)]\n"
         "\tlocal eventFrame = frame\n"
         "\tlocal fallback = not SFX.loaded(pair[1])\n"
         "\tlocal name = if fallback then pair[2] else pair[1]\n"
         "\tlocal s = SFX.play(name, if fallback then { gain = 0.9 } else nil)\n"
         "\tPlayers.LocalPlayer:SetAttribute(\"KKE_SfxGround\", (\"%d|%s|%d|%d|%s\"):format(level, name, eventFrame, if s then frame else -1, if fallback then \"fallback\" else \"pack\"))\n"
         "\treturn s\n"
         "end\n\n"
         "-- record the frame of the ball-contact event and of the kick sound's Play call (\"same frame\" check)\n"),
        ("\tlocal all: { Instance } = {}\n",
         "\tlocal all: { Instance } = {}\n\tlocal need: { Sound } = {} -- the ones Ready waits for\n"),
        ("\t\t\tlist[i] = { sound = s, stopAt = 0, token = 0, name = \"\" }\n\t\t\ttable.insert(all, s)\n",
         "\t\t\tlist[i] = { sound = s, stopAt = 0, token = 0, name = \"\" }\n\t\t\ttable.insert(all, s)\n"
         "\t\t\tif not OPTIONAL[pack] then\n\t\t\t\ttable.insert(need, s)\n\t\t\tend\n"),
        ("\t\tloops[name] = { sound = s, vol = 0, speed = 1, on = false }\n\t\ttable.insert(all, s)\n",
         "\t\tloops[name] = { sound = s, vol = 0, speed = 1, on = false }\n\t\ttable.insert(all, s)\n\t\ttable.insert(need, s)\n"),
        ("\ttask.spawn(function() -- preload the 7 assets on a separate thread, without blocking gameplay\n",
         "\ttask.spawn(function() -- preload the 8 assets on a separate thread, without blocking gameplay\n"),
        ("\t\t\tfor _, s in ipairs(all) do\n\t\t\t\tif (s :: Sound).TimeLength <= 0 then\n",
         "\t\t\tfor _, s in ipairs(need) do\n\t\t\t\tif s.TimeLength <= 0 then\n"),
        ("\t\t\tif line:find(\"NOT LOADED\") then\n",
         "\t\t\tif line:find(\"NOT LOADED\") and not line:find(\"optional\") then\n"),
        ("-- status of the 7 assets: name, id, measured TimeLength versus the manifest\n",
         "-- status of the 8 assets: name, id, measured TimeLength versus the manifest\n"),
        ("\tlocal function line(name: string, s: Sound, want: number, id: number)\n"
         "\t\tlocal len = s.TimeLength\n"
         "\t\tlocal state = if len <= 0 then \"NOT LOADED\" elseif",
         "\tlocal function line(name: string, s: Sound, want: number, id: number)\n"
         "\t\tlocal len = s.TimeLength\n"
         "\t\tlocal state = if len <= 0 then (if OPTIONAL[name] then \"NOT LOADED (optional: fallback sounds in use)\" else \"NOT LOADED\") elseif"),
        ("-- /kk sfx test: plays the 54 sounds one by one;",
         "-- /kk sfx test: plays every sound one by one (the sounds of an optional pack that is not loaded are skipped and counted as passed);"),
        ("\t\tlocal data = SoundData.Sounds[name]\n\t\tlastPlay[name] = 0\n\t\twallCount = 0\n\t\tlocal s = SFX.play(name, { wallFree = true })\n",
         "\t\tlocal data = SoundData.Sounds[name]\n"
         "\t\tif OPTIONAL[data.pack] and not SFX.loaded(name) then\n\t\t\tpass += 1\n\t\t\tcontinue\n\t\tend\n"
         "\t\tlastPlay[name] = 0\n\t\twallCount = 0\n\t\tlocal s = SFX.play(name, { wallFree = true })\n"),
    ]),
    patch(SRC + "client\\init.client.lua", [
        ("-- batch AF2: ground impact by strength. Sound: the existing brick sounds on the strong levels (there is no dedicated big boom yet)\n",
         "-- batch AF2 / AF2s: ground impact by strength. Sound: impact_l3 / l4 / l5 of pack_impact on the contact frame (SFX.ground; the old wall\n"
         "-- sounds while that pack is not loaded). Levels 1 and 2 keep ball_land only.\n"),
        ("\tif level >= 5 then\n\t\tSFX.play(\"boss_break\", { gain = 0.9 })\n\telseif level == 4 then\n\t\tSFX.play(\"break_brick\", { gain = 0.9 })\n"
         "\telseif level == 3 then\n\t\tSFX.play(\"crack_brick\", { gain = 0.9 })\n\tend\n",
         "\tif level >= 3 then\n\t\tSFX.ground(level)\n\tend\n"),
    ]),
]
for p, s in out:
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p)
