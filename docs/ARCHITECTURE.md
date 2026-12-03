# Kiến trúc Kungfu Kick Evolution (bản đồ code)

Tài liệu này là bản đồ để tìm đúng file trước khi sửa. Luật game, số liệu và thiết kế nằm ở `docs/GDD_master_1202.md`; cách bật Rojo ở `docs/ROJO.md`; quy trình làm việc và kiểm tra trước khi Publish ở `docs/WORKFLOW.md`.

## 1. Ba gốc code (Rojo 7.7, đồng bộ một chiều file -> Studio)

| Thư mục | Vào Studio | Vai trò |
|---|---|---|
| `src/shared` | `ReplicatedStorage.KKE` | Số liệu và luật dùng chung: `Econ`, `Balance`, `KickSim`, `FlightModel`, `SecretShot`, `TeamConfig`, `Features`, dữ liệu sinh từ Blender/JSON (`*Data.lua`) |
| `src/server` | `ServerScriptService.KKEServer` | Mọi thứ có quyền: tiền, profile, lưu dữ liệu, kiểm tra cú đá, cửa hàng, đội, Belt Up |
| `src/client` | `StarterPlayer.StarterPlayerScripts.KKEClient` | Input, UI, camera, hoạt cảnh cú đá, VFX, âm thanh |

Mọi node có `$ignoreUnknownInstances`, nên map, mesh, lighting và `_Vendor` trong place không do Rojo quản lý. Sửa script ở file, không sửa trong Studio (Studio không ghi ngược ra file).

## 2. Vòng đá (server quyết định kết quả)

1. Client gọi `RequestKick` (RemoteFunction): server cho một `seed` và chuyển state sang `charging`.
2. Người chơi nhả nút, client gọi `ReleaseKick(clientTime)`: server chỉ nhận thời điểm client trong khoảng `Balance.Rhythm.PingGrace` (±0,08 s) quanh giờ của server, rồi tự tính `KickSim.resolveKick` + `FlightModel.show`. Tiền thắng được giữ ở trạng thái chờ.
3. Client diễn hoạt cảnh (KickAnim, BallSim, VFX) rồi bắn `ReportKick` khi bóng dừng. Server cộng tiền lúc đó; vòng an toàn 4 Hz tự chốt nếu client im lặng.

Kết quả (quãng đường, tiền, Secret Shot) không bao giờ lấy từ client. Client chỉ gửi thời điểm nhả nút.

## 3. Dữ liệu người chơi

- `ProfileSchema`: dạng lưu (DataStore `KK_Profile_v1`), bảng mặc định, migrate theo `v` (hiện là 6), kẹp mọi số khi load. Thêm trường mới thì tăng `ProfileSchema.Version` và thêm một bước `MIGRATE`.
- `DataService`: `UpdateAsync`, khóa phiên 180 s, thử lại khi lỗi.
- `PlayerData`: tự lưu mỗi 60 s, lưu khi rời game, `BindToClose` chờ tối đa 25 s. Remote `Welcome` chỉ đi từ server xuống.
- `Profile`: bảng trong bộ nhớ khi đang chơi (tiền, level, đội, belt...).
- `DataMock` / `DataTest`: chạy thử lớp dữ liệu trong Studio (`/kk data test`).

## 4. Remote (server tạo trong `Remotes`)

| Remote | Loại | File server |
|---|---|---|
| `RequestKick`, `ReleaseKick` | RemoteFunction | `init.server.lua` |
| `ReportKick` | RemoteEvent | `init.server.lua` |
| `ShopAction` | RemoteFunction | `Shop.lua` |
| `UpgradeAction`, `CoachInfo` | RemoteFunction | `Upgrades.lua` |
| `TeamAction` / `TeamState` | RemoteFunction / RemoteEvent | `Team.lua` |
| `RebirthAction`, `RebirthInfo` | RemoteFunction | `Rebirth.lua` |
| `TrainingAction`, `TrainingTap` | RemoteFunction, RemoteEvent | `Training.lua` |
| `TutorialAction` | RemoteFunction | `Tutorial.lua` |
| `SettingsAction` | RemoteFunction | `Settings.lua` |
| `KickSpotAction` | RemoteFunction | `KickSpots.lua` |
| `Notice`, `Welcome`, `DevNote` | RemoteEvent (chỉ server -> client) | `Notices.lua`, `PlayerData.lua`, `DevCommands.lua` |
| `SecretNote` | RemoteEvent, không còn bắn | `init.server.lua` (còn giữ vì `SecretShotFX` client vẫn chờ nó) |

Quy tắc khi thêm remote: server kiểm `typeof` từng tham số, giới hạn tần suất, kiểm trạng thái (ví dụ `p.busy`) và không tin số do client gửi. Client gọi `InvokeServer` trong `pcall` để server lỗi không làm hỏng luồng UI.

## 5. Feature flag

`src/shared/Features.lua` có các cờ bật/tắt tính năng (EndlessLane, SecretShots, reveal...). Tắt một cờ phải đưa game về hành vi cũ, không cần sửa code khác.

## 6. Nhân vật và hoạt cảnh

NPC là mesh neo (Anchored), không Humanoid, di chuyển bằng `workspace:BulkMoveTo`. Cú đá ghi thẳng `Motor6D.Transform` từ dữ liệu sinh sẵn (`KickData*.lua`, `TrainData.lua`, `SecretCutData.lua`).

## 7. File sinh tự động (đừng sửa tay)

| File trong `src` | Sinh từ |
|---|---|
| `client/KickData*.lua`, `TrainData.lua`, `SecretCutData.lua` | script Python trong `blender/` |
| `client/SoundData.lua` | `audio/manifest.json` + `tools/build_sounddata.py` |
| `shared/MapData.lua`, `ItemData.lua`, `WallData.lua`, `CrowdData.lua`, `PowerData.lua` | JSON trong `roblox_assets/` |
| `client/RevealV2Data.lua`, `RevealV2Obj*.lua` | `tools/build_reveal_v2_data.py` |

File nhị phân (.blend, .fbx, .wav, .png) không vào git; script và JSON sinh ra code thì có.

## 8. Công cụ

- Lint: `selene src` (cấu hình `selene.toml`, chuẩn `roblox`).
- Kiểm kiểu: `powershell -ExecutionPolicy Bypass -File tools/typecheck.ps1` (luau-lsp + sourcemap Rojo; lần đầu tải định nghĩa kiểu Roblox vào `.luau-defs/`).
- Lệnh dev trong chat: `/kk ...` (`DevCommands.lua`). Lệnh đổi dữ liệu đã lưu (cash, gems, lv, belt...) chỉ chạy trong Studio, trừ khi bật `LIVE_ECONOMY_CMDS`.

## 9. Việc còn treo (biết nhưng chưa dọn)

- `client/Ragdoll.lua` không còn ai `require`.
- `init.server.lua` vẫn dựng `NpcTemplate` vì `init.client.lua` còn `WaitForChild("NpcTemplate", 10)`; bỏ cả hai cùng lúc.
- Remote `SecretNote` không còn bắn; bỏ cùng phần chờ trong `SecretShotFX.init`.
- `wally.toml` khai báo ProfileStore nhưng code không dùng (lớp dữ liệu tự viết ở mục 3).
- Khoảng một nửa file chưa có `--!strict`; thêm dần sau khi `tools/typecheck.ps1` sạch lỗi ở file đó.
