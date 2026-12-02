-- NẠP TOÀN BỘ CODE từ F:\KungfuKick\src vào place KUNGFU KICK (chế độ Edit).
-- Bước 1 (PowerShell):  powershell -File F:\KungfuKick\tools\make_sync.ps1      (không đối số = mọi file)
-- Bước 2: dán file này vào Command Bar của Studio rồi Enter.
-- Quy ước: client/X.lua -> StarterPlayerScripts.KKEClient.X ; server/X.lua -> ServerScriptService.KKEServer.X ; shared/X.lua -> ReplicatedStorage.KKE.X
-- (KKEClient.client và KKEServer.server là chính LocalScript / Script đó). Thiếu ModuleScript thì tự tạo.
-- Place mới tinh thì cần có sẵn: LocalScript "KKEClient" trong StarterPlayerScripts, Script "KKEServer" trong ServerScriptService,
-- Folder "KKE" trong ReplicatedStorage; rồi chạy tools\BuildPlace.lua để có mesh mẫu và ánh sáng.
assert(game.PlaceId == 139201773593979, "sai place: " .. tostring(game.PlaceId))
local RS, SSS, SP = game:GetService("ReplicatedStorage"), game:GetService("ServerScriptService"), game:GetService("StarterPlayer")
local roots = { client = SP.StarterPlayerScripts.KKEClient, server = SSS.KKEServer, shared = RS.KKE }
local n, bad, changed = 0, {}, {}
for _, o in ipairs(game:GetObjects("rbxasset://kke_sync/sync.rbxmx")) do
	local dir, name = o.Name:match("^(%w+)/(.+)%.lua$")
	local root = roots[dir]
	local isMain = name == "KKEClient.client" or name == "KKEServer.server"
	local target = if isMain then root else root:FindFirstChild(name)
	if not target then
		target = Instance.new("ModuleScript")
		target.Name = name
		target.Parent = root
	end
	if target.Source ~= o.Source then
		target.Source = o.Source
		table.insert(changed, name)
	end
	local f, err = loadstring(o.Source)
	if not f then
		table.insert(bad, name .. ": " .. tostring(err))
	end
	n += 1
end
game:GetService("ChangeHistoryService"):SetWaypoint("KKE SyncAll")
print(("[SyncAll] %d file; đổi: %s; lỗi: %s"):format(n, table.concat(changed, ", "), table.concat(bad, " | ")))
