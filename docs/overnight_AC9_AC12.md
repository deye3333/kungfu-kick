# Overnight brief AC9 to AC12 + final check (received 2026-12-01T19:13:45Z, copied verbatim from the coordinator's note)

ĐỢT AC9 TỚI AC12 + SOÁT CUỐI, chạy liền một mạch qua đêm, Kungfu Kick Evolution. Anh Nhật đang ngủ (01:57 ngày 02/12: "giờ a đi ngủ, em hãy tự làm mọi thứ và mai sáng a sẽ vào kiểm tra lại"; 01:42 "Tìm 1 style art nào đó và làm mọi thứ đồng nhất với nó", chọn "Stylized & Cartoon"). Không hỏi anh, tự chọn hợp lý, ghi lựa chọn vào báo cáo. Làm liền AC9, AC10, AC11, AC12 rồi soát cuối, KHÔNG chờ em giữa các đợt. Chỉ nhắn em MỘT lần khi xong hết (hoặc khi bị chặn hẳn không làm tiếp được).

BƯỚC 0: chép nguyên văn tin này vào F:\KungfuKick\docs\overnight_AC9_AC12.md; đầu mỗi đợt đọc lại file đó (phòng khi ngữ cảnh bị rút gọn). Sau mỗi đợt ghi 3 tới 5 dòng tiến độ vào F:\KungfuKick\docs\overnight_log.md.

LUẬT (giữ nguyên)
- Chỉ place KUNGFU KICK (PlaceId 139201773593979); kiểm PlaceId trước khi ghi. Không động vào Frogloria.
- KHÔNG Save, KHÔNG Publish, KHÔNG đổi Game Settings (anh chưa gõ cho phép). Không dừng Play do anh bật.
- Sao lưu src trước mỗi đợt vào F:\KungfuKick\backup\: src_v3o_20261202 (AC9), src_v3p_20261202 (AC10), src_v3q_20261202 (AC11), src_v3r_20261202 (AC12).
- Hình làm ở Blender bằng kk3_kit.py, không dựng block Roblox. Upload được (anh cho phép 19:22 ngày 01/12), không upload animation. Giữ id cũ trong config (OldAssetId hoặc chú thích) để quay lại được.
- Chữ game và tên biến tiếng Anh. Server-authoritative; nếu có remote mới thì kiểm kiểu, phạm vi, tần suất.
- Mỗi món tối đa 2 vòng tự sửa. Mỗi đợt tối đa 4 ảnh; soát cuối tối đa 6 ảnh.
- Tam giác: mỗi món tối đa 4.000 (tính cả viền); vật lặp nhiều (khán giả, cây, cờ, cọc) tối đa 600 mỗi bản.
- Giữ nguyên vị trí, cỡ vùng tương tác, va chạm và mọi số gameplay, kinh tế; chỉ thay hình (trừ ba phần AC7 ở dưới).

CHỈNH STYLE v1.1 (rút từ báo cáo AC8, áp từ giờ)
- Viền mực tính theo cỡ THẬT sau khi scale: vật dưới 3 stud dày 0,05; 3 tới 12 stud dày 0,08 tới 0,12; công trình trên 12 stud dày 0,15 tới 0,2. Làm lại viền các nhà đang scale 55% (hiện chỉ khoảng 0,07) cho đạt 0,15.
- Bloom Intensity 0,45, Size 24, Threshold 1,5. Cửa sổ nhà không dùng Neon nữa: SmoothPlastic vàng kem #FFE9A8 (cảnh ban ngày). Neon chỉ cho viền tương tác và lõi nhỏ của đèn lồng.
- Nền: nền chung là cỏ #5FCB45 / #52BC3B sọc rộng khoảng 8 stud; đường cát #F0C27A / #E3AE62 chỉ ở lối đi trước hàng sân (apron và dải đi bộ) và sân làng quanh nhà; mặt 5 sân mini cỏ sáng #6AD94F / #5CCB43 có sọc, vạch phấn #F7FFF2 (biên, giữa sân, vòng giữa, vòng cấm). Nếu AC8 đã phủ cát cả khu thì sửa lại đúng như vậy.

