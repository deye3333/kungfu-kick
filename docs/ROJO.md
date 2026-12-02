# Rojo cho Kungfu Kick (chỉ quản lý CODE)

Đã cài: Rojo CLI 7.7.1 tại `F:\RobloxTools\rojo\rojo.exe`; plugin Rojo tại `%LOCALAPPDATA%\Roblox\Plugins\Rojo.rbxm` (khởi động lại Studio để plugin hiện).
`default.project.json` chỉ map 3 chỗ: `ReplicatedStorage.KKE` <- src/shared, `ServerScriptService.KKEServer` <- src/server, `StarterPlayer.StarterPlayerScripts.KKEClient` <- src/client.
Mọi node có `$ignoreUnknownInstances`, nên map, mesh (KKE.Meshes/MapMeshes/ItemMeshes), lighting, `_Vendor`, EasyVFX trong place KHÔNG bị đụng.
Lúc chuẩn bị, size từng script trong place trùng 100% với `src` (không có script nào chỉ nằm trong place, trừ FastCast ở `_Vendor` và EasyVFX_Authoring, đều không quản lý bằng Rojo).

## Bật lần đầu (làm khi không còn thread nào sửa script trong Studio)
1. Chạy 1 lần: `powershell -File F:\KungfuKick\tools\rojo_migrate.ps1` (đổi tên KKEClient.client.lua -> init.client.lua và KKEServer.server.lua -> init.server.lua; sau đó make_sync.ps1/SyncAll.lua không dùng nữa).
2. Chạy server: `F:\RobloxTools\rojo\rojo.exe serve` (trong F:\KungfuKick).
3. Studio mở place KUNGFU KICK, tab Plugins > Rojo > Connect (localhost:34872). Rojo hiện bảng diff, kiểm tra rồi Accept.
4. Từ đó sửa file trong src là Studio cập nhật ngay. Sửa script trong Studio thì không tự về file, nên chỉ sửa ở file.

## Lưu ý
- Studio không được sửa script song song với file, kẻo bị ghi đè.
- Place vẫn phải Save/Publish thủ công như cũ.
