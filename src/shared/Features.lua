--!strict
-- FEATURE SWITCHES (batch AD1). Systems that are parked for now: their code and saved data stay, a flag only hides them and makes the
-- server refuse their requests. Flip a flag back to true to bring the system back.
local Features = {}

Features.Rebirth = false -- Belt Up: shrine, its neon ring, the belt chip on the HUD, the "White Belt" overhead tag, the Belt Up panel and remote
Features.DecorHouses = false -- decoration buildings of the start area (houses, village gates, drums, dummies, weapon rack); the Coach Dojo and the Equipment shop stay

return Features
