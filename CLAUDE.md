# Kungfu Kick

## Bộ nhớ dài hạn (vault obsidian-mind tại F:\ObsidianMind)

Vault dùng chung cho mọi game Roblox của anh Nhật, truy cập qua MCP server `om`.

- Đầu mỗi phiên làm việc, gọi `recall` để lấy bài học đã lưu cho repo này trước khi đề xuất thiết kế hoặc sửa hệ thống lớn.
- Trước khi làm lại thứ có vẻ đã từng bị loại bỏ, dùng `search` để kiểm tra vault xem đã có quyết định trước đó chưa.
- Khi rút ra bài học còn đúng ở game khác (lỗi hay gặp, quy ước, quyết định thiết kế), dùng `remember`.
- Cuối việc lớn, dùng `record_work` để ghi lại đã làm gì ở Kungfu Kick.
- Không Save/Publish place Roblox khi chưa hỏi anh Nhật.

## Tài liệu

Bản đồ code (remote, vòng đá, dữ liệu, file sinh tự động): `docs/ARCHITECTURE.md`. Chuẩn code và checklist trước khi Publish: `docs/WORKFLOW.md`.

## Lint

Trước khi báo xong việc sửa `src`, chạy selene: `& "$env:USERPROFILE\.rokit\bin\selene.exe" src` và không để thêm lỗi mới. Không chạy StyLua hàng loạt lên `src` khi chưa hỏi anh Nhật.
