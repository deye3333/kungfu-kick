-- batch TX1: switches every SurfaceAppearance of the place from one brick texture set to the other (run in Edit, command bar or
-- Studio MCP). TARGET = "v2" (new studs) or "v1" (back to the old look). Only the three images that differ are touched (stud colour,
-- checker colour, normal); the roughness map is shared. Prints how many maps were changed per service. Keep Features.BrickTex
-- (src\shared\Features.lua) on the same name so the build tools use the same set.
local TARGET = "v2"

assert(game.PlaceId == 139201773593979, "wrong place")
local BrickTex = require(game:GetService("ReplicatedStorage").KKE.BrickTex)
local to = BrickTex.sets[TARGET]
assert(to, "unknown set " .. TARGET)
local map = {} -- id of any other set -> id of the target set
for name, set in pairs(BrickTex.sets) do
	if name ~= TARGET then
		for _, key in ipairs({ "stud", "chk4", "normal" }) do
			map[string.match(set[key], "%d+$")] = to[key]
		end
	end
end
local changed, left, n = {}, {}, 0
for _, svc in ipairs(game:GetChildren()) do
	local ok, list = pcall(function()
		return svc:GetDescendants()
	end)
	if ok then
		for _, d in ipairs(list) do
			n += 1
			if n % 20000 == 0 then
				task.wait()
			end
			if d:IsA("SurfaceAppearance") then
				for _, prop in ipairs({ "ColorMap", "NormalMap" }) do
					local id = string.match((d :: any)[prop], "%d+$")
					if id and map[id] then
						(d :: any)[prop] = map[id]
						changed[svc.Name] = (changed[svc.Name] or 0) + 1
					end
				end
				for _, key in ipairs({ "stud", "chk4", "normal" }) do
					local id = string.match(to[key], "%d+$")
					if string.match(d.ColorMap, "%d+$") == id or string.match(d.NormalMap, "%d+$") == id then
						left[svc.Name .. " " .. key] = (left[svc.Name .. " " .. key] or 0) + 1
					end
				end
			end
		end
	end
end
local out = { "[SwitchBrickTex] target " .. TARGET }
for k, v in pairs(changed) do
	table.insert(out, "changed " .. k .. " = " .. v)
end
for k, v in pairs(left) do
	table.insert(out, "now on target: " .. k .. " = " .. v)
end
print(table.concat(out, " | "))
return table.concat(out, "\n")
