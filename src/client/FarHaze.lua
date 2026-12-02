--!strict
-- FAR HAZE (batch F1, Features.FarHaze). The far end of the lane and the far part of the grass fade into haze of the sky colour, so the
-- place where the scenery ends is not seen. Only the Atmosphere of Lighting is touched, and only while the game runs on this device
-- (the Lighting saved in the place stays as it is): Density, Haze, Color, Decay. Brightness, ambient light, colour grade, bloom and the
-- time of day are not changed.
local Lighting = game:GetService("Lighting")
local Features = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE"):WaitForChild("Features"))

local FarHaze = {}

FarHaze.Density = 0.3 -- the place has 0.2
FarHaze.Haze = 0.8 -- the place has 0

function FarHaze.init()
	if (Features :: any).FarHaze ~= true then
		return
	end
	local a = Lighting:FindFirstChildOfClass("Atmosphere")
	if not a then
		return
	end
	a.Density = FarHaze.Density
	a.Haze = FarHaze.Haze
	a.Decay = a.Color -- the haze takes the colour the place gives the sky
end

return FarHaze
