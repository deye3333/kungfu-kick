--!strict
-- BRICK TEXTURES (batch TX1): the ONE place where the image ids of the brick look are written. Two sets with the same UV scheme
-- (UV = studs / 8): "v1" (soft studs, batch B1b) and "v2" (rounded square studs with a crisp bevel, tools\tex2.py). The roughness
-- map is shared. Features.BrickTex picks the set; every build tool (tools\Build*.lua) reads BrickTex.current().
-- Switching the place from one set to the other: tools\SwitchBrickTex.lua (run in Edit).
local Features = require(script.Parent.Features)

local BrickTex = {}

export type Set = { stud: string, chk4: string, normal: string, rough: string }

local ROUGH = "rbxassetid://115027790081037"

BrickTex.sets = {
	v1 = { stud = "rbxassetid://86702431349468", chk4 = "rbxassetid://74243139103391", normal = "rbxassetid://114108310014090", rough = ROUGH },
	v2 = { stud = "rbxassetid://124192137178444", chk4 = "rbxassetid://82827899277134", normal = "rbxassetid://114584826127654", rough = ROUGH },
} :: { [string]: Set }

-- name of the set in use; an unknown name falls back to "v1"
function BrickTex.name(): string
	local n = (Features :: any).BrickTex
	return if typeof(n) == "string" and BrickTex.sets[n] then n else "v1"
end

function BrickTex.current(): Set
	return BrickTex.sets[BrickTex.name()]
end

return BrickTex