AC9: XONG KHU BẮT ĐẦU + BA PHẦN AC7 (sao lưu src_v3o_20261202)
1. Ba phần AC7 (đặc tả như AC8):
   a. HUD rút gọn: tag "HideInKick" cho các khung HUD cấp trên, trừ Lực và thanh lực. Vào thế sút thì ẩn (0,15 giây), hiện lại khi đóng màn Phát hiện hoặc bước ra khỏi Kick Zone. Không sửa logic bên trong nút. Thử lại mọi nút sau khi hiện.
   b. Sau chớp trắng: camera cắt sang góc cố định nhìn sân của mình từ dải trống; cầu thủ mới bật lên ở ô của nó kèm cụm bụi 3D và chữ "NEW!" trong 1,2 giây, rồi camera tween về nhân vật (nhân vật vẫn đứng ở Kick Zone, không dịch chuyển). Chạm để bỏ qua. Cầu thủ vào ghế dự bị thì không cắt camera, chỉ hiện "Added to bench (n/16)". Chạy ở client theo sự kiện server đã có, không thêm remote nếu không cần.
   c. Icon bàn tay cho nút x2: dựng ở Blender theo style v1 (bàn tay trắng, viền mực, khối tròn), render PNG nền trong, upload, thay chữ TAP.
2. Đổi sang style v1 các món còn lại của khu bắt đầu: rào 5 sân mini (cột, thanh ngang, trụ cổng có quả cầu vàng), khung thành mini, khán đài nhỏ của sân (nếu có), Coach (đồ võ cam, đai đen, băng trán trắng làm bằng mesh Blender gắn vào thân R15; giữ thân, animation và vùng tương tác), đĩa nâng bậc, bóng tập bậc 1 tới 3, bảng chủ sân, món nào còn sót.
3. Áp STYLE v1.1 ở trên (viền nhà, Bloom, cửa sổ, nền).
4. Thử: selftest, data test, một lượt Play ngắn (tự bật, tự dừng): tập, bán, nâng bậc, sút một cú tới màn Phát hiện; thử cắt camera và ghế dự bị bằng lệnh thử nếu dựng được tình huống.

