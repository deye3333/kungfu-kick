--!strict
-- SECRET SHOT CUTSCENE (batch AF3s: frame only). SecretCutscene.play(tier, ctx) is called by client/init when the server's kick result carries
-- secretTier > 0, right after the release. ctx = { character: Model?, kickCFrame: CFrame?, outcome: any }.
-- It returns at once for now: batch AF3b fills in the cutscene after the owner has approved the motion in Blender. It must never yield longer
-- than the cutscene itself and never change the kick result.
local SecretCutscene = {}

export type Context = { character: Model?, kickCFrame: CFrame?, outcome: any }

-- returns the seconds the cutscene took (0 = nothing played)
function SecretCutscene.play(_tier: number, _ctx: Context): number
	return 0
end

return SecretCutscene
