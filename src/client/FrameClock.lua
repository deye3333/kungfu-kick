--!strict
-- FRAME CLOCK (batch AF5): ONE render step for everything the player sees in a kick. A kick loop calls FrameClock.wait() instead of
-- RenderStepped:Wait(); with Features.KickSync all waiting loops are resumed from the same bound render step (priority Camera + 1), in
-- the order they went to sleep, with the same dt. So the run-up, the hit-stop, the ball and the kick camera share one clock, the ball
-- is placed before the camera reads it, and the kick probe (priority Last + 1) sees the finished frame.
-- Without the flag it is RenderStepped:Wait() as before.
local RunService = game:GetService("RunService")
local Features = require(game:GetService("ReplicatedStorage"):WaitForChild("KKE").Features)

local FrameClock = {}

FrameClock.sync = Features.KickSync == true
FrameClock.MaxDt = 1 / 20 -- a hitch never moves the show by more than this in one frame
FrameClock.where = if FrameClock.sync then "BindToRenderStep priority 201 (Camera + 1)" else "RenderStepped event (thread resumed by RenderStepped:Wait)"

local waiting: { thread } = {}
local spare: { thread } = {}
local bound = false

local function step(dt: number)
	if #waiting == 0 then
		return
	end
	local list = waiting
	waiting, spare = spare, list
	for i = 1, #list do
		local co = list[i]
		list[i] = nil :: any
		task.spawn(co, dt)
	end
end

function FrameClock.wait(): number
	if not FrameClock.sync then
		return RunService.RenderStepped:Wait()
	end
	if not bound then
		bound = true
		RunService:BindToRenderStep("KKEFrameClock", Enum.RenderPriority.Camera.Value + 1, step)
	end
	table.insert(waiting, coroutine.running())
	return math.min(coroutine.yield(), FrameClock.MaxDt)
end

return FrameClock