AC10: LÀN SÚT, 10 VÙNG CLB, THE WALL (sao lưu src_v3p_20261202)
- Cỏ làn sọc ngang theo chiều sút (#5FCB45 / #52BC3B, mỗi sọc 10 m), vạch phấn hai mép và vạch mốc mỗi 10 m. Kick Zone giữ 100 x 10 stud ở giữa.
- Bờ đất hai bên làn (đang là asset 133299119916359), khán đài, cờ, cây, cọc mốc (x ±57,5): dựng lại theo style v1, cùng vị trí và va chạm.
- 10 cổng vùng CLB: cổng hoạt hình (cột tròn, xà cong, bảng tên CLB, màu CLB lấy từ config hiện có). Tên CLB giữ nguyên (tên tự đặt, không tên thật, không logo).
- Cảnh vùng (asset 84188363229579 và các mẫu cảnh của 10 vùng): dựng lại theo style v1, giữ pool hiện có (tối đa 2 bản dự phòng, đỉnh Instance không vượt 478).
- The Wall (tường xa không vỡ): khối gạch hoạt hình to, gạch #F28A52 / #E2733F, vữa #FFE9C9, viền mực 0,2, mép trên bo tròn; giữ đúng vị trí và va chạm.
- Thử: một cú sút xa, nhìn bóng bay qua 2 tới 3 vùng; kiểm cọc mốc, cổng, The Wall đúng chỗ.

AC11: TƯỜNG VÀ BÓNG TẬP BẬC 4 TỚI 13 + VFX (sao lưu src_v3q_20261202)
- Tường tập bậc 4 tới 13 và bóng tập đủ 13 bậc theo style v1, mỗi bậc khác rõ (màu, hoa văn khối, cỡ), cùng cỡ chân và vị trí như bậc 1 tới 3 của AC8; gộp vào KK3_Walls hoặc gói mới.
- VFX theo style v1: cú sút (vệt gió khối, vòng bụi), bóng chạm đất, bóng chạm The Wall, cú Perfect, nâng bậc, bán cầu thủ, Lên đai. Dùng mesh khối tròn màu bảng style (bụi tròn, sao 5 cánh có khối, vệt gió cong), không hình phẳng 2D, nhịp khớp animation đang có; giảm bớt khi bật Giảm chuyển động.
- Thử: một lượt Play tập bậc 1, nâng lên bậc 4 bằng lệnh thử, sút có Perfect.

AC12: UI VÀ ICON THEO STYLE v1 (sao lưu src_v3r_20261202)
- Lưu ý: anh từng dặn UI mới chỉ vào Studio khi anh quyết định. Vì vậy làm UI mới thành một lớp giao diện có công tắc: module UITheme có "Cartoon" (mặc định để anh xem sáng nay) và "Classic" (giao diện hiện tại), đổi bằng một dòng config, KHÔNG xoá giao diện cũ.
- Kiểu Cartoon: khung nền kem #FFF8EA, UIStroke mực #14112B dày 4 px, bo góc 20 tới 24 px, bóng khối màu mực lệch xuống 6 tới 7 px; chữ LuckiestGuy cho tiêu đề, số và nút, FredokaOne cho chữ thường; chữ trắng viền mực 2 tới 3 px; nút chuyển sắc dọc, vệt sáng phía trên, vệt tối phía dưới: nút chính vàng #FFE27A tới #FFC83D (KICK!), hồng #FF8AA8 tới #FF4F8B (STOP TRAINING), xanh lá cho mua; thanh tiến trình nền #2A2440, phần đầy #7FF6FF tới #22C8E8; số Cash xanh lá #7CF29A, Lực xanh lơ #6FE3FF; nút nảy khi hiện và khi bấm (TweenService Back Out 0,12 tới 0,18 giây), tắt khi bật Giảm chuyển động.
- Dựng lại 20 icon (ảnh ghép 5 x 4, giữ thứ tự để IconData.lua không đổi) và 4 icon (bánh răng, bàn tay, loa, tick) theo style v1: khối tròn, viền mực #14112B, tô dốc; render từ Blender, upload, thay id, giữ id cũ.
- Thử: mở từng bảng (Võ đường, Tiệm, Sổ tay, Đội hình, Đền Lên đai, Cài đặt, hướng dẫn), bấm thử nút, đổi công tắc sang Classic rồi về Cartoon xem có lỗi không.

SOÁT CUỐI
- Tìm mọi MeshPart, Part nhìn thấy chưa theo style v1 (id không thuộc bộ KK3 mới); đổi nếu kịp, không thì liệt kê.
- Số đo: tổng tam giác workspace, số MeshPart, số Instance, bộ nhớ (Stats:GetTotalMemoryUsageMb), số Part có va chạm; so với trước AC8 nếu có số.
- Soát code mới (camera, HUD, UITheme, VFX): rò kết nối, vòng lặp mỗi khung, remote mới (nếu có) đã kiểm chưa.
- selftest, data test, một lượt Play trọn vòng (tập, bán, nâng bậc, sút, Phát hiện, mở các bảng), Output không lỗi; src khớp place.
- Ảnh (tối đa 6): toàn khu bắt đầu nhìn từ trên cao, cụm trước cổng sân 1, Coach và Shop, làn và một cổng vùng, The Wall, khoảnh khắc sút có HUD rút gọn.

BÁO LẠI MỘT LẦN khi xong hết, tiếng Việt, ngắn: mỗi đợt 3 tới 6 dòng (đã làm, asset id mới, cái chưa đạt), số đo soát cuối, lựa chọn em tự quyết, việc anh cần làm. Nếu tới 07:00 giờ máy vẫn chưa xong thì dừng ở điểm ổn định gần nhất (Output không lỗi, src khớp place) và báo phần đã xong.
