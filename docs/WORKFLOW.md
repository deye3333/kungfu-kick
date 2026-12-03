# Quy trình làm việc và kiểm tra trước khi Publish

Bản đồ code: `docs/ARCHITECTURE.md`. Luật riêng cho AI (Save/Publish, Blender, lint): `CLAUDE.md`.

## Chuẩn code

- File mới bắt đầu bằng `--!strict`. File cũ thêm `--!strict` khi `tools/typecheck.ps1` báo sạch lỗi ở file đó (chỉ ảnh hưởng kiểm tra kiểu, không đổi cách game chạy).
- Tên: `PascalCase` cho module/Instance/remote, `camelCase` cho biến và hàm, `UPPER_SNAKE_CASE` cho hằng số.
- Server giữ mọi quyền: client chỉ gửi ý định (nút bấm, thời điểm), server tự tính kết quả và tiền.
- Mỗi remote mới: kiểm `typeof` từng tham số, giới hạn tần suất, kiểm trạng thái; client gọi `InvokeServer` trong `pcall`.
- VFX chỉ chạy ở client; server bắn tín hiệu, client dựng hiệu ứng và tự dọn (`Debris` hoặc pool).
- Tính năng mới đặt sau một cờ trong `src/shared/Features.lua` để tắt được ngay khi có lỗi.
- Thêm trường vào profile: tăng `ProfileSchema.Version`, thêm bước `MIGRATE`, thêm giá trị mặc định và kẹp số.

## Trước khi báo xong một việc sửa `src`

1. `selene src` không thêm cảnh báo mới.
2. `powershell -ExecutionPolicy Bypass -File tools/typecheck.ps1 <file đã sửa>` không thêm lỗi kiểu mới.
3. Playtest trong Studio đúng phần đã sửa, đọc Output không có lỗi đỏ.
4. Commit chỉ các file của việc đó (`git add <đường dẫn>`, không `git add -A` khi có việc khác đang dở).

## Checklist trước khi Publish

- [ ] Rojo đã đồng bộ bản mới nhất (bảng diff của plugin trống).
- [ ] `selene src` và `tools/typecheck.ps1` không có lỗi mới.
- [ ] Playtest 1 người: đá đủ 4 mức timing, mua nâng cấp, mua bóng/aura, Belt Up, tutorial từ đầu (`/kk tut reset`).
- [ ] Playtest nhiều người (Test > Clients and Servers, 2 đến 3 client): mỗi người có sân riêng, không thấy hoạt cảnh của nhau sai chỗ.
- [ ] `/kk data test` PASS trong Studio.
- [ ] Không còn cờ thử nghiệm bật nhầm trong `Features.lua`.
- [ ] Game Settings: Max Players = 5 (chỉ có 5 sân, `TeamConfig.MaxPlots`).
- [ ] Game Settings: Enable Studio Access to API Services đúng như ý (bật thì Studio ghi vào DataStore thật).
- [ ] Đo nhanh: MicroProfiler và bộ nhớ khi 5 người cùng đá, FPS trên máy yếu hoặc Device Emulator điện thoại.
- [ ] Save place, ghi bản Save vào log, rồi mới Publish.
- [ ] Sau Publish: vào server thật kiểm tra profile cũ load đúng (tiền, level, đội còn nguyên).
