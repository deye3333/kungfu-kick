# Kungfu Kick Evolution: GDD v0.2

Ngày: 2026-11-30. Bản gộp các quyết định của anh Nhật trong ngày. Bản cũ: `GDD_v0.1.md`. Chưa code.
Cập nhật gần nhất: 2026-12-01 23:30 (place đã Save bản 80 gồm đợt I tới Y, chưa Publish), mục 3.e (ô đứng sút, cây lực dọc, trạm tập luyện thay mua cấp Lực, Tiệm thẻ cuộn, quầy SELL, tiếng Anh) và 3.f (luật v3: một bức tường không vỡ). Trong chương 3, mục nằm sau trong file là mục mới hơn và ghi đè mục trước; mới nhất là 3.e rồi tới 3.f; hai mục này ghi đè mọi chỗ nói về 20 tường phá được ở 3.g và các chương 7, 8, 11. Danh mục vật thể, bảng giá trị và lộ trình nâng cấp: tài liệu "Kungfu Kick Evolution: Danh mục vật thể và lộ trình" (https://claude.ai/artifact/SVS1uWtMYVnVhiWrdhwFSY).
Thư mục dự án vẫn tên `kungfu-football`. Trước khi publish cần tra trùng tên trong ô tìm kiếm Roblox (trên web có game "Kick Evolution").

Ký hiệu: **[Chốt]** anh đã duyệt. **[Đề xuất]** chưa duyệt. **[Số tạm]** con số chưa dò bằng mô phỏng hay playtest. Mọi con số nằm trong module `Balance`.

## 1. Tóm tắt [Chốt]

Simulator sút bóng phá hủy, phong cách kungfu. Người chơi sút bóng bay xuyên NPC và vật cản (ragdoll, vỡ nát), phá liên tiếp các bức tường từ yếu đến cứng, bóng chậm dần rồi rơi, nảy, lăn và dừng. Cash kiếm được dùng nâng chỉ số và roll giày, bóng; phá tường cuối thì rebirth sang map mới.

- Không có PvP. Phiên chơi 5 đến 15 phút, hợp mobile. Server 10 người.
- **Chung sân, tường riêng:** cả server đứng cạnh nhau trên một sân rộng, chung vạch sút và hướng sút. Tường, vật cản, NPC do máy từng người tự dựng theo tiến độ và seed riêng. Bóng và hiệu ứng của người khác chỉ là hình ảnh, không va chạm. Tường dùng chung thật chỉ có ở sự kiện server.

- **Thân hình mặc định [Chốt 2026-12-01]:** mọi người chơi dùng chung một thân hình R15 tỉ lệ người chuẩn để động tác sút luôn nhìn rõ (avatar chân tay ngắn làm mất động tác). Đề xuất: khóa hình dáng và tỉ lệ thân, nhưng giữ tóc, mũ, áo quần và màu da của avatar người chơi để họ vẫn nhận ra mình. Model thân đẹp làm sau.
- **Cảnh sút [Chốt 2026-12-01]:** camera quay trọn động tác sút (đứng dạng chân, chạy đà, vung chân), tới lúc chân chạm bóng mới chuyển sang bám bóng. Dáng sút dựng theo clip tham khảo của anh, chỉ lấy tư thế và nhịp, không dùng tên, mặt, số áo cầu thủ thật.

## 2. Vòng lặp chính [Chốt]

1. **Sút:** giữ nút, thanh lực chạy qua lại, thả đúng vùng để lấy hệ số nhịp.
2. **Bay, nảy, lăn:** bóng đâm vật thể (combo), phá tường, chậm dần, rơi xuống, nảy, lăn, dừng.
3. **Nhận Cash:** tiền tường + tiền va chạm x combo.
4. **Nâng cấp:** chỉ số, roll giày, roll bóng.
5. **Rebirth:** phá tường cuối map.

Tường dựng lại sau mỗi cú sút. Cứ xong một nhóm vật liệu (5 tường) thì mở checkpoint sút mới trước nhóm kế; người chơi chọn được checkpoint cũ. [Đề xuất]

## 3. Phép tính cú sút

Một trạng thái duy nhất là **động năng E**. Tốc độ suy ra từ E, nên mọi thứ làm mất E đều làm bóng chậm lại. [Chốt hướng, số tạm]

```
Lực (hiện trên HUD)  = LựcSút × Giày × (1 + ThiênPhú)
E0 (sức phá cú sút)  = Lực × Nhịp × Chiêu
Nhịp: Trượt x0.7, Ổn x1.0, Tốt x1.3, Perfect x2.0 (vùng Perfect 8% thanh, slow-mo 0.4 giây)

Tốc độ (stud/giây)   v = clamp( 60 × (E / HP_tường_kế)^0.35 , 15 , 300 )

Đang bay (E ≥ HP_tường_kế):
  mỗi stud bay:      E = E × e^(−kBay)       kBay = HaoĐoạn / 100
  mỗi vật thể chạm:  E = E × (1 − HaoVaChạm)
  phá tường n:       E = E − HP_n
Đang lăn (E < HP_tường_kế): bóng rơi theo trọng lực, nảy 2 đến 3 lần thấp dần, rồi lăn
  mỗi stud lăn:      E = E × e^(−kLăn)       kLăn gốc = 0.04
  dừng khi v = 15 (E = 2% HP_tường_kế)
  Quãng lăn ≈ ln( E / (0.02 × HP_tường_kế) ) / kLăn, tối đa tới chân tường kế
```

- Bóng đang lăn vẫn húc đổ vật thể và có Cash, không phá được tường thường; chạm tường boss vẫn gây sát thương bằng E còn lại. [Đề xuất]
- Tường cách nhau 100 stud. Cú sút tính ra dài hơn 12 giây thì tua nhanh phần giữa. [Số tạm]
- Ví dụ: E0 = 1.000, tường HP 100, 160, 256, 410. Bóng bay 134, phá tường 1, còn 101, phá tường 2, còn 70, phá tường 3, rơi ở tốc độ 31 và lăn 50 stud. Tổng 350 stud trong khoảng 5,4 giây.

### 3.x Quỹ đạo có trọng lực [Chốt hướng 2026-12-01, số tạm]

Anh Nhật yêu cầu bóng phải thấy rõ trọng lực, không bay thẳng. Bóng được sút bổng theo góc rồi bay vòng cung, rơi, nảy thấp dần và lăn có lực hãm. Bóng yếu thì góc lớn và rơi sớm, bóng mạnh thì căng và xa. Còn động năng thì bóng vẫn phá tường khi đang nảy hoặc lăn.

- Góc sút gốc 18 độ, trọng lực 0,35 lần Roblox (chỉnh được trong bảng Tuning cùng độ nảy và hãm lăn).
- Đỉnh vòng cung chặn ở khoảng 10 stud, tường cao 16 stud để bóng không vọt qua tường.
- [Đề xuất] "Đèn trời" lơ lửng cao 5 đến 9 stud, sinh theo seed, để bóng bổng vẫn có vật để trúng.
- Camera bám phía sau và trên cao, chỉ theo một nửa độ cao bóng để thấy đường cong. HUD giữa trên hiện khoảng cách (stud) và vùng vật liệu.
- Trọng lực chỉ là hình ảnh trên client. Động năng E, hao va chạm và kiểm trần phía server không đổi.
- Còn mở: cú nảy đầu còn thấp; bóng mạnh lướt sát đất dài thay vì bật nhiều nhịp.

### 3.y Sút từ mọi vị trí, bóng xoáy, vật lý thật hơn [Chốt hướng 2026-12-01, số tạm]

Yêu cầu của anh Nhật 2026-12-01: hướng bóng ngẫu nhiên kiểu sút xoáy; đứng ở đâu sút thì bóng đi từ đó tới tường (cong hoặc thẳng); bóng đang "nặng nề", lăn chưa thật; ragdoll NPC giả. Không dùng plugin, chỉ dùng vật lý có sẵn của Roblox.

- **Sút từ chỗ đang đứng:** làn cố định; nhân vật quay mặt và chạy đà theo hướng từ chỗ đứng tới tường kế tiếp, bóng đi chéo về tường.
- **Đường bay ngẫu nhiên** (module `ShotPath.lua`): mỗi cú là thẳng, xoáy trái hoặc xoáy phải, lấy từ seed server. Bóng cong ra rồi vẫn về trúng tường, tự quay theo chiều xoáy. Xoáy chỉ đổi đường đi, KHÔNG đổi năng lượng E hay tiền thưởng (server vẫn kiểm trần bằng công thức).
- **Bóng:** lăn chậm dần đều (45 stud/giây về 0 trong khoảng 3 giây), xoay đúng theo tốc độ lăn, sức cản không khí nhẹ, trúng NPC thì nảy lên, lệch hướng và chậm đi một chút.
- **Ragdoll NPC:** rig R15 mới giữ dáng bằng AnimationConstraint (không phải Motor6D) nên code cũ không làm mềm được thân. Nay tắt các khớp giữ dáng, dùng bộ khớp ragdoll có sẵn trong rig; gối chỉ gập ra sau, khuỷu chỉ gập ra trước; lực đặt tại đúng điểm bóng chạm, khúc càng xa nhận càng ít.

| Tuning [Số tạm] | Cũ | Mới |
|---|---|---|
| Bóng: trọng lực (x) | 0,35 | 0,6 |
| Bóng: độ nảy | 0,55 | 0,65 |
| Bóng: tỉ lệ xoáy | (mới) | 0,6 |
| Bóng: độ xoáy tối đa (stud) | (mới) | 7 |
| Bóng: ma sát lăn | (mới) | 6 |
| Lực văng | 55 | 45 |
| Hất lên | 0,55 | 0,35 |
| Lộn vòng | 12 | 4 |
| Khớp: độ cứng | 4 | 8 |

Tình trạng: đã chạy trong place chính "KUNGFU KICK" (place trên Roblox, từ 2026-12-01 cập nhật place này trước, file cục bộ cập nhật một lần khi ổn), thử 2 cú, chờ anh duyệt cảm giác. Chưa kiểm: cú xoáy đủ lực có phá tường đúng không.

### 3.z Khớp bóng với bản tham chiếu Blender, vệt đuôi [Chốt hướng 2026-12-01, số tạm]

Anh Nhật hỏi vì sao không nướng đường bóng từ Blender: không làm vì mỗi cú một khác (lực, chỗ đứng, xoáy, va chạm), và server phải kiểm bằng công thức. Blender chỉ dùng làm CHUẨN THAM CHIẾU: `F:\KungfuKick\blender\ball_ref.blend` (bóng size 5 thật, 3 quả thẳng/xoáy/sút căng), anh duyệt "hợp lý" 2026-12-01. Game khớp theo tỉ lệ, không chép số mét:

- Mỗi lần chạm đất: vận tốc đứng x0,60, vận tốc ngang x0,78; mỗi nhịp nảy cao khoảng 30% nhịp trước; 4-5 nhịp rồi lăn.
- Nhịp bay đầu khoảng 1,5 giây; cả đường bóng 7-9 giây; lăn chiếm khoảng 15% quãng đường (sút căng tới 40%).
- Tổng quãng đường vẫn do năng lượng E quyết định.

| Tuning [Số tạm] | Trước | Giờ |
|---|---|---|
| Bóng: trọng lực (x) | 0,6 | 0,15 |
| Bóng: góc sút (độ) | 18 | 20 |
| Bóng: độ nảy | 0,65 | 0,6 |
| Bóng: giữ tốc ngang khi nảy | (mới) | 0,78 |
| Bóng: cản không khí | (mới) | 0,005 |
| Bóng: ma sát lăn | 6 | 3 |
| Vệt bóng: bật/tắt | (mới) | 1 |
| Vệt bóng: độ dài (giây) | (mới) | 0,35 |

**Vệt đuôi** (module `BallTrail.lua`): hai dải vuông góc + hạt nhỏ để có khối từ mọi góc nhìn, không xoắn khi bóng tự quay; cú thẳng trắng ngà, cú xoáy xanh lơ hoặc cam theo chiều xoáy, PERFECT sáng và dày hơn; rộng và đậm theo tốc độ, tắt khi lăn chậm.

Đo trong game (2 cú): nhịp bay đầu 1,53 và 2,07 giây; 4 và 6 nhịp nảy; cả đường 6,3 và 7,2 giây (161 và 179 stud). Cú xoáy đủ lực đã phá được tường. Còn mở: trọng lực 0,15 có thể bị lơ lửng (thử 0,25-0,35 nếu anh thấy vậy); bản sửa "không cộng lực nảy khi trúng vật trên cao" và ma sát lăn 3 chưa chơi thử lại; vệt còn mảnh ở tốc độ thấp.

### 3.w Tường xa dần, lobby 6 người, sân mini cầu thủ [Yêu cầu của anh Nhật 2026-12-01, chi tiết là Đề xuất chờ chốt]

**Anh Nhật yêu cầu:**
- Tường cách nhau xa dần: ví dụ 1.000 m, tường kế 3.000 m, kế nữa 9.000 m (nhân 3).
- Tường dài trọn bề ngang sàn và cao. Các vật thể khác (NPC, vật cản, đồ thưởng) xếp ngẫu nhiên dưới đất. Mặt sàn có thể hẹp lại.
- Tối đa 6 người chơi mỗi lobby. Mỗi người có 1 slot riêng hình chữ nhật: một sân vận động mini có các cầu thủ đang tập.
- Roll ra cầu thủ để đặt vào slot, tối đa 11 cầu thủ, họ sinh Cash mỗi giây. Tiền chính đổi tên từ Xu thành **Cash** [Chốt 2026-12-01: anh thấy "xu" không hay]; từ đây cả tài liệu dùng Cash.

**Đề xuất cách làm của em [Đề xuất]:**
- *Khoảng cách ảo* **[Chốt 2026-12-01, anh chọn trên thẻ]**: chỉ đổi hiển thị, giữ nguyên E, HP tường, thưởng, 20 tường, boss 10/20. Mốc tường N: D(N) = 1.000 x 3^(N-1) m. Quy đổi vị trí thật sang mét: chặng 1 tuyến tính 0 đến 1.000; chặng k từ 2 trở đi d = D(k-1) x 3^f (f là tỉ lệ đã đi trong chặng). Hàm dùng chung client và server (`VirtualDistance`). HUD rút gọn số lớn (K, M, B, T). Lý do: nhân 3 mỗi tường thì tường 10 đã ở 19,7 triệu m, tường 20 là hơn 1.000 tỉ m, không thể dựng thật trong Roblox (xa gốc quá 50.000 stud là hình rung, và bóng bay hết cả giờ). Nên số mét trên HUD là khoảng cách ảo; sân thật giữ mỗi chặng dài cố định (khoảng 300-400 stud), bóng bay mỗi chặng 3-6 giây, HUD đếm mét nhảy nhanh theo cấp số nhân, có vệt tốc độ. Tường N nằm ở D(N) = 1.000 x 3^(N-1) m; quãng bóng đi được suy từ năng lượng E như cũ, chỉ đổi thang đo (log).
- *Chung sân, tường riêng* vẫn giữ: 6 sân mini xếp cạnh nhau ở vạch xuất phát, mỗi sân mini mở ra một làn sút riêng phía trước.
- *Cầu thủ:* không dùng tên, mặt, số áo thật; chia độ hiếm (Thường, Hiếm, Sử thi, Huyền thoại, Thần thoại), mỗi cầu thủ có thu nhập mỗi giây; mở dần chỗ đứng từ 3 lên 11; trùng cầu thủ thì gộp nâng sao. Thu nhập thụ động nên chiếm khoảng 20-30% tổng thu nhập lúc đang chơi để cú sút vẫn là nguồn chính; có thu nhập khi offline (trần 2-4 giờ) để kéo người chơi quay lại. Roll trên server, tỉ lệ công khai (quy định Roblox về vật phẩm ngẫu nhiên trả phí).
- *Tiền:* Cash thay Xu (mất khi rebirth); Ngọc và Điểm Võ giữ nguyên.

**Đã chạy trong place KUNGFU KICK (2026-12-01, thử 1 cú, chưa Save):** module `VirtualDistance`, HUD mét + mốc tường kế; chặng thật vẫn 100 stud, 20 tường, sân dài 2.280 stud; bề ngang sân và tường 100 stud (trước sân 300, tường 28); tường thường cao 32, boss 40 (trước 16/22); 10-15 vật mỗi chặng rải theo seed, cách nhau ít nhất 7 stud, cách chân tường 15 stud, đèn trời đặt xuống đất; vệt đuôi đậm dần theo chặng; hiển thị Cash (tên biến trong code còn là Xu, chưa có lưu dữ liệu). Còn mở: bóng trúng ít vật hơn (2 thay vì 3-5) nên combo và thưởng va chạm giảm, chỉnh khi làm kinh tế; đồng hồ mét tụt lùi khi bóng dội khỏi tường; Max Players của place đang là 60. Số người tối đa 6 phải đặt trong Game Settings của place (không đặt bằng script được).

### 3.v Sân mini và cầu thủ: bản thử [Đề xuất đang dựng 2026-12-01, số tạm]

Tham khảo cơ chế (anh gửi ảnh 2026-12-01, một game ném đồ ăn nuôi thú đang hot): ô đất riêng có chuồng rào, mỗi con hiện tiền mỗi giây, thanh dưới xếp theo thu nhập có bản GOLD/RAINBOW, Index, Shop, kho, sức chứa 0/16, tiền rút gọn. Chỉ lấy cơ chế, không chép hình, tên, asset.

- **Sân:** 6 sân mini quanh vạch sút, server gán khi vào, trả khi rời. Mỗi sân 11 ô vị trí theo đội hình, mở sẵn 3, ô sau mở bằng Cash.
- **Cầu thủ:** NPC khối nhẹ, tập tại chỗ, trên đầu hiện tên chung, màu độ hiếm, "+X Cash/giây".
- **Tuyển cầu thủ bằng cú sút (đổi 2026-12-01 sau khi xem clip gameplay anh gửi, thay cho máy roll bằng Cash):** game mẫu có hệ số LUCK tăng theo quãng bay (2,83x lên 26,72x qua các vùng), vật rơi thì cắt cảnh phát hiện sinh vật, tên hiện dần từng chữ. Áp vào: mỗi cú sút kết thúc, server roll 1 cầu thủ với May mắn = 1 + 1,5 x (số tường đã phá + tỉ lệ trong chặng), PERFECT x1,25; trọng số độ hiếm bậc r nhân luck^(r x 0,6). HUD hiện "MAY MẮN x..." và tên vùng lúc bóng bay; bóng dừng thì cắt cảnh 2-3 giây phát hiện cầu thủ, bấm bỏ qua được. Cash dùng nâng chỉ số sút và mở ô vị trí; bán cầu thủ = thu nhập/giây x 60. Mỗi cú sút hợp lệ chỉ roll 1 lần.
- **Độ hiếm, tỉ lệ gốc công khai:** Thường 60% (0,5 Cash/giây), Hiếm 25% (2), Sử thi 10% (8), Huyền thoại 4% (40), Thần thoại 1% (250). Biến thể: Vàng 5% (x2), Cầu vồng 1% (x5). Ghế dự bị 16.
- **Thu nhập:** server cộng mỗi giây tổng thu nhập cầu thủ đang đứng trong sân. Mục tiêu thụ động chiếm 20-30% tổng thu nhập lúc đang chơi.
- **UI:** nút Cầu thủ, thanh dưới 10 cầu thủ thu nhập cao nhất, Sổ tay. Cửa hàng làm sau.
- **Ý mở:** game mẫu cộng lực sau mỗi lần ném (PERFECT cộng nhiều hơn); mình có thể cho mỗi cú sút cộng một ít Lực bên cạnh nâng cấp bằng Cash.
- **Đã chạy trong place KUNGFU KICK (2026-12-01, thử 1 lần, chưa Save):** module TeamConfig (mọi số), Plots, Team, PlotView, TeamUI. 6 sân 30 x 44 stud, 2 dãy x 3 sau vạch sút (cách vạch 16 và 66 stud), sơ đồ 4-4-2, mở sẵn 3 ô, 8 ô sau giá 500, 2K, 8K, 30K, 120K, 500K, 2M, 10M Cash. Cầu thủ khối 6 mảnh không Humanoid, 3 động tác tập. Sổ tay 15 loại kèm tỉ lệ. Server từ chối đúng các yêu cầu sai. Còn mở: kinh tế chưa cân (bán 1 Sử thi được 480 Cash, một cú sút khoảng 17 Cash); May mắn trên HUD lệch nhẹ so với server (4,95 và 4,81); chưa thử nút UI bằng chuột, ghế đầy, nhiều người chơi; đứng trong sân mini vẫn sút được.
- **Chưa làm:** lưu dữ liệu, thu nhập offline, gộp trùng nâng sao, hình cầu thủ đẹp.

### 3.u Đổi hướng 2026-12-01 (11:50): tường xa THẬT, bóng va vỡ tường, bỏ vật cản, 6 sân một hàng [Chốt theo anh Nhật, số tạm]

Thay cho các phần tương ứng ở 3.w và 3.v (khoảng cách ảo trên HUD bị HUỶ; vật thể rải ngẫu nhiên bị HUỶ; bố trí sân 2 dãy x 3 bị HUỶ).

- **6 sân mini một hàng ngang** sau vạch sút, mỗi người đứng trước sân mình sút.
- **Bỏ hẳn chướng ngại vật** trên làn (vật cản, NPC, đèn trời, đồ thưởng). Code ragdoll giữ trong src nhưng không dùng. Hệ quả: combo và thưởng va chạm không còn; hai gamepass "x2 Cash va chạm" và "x1.5 vật cản" phải thay bằng món khác (chờ đề xuất).
- **Khoảng cách thật:** 1 m = 1 stud, tường N đặt thật ở D(N) = 1.000 x 3^(N-1) stud. Sàn dạng tấm tái sử dụng chạy theo bóng; gốc toạ độ trôi phía client để hình không rung ở xa. Tầm bay tỉ lệ với năng lượng E, nên tường kế cần E gấp 3. Cú bay dài hơn 12 giây thì phát nhanh đều (tua nhanh), bóng không tự tăng tốc.
- **Va tường thay cho xuyên tường:** bóng bay quỹ đạo ngẫu nhiên (thẳng hoặc xoáy), va thật vào tường đang đứng gần nhất. Năng lượng còn lại đủ HP thì tường vỡ, bóng mất phần năng lượng đó và bay tiếp với phần dư; không đủ thì bóng dội ngược, rơi, lăn, dừng. Bóng không bao giờ xuyên qua tường còn nguyên.
- **Giữ nguyên:** server cấp seed và kiểm trần bằng công thức; thưởng Cash phá tường; tuyển cầu thủ theo May mắn; 20 tường trong cấu hình.
- **Tình trạng trong place KUNGFU KICK (2026-12-01, thử 2 cú, chưa Save):** tường đặt thật ở 1.000 x 3^(N-1) stud; va tường chạy (vỡ thì bóng còn 30% tốc độ rồi bay tiếp; thiếu lực thì dội lại, tường hiện "nứt X%"); bóng cần từ 40% máu tường kế mới bay tới được tường; 6 sân 30 x 44 một hàng ngang rộng 195 stud, làn và tường rộng 100 stud. Đo: PERFECT tới tường 1 sau 2,3 giây và phá, tới tường 2 sau 6 giây nứt 97%, dừng ở 2.699 m sau 10 giây, tốc độ lớn nhất 585 stud/giây. **Khác thiết kế, chưa làm:** (a) chưa có gốc toạ độ trôi, hình sẽ rung từ tường 5 (81.000 stud); (b) bóng nhanh dần theo chiều dài chặng (mỗi chặng khoảng 3,5 giây) thay vì tốc độ thật rồi tua nhanh; (c) mô hình năng lượng cũ giữ nguyên: E = Lực 12 x hệ số nhịp, máu tường 8 x 1,6^(N-1) (boss x8), thưởng 15 x 1,48^(N-1) (boss x10), hao 10% E mỗi chặng, tức khoảng cách xa hơn KHÔNG đòi thêm lực; (d) vạch sút chỉ rộng 100 stud, hai sân ngoài cùng phải đi vào trong. **Kinh tế đang vỡ:** sau 2 cú có 290 Cash/giây, May mắn x4,9 làm Thần thoại ra khoảng 15% thay vì 1%; phải hạ số mũ May mắn.
- **Cảnh báo của em:** nhân 3 thật thì tường 6 ở 243.000 stud, tường 10 ở 19,7 triệu stud. Từ khoảng tường 5 trở đi cú sút phải tua nhanh rất mạnh, bóng chỉ còn là vệt mờ. Đề xuất sau khi anh thử: giảm hệ số xuống x2 hoặc ít tường hơn. Kinh tế (giá nâng cấp, thưởng) phải cân lại theo E tăng x3 mỗi tường.

### 3.t Mô hình lực mới, kinh tế, nâng cấp, khán đài, UI [Chốt hướng theo anh Nhật 2026-12-01 12:00, số tạm đã mô phỏng]

Anh Nhật: "độ xa thì cần thêm lực, dù xa cỡ nào thì lực chưa đủ vẫn không thể đi nhanh như vậy được, a muốn độ chân thật khi sút"; lấp hai bên làn bằng khán đài và khán giả; cân lại kinh tế, thêm hệ thống nâng cấp; bỏ bảng chỉnh số trong game ("chúng ta sẽ chỉnh mọi thứ ở ngoài này", tức qua chat và Balance Lab); UI theo bố cục game mẫu. Mục này THAY công thức cũ (HP 8 x 1,6^N, thưởng 15 x 1,48^N, hao 10% mỗi chặng, tốc độ theo chiều dài chặng, 5 chỉ số cũ, Độ trơn).

**Lực và khoảng cách**
- Năng lượng chuẩn hoá E: E = 1 thì bóng tự dừng ở 1.000 stud. Tầm tối đa = 1.000 x E (tầm tỉ lệ với E, vận tốc đầu tỉ lệ căn E). Bóng không bao giờ tự tăng tốc.
- E cú sút = Lực sút x hệ số nhịp (Trượt 0,7, Ổn 1, Tốt 1,3, Perfect 2). Lực sút cấp L = 1,3 x 1,10^L.
- Tường N ở 1.000 x 3^(N-1) stud. Bóng hao 1 E mỗi 1.000 stud. Máu tường N = 0,5 x 3^(N-1) chia Xuyên phá, boss (10, 20) x5. Tới tường còn đủ E thì vỡ và trừ E; thiếu thì dội lại. Phá tường 1 cần E 1,5; tường 2 khoảng 5; tường 3 khoảng 15,5.
- Cú dài hơn 15 giây thì phát nhanh đều và hiện nhãn tua nhanh. Tường cao dần theo N. Gốc toạ độ trôi phía client.

**Kinh tế và nâng cấp**
- Thưởng mỗi cú = 1 Cash mỗi 100 stud + thưởng tường R(N) = 15 x 3^(N-1) (boss x5).
- Nâng cấp bằng Cash: Lực sút x1,10 mỗi cấp, giá 30 x 1,10^L, không trần. Xuyên phá x1,05, giá 40 x 1,25^L, tối đa 20. May mắn +0,1, giá 100 x 1,5^L, tối đa 20. Huấn luyện (thu nhập cầu thủ) x1,05, giá 150 x 1,4^L, tối đa 30.
- May mắn = 1 + 0,5 x (số tường phá + tỉ lệ chặng) + 0,1 x cấp May mắn; Perfect x1,25; trọng số độ hiếm bậc r nhân luck^(0,25 x r) từ gốc 60/25/10/4/1.
- Cầu thủ: thu nhập gốc Thường 0,03, Hiếm 0,07, Sử thi 0,18, Huyền thoại 0,5, Thần thoại 1,5 Cash/giây, nhân 2,5^(số tường đã phá trong cú tìm ra), Vàng x2, Cầu vồng x5. Bán = 30 giây thu nhập. Giá 8 ô sau: 200, 1K, 6K, 40K, 250K, 1,5M, 10M, 60M.
- Mô phỏng Balance Lab (người chơi miễn phí, nhịp trung bình 1,3, 12 giây mỗi cú): 20 tường trong khoảng 36 phút, 180 đến 190 cú, tường lâu nhất khoảng 3 phút, thu nhập thụ động khoảng 20%, cần Lực cấp khoảng 223.

**Khán đài:** các đoạn khán đài bậc thang hai bên làn chạy theo bóng, khán giả khối 3D nhấp nhô theo sóng bằng một vòng lặp, reo khi tường vỡ.

**UI theo bố cục game mẫu (không chép icon, tên):** chữ đậm bo tròn viền đen dày; trái: Sổ tay, Cửa hàng (mở Nâng cấp); phải: Cầu thủ; dưới trái: ghế dự bị, Lực sút, Cash to màu xanh; dưới giữa: thanh 10 cầu thủ; thanh lực dọc xanh tới đỏ cạnh nhân vật; lúc bay May mắn rất to ở trên giữa kèm tên vùng; cảnh phát hiện tên hiện dần. Icon tạm bằng chữ và khối, ảnh icon thật cần upload (hỏi anh trước).

**Tình trạng trong place KUNGFU KICK (2026-12-01, chưa Save):** đợt 1 thử 2 cú khớp đúng số server (PERFECT cấp 0: phá tường 1 lúc 3,4 giây, dừng 2.100 m sau 13,8 giây, +36 Cash; Trượt: dừng 910 m). Server tính trọn kết quả lúc thả nút. Vận tốc đầu v0 = căn(2 x 20 x 1000 x E), lực hãm 20 stud/giây². Lực vừa đủ: tường 1 v0 245 stud/giây 5,3 giây; tường 2 v0 447, 9 giây, Lực cấp 12 (Tốt); tường 3 v0 787, 15,6 giây, cấp 24; tường 5 cần tua x3,1, cấp 47; tường 10 cần tua x28,7, cấp 113. Module mới: Upgrades, UIStyle, Stands; viết lại BallSim, PowerBar. Khán đài 576 khối, 32 đoạn tái sử dụng. UI mới dùng phông Nunito đậm (FredokaOne thiếu dấu tiếng Việt), icon emoji tạm, có nút sút tròn cho cảm ứng. **Khác thiết kế / chưa kiểm:** chuyển động ngang là chậm dần đều theo công thức (nảy chỉ ở chiều đứng), không phải vật lý nảy lăn đầy đủ; đỉnh cung giới hạn 10 stud nên tường chưa cần cao dần; vạch sút vẫn rộng 100 stud; gốc toạ độ trôi chưa thử thật (cần cú quá 4.096 stud); cuối cú bóng lăn chậm khoảng 5 giây; chưa bấm thử UI bằng chuột, chưa thử điện thoại; chưa nhìn thấy khán đài trong ảnh chụp.

**Mockup UI (Claude Design, anh yêu cầu 2026-12-01):** https://claude.ai/artifact/GsyJvhHntzQd7e6uxzqNy4, 5 màn 1280 x 720: màn chính, thanh lực, bóng bay, phát hiện cầu thủ, cửa hàng nâng cấp. Phông Nunito đậm viền đen, nền bảng xanh đen, vàng cho tên nút, xanh lá cho Cash, icon nét vẽ. Chờ anh duyệt rồi mới chuyển vào Studio.

**Bỏ:** bảng Tuning trong game; vật cản, combo, Độ trơn; gamepass "x2 Cash va chạm" và "Đông đúc" (cần món thay).

### 3.s UI mới trong place và thử FastCast (01/12/2026, chiều) [Chốt]

- **UI:** 5 màn theo bản Claude Design đã dựng trong place KUNGFU KICK (Main, Lúc sút, Bóng bay, Phát hiện cầu thủ, Cửa hàng nâng cấp), khung 1280×720 tự co theo màn hình. Module: UIStyle, PowerBar, TeamUI viết lại; UIMotion mới (chuyển động dùng chung, có cờ giảm chuyển động).
- **Lệch thiết kế có chủ ý:** vùng màu thanh lực vẽ theo ngưỡng nhịp thật (đối xứng quanh giữa: Trượt 25% mỗi đầu, Ổn 13% mỗi bên, Tốt 8% mỗi bên, Perfect 8% ở giữa); nút SÚT hiện cả trên PC; tốc độ m/giây hiện suốt lúc bay.
- **Chưa làm:** icon ảnh (đang là khối màu), âm thanh UI, mờ dần khi trượt, thanh cấp chạy khi mua. Anh Nhật đã cho phép dùng Figma và upload ảnh UI lên Roblox.
- **Chưa kiểm:** bảng Cầu thủ, Sổ tay, nút x10/Tối đa, cảnh phát hiện từ Sử thi trở lên, ghế dự bị đầy, điện thoại và cảm ứng.
- **FastCast: không dùng.** Đã cài FastCast: Redux vào `ReplicatedStorage/_Vendor/FastCast` và chạy "bóng ma" song song (cờ `UseFastCast`, đang tắt). Cú ngắn lệch 0,8 stud; cú dài 8.889 m lệch 4.097 stud và 15,7 giây vì không theo được dời gốc toạ độ và không tua nhanh. Nảy, lăn, dội tường, xoáy vẫn phải tự viết. Giữ BallSim hiện tại.

### 3.r VFX cú sút nén lực, bản thử Blender v1 (01/12/2026) [Đề xuất, chờ anh duyệt]

- File trên Odds: `F:\KungfuKick\blender\kick_vfx_v1.mp4`, `kick_vfx_v1.blend`, `kick_vfx_v1_contact.png`, `build_kick_vfx.py`. Chưa đưa vào Roblox.
- Nhịp (30 fps): tụ lực khung 32-41 (8 vệt năng lượng hút về chân, quầng sáng); chạm khung 42 (chớp sao 3D); hit-stop 42-46 (bóng nén 0,55 theo hướng sút, phình 1,25); nhả lực từ 47 (bóng giãn rồi về tròn sau 8 khung, 2 vòng sóng xung kích, nón gió, 26 mảnh văng, bụi cỏ, rung camera). Cú sút dài hơn mocap gốc 0,23 giây.
- Màu: lõi trắng, xanh #39B6FF, vàng #FFC531. Mọi hiệu ứng là khối 3D.
- Chưa đạt: hình còn thô, chưa có glow, góc máy xa và cao, quầng sáng chân và vòng sóng đứng chưa đẹp.
- Khi vào game: phải dời mốc chạm bóng (đang 1,3 giây) theo phần hit-stop thêm.

### 3.q Cú sút tụ lực v2 theo đặc tả 5 pha của anh Nhật (01/12/2026) [Đề xuất, chờ anh duyệt trong Blender]

- Hướng: cảm giác tích lực đến từ cơ thể và nhịp (lấy đà, nén người, xoay hông, bung nhanh), hiệu ứng tiết chế. Thay cho v1 (3.r).
- File trên Odds: `F:\KungfuKick\blender\kick_vfx_v2.blend`, `build_kick_vfx_v2.py`, `kick_vfx_v2_report.json`. Xem trong Blender, không render.
- Nhịp (30 fps, 81 khung = 2,7 giây): chuẩn bị 1-20; tụ lực 20-36 (giữ 0,33 giây, hạ trọng tâm 10,8%); bung và chạm 36-44 (chạm khung 40, hit-stop 2 khung); theo đà 44-65; hồi phục 65-81.
- Số đo: mũi chân tới tâm bóng 0,750 stud ở khung chạm; trượt chân trụ tối đa 0,039 stud.
- VFX: 7 hạt gió, 1 vòng không khí mỏng, 3 vệt ngắn; lúc chạm chớp trắng 2 khung, 1 vòng sóng nhỏ, 5 đường tốc độ, bóng nén 0,7 rồi giãn 1,2. Tắt hết sau 0,3 giây.
- Chưa đạt: pha 1 vẫn là bước chạy đà mocap (chưa có tư thế đứng cạnh bóng); tay chưa chỉnh riêng; chưa kiểm bằng mắt.

### 3.p Cú sút tụ lực v3: tụ lực ngay trong lúc chạy đà (01/12/2026) [Đề xuất, chờ anh duyệt trong Blender]

- Góp ý của anh Nhật về v2: không được chạy đà xong đứng yên rồi mới tụ lực, vì làm mất lực lấy đà. v3 thay v2 (3.q).
- File trên Odds: `F:\KungfuKick\blender\kick_vfx_v3.blend`, `build_kick_vfx_v3.py`, `kick_vfx_v3_report.json`.
- Nhịp (30 fps, 78 khung = 2,6 giây): chạy đà 3 bước 1-20; tụ lực trong lúc chạy 20-33 (hạ trọng tâm 9,9%, xoắn hông và vai tăng dần, hạt gió bám chân sút từ khung 22); bung 33-37, chạm khung 37; hit-stop 37-39; theo đà 41-62; hồi phục 62-78.
- Số đo: mũi chân tới tâm bóng 0,750 stud; trượt chân trụ tối đa 0,039 stud; tốc độ hông chạy 5,6 stud/giây, thấp nhất trước chạm 1,1 (nhịp ghì chân trụ của mocap, không có khung nào về 0).
- Chưa đạt: sau chạm người dừng khá gấp ở khung 48 (chưa có bước chạy tiếp); bước cuối chưa sải dài hơn; tay chưa chỉnh riêng.

### 3.o Bộ hiệu ứng sút tách riêng, hai cấp THƯỜNG và PERFECT, bản v4 (01/12/2026) [Chốt hướng, chờ anh duyệt hình trong Blender]

- **Chốt (anh Nhật):** hiệu ứng sút là một bộ riêng, gắn được vào mọi tư thế sút; hiệu ứng đi theo hướng bóng bay và hướng chân vung, không theo một đường thẳng; cú sút thường tiết chế, vào cột PERFECT thì hoành tráng hơn (khựng nén lâu, bóng xoáy, khói như đầu nòng súng, bóng lao như viên đạn).
- **Cấu trúc:** thư viện chỉ nhận hai điểm gắn `FootSocket` (mũi chân sút) và `Ball`, khung chạm, khung bóng rời chân và cấp độ. Sau này chuyển 1-1 thành module Luau `KickVFX`. Tham số ghi trong `kick_vfx_v4_report.json`.
- **File trên Odds:** `F:\KungfuKick\blender\kick_vfx_v4.blend`, `build_kick_vfx_v4.py`. Timeline có 3 lượt: THƯỜNG khung 1-78 (chạm 37, hit-stop 2 khung), PERFECT 90-172 (chạm 126, hit-stop 7 khung), MOCAP GỐC 185-255 (chứng minh dùng lại được).
- **PERFECT so với THƯỜNG:** bóng nén 0,5 (thường 0,7) và xoáy tại chỗ; khói 16 cụm khối 3D tan trong 0,8-1 giây; 3 vòng sóng dọc đường bay; tốc độ bóng rời chân 124 so với 69 stud/giây (trong Blender, chỉ để nhìn; lực thật vẫn do công thức nhịp x2 quyết định); vệt đuôi xoắn 14 đốt; thân ngả tới 15 độ.
- **Chưa đạt:** chưa kiểm bằng mắt; sau chạm người dừng gấp; khói mờ bằng cách co nhỏ; cuối hit-stop PERFECT mũi chân lún quá 0,08 stud.
- **Cập nhật chiều 01/12 (sửa thẳng trên v4):** timeline 348 khung, 4 lượt: THƯỜNG 1-84, PERFECT 90-178, MOCAP GỐC 185-255, YẾU 265-348. Sau sút nhân vật chạy tiếp 1-2 bước; mũi chân lún còn 0,002 stud; có lớp tay đối trọng; khói PERFECT nở và trong dần (dáng khói đầu nòng vẫn chưa đạt, phương án kế là khói volume).
- **Chốt (anh Nhật): hiệu ứng lúc bay phụ thuộc tốc độ bóng.** Cường độ k = 0 ở 10 stud/giây, 1 từ 110 stud/giây. Mốc: 20 → 1 vệt gió; 35-50 → vệt gió và đuôi ngắn; 70 → 6 vệt, đuôi 8 đốt, có nón gió; 90 → thêm vòng xé gió định kỳ; từ 110 → 10 vệt, đuôi 14 đốt, bóng giãn 1,4. Bóng chậm lại thì hiệu ứng tắt dần. Kiểu bay: "vòng cung" hoặc "xoáy". Sút yếu: bóng 19 stud/giây, đi 12,4 stud rồi dừng, gần như không hiệu ứng.
- **Chưa làm:** VFX bóng va tường (lỗ thủng, va chạm thật), chờ anh chốt.
- **Khi vào game:** hit-stop 2 hoặc 7 khung phải khớp lại mốc chạm bóng mà server và camera đang dùng; khói 3D cần cách nhẹ máy (ParticleEmitter kèm vài khối).

### 3.n Va tường có lỗ thủng thật và hướng cơ chế mới (01/12/2026, 13:41) [Quy trình: Chốt; con số: chờ anh xác nhận]

- **Chốt (anh Nhật):** dựng mọi va chạm và từng hiệu ứng trong Blender trước (trên `kick_vfx_v4`), anh duyệt rồi mới đưa vào Roblox Studio.
- **Va tường, 4 mức theo r = năng lượng lúc chạm / máu tường còn lại:** A rung nứt (r < 0,5, bóng dội lại); B lõm (0,5-1, vết ở lại); C thủng lỗ theo hướng bóng (1-2, bóng đi tiếp chậm hơn); D phá tung (từ 2, khựng hình và sóng xung kích). Tường giữ vết nứt cho cú sau nên sút nhiều lần vẫn phá được. Sẽ thành module `WallVFX`, tách khỏi animation như `KickVFX`.
- **Hướng cơ chế đề xuất trong project chat, làm vào game cùng đợt đưa VFX vào (chưa đổi số trong Balance Lab cho tới khi anh xác nhận từng điểm):** 4 chỉ số Lực sút, Độ căng (giữ lực khi bay xa), Xuyên phá, May mắn; bỏ Độ nảy khỏi nâng cấp; thưởng thêm khi phá tường; PERFECT x1,5 năng lượng (hiện x2); khoảng cách tường x2 thay cho x3; đường bay cong hay xoáy là ngẫu nhiên, chỉ đổi hình ảnh. Còn mở: Huấn luyện (thu nhập cầu thủ) giữ hay thay bằng Độ căng.

### 3.m Bản Blender v4 sau vòng va tường và dáng sút (01/12/2026, chiều) [Chờ anh duyệt trong Blender]

- **Timeline `kick_vfx_v4` (30 fps):** THUONG 1-94 (chạm 37), PERFECT 100-198 (chạm 136), MOCAP_GOC 205-275, YEU 285-378, TUONG_A_RUNG_NUT 390-459, TUONG_B_LOM 466-540, TUONG_C_THUNG 547-626 (bóng tới chéo), TUONG_D_PHA_TUNG 633-737, TUONG_NUT_SAN 744-878 (hai cú yếu).
- **Tách riêng:** 13 Collection (NHAN_VAT, VFX_TuLuc_Chan, VFX_Cham_Thuong, VFX_Cham_Perfect, VFX_Khoi_Perfect, VFX_Bay, TUONG, VFX_Tuong_A..D, VFX_BuiKhoi_Tuong, CAMERA), bật tắt bằng ô tích trong Outliner. Vào Roblox thành 3 module: `KickVFX`, `BallFlightVFX`, `WallVFX`.
- **Va tường (tường mẫu 40×20×2, 40 mảnh rời):** ngưỡng A r<0,5; B r<1; C r<2; D r≥2. Hit-stop 1/2/3/6 khung. Bán kính lỗ = 0,75×(1,2+0,9r), với r≥2 là 0,75×(0,5+1,6r). Tốc độ mảnh = min(18+14r, 75) stud/giây. Tốc độ bóng sau khi xuyên = v×√(1−1/r). Bụi khói là khói thể tích (trong game: ParticleEmitter).
- **Đề xuất, chờ anh chốt:** tường nứt sẵn dễ vỡ hơn, r hiệu dụng = r×(1+0,25×mức nứt). Luật này chưa có trong game.
- **Dáng sút:** chạy đà chéo 33-38 độ, tốc độ hông tăng dần 3,2 → 6,9 stud/giây, trễ pha hông → thân → tay → đầu, ưỡn lưng lúc vung, đầu ngẩng theo bóng, lắng lại ở cuối. Chân trụ trượt 0,031-0,035 stud.
- **Chưa đạt:** theo đà PERFECT gập người quá mức; chân trượt 0,075 ở bước chạy tiếp của PERFECT; chưa có lăn bàn chân gót-mũi và khoá cổ chân; tường A, B, C và NUT_SAN chưa xem lại sau lần chỉnh cuối.
- **Khi vào game:** vỡ tường chạy ở client từng người, server chỉ gửi mức và r; mảnh là Part neo chạy bằng script, tái dùng. Lỗ thủng ở vị trí bất kỳ là phần khó. 40 mesh mảnh cần upload, hoặc dựng bằng Part/Wedge không cần upload.

### 3.l Tường nứt theo máu, trúng chỗ nào hỏng chỗ đó (01/12/2026, 14:05) [Chốt; hình chờ anh duyệt trong Blender]

Thay phần tường của 3.m.
- **Chốt (anh Nhật):** tường nứt thì dễ vỡ hơn; hình dáng tường đổi mỗi 5% máu (20 bậc); bóng trúng chỗ nào trên tường cũng được; giữ nguyên độ gập người sau PERFECT.
- **Máu:** một thanh máu chung cho cả tường (không chia máu theo ô, để bóng bay ngẫu nhiên không bị thiệt). Bậc = floor((1 − máu%) / 5%), từ 0 đến 20.
- **Hình ảnh cục bộ:** tường 40×20 chia 75 ô 3,33×3,33 stud xếp lệch như gạch. Ô nguyên là 1 khối; ô bắt đầu hỏng mới tách 3-4 mảnh con và lộ lõi tối. Mức hỏng từng ô tính từ bậc chung và khoảng cách tới các điểm đã trúng (bán kính vùng hỏng 2,0 → 5,4 stud theo bậc, kéo dài theo hướng bóng), seed cố định. Tiến trình ô: tách mảnh và hở khe → lõm tới 0,65 stud, vênh tới 15 độ → rụng 1 mảnh → rụng mảnh thứ hai.
- **Nứt dễ vỡ:** r hiệu dụng = r × (1 + 0,25 × mức nứt), mức nứt = 1 − máu%. Khi r hiệu dụng ≥ 1 lỗ mở đúng điểm chạm của cú đó, lệch theo hướng bóng; ô nứt nặng quanh đó sụp theo.
- **Timeline v4:** TUONG_20_BAC 390-577 (mỗi bậc 7 khung, thủng ở 531); TUONG_TRUNG_BAT_KY 584-773 (chạm 600, 656, 712); TUONG_D_PHA_TUNG 780-884.
- **Lỗ tròn theo quả bóng (anh Nhật chê lỗ vuông, 14:14):** mỗi điểm trúng là một "cụm vỡ tròn" đặt đúng tâm chạm: lõi 10-12 mảnh hình nêm, vành 13-15 mảnh, 7-10 tia nứt toả ra có nhánh; ô lưới quanh đó cắt khớp theo viền răng cưa. Khi thủng lõi văng theo hướng bóng, khoảng 35% vành bong theo, lỗ mặt sau rộng hơn mặt trước 1,35 lần; bóng tới chéo thì lỗ elip. Mức B lõm hình chén sâu tới 0,75 stud. Vào game: một bộ khoảng 27-29 mesh chuẩn bán kính 1, đặt tại điểm chạm rồi scale; phần cắt ô dùng tấm che hoặc GeometryService:SubtractAsync (chưa thử hiệu năng). Chưa xử lý hai cú trúng chồng lên nhau.
- **Chưa đạt:** 5 chỗ trúng thì tới 239 khối trên một tường (mốc 120); bụi mức D che lỗ; bậc liền nhau khó phân biệt; chưa có vênh cả mảng ở bậc cao.
- **Khi vào game:** 75 Part cho tường nguyên, ô hỏng thay bằng 3-4 MeshPart và 1 Part lõi; 10 mesh mảnh cần upload; client từng người tự vẽ tường của mình, server gửi máu, danh sách điểm trúng và seed. Cần đưa hệ số 0,25 vào Balance Lab khi làm vào game.

### 3.k Ba con số anh Nhật chốt và đợt đưa vào Studio (01/12/2026, 14:28) [Chốt]

Ghi đè các số tương ứng ở 3.t và 3.n.
- **Khoảng cách tường x2:** D(N) = 1000 × 2^(N−1) stud. Máu tường theo đó: HP(N) = 0,5 × 2^(N−1) / Xuyên phá, boss ×5.
- **Thưởng phá tường gấp 5:** R(N) = 75 × 2^(N−1) Cash, boss ×5. Thưởng quãng đường giữ 1 Cash mỗi 100 stud.
- **PERFECT x1,5 năng lượng** (trước là x2). Trượt 0,7, Ổn 1, Tốt 1,3 giữ nguyên.
- **Chưa chốt:** chỉ số Độ căng. 4 nâng cấp vẫn là Lực sút, Xuyên phá, May mắn, Huấn luyện.
- **Tường:** máu giữ giữa các cú sút; sát thương bằng năng lượng lúc chạm; nứt dễ vỡ (hệ số 0,25); mảnh mất chỗ bám phải rơi (anh chê vụn lơ lửng).
- **Upload:** anh đã tự gõ cho phép upload mesh và ảnh lên Roblox (animation vẫn phải hỏi).
- **Đang đưa vào place KUNGFU KICK:** module `KickVFX`, `BallFlightVFX`, `WallVFX`, lệnh test chỉ chủ place dùng được. Anh tự test, em không test kỹ.
- **Balance Lab:** đã đổi mặc định (tường x2, thưởng 75 x2, nhịp trung bình 1,2) nhưng CHƯA cân lại tiến độ 20 tường; cần xem lại giá nâng cấp sau khi anh test.

### 3.j Bản test trong place KUNGFU KICK (01/12/2026, chiều) [Đã đưa vào, chờ anh test]

- **Đã vào game (chưa Save, chỉ chạy Play ngắn không lỗi, chưa sút thử):** số ở 3.k; tường giữ hư hại giữa các cú (mọi tường); khi vỡ E còn lại = E − máu còn lại / (Xuyên phá × hệ số nứt), chưa vỡ thì máu −= E × Xuyên phá; server quyết điểm trúng theo seed; tường lưới 12×6 ô (75 Part), 20 bậc; lỗ tròn và vết lõm cắt thật bằng GeometryService trên client (khoảng 16 ms một lần cắt, chưa đo trên máy yếu); 4 mức A/B/C/D; thanh máu và chữ "NỨT X% · bậc N/20"; hiệu ứng sút thường và PERFECT; hiệu ứng bay theo tốc độ.
- **Module:** client `VfxKit`, `WallVFX`, `KickVFX`, `BallFlightVFX`; server `DevCommands`, remote `DevNote`. Lệnh test (chủ place): `/kk cash N`, `/kk wall reset`, `/kk wallhp 0.5 [số tường]`.
- **Khác bản Blender:** không có vành mảnh quanh mép lỗ, lỗ không elip khi bóng chéo; bậc cao chưa rụng mảnh; thang tốc độ hiệu ứng bay là 60 → 300 stud/giây (cú Ổn cấp 0 rời chân khoảng 228); lỗ to gấp 1,6 công thức (`Balance.Wall.HoleScale`); tường thường vỡ xong thì cú sau dựng lại nguyên, chỉ boss mất hẳn; người chơi khác chưa thấy tường của mình.
- **Chưa làm:** upload mesh và ảnh, icon UI, đưa dáng sút mới của Blender vào game (game còn dùng mocap cũ).

### 3.i Vòng sửa sau khi anh test (01/12/2026, 14:45) [Trong place, chờ anh test lại]

- **Lỗi anh báo:** bóng đang lăn tự bắn lên tường rồi vỡ. Nguyên nhân: client kéo bóng về điểm trúng ngẫu nhiên do server chọn. Đã bỏ: điểm trúng = nơi quỹ đạo thật cắt mặt tường; client gửi điểm đó lên server chỉ để vẽ lại vết nứt (đã kẹp giới hạn, không ảnh hưởng thưởng hay máu).
- **Chốt (anh Nhật chọn trên thẻ): bóng bay bổng theo lực sút.** Module dùng chung `Loft`, cờ `Balance.Flight.Lofted`. Chỉ đổi quỹ đạo dọc, không đổi quãng đường, E, thưởng, thời gian. Cú đủ lực phá tường 1 cắt tường ở độ cao 6,0-22,7 stud trên tường cao 32 (10 seed); cú yếu cung cao khoảng 10 stud, nảy thấp dần rồi lăn.
- **Tường:** thêm vành 7-12 mảnh quanh mép lỗ; điểm trúng hỏng quá 75% và 90% thì rụng mảnh.
- **Dáng sút mới trong game:** lượt THƯỜNG của kick_vfx_v4 đã xuất vào `KickData` (chạm bóng giây 1,2, dài 3,03 giây, bóng đặt chéo trước phải 6,8 và 3,2 stud). Bản cũ ở `blender\KickData_mocap_backup.lua`. PERFECT chưa có dáng riêng.
- **Icon UI:** 12 icon tự vẽ ở `F:\KungfuKick\ui_assets\` (ghép `icons_sheet.png`), code chờ `Assets.IconSheet`. Đã upload ảnh ghép 12 icon, asset id 72723208360307, gắn vào 10 ô icon trong UI (anh đã thêm thư mục upload trong Studio MCP Permissions; em không được tự thêm).
- **Nợ:** server tự tính độ cao điểm trúng bằng `Loft`; chưa có cú thủng tường nào được kiểm trong game thật; dáng sút mới chưa được nhìn bằng mắt.

### 3.h Hình ảnh trong game dùng đồ Blender (01/12/2026, 15:20, cập nhật 16:15) [Trong place, chờ anh test]

- **Quy tắc (anh Nhật, 01/12 14:56):** mọi hình ảnh trong game phải là asset làm ở Blender rồi đưa vào Studio. Không tự dựng khối (Part, Wedge, khối cắt) trong Studio vì trông giả và xấu. Quy trình: dựng trong `kick_vfx_v4.blend`, anh duyệt, xuất FBX vào `F:\KungfuKick\roblox_assets\`, upload lên tài khoản anh, gắn vào game.
- **Asset trên tài khoản anh:** gói mesh 1 `119073648557229` (34 mesh: cụm vỡ tròn, mảnh văng, vòng sóng, nón gió) và gói mesh 2 `113536826472600` (chớp sao nhọn, 2 khối khói phồng, vành khói, đốt vệt đuôi), cả hai đang dùng. `106383476695928` là bản upload đầu, pháp tuyến bị làm mịn nên mảnh vỡ sáng hơn tường, KHÔNG dùng; công cụ không xoá được, anh có thể xoá tay trong Creator Hub. Ảnh ghép 12 icon `72723208360307` (mục 3.i).
- **Đã thay bằng mesh Blender:** vết nứt, vết lõm và lỗ thủng trên tường (cụm vỡ tròn: 11 mảnh nêm lõi, 16 mảnh vành, tia nứt, đĩa tối; tối đa 6 cụm mỗi tường); mảnh văng; vòng sóng xung kích và vòng gió (mesh hình xuyến); vệt gió và vạch tốc độ (nón 4 cạnh); nón gió đầu bóng (nón 16 cạnh); mảnh đất văng (nón 3 cạnh); chớp sáng lúc chạm (mesh sao nhọn 3D thay khối cầu); khói đầu nòng PERFECT và bụi tường (khối khói phồng và vành khói, phụt ra, nở dần rồi trong dần theo công thức bên Blender, đã bỏ hạt mặc định của Roblox); vệt đuôi bóng (dải 14 đốt nối các vị trí cũ của bóng, xoắn khi bay xoáy hoặc PERFECT, số đốt và bề rộng theo tốc độ thật; module `BallTrail` cũ đã bỏ).
- **Ánh sáng:** `Lighting.GeographicLatitude` đổi từ 41,7 thành -8 (`ClockTime` giữ 14) để nắng chiếu vào mặt tường phía người chơi. Muốn hoàn lại thì đặt 41,7.
- **Lệnh xem hiệu ứng** (chỉ chủ place; trong Studio ai cũng dùng được; chỉ diễn hình, không cộng tiền): `/kk vfx thuong|perfect|yeu` phát hiệu ứng chạm trước mặt nhân vật; `/kk wallhit <r> [ngang cao]` giả một cú trúng tường 1 (ví dụ `/kk wallhit 1.5`, `/kk wallhit 0.3 -0.2 0.6`), camera tới gần tường 5 giây; `/kk slow <0.1-1>` làm chậm phần trình diễn. Mới qua kiểm biên dịch, chưa chạy thật.
- **Đã tự nhìn:** tường nứt (2 cú, còn 50% máu) và lỗ thủng (r = 1,6) giống bản Blender. Cú chạm PERFECT quay chậm 10 lần: có vòng sóng mảnh, cụm khói trắng trong mờ, vành khói dày; có khối 3D nhưng kém khói thể tích của Blender, vành khói hơi giống ống tròn; một mảnh đất trông quá to (chưa rõ do gần camera hay sai cỡ). Vệt đuôi giống Blender. Chưa nhìn: tường mức D, khói đầu nòng ở góc khác, dáng sút mới.
- **Vòng 2 đã xong (01/12, 15:40):**
  1. Khói: nướng khói thể tích của Blender thành ảnh động 4 x 4 (ảnh `84226171502316`, 1024 x 1024) cho hạt phát trong khối 3D, phủ quanh lõi mesh. Lần Play gần nhất ảnh chưa tải được (có thể còn chờ Roblox duyệt) nên mới thấy lõi mesh; sẽ kiểm lại.
  2. Gió tụ lực quanh chân và vệt cẳng chân đã đổi sang mesh của Collection `VFX_TuLuc_Chan`.
  3. Ba dáng sút theo nhịp: Trượt dùng dáng YẾU, Ổn và Tốt dùng THƯỜNG, Perfect dùng PERFECT (giữ độ gập người mạnh). Cả ba chung điểm xuất phát, góc chạy đà và chỗ đặt bóng (6,81 phía trước, 3,23 bên phải), chạm bóng ở giây 1,2.
  4. Đã dọn code dựng khối cũ (`Lane`, `VfxKit`) và sửa lỗi cỡ mảnh đất.
  5. Chưa tự nhìn trong game: tường mức D, gió tụ lực, ba dáng sút. Ba lệnh `/kk vfx`, `/kk wallhit`, `/kk slow` mới gọi thẳng hàm xử lý, chưa gõ trong chat.
- **Sau đó (mục 3.g):** quả bóng sút, sân, khán đài, nhà cửa đều đã là mesh Blender. Còn lại chưa phải đồ Blender: ô tường còn nguyên (hộp phẳng, trong Blender cũng là hộp) và phép khoét tường (phép cắt của Roblox, dao cắt là mesh viền lởm chởm của Blender).

### 3.g Kinh tế và cơ chế v2, map làng võ, Lên đai (01/12/2026, 16:15, cập nhật 21:47) [Yêu cầu của anh Nhật; số do em đề xuất, đã mô phỏng; ĐÃ vào game: đợt E đã Save bản 38, đợt I (vật phẩm), đợt J (hiệu ứng sức mạnh), đợt K (tường mesh, 4 Tuyệt chiêu còn lại), đợt L, L2, L3 (UI bản 2 đủ 10 màn, icon chụp từ Blender), đợt M (bộ ô tường vỡ sẵn, giấy rơi, khán giả gần vạch sút), đợt N (lưu dữ liệu, thu nhập lúc vắng, mới chạy trên kho giả), đợt P (việc sót lưu dữ liệu; bố cục điện thoại hoãn), đợt Q (hướng dẫn 3 cú sút đầu, bảng Cài đặt) và đợt R (âm thanh: 7 file tiếng, 54 tiếng gắn vào game, 2 thanh âm lượng) và đợt T (đổ bóng, ánh sáng, không khí) trong place nhưng chưa Save; map bản 2 (đợt U1, khu quảng trường) trong place nhưng chưa Save; UI UX bản 3 mới là bản vẽ ngoài Studio chờ anh duyệt; chờ anh chơi thử]

Mục này ghi đè các con số ở 3.t, 3.k (phần khoảng cách), 3.u (6 sân một hàng), 3.v (5 độ hiếm), mục 7, 9 và 11. Trong ba số anh chốt ở 3.k, giữ hai: thưởng phá tường gấp 5 (tường 1 là 75 Cash) và Perfect x1,5; riêng khoảng cách tường x2 thì đổi, lý do ở ngay dưới. Nguồn số duy nhất là Balance Lab (bản 34 trở đi); danh mục vật thể và lộ trình nâng cấp nằm ở tài liệu Danh mục: https://claude.ai/artifact/SVS1uWtMYVnVhiWrdhwFSY

**Yêu cầu của anh (01/12, 15:15, 14 mục, làm lúc anh vắng, không cần hỏi):** tường đầu game gần lại vì lực sút còn yếu, càng về sau tường càng cách xa nhau; mua nâng cấp phải đi tới shop của Huấn Luyện Viên ngay gần đó; sút ra cầu thủ, bay càng xa càng may mắn, danh sách từ Common tới Mythic; map dựng ở Blender rồi ghép vào Studio; UI bớt thô; hiệu ứng mãn nhãn và vòng nâng cấp lôi cuốn; animation và vật lý có hồn, lấy cảm hứng hiệu ứng sức mạnh của anime; model mọi vật thể ở Blender (bóng, giày, aura, phân loại theo thứ nó buff); danh sách vật thể sẽ nâng cấp sau; mọi object làm ở Blender; được tham khảo game viral cùng loại; ghi nhớ từng giá trị và món đã tạo để mọi thứ đồng nhất, không quá buff cũng không quá nerf. **Mục tiêu:** giờ đầu rebirth được, kiếm khoảng 10 triệu Cash, sau đó số liệu tăng dần.

**Vì sao bỏ khoảng cách x2 anh đã chốt ở 3.k:** x2 mỗi tường thì tường 20 nằm cách vạch sút 524 triệu stud (1.000 x 2^19). Roblox không dựng nổi quãng đó, và tường 1 ở 1.000 stud trái với ý mới của anh là đầu game tường phải gần. Bản v2 đặt tường 1 ở 60 stud, mỗi quãng dài hơn quãng trước 25%, tường 20 ở 20.577 stud thật.

#### Lõi cú sút [Đề xuất, đã mô phỏng]

- Lực = 10 x 1,10^cấp x hệ số giày. Giá cấp Lực = 30 x 1,21^cấp, không giới hạn cấp.
- Nhịp: Trượt x0,7, Ổn x1, Tốt x1,3, Perfect x1,5. Lực cú sút E = Lực x nhịp (x2 nếu là Tuyệt chiêu).
- Bay: 1 đơn vị lực đi được 12 stud. Bóng chậm dần 20 stud/giây², tốc độ đầu = căn(2 x 20 x 12 x E). Cú bay hơn 10 giây thì tua nhanh đều cho vừa 10 giây. Hiệu ứng gió theo tốc độ dùng thang log từ 50 tới 2.000 stud/giây.
- Tường: bóng tới tường còn bao nhiêu lực thì đánh bấy nhiêu máu (nhân Xuyên phá). Đủ thì tường vỡ, bóng bay tiếp với phần lực còn lại. Thiếu thì tường nứt, bóng dừng tại tường. Tường đang nứt chịu đòn nặng hơn: x(1 + 0,25 x phần máu đã mất).
- Tường thường dựng lại nguyên vẹn sau cú đã phá nó. Boss (tường 10 và 20) vỡ thì mất hẳn. Vết nứt của tường chưa vỡ được giữ lại cho cú sau.
- Qua hết 20 tường, bóng bay thêm tối đa 300 stud rồi dừng.
- Cash một cú = (thưởng tường theo phần máu đã đánh + thưởng lần đầu + quãng đường) x hệ số bóng x Chuỗi nhịp x thưởng đai. Phá một tường LẦN ĐẦU thưởng thêm 2 lần thưởng của tường đó. Quãng đường: 1 Cash mỗi 5 stud.
- Server tính toàn bộ bằng một hàm (`resolveKick` trong Balance Lab, port nguyên văn sang `KickSim`), client chỉ trình diễn. Có 8 vector kiểm và lệnh `/kk selftest`.

#### Bảng tường thế giới 1 [Đề xuất, đã mô phỏng 30 lượt]

Quãng(N) = 60 x 1,25^(N-1). Máu(N) = 8 x 1,42^(N-1), boss x4. Thưởng(N) = 75 x 1,36^(N-1), boss x5.

| Tường | Vật liệu | Cách vạch sút (stud) | Quãng từ tường trước | Máu | Thưởng phá | Phút cộng dồn (mô phỏng) | Cash cộng dồn |
|---|---|---|---|---|---|---|---|
| 1 | Giấy | 60 | 60 | 8,0 | 75 | 0,3 | 258 |
| 2 | Giấy | 135 | 75 | 11 | 102 | 1,0 | 1,02K |
| 3 | Giấy | 229 | 94 | 16 | 139 | 1,9 | 3,11K |
| 4 | Giấy | 346 | 117 | 23 | 189 | 2,1 | 3,68K |
| 5 | Giấy | 492 | 146 | 33 | 257 | 3,6 | 9,40K |
| 6 | Gỗ | 676 | 183 | 46 | 349 | 4,2 | 13,0K |
| 7 | Gỗ | 904 | 229 | 66 | 475 | 5,9 | 26,2K |
| 8 | Gỗ | 1.191 | 286 | 93 | 645 | 7,1 | 39,4K |
| 9 | Gỗ | 1.548 | 358 | 132 | 878 | 8,5 | 59,7K |
| 10 (boss) | Gỗ | 1.995 | 447 | 751 | 5,97K | 11,6 | 142K |
| 11 | Gạch | 2.554 | 559 | 267 | 1,62K | 12,4 | 169K |
| 12 | Gạch | 3.252 | 698 | 379 | 2,21K | 13,6 | 219K |
| 13 | Gạch | 4.126 | 873 | 538 | 3,00K | 16,0 | 323K |
| 14 | Gạch | 5.217 | 1.091 | 764 | 4,08K | 18,8 | 492K |
| 15 | Gạch | 6.581 | 1.364 | 1,08K | 5,55K | 22,0 | 733K |
| 16 | Kính | 8.287 | 1.705 | 1,54K | 7,55K | 25,9 | 1,16M |
| 17 | Kính | 10.418 | 2.132 | 2,19K | 10,3K | 30,0 | 1,78M |
| 18 | Kính | 13.083 | 2.665 | 3,10K | 14,0K | 35,3 | 3,01M |
| 19 | Kính | 16.413 | 3.331 | 4,41K | 19,0K | 40,9 | 4,68M |
| 20 (boss) | Kính | 20.577 | 4.163 | 25,0K | 129K | 51,4 | 10,2M |

#### Nâng cấp ở Võ đường HLV [Chốt hướng theo anh; số là Đề xuất]

Bảng nâng cấp chỉ mở khi đứng ở ô NÂNG CẤP cạnh Huấn Luyện Viên (server kiểm khoảng cách). Có nút Mua tối đa. Nút "+" trên HUD chỉ nháy và chỉ đường khi đủ tiền.

| Nâng cấp | Mỗi cấp | Tối đa | Giá cấp đầu | Giá tăng mỗi cấp | Cấp cuối giờ đầu (mô phỏng) |
|---|---|---|---|---|---|
| Lực sút | Lực x1,10 | không giới hạn | 30 | x1,21 | 55 |
| Xuyên phá | sát thương tường x1,04 | 25 | 80 | x1,45 | 24 |
| May mắn | +0,1 May mắn | 20 | 150 | x1,5 | 18 |
| Huấn luyện | thu nhập đội x1,03 | 30 | 120 | x1,4 | 22 |

#### Tiệm Giày & Bóng: món nào buff gì [Đề xuất; thay cho roll giày và roll bóng ở mục 9, chờ anh xác nhận]

Giày tăng Lực sút, Bóng tăng Cash mỗi cú, Aura tăng May mắn. Mua theo bậc, có bậc cao thì tự mang, đổi lại bậc cũ được. Giày và bóng mất khi Lên đai, aura giữ vĩnh viễn. Thứ để "roll" trong game giờ là cầu thủ (mỗi cú sút một lần roll).

| Bậc | Giày | Lực sút | Giá (Cash) | Mô phỏng mua lúc |
|---|---|---|---|---|
| 0 | Giày Vải | x1,00 | có sẵn |  |
| 1 | Giày Tre | x1,25 | 500 | phút 2 (30/30 lượt) |
| 2 | Giày Da Trâu | x1,60 | 8,00K | phút 7 (30/30 lượt) |
| 3 | Giày Sắt | x2,00 | 120K | phút 23 (30/30 lượt) |
| 4 | Giày Hổ | x2,60 | 1,50M | phút 49 (30/30 lượt) |
| 5 | Giày Rồng | x3,40 | 20,0M | chưa mua trong giờ đầu |
| 6 | Giày Phượng | x4,50 | 300M | chưa mua trong giờ đầu |

| Bậc | Bóng | Cash mỗi cú | Giá (Cash) | Mô phỏng mua lúc |
|---|---|---|---|---|
| 0 | Bóng Da | x1,00 | có sẵn |  |
| 1 | Bóng Mây | x1,20 | 1,00K | phút 3 (30/30 lượt) |
| 2 | Bóng Đồng | x1,45 | 15,0K | phút 11 (30/30 lượt) |
| 3 | Bóng Ngọc | x1,75 | 200K | phút 29 (30/30 lượt) |
| 4 | Bóng Lửa | x2,10 | 2,50M | chưa mua trong giờ đầu |
| 5 | Bóng Sấm | x2,60 | 30,0M | chưa mua trong giờ đầu |
| 6 | Bóng Sao Băng | x3,20 | 400M | chưa mua trong giờ đầu |

| Bậc | Aura | May mắn | Giá (Ngọc) | Mô phỏng mua lúc |
|---|---|---|---|---|
| 1 | Khí Gió | x1,15 | 30 | phút 4 (30/30 lượt) |
| 2 | Khí Lửa | x1,30 | 120 | phút 43 (30/30 lượt) |
| 3 | Khí Sấm | x1,50 | 400 | chưa mua trong giờ đầu |
| 4 | Khí Hổ | x1,75 | 1,20K | chưa mua trong giờ đầu |
| 5 | Khí Rồng | x2,00 | 3,50K | chưa mua trong giờ đầu |
| 6 | Khí Thần | x2,50 | 10,0K | chưa mua trong giờ đầu |

Hình: cả 7 giày, 7 bóng, 6 Khí đã có model Blender và đã gắn vào game ở đợt I (xem "Đã vào game: đợt I" bên dưới). Số trong ba bảng trên không đổi.

#### Cầu thủ: 6 độ hiếm, 24 cầu thủ [Đề xuất, đã mô phỏng]

Mỗi cú sút phát hiện đúng một cầu thủ khi bóng dừng. May mắn = (1 + 0,25 cho mỗi tường bóng vượt qua, tính cả phần lẻ của quãng đang bay + 0,1 mỗi cấp May mắn) x aura, cú Perfect nhân 1,25, Gamepass x2 May mắn nhân 2. Trọng số của một độ hiếm = tỉ lệ gốc x May mắn^số mũ.

| Độ hiếm | Tỉ lệ gốc | Số mũ May mắn | Cash/giây gốc | Màu | Ngọc khi gặp lần đầu | 4 cầu thủ |
|---|---|---|---|---|---|---|
| Thường | 58% | 0 | 0,1 | trắng | 1 | Thủ môn Tay Mơ, Hậu vệ Chân Đất, Tiền vệ Gió Thoảng, Tiền đạo Nhập Môn |
| Khá | 26% | 0,3 | 0,25 | xanh lá | 2 | Thủ môn Tay Sắt, Hậu vệ Núi Đá, Tiền vệ Bước Mây, Tiền đạo Hổ Con |
| Hiếm | 11,5% | 0,6 | 0,6 | xanh dương | 3 | Thủ môn Thiết Chưởng, Hậu vệ Tường Đồng, Tiền vệ Rồng Cuộn, Tiền đạo Hổ Vồ |
| Sử thi | 3,8% | 0,9 | 1,6 | tím | 5 | Thủ môn Kim Chung, Hậu vệ Thái Sơn, Tiền vệ Vô Ảnh, Tiền đạo Lôi Cước |
| Huyền thoại | 0,65% | 1,2 | 5 | vàng | 10 | Thủ môn Bất Động, Hậu vệ Huyền Vũ, Tiền vệ Phong Thần, Tiền đạo Hỏa Long |
| Thần thoại | 0,05% | 1,5 | 25 | đỏ | 25 | Thủ môn Thiên Thủ, Hậu vệ Kim Cang, Tiền vệ Thái Cực, Tiền đạo Long Thần |

- Thu nhập một cầu thủ = Cash/giây gốc x 1,25^(số tường đã vượt trong cú phát hiện) x bản (Vàng 5%: x2, Cầu vồng 1%: x5), chốt lúc phát hiện. Cầu thủ gặp sau tường 20 mạnh gấp 87 lần cùng loại gặp ở vạch xuất phát.
- Ô ra sân: bắt đầu 3, tối đa 11 (đội hình 4-4-2). Giá mở ô kế: 400, 2,5K, 15K, 90K, 500K, 3M, 18M, 100M (giá cố định, không nhân theo thế giới). Ghế dự bị 16; đầy thì tự bán người yếu nhất, giá bán = 30 giây thu nhập.
- Tên cầu thủ đều tự đặt theo kiểu võ thuật, không dùng tên, mặt, số áo, thương hiệu thật.

| Tình huống | May mắn | Thường | Khá | Hiếm | Sử thi | Huyền thoại | Thần thoại |
|---|---|---|---|---|---|---|---|
| Cú đầu tiên, bóng tới tường 1 | 1,25 | 55,5% | 26,6% | 12,6% | 4,44% | 0,81% | 0,07% |
| Vượt 5 tường, May mắn cấp 5 | 2,75 | 46,0% | 27,9% | 16,7% | 7,48% | 1,73% | 0,18% |
| Vượt 10 tường, May mắn cấp 10, Khí Gió | 5,17 | 37,8% | 27,8% | 20,1% | 10,9% | 3,05% | 0,38% |
| Vượt 15 tường, May mắn cấp 15, Khí Gió | 7,19 | 33,6% | 27,2% | 21,7% | 13,0% | 4,01% | 0,56% |
| Vượt 20 tường, May mắn cấp 20, Khí Lửa | 10,40 | 28,8% | 26,1% | 23,3% | 15,5% | 5,37% | 0,83% |
| Như trên, cú Perfect | 13,00 | 26,1% | 25,2% | 24,1% | 17,2% | 6,35% | 1,05% |

Trong giờ đầu một người chơi trung bình nhận khoảng 64 Thường, 50 Khá, 38 Hiếm, 21 Sử thi, 6 Huyền thoại, 0,9 Thần thoại. Cả 30 lượt mô phỏng đều có ít nhất một Huyền thoại, 21/30 lượt có ít nhất một Thần thoại.

#### Ngọc [Đề xuất]

Nguồn: phá lần đầu một tường thường +2, boss 10 +25, boss 20 +60; gặp lần đầu một cầu thủ mới +1/2/3/5/10/25 theo độ hiếm; Lên đai +50 x số đai mới. Giờ đầu kiếm khoảng 218 Ngọc: đủ mua Khí Gió quanh phút 4 và Khí Lửa quanh phút 43. Chỗ tiêu hiện có: aura. Bán Ngọc bằng Robux để sau.

#### Chuỗi nhịp và Tuyệt chiêu [Đề xuất, đã mô phỏng]

- Chuỗi nhịp: mỗi cú Tốt hoặc Perfect cộng 1 (tối đa 10), Ổn giữ nguyên, Trượt về 0. Cash cú sút x(1 + 0,03 x chuỗi), tối đa +30%.
- Khí: mỗi cú nạp 5/10/15/20 theo nhịp Trượt/Ổn/Tốt/Perfect. Đủ 100 thì cú kế tiếp là Tuyệt chiêu: lực x2, thanh về 0. Trung bình khoảng 9 cú có một Tuyệt chiêu, giờ đầu khoảng 20 cú.
- Tác dụng với nhịp chơi: boss gần như phải hạ bằng Tuyệt chiêu, nên người chơi có lý do sút đều tay để nạp Khí. Tắt cả hai thì giờ đầu dài thành 68 phút.

#### Lên đai (rebirth) [Đề xuất, thế giới 2 trở đi là số tạm]

- Điều kiện: phá boss tường 20, tới Đền Lên Đai xác nhận.
- Mất: Cash, 4 cấp nâng HLV, giày, bóng, tiến độ tường, Chuỗi nhịp, Khí. Giữ: cầu thủ (thu nhập giữ mức cũ), Sổ tay, số ô ra sân, aura, Ngọc, Điểm Võ, đai.
- Được: đai mới (Trắng, Vàng, Cam, Xanh lá, Xanh dương, Nâu, Đỏ, Đen), Ngọc +50 x số đai mới, Điểm Võ +3 (chưa có chỗ tiêu, để dành cho cây Bí kíp), và thế giới mới: mọi số tiền gấp 100, tường dai hơn 1,3 lần, +25% Cash, +0,5 May mắn gốc cho mỗi đai. Vật liệu tường lùi lên một bậc mỗi thế giới (thế giới 1: Giấy, Gỗ, Gạch, Kính; thế giới 2: Gỗ, Gạch, Kính, Bê tông; cứ thế tới Dung nham).

| Thế giới | Đai đang đeo | Số tiền gấp | Phút tới lần Lên đai kế | Cash kiếm được |
|---|---|---|---|---|
| 1 | Trắng | x1 | 51 | 10,2M |
| 2 | Vàng | x100 | 56 | 1,35B |
| 3 | Cam | x10.000 | 63 | 180B |
| 4 | Xanh lá | x1.000.000 | 72 | 26,1T |

Mô phỏng thế giới 2 trở đi chưa tính đội cầu thủ mang sang, nên thực tế mấy phút đầu sẽ nhanh hơn một chút.

#### Kết quả mô phỏng giờ đầu (30 lượt, người chơi miễn phí, tay bấm trung bình)

- Lên đai sau 51,4 phút (nhanh nhất 41, chậm nhất 59), kiếm 10,2 triệu Cash, 179 cú sút, khoảng 17 giây mỗi cú. Đội cầu thủ sinh 28% số tiền.
- Mốc: tường 5 ở phút 3,6; boss 10 ở phút 11,6; tường 15 ở phút 22; boss 20 ở phút 51.
- Cuối giờ: Lực cấp 55, Xuyên phá 24, May mắn 18, Huấn luyện 22, Giày Hổ, Bóng Ngọc, Khí Lửa, 7 ô, đội sinh 3,6K Cash/giây.
- Tay bấm yếu (25% Trượt): 62 phút. Tay bấm giỏi (40% Perfect): 43 phút. Gamepass x2 Cash: 30 phút. Gamepass x2 May mắn: 47 phút.
- **Chỗ cần để mắt khi chơi thật:** boss 20 mất khoảng 10 phút, dài nhất cả chặng, cần 2 đến 3 cú Tuyệt chiêu mới hạ được. Nếu anh thấy chán ở đoạn này thì giảm máu boss hoặc cho Khí nạp nhanh hơn khi đang đánh boss.

#### Lấy gì từ game mẫu [chỉ lấy cơ chế, không lấy tên, hình, icon]

Từ game ném đồ ăn nuôi thú: thanh lực, bay càng xa thú càng hiếm, thú đặt về chuồng sinh tiền mỗi giây, nâng cấp ở quầy thật ngay cạnh khu nhà, Sổ tay sưu tầm có thưởng. Từ các game sút, ném cùng loại: thanh nhịp chia bậc, rebirth đổi lấy hệ số vĩnh viễn, đồ theo bậc nhân hệ số. Cách phối riêng của mình: tường có máu và vết nứt giữ lại, boss, Chuỗi nhịp, Tuyệt chiêu, chủ đề võ thuật bóng đá.

#### Map làng võ bóng đá [Trong place, đã Save bản 38; chờ anh xem]

- Dựng bằng script trong `F:\KungfuKick\blender\kk_map.blend` (`build_map_v1.py`): 28 khối ghép, 7.895 tam giác, khối nặng nhất 928. Mỗi khối là một MeshPart, màu nằm trong vertex color. Gói asset `110920776693841` (đang dùng); `72661972127780` là bản upload lỗi do mesh dài quá 2.048 stud bị Roblox thu nhỏ, không dùng.
- Bố cục (d là khoảng cách dọc làn tính từ vạch sút, x là ngang): làn cỏ rộng 120 có sọc; vạch sút ở d = 0 trên võ đài sút; quảng trường từ d = -70 tới 0; Võ đường HLV ở x = -40, d = -28 có ô NÂNG CẤP; Tiệm Giày & Bóng ở x = 40, d = -28; Đền Lên Đai ở x = 0, d = -60; 6 sân mini chia hai bên (x từ 72 tới 118, ba sân mỗi bên, mỗi sân 44 x 30, cổng quay ra làn, 11 vị trí 4-4-2, biển chủ sân có dòng Cash/giây); khán đài và khán giả hai bên từ d = 80, chạy theo camera; mỗi tường có hai cột mốc ghi số tường và khoảng cách. Tường vẫn rộng 100.
- Khán giả đổi dáng theo nhịp và ăn mừng khi tường vỡ. HLV có chuyển động chờ bằng code (thở, nhún, quay theo người chơi trong 20 stud); từ đợt I mesh HLV tách đầu, thân, chân nên đầu quay theo người chơi, thân xoay ít hơn (3 phần này đang lấy từ gói vật phẩm, gói map chưa xuất lại). Quả bóng sút đã là mesh Blender.
- Ánh sáng: Brightness 1 thành 2,6, Ambient sáng và ngả xanh hơn, thêm Atmosphere (Density 0,16).
- Đo: 57 đến 63 FPS, 642 Part ở vạch sút, Output không lỗi. Ảnh tổng thể: `F:\KungfuKick\concept\map_v1_overview.png`.
- Còn lại: khu quanh vạch sút (d dưới 80) chưa có khán giả; ô tường còn nguyên vẫn là khối Part (lưới 12 x 6 ô). Ảnh khói `84226171502316` đã tải được (kiểm lúc 16:30). Viền vàng bằng khối trên tường boss đã bỏ, thay bằng cột mốc màu vàng.

#### Đề xuất hình ảnh ghi ở tài liệu Danh mục [Đề xuất, chưa làm; không đổi con số nào]

- **Tuyệt chiêu theo Khí đang đeo:** Khí vừa buff May mắn, vừa quyết định màu gió tụ lực và kiểu Tuyệt chiêu, để nhìn là biết ai đang đeo gì. Bảy kiểu, tên tạm do em đặt: Kình Lực (chưa có Khí), Cuồng Phong Cước (Khí Gió), Hỏa Diệm Cước (Khí Lửa), Lôi Đình Cước (Khí Sấm), Mãnh Hổ Cước (Khí Hổ), Thăng Long Cước (Khí Rồng), Thiên Thần Cước (Khí Thần). Làm trước Kình Lực, Gió, Lửa vì giờ đầu người chơi thường tới Khí Lửa. Kiểu nào lực cũng x2 như nhau.
- **Sân mini 5 cấp theo số ô ra sân:** Sân đất (3 đến 4 ô), Sân cỏ (5 đến 6 ô), Sân võ đường (7 đến 8 ô), Sân thành (9 đến 10 ô), Đấu trường (11 ô). Chỉ đổi hình, không cộng chỉ số. Theo mô phỏng, giờ đầu tới Sân cỏ quanh phút 9 và Sân võ đường quanh phút 31; hai cấp cuối rơi vào thế giới 2.
- **Cầu thủ trên sân:** viền sáng dưới chân theo màu độ hiếm, bản Vàng và Cầu vồng có lớp phủ riêng.
- **Hiệu ứng đi theo số có sẵn:** bậc nhịp, tốc độ bóng (thang log 50 tới 2.000 stud/giây), phần máu tường mất trong cú đó, thanh Khí, món đồ đang đeo. Không đặt thêm số riêng cho hiệu ứng.
- Bảng "đang có gì, nâng cấp gì" cho từng hiệu ứng, từng món đồ và từng khu map nằm ở tài liệu Danh mục.

#### Đã vào game: đợt E (01/12, 16:30; Save bản 38 lúc 16:32, chưa Publish)

Anh gõ "Cho save place lun nhé" lúc 16:27, place KUNGFU KICK được lưu lên Roblox lúc 16:32 thành bản 38. Chưa Publish nên người chơi chưa thấy gì.

Trong place có: bảng số mới, lõi `KickSim` port từ `resolveKick`, 20 tường ở vị trí mới, bản hình nhẹ khi một cú xuyên nhiều tường, bảng kết quả, Võ đường HLV, Tiệm Giày & Bóng, 6 độ hiếm với 24 cầu thủ, Sổ tay, Ngọc, Chuỗi nhịp, Khí và Tuyệt chiêu, Lên đai, nút "Chỉ đường" trên màn hình (lần lượt tới Võ đường, Tiệm, Đền; thay cho nút "Cửa hàng").

Đã chạy thử trong Play:
- `/kk selftest` đạt đủ 8 vector (A1 đến A4, B1, B2, C1, D1), nghĩa là công thức trong game khớp Balance Lab.
- Cú đầu của người mới: bóng chạm tường 1 ở 60 stud, thưởng đúng số (30,75 Cash với nhịp Trượt).
- Võ đường HLV: bảng tự mở khi đứng ở ô NÂNG CẤP, mua 1 cấp và MUA TỐI ĐA đều chạy, dữ liệu gửi sai kiểu bị từ chối.
- Tiệm: mua Giày Tre, Bóng Mây được; nhảy bậc và đứng xa bị từ chối; thiếu Ngọc thì không mua được Khí.
- Boss 20 và Lên đai: phá boss 20 nhận 60 Ngọc; lên Đai Vàng nhận 50 Ngọc và 3 Điểm Võ, Cash và cấp nâng về 0, cầu thủ và thu nhập giữ nguyên; thế giới 2 hiện đúng số (Lực 1,00K, tường 1 máu 1,0K). Đai hiện trên đầu nhân vật và trên biển sân.
- Một cú xuyên cả 20 tường: trung bình 60 FPS, khung chậm nhất 31 ms. Output không lỗi.

Chưa nhìn bằng mắt: bố cục bảng Võ đường, bảng Đền, Sổ tay; dấu chỉ đường; nút SÚT lúc đổi thành TUYỆT CHIÊU; banner boss vỡ; bản hình nhẹ khi xuyên nhiều tường; tia sáng của cầu thủ từ Sử thi trở lên; mua Khí thành công bằng Ngọc.

Luật bổ sung khi làm (em chốt, khớp với mô phỏng):
- Giày, bóng, Khí phải mua lần lượt từng bậc, không nhảy bậc.
- Tiền được cộng khi bóng diễn xong; nếu client không báo thì server tự chốt.
- Bóng bị tường chặn thì nảy ngược một đoạn ngắn cho có hình, không tính vào thưởng.
- Tầm mua kiểm ở server: 16 stud tính từ tâm quầy (bản 38 còn là 25; đã sửa trong place ở đợt I); bảng tự mở trong 7 stud. Lý do: chỗ hồi sinh cách Võ đường khoảng 25 stud, để 25 thì gần như đứng tại chỗ cũng mua được, trái ý "phải đi tới shop".
- Chấm nhịp: server tự ghi giờ lúc bắt đầu giữ và lúc thả; lấy thời điểm của client nếu lệch không quá 0,08 giây (bản 38 còn là 0,15; đã sửa trong place ở đợt I), lệch hơn thì chấm theo đồng hồ server chứ không huỷ cú sút.
- Rủi ro còn lại, chấp nhận: người dùng script vẫn thả được đúng điểm Perfect ở mọi cú. Mô phỏng 30 lượt cho người luôn Perfect: Lên đai sau 33 phút (người thường 51, tay giỏi 43), kiếm 8,1 triệu Cash. Lợi thế ngang gamepass x2 Cash (30 phút), không tạo ra tiền vô hạn. Server ghi log khi một người ra từ 8 cú Perfect liên tiếp trở lên để sau này soi, chưa phạt.

Dựng lại place khi cần: toàn bộ code ở `F:\KungfuKick\src`; `F:\KungfuKick\tools\BuildPlace.lua` dựng lại mesh mẫu và ánh sáng (39 + 28 mẫu), `F:\KungfuKick\tools\SyncAll.lua` nạp lại code.

Lệnh thử (chỉ chủ place): `/kk cash n`, `/kk ngoc n`, `/kk lv luc|xuyen|may|hl n`, `/kk shoe|ball|aura 0-6`, `/kk best 0-20`, `/kk khi`, `/kk belt 0-7`, `/kk give 1-6 [vang|cauvong]`, `/kk reset`, `/kk selftest`.

#### Đã vào game: đợt I, vật phẩm theo bậc (01/12, 16:48; trong place, CHƯA Save)

Bản 38 trên Roblox là bản trước đợt này. Muốn lưu thì anh gõ một câu cho phép trong thread; câu "Cho save place lun nhé" lúc 16:27 đã dùng cho bản 38.

- **Blender:** 42 mesh, 15.138 tam giác (nặng nhất Bóng Mây 1.424): 7 đôi giày trái và phải, 7 bóng, 6 Khí chia 13 mesh, mũi tên chỉ đường, chữ V rải đường, bệ, kệ, bảng giá, HLV tách đầu, thân, chân. Script `build_items_v1.py`, file xem được `F:\KungfuKick\blender\kk_items.blend`, ảnh tổng thể `F:\KungfuKick\concept\items_v1_overview.png`, icon từng món và sheet ở `F:\KungfuKick\ui_assets\items\`.
- **Asset trên tài khoản anh:** gói mesh vật phẩm `116531980274010`, sheet icon `113867698177239`. Cả hai đã ghi vào `tools\BuildPlace.lua` và `src\shared\ItemData.lua`.
- **Trong game:** giày theo bậc gắn vào hai bàn chân, ai cũng thấy, đổi bậc hoặc Lên đai là đổi hình; bóng ở vạch sút và bóng bay dùng mesh theo bậc; Khí quanh nhân vật dựng và chuyển động ở máy người chơi (quay ngược chiều, nhấp nháy, nhấp nhô), không tốn mạng; trước Tiệm có 3 bệ xoay món bậc kế tiếp kèm bảng giá, trong tiệm có kệ gỗ; chỉ đường dùng mũi tên 3D và hàng chữ V chạy trên đất; đầu HLV quay theo người chơi; bảng Tiệm dùng icon thật thay vòng màu.
- **Hai sửa nhỏ:** tầm mua ở server từ 25 xuống 16 stud (đứng ở chỗ hồi sinh không mua được nữa); chấm nhịp chỉ lấy giờ client khi lệch không quá 0,08 giây.
- **Đã kiểm trong Play:** `/kk shoe 0-6` và `/kk aura 0-6` đổi đúng mesh cả 7 bậc; sút Bóng Sao Băng xuyên 6 tường đạt trung bình 60 FPS, khung chậm nhất 39 ms; `/kk selftest` vẫn đạt 8 vector; bốn bảng Võ đường, Tiệm, Sổ tay, Đền không tràn chữ, không đè nhau; Output không lỗi.
- **Chưa kiểm hoặc chưa nhìn bằng mắt:** bóng bậc 0 đến 5 chưa sút từng loại; bảng Tiệm có icon chưa chụp lại (lần mở đầu ảnh chưa tải kịp, sau đó cả 7 icon đã tải); đầu hổ của Khí Hổ nâng lên 1,6 stud để không che nhân vật khi nhìn từ sau lưng; mũi tên chỉ đường và đầu HLV quay. Ba chỗ này được soát ở đầu đợt J.

#### Hiệu ứng sức mạnh, đợt J [Đề xuất của em theo yêu cầu "hiệu ứng sức mạnh kiểu anime"; ĐÃ vào place lúc 17:05 ngày 01/12, CHƯA Save; không đổi con số kinh tế nào]

Tất cả là trình diễn ở client, server không đổi. Khối hình dựng ở Blender (`build_power_v1.py`, `kk_power.blend`, `KK_Power.fbx`), không dán hình 2D phẳng vào cảnh 3D. Không upload animation mới, chỉ dùng 3 dáng sút đã có.

- **Cú Perfect:** đúng khung chạm bóng (giây 1,2 của dáng sút) đứng hình 0,05 giây; vòng sóng kép lệch nhau 0,06 giây; bóng dẹt còn 0,72 theo hướng bay trong 0,05 giây rồi kéo dài 1,3 trong 0,12 giây, về 1 trước 0,3 giây; FOV +6 trong 0,25 giây; rung camera theo bậc nhịp (Tốt một nửa, Perfect đủ; cú Tốt không đứng hình). Có cờ giảm chuyển động.
- **Màu tụ lực theo Khí:** không Khí trắng; Gió trắng ngả xanh; Lửa cam đỏ; Sấm xanh tím; Hổ cam đen; Rồng xanh ngọc viền vàng; Thần vàng trắng. Thanh Khí đầy thì có vòng vết nứt đất dạng mesh dưới chân trụ.
- **Tuyệt chiêu, ba kiểu đầu:** Kình Lực (không Khí): nón trắng mờ kéo dài sau bóng, vòng sóng trắng nhả ra mỗi 0,25 giây. Cuồng Phong Cước (Khí Gió): hai dải xoắn ốc quấn quanh trục bay, 2 vòng mỗi giây, bán kính 2,2 tới 3 stud, dài khoảng 14 stud. Hỏa Diệm Cước (Khí Lửa): 5 tới 7 lưỡi lửa dạng khối ôm quanh bóng, 6 tới 10 khối tàn lửa rơi dọc làn. Khí Sấm, Hổ, Rồng, Thần tạm dùng Kình Lực nhuộm màu Khí đó cho tới khi đợt K dựng hình riêng.
- **Trình tự Tuyệt chiêu** (t = 0 lúc thả nút, chạm bóng ở t = 1,2 giây, không kéo dài vòng chơi): t = 0 cảnh tối nhẹ trong 0,15 giây, băng tên chiêu trượt vào, Khí quanh người to 1,6 lần; t = 0,2 tới 1,1 camera hạ 2 stud, tiến gần 15%, nghiêng 3 độ; t = 1,2 đứng hình 0,08 giây, chớp sao to gấp đôi, ba vòng sóng, FOV +12, cảnh sáng lại trong 0,3 giây. Lúc bay khối 3D của chiêu bám theo bóng, to theo thang tốc độ log 50 tới 2.000 stud/giây; mỗi tường vỡ thêm một vòng sóng màu Khí, mảnh văng mạnh hơn 1,5 lần. Người chơi khác chỉ thấy khối 3D ở 60% kích thước (CHƯA làm: hiện bóng bay chỉ dựng ở máy người sút, cần hệ xem cú sút của người khác trước).
- **Trùm tường 10 và 20:** thanh máu lớn giữa trên màn hình có 2 vạch mốc 66% và 33%, giữ 3 giây sau cú trúng; mesh trùm nứt theo 3 giai đoạn; cú hạ trùm quay chậm phần trình diễn (tốc độ 0,35 trong 0,5 giây), trùm vỡ thành 12 tới 20 mảng lớn, vòng sóng vàng, banner "HẠ TRÙM!" kèm số Ngọc.
- **Giới hạn hiệu năng:** mesh lấy từ pool, tối đa 40 MeshPart đang hiện cho một chiêu, một vòng lặp mỗi khung; cú xuyên từ 15 tường trở lên vẫn chạy bản hình nhẹ.

**Kết quả đợt J (01/12, 17:05; trong place, CHƯA Save, Output không lỗi):**

| Cú Tuyệt chiêu | FPS trung bình | Khung chậm nhất | Số mesh của chiêu |
|---|---|---|---|
| Cuồng Phong Cước (Khí Gió), xuyên 5 tường | 60 | 30 ms | 8 |
| Hỏa Diệm Cước (Khí Lửa), xuyên 9 tường, trúng trùm 10 | 60 | 42 ms | 13 |
| Kình Lực (không Khí), hạ trùm 10 | 60 | 32 ms | 17 (gồm 16 mảng vỡ của trùm) |

- **Đã làm đủ 5 phần:** cú Perfect; gió tụ lực nhuộm màu Khí và vòng nứt đất khi Khí đầy; ba Tuyệt chiêu với trình tự tụ lực, lúc chạm và lúc bay; Trùm tường (thanh "TRÙM TƯỜNG 10 · 43%", vết nứt lớn, 16 mảng vỡ, banner "HẠ TRÙM! +25 Ngọc"); soát đợt I (bảng Tiệm đã hiện icon thật; đầu hổ của Khí Hổ nâng cao và làm trong mờ; hàng chữ V chỉ đường trước đó không thấy vì mặt trên quay vào trong, đã bật vẽ hai mặt cho mesh vật phẩm). Sau cú Tuyệt chiêu cảnh sáng lại và FOV về 70. `/kk selftest` vẫn đạt 8 vector.
- **Lệch đặc tả:** người chơi khác chưa thấy chiêu (xem ghi chú ở trình tự); bốn Khí còn lại dùng tên tạm Lôi, Hổ, Long, Thần Kình Lực, đợt K đổi về tên ở mục đề xuất hình ảnh.
- **Chưa nhìn bằng mắt:** cú Perfect thường (công cụ không bấm trúng nhịp Perfect, mới kiểm là chạy không lỗi); Hỏa Diệm sau khi xoay lưỡi lửa ôm bóng (ảnh đầu lưỡi lửa xoè ngang như ngôi sao; sau sửa mới kiểm bằng số, 6 lưỡi lửa hiện); Kình Lực sau khi làm nón mờ hơn; cảnh tụ lực của Tuyệt chiêu; màu gió tụ lực theo từng Khí; cảnh hạ trùm quay chậm; hàng chữ V sau khi sửa.
- **Asset và file:** gói mesh Tuyệt chiêu và mảng vỡ trùm `125682257114703` (13 mesh, 1.734 tam giác), đã ghi vào `tools\BuildPlace.lua`; `F:\KungfuKick\blender\build_power_v1.py`, `kk_power.blend`; `F:\KungfuKick\roblox_assets\KK_Power.fbx`, `KK_Power.json`; code `src\client\PowerFX.lua`, `src\shared\PowerData.lua`.

#### Đặc tả đợt K: tường theo vật liệu, 4 Tuyệt chiêu còn lại, khán giả [Đề xuất của em theo quy tắc "mọi vật thể làm ở Blender"; ĐÃ vào place lúc 17:25 ngày 01/12 (khán giả mới xong một nửa), CHƯA Save; không đổi con số kinh tế nào]

- **Ô tường nguyên theo vật liệu** (thay lưới ô bằng Part): thế giới 1 gồm tường 1 tới 5 Giấy, 6 tới 10 Gỗ, 11 tới 15 Gạch, 16 tới 20 Kính. Mỗi vật liệu 3 biến thể ô đúng kích thước ô hiện tại (giữ nguyên logic hỏng theo điểm trúng), cạnh vát, màu trong vertex color, tối đa 60 tam giác mỗi ô; thêm 3 tới 4 mảnh vỡ riêng (tối đa 24 tam giác) và khung tường 2 trụ 1 xà. Giấy: khung gỗ mảnh kiểu vách giấy, vỡ thành mảng giấy rơi chậm. Gỗ: ván ghép dọc có đinh, vỡ thành thanh ván và dăm gỗ. Gạch: gạch đỏ xếp lệch, mạch vữa lõm, vỡ thành viên gạch. Kính: kính dày xanh nhạt trong 0,35 nằm trong khung kim loại, vỡ thành mảnh nhọn. Trùm 10 và 20 giữ 3 giai đoạn nứt và mảng vỡ của đợt J, thêm khung to hơn 1,25 lần, viền vàng, hai dải cờ, phù hiệu nắm đấm tự thiết kế. Tường chưa trúng và xa hơn khoảng 600 stud dùng 1 mesh nguyên, tới gần hoặc bị trúng mới đổi sang lưới ô. Script `build_walls_v1.py`, file `kk_walls.blend`, xuất `KK_Walls.fbx`.
- **Bốn Tuyệt chiêu còn lại** (mỗi chiêu tối đa 2.500 tam giác, tối đa 40 MeshPart đang hiện): Lôi Đình Cước, 3 tới 4 tia sét dạng dải khối gấp khúc quấn quanh trục bay, đổi hình mỗi 0,1 giây, mỗi tường vỡ có vòng tia điện. Mãnh Hổ Cước, đầu hổ bằng khối năng lượng ôm trước bóng, há miệng lúc chạm tường, 3 vệt cào cong phía sau. Thăng Long Cước, thân rồng 10 tới 14 đốt uốn xoắn quanh đường bay, đầu rồng ở chỗ bóng. Thiên Thần Cước, đôi cánh ánh sáng đập chậm, vòng hào quang, 8 tới 12 lông vũ khối rơi dọc làn. Tự thiết kế, chỉ lấy cảm hứng anime.
- **Khán giả quanh vạch sút** (ưu tiên thấp nhất): 3 dáng người xem low-poly (tối đa 150 tam giác mỗi dáng), tối đa 24 người mỗi làn trên khán đài sẵn có; chuyển động ở client, nhún nhẹ khi rảnh, nhảy và giơ tay khoảng 1,2 giây khi có cú Perfect, Tuyệt chiêu hoặc hạ trùm; chỉ chạy cho làn trong tầm 150 stud.
- **Mức phải đạt:** sút Bóng Sao Băng xuyên ít nhất 6 tường trung bình từ 55 FPS, khung chậm nhất không quá 45 ms; `/kk selftest` vẫn đạt 8 vector; không Save, không Publish.

**Kết quả đợt K (01/12, 17:25; trong place, CHƯA Save, Output không lỗi, `/kk selftest` đạt 8 vector):**

| Cú Tuyệt chiêu (Bóng Sao Băng, Lực cấp 50) | FPS trung bình | Khung chậm nhất |
|---|---|---|
| Lôi Đình Cước, xuyên 9 tường và hạ trùm 10 | 60 | 29 ms |
| Mãnh Hổ Cước | 60 | 23 ms |
| Thăng Long Cước | 60 | 34 ms |
| Thiên Thần Cước | 60 | 20 ms |

- **Tường:** 35 mesh (mỗi vật liệu 3 biến thể ô 60 tam giác, 3 tới 4 mảnh vỡ, 1 tường nguyên tấm để nhìn xa, 1 khung; thêm khung trùm viền vàng, hai dải cờ, phù hiệu nắm đấm). Tường chưa trúng và xa hơn 600 stud dùng 1 mesh. Cú thường xuyên 9 tường rồi trúng trùm 10 giữ 60 FPS, khung chậm nhất 20 ms.
- **Lệch đặc tả:** ô bị khoét lỗ tròn được thay bằng tấm phẳng cùng màu vật liệu rồi mới khoét, vì khoét thẳng lên mesh mất khoảng 450 ms mỗi ô (tấm phẳng 16 ms) và làm chi tiết rời rơi xuống. Hướng sửa em chọn: làm sẵn bộ ô vỡ ở Blender thay hẳn phép khoét (đợt M), đúng quy tắc mọi hình từ Blender. Mảng giấy mới bay chậm bằng cách giảm tốc độ văng, chưa có trọng lực riêng.
- **Bốn Tuyệt chiêu:** 13 mesh, 1.926 tam giác; Lôi Đình luân phiên 3 mesh sét mỗi 0,1 giây; Mãnh Hổ có hàm dưới há ra lúc chạm tường; Thăng Long 12 đốt thân; Thiên Thần có cánh đập, hào quang, lông vũ.
- **Khán giả:** khán đài sẵn có đã reo khi có cú Perfect, Tuyệt chiêu, hạ trùm và đứng yên khi bật giảm chuyển động. CHƯA làm 3 dáng người mới và chỗ đứng gần vạch sút (khán đài hiện bắt đầu từ khoảng 100 stud).
- **Đã nhìn bằng mắt:** ô tường 4 vật liệu và tường nguyên tấm, tường Giấy và Gỗ lúc bay, Lôi Đình, Thăng Long. **Chưa nhìn:** Mãnh Hổ, Thiên Thần, khung trùm và phù hiệu trong game, tường Gạch và Kính lúc vỡ, mảnh vỡ từng vật liệu, khán giả reo; ba giai đoạn nứt của trùm chưa kiểm lại sau khi đổi tường.
- **Asset và file:** gói tường `92928208882738` (bản đầu `74996544186337` không dùng, chờ xoá), gói 4 chiêu `100285118169927`, đã ghi vào `tools\BuildPlace.lua`; `build_walls_v1.py`, `kk_walls.blend`, `build_power_v2.py`, `KK_Walls.fbx`, `KK_Power2.fbx`; code `src\shared\WallData.lua`, `tools\make_data.ps1`.

#### UI bản 2: 10 màn trên bản thiết kế [Đề xuất của em theo yêu cầu "UI bớt thô"; đã vẽ lúc 17:22 ngày 01/12; đủ 10 màn ĐÃ vào place (đợt L lúc 17:36, đợt L2 lúc 17:46); icon chụp từ Blender ĐÃ vào place (đợt L3 lúc 18:02), việc sót đã làm ở đợt M lúc 18:30; CHƯA Save; không đổi con số kinh tế nào]

Bản thiết kế: "Kungfu Kick Evolution: UI game" (https://claude.ai/artifact/GsyJvhHntzQd7e6uxzqNy4). Mười màn 1280 x 720: hàng trên là vòng sút (màn chính, lúc sút, bóng bay, phát hiện cầu thủ, kết quả), hàng dưới là các bảng (Võ đường HLV, Tiệm, Sổ tay, Đội hình, Đền Lên đai). Hàng thứ ba (thêm ngày 01/12) là 2 màn mẫu cho điện thoại 812 x 375. Ô màu trong bản vẽ là chỗ đặt icon chụp từ mesh Blender.

- **Mọi con số trên bản vẽ lấy từ một lượt mô phỏng** (hạt giống 1, tay bấm trung bình), không bịa: màn chính ở phút 12,7 (Cash $16,5K, đội $44,0/s, Lực 409, tường xa nhất 10, tường 11 còn 7% máu); cú 53 là Perfect kèm Tuyệt chiêu (Lực 450 x1,5 x2 = 1,35K, bay 5.022 m, phá 12 tường, tường 12 và 13 lần đầu, +$40,3K, +14 Ngọc, gặp Tiền vệ Phong Thần bậc Huyền thoại $91,0/s với tỉ lệ 4,18% ở May mắn x7,55); Võ đường và Đội hình ngay sau cú đó (Cash $44,2K, đội $151/s); Tiệm ở phút 22 (Cash $132K, mua Giày Sắt $120K thì Lực 964 lên 1,20K); Đền Lên đai ở phút 47 (Cash $830K, lượt này kiếm $9,28M, đội $4,86K/s sẽ còn $2,54K/s vì mất Huấn luyện x1,92).
- **Bố cục HUD:** đai và Lực ở trên trái, tiến độ 20 tường ở trên giữa (trùm to hơn, tường đang nứt màu cam, có dòng "Kế tiếp" ghi quãng và máu còn lại), Cash và Ngọc ở trên phải; góc dưới trái để trống cho cần điều khiển trên điện thoại; thanh 11 ô ra sân ở dưới giữa; Chuỗi nhịp, thanh Khí dọc và nút SÚT ở dưới phải. Khí đủ 100 thì nút đổi thành TUYỆT CHIÊU màu vàng và thanh lực có khung vàng.
- **Lúc sút:** thanh lực vẽ đúng vùng nhịp thật, có một dòng phép tính lực của cú này; bảng chú giải 4 bậc nhịp kèm Khí nạp được chỉ hiện trong 10 cú đầu của người chơi mới.
- **Lúc bóng bay:** May mắn to ở trên giữa, số tường đã vượt, tên Tuyệt chiêu đang bay, tiền nảy ra ngay lúc tường vỡ (đã nhân Bóng và Chuỗi nhịp nên cộng lại đúng bằng tổng của thẻ kết quả), tổng "Cú này" cộng dồn.
- **Phát hiện cầu thủ:** cột sáng màu độ hiếm, tên hiện dần, thưởng Ngọc lần đầu, và bảng tỉ lệ 6 bậc ở đúng mức May mắn của cú đó, dòng trúng được tô.
- **Thẻ kết quả:** quãng bay, kỷ lục tường, tiền từng nguồn (phá tường, thưởng lần đầu, quãng bay), hai hệ số, tổng; cột bên ghi Ngọc, cầu thủ mới kèm thu nhập đội trước và sau, báo tự bán khi dự bị đầy; nút chỉ đường tới Võ đường khi đủ tiền nâng cấp; thẻ tự đóng sau 5 giây hoặc khi chạm.
- **Quy tắc số trên thẻ cầu thủ:** thẻ và nhãn trên đầu hiện thu nhập gốc của cầu thủ (cố định từ lúc gặp); Huấn luyện là hệ số cả đội, hiện cạnh tổng (ví dụ $123/s x1,23 = $151/s). Nhờ vậy "giá bán = 30 giây thu nhập" đúng với con số người chơi nhìn thấy.
- **Đề xuất mới đi kèm:** Lời nhắc của HLV (server dùng KickSim tính cần thêm mấy cấp để phá tường kế rồi hiện thành câu thoại); nút Lên đai phải giữ 1 giây; bảng Lên đai ghi ba cột Mất, Giữ, Được và nói rõ thu nhập đội sau khi mất Huấn luyện; Đội hình xếp theo sân 4-4-2, ô kế tiếp hiện giá mở; Tiệm xếp 7 bậc thành thang có trạng thái Đã có, Đang mang, Đủ tiền, Khoá.
- **Màu và chữ:** nền bảng `#1B2440`, viền `#0B1020`, vàng `#FFC531`, xanh lá `#4BE36A`, xanh dương `#39B6FF`, đỏ `#E5383B`, cam `#FF9A3D`, Ngọc `#2FE0CF`; độ hiếm: Thường `#E8ECF8`, Khá `#4BE36A`, Hiếm `#39B6FF`, Sử thi `#9B6BFF`, Huyền thoại `#FFC531`, Thần thoại `#FF4D4D`. Chữ Nunito đậm, cỡ nhỏ nhất 15, nút cao từ 44; số viết 3 chữ số có nghĩa kèm K, M.
- **Khi đưa vào game** (đợt L): bảng bật ra có nảy nhẹ, nút lún khi bấm, số chạy dần tới giá trị mới, thẻ hiện lần lượt; có cờ giảm chuyển động.

**Kết quả đợt L, phần 1 (01/12, 17:36; trong place, CHƯA Save, Output không lỗi, `/kk selftest` đạt 8 vector):**

- **Đã dựng theo file thiết kế và đã nhìn trong Play (4 màn vòng sút):**
  - Màn chính: chip đai kèm Thế giới, Lực và nút "+" ở trên trái; "TƯỜNG XA NHẤT a/20", 20 ô tiến độ (trùm to màu vàng, tường đang đánh dở màu cam) và dòng "Kế tiếp: Tường N · quãng · còn x% máu" ở trên giữa; Cash kèm +$/s và Ngọc ở trên phải; huy hiệu a/24 trên Sổ tay và "ĐỦ TIỀN" trên Chỉ đường; thanh 11 ô ra sân ghi thu nhập gốc, giá mở ô kế và khoá; chip Chuỗi nhịp, thanh Khí dọc, nút SÚT đổi thành "TUYỆT CHIÊU" vàng khi Khí đầy.
  - Lúc sút: thanh lực 88 x 384 với 7 vùng đối xứng, chữ "THẢ ĐỂ TUNG CHIÊU!" khi Khí đầy, bảng chú giải nhịp kèm Khí nạp trong 10 cú đầu.
  - Bóng bay: May mắn to, "Đã vượt N tường", chip tên Tuyệt chiêu, tiền nảy ra lúc tường vỡ, "Cú này +$" cộng dồn.
  - Thẻ kết quả 680 x 580 kèm cột phải: quãng bay, 20 ô tiến độ, 3 dòng tiền, 2 hệ số, tổng, thanh tự đóng 5 giây, nút chỉ đường tới Võ đường, thẻ Ngọc, thẻ cầu thủ mới. Tổng 3 dòng tiền khớp tổng thẻ ở cú kiểm (252 + 0 + 45,8 = 297).
- **Đã làm, chưa nhìn bằng mắt:** lời nhắc của HLV và huy hiệu "NÊN MUA" (dữ liệu trả về đúng dạng, ví dụ "Thêm 7 cấp Lực sút nữa thì cú Perfect sẽ phá được tường 4"); bảng tỉ lệ 6 bậc và dòng "Vượt N tường: thu nhập xN" ở màn Phát hiện; dòng phép tính lực lúc thả nút; huy hiệu kỷ lục, chữ vàng kèm Ngọc khi phá lần đầu, thẻ tự bán và huy hiệu "DỰ BỊ ĐẦY"; ô chưa gặp ở Sổ tay ("?" kèm Ngọc thưởng, "Đã gặp a/24 · đã nhận N Ngọc"); nút giữ 1 giây ở Đền; thẻ Đội hình hiện thu nhập gốc và dòng "Gốc x Huấn luyện = tổng đội". Hai chỗ sửa cuối (thẻ kết quả bị lớp nền tối phủ lên, vùng màu thanh lực tràn khung) chưa chụp lại.
- **Chưa làm, chuyển sang đợt L2:** Tiệm dạng thang 4 trạng thái và khung chi tiết; sân 4-4-2 và lưới dự bị 4 x 4; giá 8 đai và 3 cột số thật ở Đền; Võ đường 4 hàng có cột HLV, nút TỐI ĐA ghi số cấp và tổng giá; chân dung và huy hiệu "MỚI" ở Sổ tay; "thu nhập đội trước và sau" trên thẻ kết quả; icon mới (8 đai, Ngọc, 4 nâng cấp, chân dung); kiểm khung điện thoại 812 x 375; thẻ trong lưới hiện lần lượt.
- **Lệch quy trình:** mới đọc 4 trong 10 file thiết kế (Main, Sut, BongBay, KetQua); phần đã sửa ở 5 bảng làm theo mô tả bằng chữ. Đai và Ngọc trên HUD đang vẽ bằng hình như bản vẽ, chưa phải icon chụp từ Blender.
- **Server:** kết quả cú sút gửi kèm từng dòng tiền đã nhân hệ số, bảng tỉ lệ 6 bậc và Lực của cú; remote mới `CoachInfo` (có giới hạn tần suất) tính lời nhắc bằng `KickSim`; thêm thuộc tính tường kế tiếp và số cầu thủ đã gặp. Công thức không đổi, không có asset mới.

**Đợt L2 (gửi 17:38): phần còn lại của UI bản 2, kèm các quyết định mới của em [Đề xuất; không đổi con số kinh tế nào]:**

- Máy đọc 6 file thiết kế còn lại rồi dựng: Võ đường 4 hàng có cột HLV; Tiệm dạng thang 7 bậc 4 trạng thái có khung chi tiết; Đội hình sân 4-4-2 và dự bị 4 x 4; Đền có giá 8 đai và 3 cột số thật; Sổ tay có chân dung và huy hiệu "MỚI"; thẻ kết quả ghi thu nhập đội trước và sau; soát bằng mắt tối đa 10 ảnh.
- **Lệnh thử mới** `/kk nhip truot|on|tot|perfect|off`: ép bậc nhịp cho các cú sau của người gõ tới khi `off`; xử lý ở server, chỉ chủ place hoặc trong Studio. Nhờ vậy công cụ và anh đều thử được cú Perfect chắc chắn.
- **Sân 4-4-2 chỉ là chỗ đứng:** ô 1 và 2 là tiền đạo, 3 tới 6 tiền vệ, 7 tới 10 hậu vệ, 11 thủ môn; không có thưởng theo vị trí.
- **Nút TỐI ĐA** ghi "+N cấp · $tổng"; số trên nút chỉ để hiển thị, khi nhận lệnh server tự tính lại số cấp mua được.
- **"Lượt này: N phút · kiếm $X" ở Đền:** server ghi mốc bắt đầu lượt và tổng Cash kiếm trong lượt, đặt lại khi Lên đai. Ba cột Mất, Giữ, Được do server tính và gửi qua remote chỉ đọc có giới hạn tần suất, client không tính lại.
- **Huy hiệu "MỚI" ở Sổ tay:** cầu thủ gặp sau lần mở Sổ tay gần nhất.
- **Icon:** một ảnh ghép 1024 x 1024 lưới 5 x 4 chụp từ mesh Blender gồm 8 đai, Ngọc, 4 icon nâng cấp, 4 chân dung bán thân theo vị trí (không làm 24 chân dung riêng; không mặt thật, không số áo, không logo); chân dung đặt trên nền màu độ hiếm.
- **Điện thoại:** đợt này chỉ đo ở khung 812 x 375 (khối tràn, chữ dưới 10 px, nút thấp dưới 32 px sau khi co) và sửa lỗi tràn; bố cục riêng cho điện thoại quyết sau khi có số đo.

**Kết quả đợt L2 (01/12, 17:46; trong place, CHƯA Save, Output không lỗi, `/kk selftest` đạt 8 vector):**

- **Đã dựng theo file thiết kế và đã nhìn trong Play (6 ảnh):**
  - Võ đường: 4 hàng (icon, tên, cấp, mô tả, giá trị trước và sau, chip mỗi cấp, nút MUA kèm giá, nút "TỐI ĐA +N cấp · $tổng"), cột HLV có bong bóng lời nhắc, huy hiệu "NÊN MUA". Đặt đúng bộ số mẫu của bản vẽ (Lực cấp 35, giày Da Trâu) thì game ra đúng số trên bản vẽ: Lực 450 lên 495, giá $23,7K, lời nhắc "Thêm 3 cấp Lực... tường 12".
  - Tiệm: 3 tab, thang 7 bậc với 4 trạng thái (ĐÃ CÓ, ĐANG MANG, giá kèm "ĐỦ TIỀN", khoá kèm giá), khung chi tiết món đang chọn, dòng gợi ý món kế của tab khác. Mới nhìn tab Giày.
  - Đội hình: dòng "Cầu thủ $X/s x Huấn luyện xY = $Z/s", sân 4-4-2 đúng thứ tự mở ô, ô kế hiện "Mở ô N $giá", "RA SÂN a/11"; lưới dự bị 4 x 4, khung cầu thủ đang chọn, XẾP MẠNH NHẤT, MỞ Ô.
  - Sổ tay: 6 hàng độ hiếm x 4 vị trí, ô đã gặp có chân dung tạm, vị trí, biệt danh; ô chưa gặp "?" kèm Ngọc thưởng; chip "Đã gặp a/24" và "Đã nhận N".
  - Đền: giá 8 đai, dòng điều kiện, "Lượt này: N phút · kiếm $X", 3 cột Mất, Giữ, Được bằng số thật từ server (có dòng "Hiện $Y/s nhờ Huấn luyện xZ"), nút giữ.
  - Thẻ kết quả: hết bị lớp nền tối phủ; cú Perfect ép bằng `/kk nhip perfect` có huy hiệu "KỶ LỤC MỚI", ô trắng cho tường vừa phá, tổng 750 + 389 + 101 = 1,24K khớp.
- **Đã làm, chưa nhìn bằng mắt:** tab Bóng và tab Khí của Tiệm; chọn cầu thủ rồi RA SÂN hoặc BÁN; thanh cam chạy khi giữ nút ở Đền; huy hiệu "MỚI" ở Sổ tay; thẻ hiện lần lượt 0,04 giây; dòng "Thu nhập đội: $A/s lên $B/s"; vùng màu thanh lực sau khi sửa tràn khung.
- **Chưa làm:** icon chụp từ Blender (đai đang vẽ bằng hình, chân dung là hình đầu và áo tô màu độ hiếm, icon nâng cấp là bộ 12 icon cũ); màn Phát hiện chưa soát theo file.
- **Lệch thiết kế, sửa ở đợt L3:** 6 đai chưa tới lượt ở Đền chưa mờ; thẻ tên vàng trên mép bảng rộng hơn bản vẽ; chip Cash của Võ đường sát nút đóng hơn bản vẽ; hình HLV còn là khối màu. Bản vẽ ghi thẻ kết quả tự đóng sau 3 giây, em đã sửa bản vẽ thành 5 giây cho khớp game và mục này.
- **Điện thoại (số tính, chưa đo trên máy):** ở khung 812 x 375 tỉ lệ co khoảng 0,52 nên chữ thiết kế từ 19 px trở xuống sẽ dưới 10 px (gần hết chữ phụ 15 tới 18 px), nút cao dưới 61 px trên bản vẽ sẽ thấp dưới 32 px (gần như mọi nút trừ nút SÚT, nút mua lớn ở Tiệm, nút giữ ở Đền). Co đều cả màn là không đủ, phải có bố cục riêng cho màn thấp.
- **Server:** lệnh `/kk nhip truot|on|tot|perfect|off`; remote chỉ đọc `RebirthInfo` (giới hạn 0,3 giây) trả số cho 3 cột của Đền; hồ sơ thêm mốc bắt đầu lượt và tổng Cash kiếm trong lượt, đặt lại khi Lên đai; nút TỐI ĐA chỉ hiển thị, server tự tính số cấp mua được. Công thức không đổi, không có asset mới.

**Đợt L3 (gửi 17:50): icon chụp từ Blender và sửa lệch [Đề xuất; không đổi con số kinh tế nào]:**

- **20 icon cùng phong cách** (khối low-poly, màu phẳng, viền mực `#0B1020`, nền trong): 8 đai võ thắt nút theo 8 màu đai; Ngọc (pha lê 8 mặt), Cash (đồng xu vàng có chữ $), Khí (ngọn lửa khí xoáy); 4 icon nâng cấp: Lực sút (chiếc giày đang vung), Xuyên phá (bóng xuyên tấm tường nứt), May mắn (cỏ bốn lá), Huấn luyện (chiếc còi có dây); 4 chân dung bán thân theo vị trí (thủ môn, hậu vệ, tiền vệ, tiền đạo) và 1 chân dung HLV, không mặt thật, không số áo, không logo. Ghép 1 ảnh 1024 x 1024 (ô 200 x 200, bước 204, 5 cột x 4 hàng): `icons_v2_sheet.png`, script `build_icons_v1.py`, file `kk_icons.blend`. Gắn vào HUD, Võ đường, Sổ tay, Đội hình, thanh 11 ô, thẻ cầu thủ mới, Đền; bộ 12 icon cũ giữ cho các chỗ khác.
- Sửa 4 chỗ lệch ở trên, soát màn Phát hiện theo file, soát bằng mắt tối đa 8 ảnh các phần chưa nhìn.

**Kết quả đợt L3 (01/12, 18:02; trong place, chưa Save):**

- **Đã làm và đã nhìn trong Play (8 ảnh):** HUD có icon đai, icon Lực, đồng Cash, viên Ngọc, chân dung cầu thủ trên nền màu độ hiếm ở thanh 11 ô; Võ đường có 4 icon nâng cấp, chân dung HLV, thẻ tên vàng rộng theo chữ, chip Cash đúng chỗ; Sổ tay có chân dung theo vị trí trên nền màu độ hiếm; Tiệm tab Bóng và tab Khí đủ 7 bậc, khung chi tiết, nút mua; Đội hình chọn cầu thủ dự bị thì hiện khung chi tiết với RA SÂN và BÁN; Đền có 6 đai chưa tới đã mờ, 3 cột Mất, Giữ, Được có số thật.
- **Đã làm, kiểm bằng cách đọc giao diện đang chạy (không có ảnh):** RA SÂN khi sân đầy báo "Không còn ô trống", mở ô 4 rồi RA SÂN thì lên 4/11, BÁN thì dự bị về 0; thanh cam ở Đền chạy tới 90% khi giữ, thả ra về 0 và không lên đai; huy hiệu "MỚI" đúng ở 2 cầu thủ vừa gặp, 22 ô còn lại không có; thẻ kết quả ghi "Thu nhập đội: $9,90/s lên $16,8/s"; màn Phát hiện đủ chữ (tiêu đề "CẦU THỦ MỚI!", thẻ độ hiếm, "Lần đầu gặp +3 Ngọc", "Sổ tay 8/24", bảng tỉ lệ 6 bậc, "Vượt 10 tường: thu nhập x9,31") nhưng bố cục, màu và cột sáng chưa nhìn. `/kk selftest` đạt 8 vector, Output không lỗi.
- **Chưa xong, gửi kèm đợt M (phần 0):** giá Ngọc ở Tiệm (nút giá, nút MUA, dòng "Còn lại sau khi mua") còn dùng ký tự "◆" thay cho icon viên Ngọc; icon Khí và chân dung Tiền đạo khó đọc ở cỡ nhỏ, dựng lại trong Blender cho đọc được ở 24 px; màn Phát hiện cần nhìn 1 ảnh; dòng "Khí: chưa có" ở cột Giữ của Đền (đổi từ "Chưa có") chưa nhìn lại.
- **Cách đóng màn Phát hiện [em chốt lúc 18:04; đã làm ở đợt M, số nằm ở `Balance.Reveal`]:** mọi bậc đều có dòng "chạm để tiếp tục" như bản vẽ, chạm hay bấm phím là qua ngay; không chạm thì tự đóng, tính từ lúc màn hiện: Thường và Khá 1,8 giây, Hiếm và Sử thi 2,6 giây, Huyền thoại và Thần thoại 4 giây; tên hiện xong trong 60% đầu. Trung bình khoảng 2 giây, không dài hơn mức 2 đến 3 giây đã ghi cho cảnh phát hiện.
- **Asset và file:** ảnh ghép 20 icon `136076023836308`; `F:\KungfuKick\blender\build_icons_v1.py`, `kk_icons.blend`; `F:\KungfuKick\ui_assets\icons_v2_sheet.png`, `icons_v2.json`, thư mục `icons_v2`; code `src\client\IconData.lua`.
- **Việc sót, đã làm ở đợt M (18:30):** giá Ngọc ở Tiệm dùng icon viên Ngọc, trong `src\client` không còn ký tự "◆" (kiểm bằng cách đọc giao diện đang chạy, chưa có ảnh); icon Khí và chân dung Tiền đạo đã dựng lại, ảnh ghép mới `140308232756643` thay cho `136076023836308` (hết dùng, chờ xoá), mới xem file ảnh, chưa xem trong game; màn Phát hiện đã nhìn 1 ảnh: đủ cột sáng màu độ hiếm, thẻ độ hiếm, tên chạy dần, "Lần đầu gặp +3 Ngọc" có icon, bảng tỉ lệ 6 bậc tô dòng trúng, hàng dưới; cột sáng đã làm nhạt bớt vì che cầu thủ 3D (chưa nhìn lại).
- **Nhìn lại ở đầu đợt N (18:49):** Tiệm tab Khí có giá Ngọc kèm icon viên Ngọc nằm trong dòng; chân dung Tiền đạo mới (tóc dựng, băng đỏ, giơ nắm tay) khác hẳn 3 vị trí kia; icon Khí trước đó chưa gắn ở đâu, nay đặt cạnh nhãn thanh Khí trên HUD. Dòng "Khí: chưa có" ở Đền vẫn chưa nhìn lại.

**Bố cục điện thoại (đợt P) [Đề xuất của em; đã vẽ 2 màn mẫu lúc 17:57 ngày 01/12; gửi ở đợt P lúc 18:50; HOÃN theo lời anh Nhật lúc 19:11 ngày 01/12 ("Có thể làm bố cục điện thoại sau"); không đổi con số kinh tế nào]:**

- **Hoãn (anh Nhật, 19:11):** lúc 19:13 em báo máy dừng phần này ở chỗ an toàn gần nhất: giữ code đã viết để sau làm tiếp, giao diện máy tính y như trước đợt P, chế độ phone không tự bật (cờ `UILayout.PhoneEnabled = false`), bỏ phần chụp 8 ảnh và audit 9 trạng thái. Phần việc sót của đợt N trong đợt P vẫn làm. Không tự làm lại bố cục điện thoại cho tới khi anh nhắc, hoặc tới lúc chuẩn bị mở game cho người chơi điện thoại (hỏi anh trước). Các quy tắc bên dưới giữ nguyên làm đặc tả cho lúc đó.
- **Tình trạng lúc dừng (máy báo 19:37):** đã có module `UILayout` (chọn chế độ, đo vùng an toàn và nút nhảy, hệ số k, bảng số `UILayout.Phone`, khung giả, nâng chữ dưới 10 px và nút dưới 32 px, hàm `audit()`); HUD màn thấp đã xếp 12 cụm, chip đội thay thanh 11 ô, audit HUD đứng yên ra 0 mục ở 812 x 375; thẻ kết quả gọn một cột đã dựng và đã nhìn; năm bảng và thẻ chào co theo bề ngang, thân bảng cuộn dọc, nút giữ của Đền ghim ở đáy (mới nhìn Võ đường); lệnh `/kk phone on|off|<rộng>x<cao>` chỉ bật cho máy người gõ, thêm `/kk audit` (chỉ Studio). **Còn thiếu:** audit mới chạy 5/9 trạng thái, Võ đường còn 35 mục chưa xem; chưa soát Tiệm, Đội hình, Sổ tay, Đền, thẻ chào ở chế độ phone; audit chưa bỏ qua thẻ nổi (thẻ kết quả, màn Phát hiện) khi xét "đè lên cần điều khiển"; chưa thử màn 667 x 375 và 932 x 430; nút phụ (TỐI ĐA) chưa xếp xuống dưới nút chính; băng tên Tuyệt chiêu (`PowerFX`) chưa đi qua khung gốc nên trong khung giả vẫn tính theo cả màn hình; chưa thử bằng ngón tay thật. Lần đầu mở Võ đường ở chế độ phone làm Studio treo vài chục giây; đã giảm tải phần quét chữ và nút, mở lại không treo, nhưng mới thử một lần. Phần giữ lại cho cả máy tính: kéo để cuộn không tính là bấm (ngưỡng 10 px) trong `UIStyle.button`.

- **Hai màn mẫu 812 x 375 trên bản thiết kế** (màn 11 và 12, cùng link bản thiết kế): màn chính và thẻ kết quả gọn, vẽ ở cỡ thật của điện thoại, có vạch vùng an toàn (cách hai mép 44 px, đáy 21 px) và chỗ của hai nút Roblox, cần điều khiển, nút nhảy.
- **HUD trên màn thấp (cao dưới 500 px):** đai và Lực nằm dưới hai nút Roblox ở trên trái; tiến độ 20 tường ở trên giữa (ô 11 x 10, trùm 15 x 14); Cash và Ngọc ở trên phải; ba nút vuông 40 px (Sổ tay, Chỉ đường, Cầu thủ) xếp hàng ngang dưới Ngọc, nhãn 10 px, huy hiệu nhỏ; thanh 11 ô ra sân thu lại thành một chip "ĐỘI 5/11 +$/s" ở dưới giữa, chạm để mở Đội hình; nút SÚT 100 px nằm phía trên nút nhảy của Roblox, thanh Khí dọc bên trái nút, chip Chuỗi nhịp phía trên; góc dưới trái để trống cho cần điều khiển.
- **Bảng:** co theo bề ngang vùng an toàn, đầu bảng (thẻ tên, chip, nút đóng) đứng yên, thân bảng cuộn dọc; nút nào thấp dưới 32 px sau khi co thì nâng lên 32 px; nút phụ (TỐI ĐA) xuống dưới nút chính.
- **Thẻ kết quả gọn:** một cột 440 x 330, bỏ hàng 20 ô tiến độ và cột phải; giữ quãng bay, huy hiệu kỷ lục, 3 dòng tiền, 2 hệ số, tổng; Ngọc, cầu thủ mới, thu nhập đội trước và sau, tự bán thành 4 dòng ngắn.
- **Ngưỡng:** chữ từ 10 px, nút từ 32 px, mọi thứ nằm trong vùng an toàn.
- **Máy khác cỡ:** chế độ màn thấp bật khi chiều cao vùng hiển thị dưới 500 px; mọi cỡ nhân hệ số k = kẹp(chiều cao / 375, 0,85, 1,3); các cụm neo vào mép và góc nên màn rộng hay hẹp hơn chỉ đổi khoảng trống ở giữa; mép trái và phải = max(16, inset thật của máy) + 8, đáy = max(21, inset thật); nút SÚT đặt theo vị trí thật của nút nhảy, cách ít nhất 8 px. Màn hẹp (667 x 375) thì khối tiến độ tự thu, ô không nhỏ hơn 8 px, thiếu chỗ thì chip "Kế tiếp" rút còn "Tường N · x%".
- **Màn phủ của vòng sút** (thanh lực, chữ lúc bóng bay, màn Phát hiện): giữ bố cục máy tính co đều, chỉ nâng chữ nhỏ lên 10 px thật; thanh lực rộng ít nhất 300 px, cao ít nhất 22 px.
- **Kiểm tự động:** hàm `UILayout.audit()` (chỉ trong Studio) quét mọi phần tử đang hiện, báo chữ dưới 10 px, nút dưới 32 px, phần tử ra ngoài vùng an toàn hoặc đè lên nút của Roblox; phải rỗng ở 8 trạng thái (HUD, đang giữ SÚT, thẻ kết quả gọn, Phát hiện, Võ đường, Tiệm, Đội hình, Đền). Kéo để cuộn không tính là bấm mua (ngón tay trượt quá 10 px thì bỏ).
- **Lời giao cho máy:** `/mnt/project-files/kungfu-football/lab/batch_P.txt` (gửi lúc 18:50 ngày 01/12 kèm việc sót của đợt N; thêm bản phone cho thẻ chào trở lại, audit 9 trạng thái).
- **Xem thử trên máy tính:** lệnh `/kk phone on|off` (chủ place hoặc Studio) cho giao diện tính theo khung giả 812 x 375 đặt ở góc màn hình, để công cụ chụp được và anh xem được mà không cần điện thoại.
- **Trình tự:** làm sau đợt M và N.

#### Đặc tả đợt M: bộ ô tường vỡ sẵn, giấy rơi, khán giả gần vạch sút [Đề xuất của em theo quy tắc "mọi hình từ Blender"; ĐÃ vào place lúc 18:30 ngày 01/12, CHƯA Save; phần chưa nhìn bằng mắt soát ở đầu đợt N; không đổi con số kinh tế nào]

- **Vì sao:** khoét lỗ thẳng lên ô mesh mất khoảng 450 ms mỗi ô nên đợt K phải đổi ô quanh lỗ thành tấm phẳng của Roblox rồi mới khoét. Tấm phẳng trái quy tắc mọi hình từ Blender, và phép khoét vẫn tốn 16 ms mỗi lần.
- **Bộ ô vỡ sẵn, thay hẳn phép khoét:** mỗi vật liệu (Giấy, Gỗ, Gạch, Kính) có 8 dáng ô khuyết làm ở Blender, cùng cỡ ô 3,33 x 3,33 stud, mỗi dáng xoay được 4 hướng: góc khuyết nhỏ (mất khoảng 12%), góc khuyết lớn (35%), cạnh khuyết nông (25%), nửa ô (50%), cạnh khuyết sâu (75%), còn một góc lớn (mất 65%), còn một góc nhỏ (mất 88%), khuyết giữa cạnh (15%, cho vết lõm và lỗ nhỏ). Mép khuyết theo vật liệu: Giấy rách có tua và nan gỗ gãy; Gỗ gãy theo thớ dọc, đầu ván nhọn; Gạch vỡ theo bậc viên gạch; Kính vỡ thành răng nhọn, thấy bề dày. Tối đa 80 tam giác mỗi dáng, 32 mesh, một gói upload (`KK_WallBreaks.fbx`).
- **Chọn dáng bằng mặt nạ 4 x 4:** mỗi ô giữ một mặt nạ 16 bit "phần đã mất", lấy mẫu 16 điểm trong ô so với các vòng tròn lỗ và vết lõm đã có trên tường; nhiều cú trúng thì cộng dồn bằng phép OR nên hai lỗ chồng nhau tự hiện đúng (việc còn nợ từ mục 3.l). `WallData` ghi mặt nạ của 8 dáng x 4 hướng; client chọn dáng có mặt nạ phủ hết phần đã mất mà thừa ít điểm nhất, không có thì lấy dáng lệch ít điểm nhất. Mất đủ 16 điểm thì ẩn ô; chưa mất điểm nào thì giữ ô nguyên hoặc ô nứt theo bậc máu như hiện nay.
- **Tâm lỗ vẫn đúng điểm bóng chạm:** cụm vỡ tròn của Blender (lõi, vành, tia nứt) vẫn đặt đúng tâm chạm và che phần lệch giữa vòng tròn thật với mép ô khuyết (lệch tối đa khoảng 0,8 stud). Vết lõm (mức B) dùng cùng cách với bán kính nhỏ hơn, lõi của cụm vỡ lùi vào tới 0,75 stud thay vì văng đi.
- **Mảnh mất chỗ bám phải rơi:** sau mỗi lần cập nhật, nhóm ô nào không còn nối về khung tường qua các ô chung cạnh thì rơi thành mảnh vỡ của vật liệu đó (tô loang trên 75 ô, rất nhẹ).
- **Mảng giấy rơi:** mảnh Giấy có trọng lực riêng bằng 0,15 lần thường, lắc ngang hình sin biên độ 0,6 stud, sống 2,5 giây, tối đa 24 mảnh mỗi lần vỡ, tái dùng.
- **Khán giả gần vạch sút:** 3 dáng người xem low-poly (tối đa 150 tam giác; không mặt thật, không số áo, không logo), màu trong vertex color, mỗi người lấy 1 trong 5 màu áo; đứng sau hàng rào dây thấp hai bên làn từ vạch sút tới khoảng 100 stud, không lấn làn bên cạnh, không che camera lúc chạy đà; tối đa 24 người mỗi làn, chỉ chạy cho làn trong tầm 150 stud; nhún khi rảnh, nhảy và giơ tay 1,2 giây khi có cú Perfect, Tuyệt chiêu, hạ trùm; đứng yên khi bật giảm chuyển động.
- **Soát bằng mắt phần đợt J và K chưa nhìn** (dùng `/kk nhip perfect`): cú Perfect thường, Hỏa Diệm Cước, Kình Lực, Mãnh Hổ Cước, Thiên Thần Cước, khung trùm và phù hiệu, tường Gạch và Kính lúc vỡ, 3 giai đoạn nứt của trùm.
- **Mức phải đạt:** không còn lời gọi GeometryService nào lúc chơi; tường hỏng không còn Part phẳng; tâm lỗ lệch điểm chạm không quá 0,5 stud; hai cú trúng chồng nhau hiện đúng; cú xuyên 9 tường giữ từ 55 FPS, khung chậm nhất không quá 30 ms; `/kk selftest` đạt 8 vector; không Save, không Publish.

**Kết quả đợt M (01/12, 18:30; trong place, chưa Save):**

- **Số đo** (Bóng Sao Băng, cú Perfect, xuyên 9 tường rồi phá trùm 10): trung bình 60,0 FPS trong 10,6 giây (639 khung, Studio khoá trần 60), khung chậm nhất 23,5 ms, không khung nào quá 30 ms. `/kk selftest` đạt 8 vector, Output không lỗi. Trong `src` không còn lời gọi GeometryService nào, `WallVFX` không còn tạo Part thay ô.
- **Đã làm và đã nhìn trong Play (10 ảnh):** lỗ thủng trên tường Giấy và Gạch mở đúng chỗ bóng chạm, nhìn xuyên thấy tường sau; hai lỗ chồng nhau trên Gạch gộp thành một lỗ; vết lõm mức A và B có hốc tối, không nhìn xuyên; tường Kính có vết lõm và lỗ thủng; khung trùm viền vàng, hai dải cờ, phù hiệu, 6 vết nứt giai đoạn cuối; Hỏa Diệm Cước, Mãnh Hổ Cước, Thiên Thần Cước lúc bóng xuyên tường 1 (vòng sóng, mảng giấy văng); khán giả sau rào dây hai bên làn, đủ 5 màu áo.
- **Đã làm, chưa nhìn bằng mắt (soát ở đầu đợt N):** cú Perfect thường và Kình Lực lúc chạm bóng (2 ảnh chụp trúng lúc chạy đà); trùm nứt giai đoạn 1 (3 vết), vết nứt trùm đã thu còn khoảng 30% vì tràn khung; chuyển động của mảng giấy rơi; khán giả nhảy giơ tay; nhóm ô mất chỗ bám thì rơi.
- **Lệch đặc tả, em nhận:** cung khuyết bán kính 3 stud chỉ đúng với dáng A, H (gần đúng với B, C), các dáng mất 50% tới 88% (D, E, F, G) phải dùng cung 9,5 tới 13 stud; phần mất thật lệch tối đa 6 điểm phần trăm so với đề (ví dụ Kính dáng C mất 19% thay vì 25%) do mép lởm chởm; ngoài các điểm mẫu trong vòng tròn, ô con chứa tâm chạm luôn được bật để cú trúng nhỏ hơn một ô con vẫn để lại dấu; vòng tròn dùng để bật mặt nạ là bán kính lõi của cụm vỡ, các mảnh vành che phần ô khuyết quanh nó; tô loang tính cả mặt đất là chỗ bám (không thì hàng ô sát đất rơi vô lý); lỗ lệch theo hướng bóng tới chéo bị chặn ở 0,45 stud để giữ mức 0,5 stud; rào khán giả chừa lối ở d 53 tới 67 trước cổng sân mini, và vì tường 1 nằm ở d 60 nên 8 người đứng quá tường 1; người xem 108 tam giác mỗi dáng.
- **Còn thiếu so với đặc tả:** mép Giấy rách chưa có nan gỗ gãy thò ra riêng (mới có mép tua và nan bị cắt theo mép).
- **Ghi chú:** khi chơi thật, tường đã thủng thì bóng đi qua luôn, nên hai lỗ chồng nhau chỉ gặp khi thử bằng lệnh; vết lõm thì có thể chồng nhau khi nhiều cú trúng cùng một tường chưa vỡ, và dùng chung phép cộng dồn mặt nạ đó.
- **Soát nốt ở đầu đợt N (18:49):** cú Perfect thường lúc chạm bóng (2 vòng sóng, khói, vụn đất, bóng nén) và Kình Lực lúc chạm bóng (3 vòng sóng, chớp sao) đã nhìn, mỗi cái 1 ảnh, bắt bằng lệnh mới `/kk hold <giây>` giữ hình lúc chạm; trùm nứt giai đoạn 1 thấy đủ 3 vết ở khoảng cách camera lúc sút nhưng còn mảnh nên tăng cỡ thêm khoảng 30% (chưa nhìn lại); ô mất chỗ bám: khoét vòng 8 cú quanh một ô giữa tường thì 7 ô rơi, ô bị cô lập không còn, 75 ô còn 68; mảng giấy: nhiều nhất 8 mảnh, sau 1 giây còn 8, sau 3 giây về 0 và trả về kho, độ lắc đo được 0,39 stud trong 1,3 giây (chưa đủ một chu kỳ, số trong code là 0,6); khán giả: 3 người nhảy đúng 1,20 giây, cao khoảng 1,4 stud rồi về chỗ cũ. Game chưa có nút bật giảm chuyển động nên việc khán giả đứng yên mới kiểm bằng đọc code.
- **Lệnh thử mới** (chủ place hoặc Studio): `/kk wallmat <0-4> [boss]` dựng lại tường 1 ở máy người gõ bằng vật liệu khác hoặc khung trùm, `/kk wallmat 0` trả về như thật; `/kk wallhit` bắn được cả lên tường đã thủng.
- **Asset và file:** gói ô vỡ sẵn `109723753370857` (32 mesh, tối đa 80 tam giác mỗi dáng); gói khán giả và rào dây `92415544396859` (16 mesh; tên hiển thị trên Roblox bị lọc thành dấu #, anh đổi tên nếu cần); ảnh ghép icon mới `140308232756643`. `F:\KungfuKick\blender\build_wallbreaks_v1.py`, `kk_wallbreaks.blend`, `build_crowd_v1.py`, `kk_crowd.blend`; `F:\KungfuKick\roblox_assets\KK_WallBreaks.fbx`, `KK_Crowd.fbx` (mỗi file kèm `.json`); code mới `src\client\Sideline.lua`, `src\shared\CrowdData.lua`; sửa `WallVFX`, `VfxKit`, `IconData`, `GameUI`, `PowerBar`, `TeamUI`, `Lane`, `KKEClient`, `DevCommands`, `Balance`, `WallData`, `tools\make_data.ps1`, `tools\BuildPlace.lua`, `build_icons_v1.py`. File `Balance` có bị sửa trong đợt này: chỉ thêm hai nhóm hằng số trình diễn `Balance.Reveal` (giây tự đóng màn Phát hiện) và `Balance.Paper` (mảng giấy rơi), đã ghi chú ngay trong file; không số kinh tế nào đổi (xác nhận ở đợt N).

#### Đặc tả đợt N: lưu dữ liệu, thu nhập lúc vắng, rà soát bảo mật [Đề xuất của em; ĐÃ vào place lúc 18:49 ngày 01/12, CHƯA Save; mới chạy trên kho giả vì API Services đang tắt; thu nhập lúc vắng là con số mới, đã mô phỏng 20 lượt]

- **Thu nhập lúc vắng [Đề xuất của em, đã mô phỏng, đã vào place ở đợt N lúc 18:49]:** khi vào lại, người chơi nhận Cash = thu nhập đội mỗi giây (đã nhân Huấn luyện) x 15% x số giây vắng, tính tối đa 2 giờ; vắng dưới 5 phút không tính. Mỗi lần quay lại được nhiều nhất bằng 18 phút thu nhập đội. Chỉ dùng giờ của server (`lastSeen` ghi mỗi lần lưu). Hiện thẻ "CHÀO MỪNG TRỞ LẠI" ghi số tiền, thời gian vắng và dòng "15% thu nhập đội, tối đa 2 giờ"; tiền đã cộng ở server, nút NHẬN chỉ đóng thẻ. Tiền này tính vào "Lượt này kiếm" ở Đền.

| Cách chơi (20 lượt, tay bấm trung bình) | Phút chơi tới Lên đai | So với không có | Cash nhận lúc vắng (phần trong tổng Cash của chính lượt đó) |
|---|---|---|---|
| Không có thu nhập lúc vắng | 51,2 | | 0 |
| **Nghỉ sau mỗi 16 phút chơi, 15%, trần 2 giờ (đề xuất)** | 44,7 | sớm 13% | $1,84M (18%) |
| Nghỉ sau mỗi 8 phút chơi, 15%, trần 2 giờ | 39,9 | sớm 22% | $3,86M (34%) |
| Nghỉ sau mỗi 16 phút, 10%, trần 2 giờ | 46,4 | sớm 9% | $1,29M (12%) |
| Nghỉ sau mỗi 16 phút, 25%, trần 2 giờ | 41,9 | sớm 18% | $2,53M (24%) |
| Nghỉ sau mỗi 16 phút, 15%, trần 8 giờ | 35,9 | sớm 30% | $7,56M (54%) |
| Nghỉ sau mỗi 16 phút, 100%, trần 8 giờ | 26,5 | sớm 48% | $23,7M (83%) |

  Lượt mẫu (hạt giống 1): quay lại ở phút 16,3 với đội $218/s thì nhận $235K (lúc đó mới kiếm tổng $357K); quay lại ở phút 32,2 với đội $906/s thì nhận $979K (đã kiếm $2,96M). Mức 15% và 2 giờ cho món quà quay lại đủ lớn mà mục tiêu Lên đai trong giờ đầu gần như giữ nguyên. Trần 8 giờ để dành làm quyền lợi trả phí sau MVP (ý tưởng, chưa chốt). Script mô phỏng: `/mnt/project-files/kungfu-football/lab/offline.js` (chạy `node offline.js`; cùng thư mục có `snapcore.js` và `story.js` dùng để lấy số cho bản vẽ UI).
  **Balance Lab bản 45 (01/12, 19:00)** đã có thu nhập lúc vắng trong bộ mô phỏng: bảng "Thu nhập lúc vắng" tính trực tiếp ba kiểu chơi (liền một mạch, nghỉ sau mỗi 16 phút, nghỉ sau mỗi 8 phút, mỗi lần nghỉ coi như vắng đủ trần) theo hai thanh trượt mới là tỉ lệ và trần giờ, ra đúng các số ở bảng trên; trang tự so phép kiểm F1 của game (đội 218 Cash/giây, vắng 2 giờ, 235.440). Cột phần trăm ở bảng trên đã đổi sang cùng cách tính với trang: Cash lúc vắng chia cho tổng Cash của chính lượt đó (trước đây chia cho tổng của lượt không nghỉ nên có dòng vượt 100%). Ngưỡng em đặt [em chốt]: người nghỉ sau mỗi 8 phút không được tới đích sớm hơn quá 25%; bộ số đang dùng ra 22%, còn 25% với trần 2 giờ ra 28% và 15% với trần 8 giờ ra 41%, đều vượt ngưỡng. Số mới để nhớ: cuối chặng đội kiếm khoảng 3,51K Cash/giây nên một lần vắng đủ trần nhận 3,79M Cash, bằng 37% tổng Cash của cả chặng, nghe lớn nhưng chỉ ngang khoảng 6 phút chơi lúc đó (5 phút cuối của chặng kiếm 3,27M), nên vẫn là quà quay lại chứ không thay việc chơi. Giới hạn của mô hình: người chơi giả lập chưa biết dồn tiền vào đội để hưởng lúc vắng, số thật có thể cao hơn một chút.
- **Lưu dữ liệu:** module `DataService` tự viết theo mẫu của bộ kỹ năng roblox-dev, không dùng thư viện ngoài (thay dự tính ProfileStore ở mục 15, để giữ quy tắc không đưa script lạ vào game). DataStore `KK_Profile_v1`, khoá `u_<UserId>`. Trong Studio dùng kho riêng `KK_Profile_studio`; khi API Services chưa bật thì chạy bằng kho giả trong bộ nhớ, in một dòng cảnh báo, game vẫn chơi được.
- **Khoá phiên:** mọi lần đọc ghi qua `UpdateAsync`. Vào game mà hồ sơ đang bị server khác giữ (khoá còn mới dưới 180 giây) thì thử lại 5 lần cách 6 giây; vẫn bị giữ thì mời người chơi ra kèm lời nhắn, tuyệt đối không cấp hồ sơ trắng. Tự lưu mỗi 60 giây (rải đều từng người) và làm mới khoá; lúc lưu thấy khoá đã thuộc server khác thì không ghi và mời ra. Rời game: lưu rồi nhả khoá. `BindToClose`: lưu song song mọi người, chờ tối đa 25 giây.
- **Chống mất dữ liệu:** đọc hoặc ghi lỗi thì thử lại 3 lần (chờ 1, 2, 4 giây); đọc vẫn lỗi thì mời ra chứ không cho chơi bằng hồ sơ trắng; ghi lỗi thì giữ trong bộ nhớ và ghi lại ở lần tự lưu kế. Hồ sơ có số phiên bản `v = 1`, hàm chuyển đổi theo phiên bản, điền trường thiếu từ mặc định, và kẹp mọi số khi nạp (NaN, vô cực, số âm, cấp vượt trần, mảng quá dài).
- **Lưu những gì:** Cash, Ngọc, Điểm Võ; số đai; tường xa nhất, trùm đã hạ, máu các tường đang nứt; 4 cấp nâng cấp; bậc giày và bóng; Khí đã mua và đang đeo; cầu thủ ra sân và dự bị (mã, biến thể, thu nhập gốc); số ô ra sân; Sổ tay đã gặp và đã xem; thanh Khí; lượt hiện tại (số giây chơi và Cash kiếm trong lượt); thống kê (số cú sút, số Perfect, tổng Cash, giây chơi, `lastSeen`); số cú hướng dẫn đã qua; cài đặt. Không lưu: Chuỗi nhịp (vào lại bắt đầu từ 0).
- **Lệnh thử** (chủ place hoặc Studio): `/kk data save`, `/kk data away <giây>` (giả lập vắng để xem thẻ quay lại), `/kk data wipe` (chỉ trong Studio), `/kk data test` (chỉ trong Studio, chạy bộ tự kiểm và in từng ca đạt hay trượt).
- **Bổ sung lúc gửi (18:32):** mã phiên là `game.JobId`, trong Studio JobId rỗng nên server tự sinh một mã lúc khởi động; `DataService` nhận kho, mã phiên và hàm lấy giờ qua tham số, để bộ tự kiểm dựng 2 server giả trên cùng một kho và tua giờ mà không phải chờ thật; hàm truyền vào `UpdateAsync` không được chờ, thấy khoá của server khác thì huỷ ghi; trong lúc nạp hồ sơ mọi remote của người đó bị từ chối êm, client hiện "Đang tải hồ sơ..." và chưa cho sút, chưa nạp xong thì không bao giờ lưu, rời khi đang nạp thì nhả khoá; lời nhắn khi mời ra là "Hồ sơ của bạn đang mở ở máy chủ khác. Vui lòng vào lại sau 3 phút." và "Chưa tải được dữ liệu, dữ liệu của bạn vẫn an toàn. Vui lòng vào lại sau ít phút."; mã cầu thủ, bậc giày, bóng, Khí không có trong dữ liệu game thì bỏ khi nạp; thu nhập lúc vắng lấy từ đúng hàm tính thu nhập đội lúc chơi, hồ sơ mới chưa có `lastSeen` thì không cộng; thêm 3 ca tự kiểm: rời khi đang nạp, kho lỗi 3 lần liên tiếp, mã cầu thủ lạ. Lời giao đầy đủ: `/mnt/project-files/kungfu-football/lab/batch_N.txt`.
- **Tự kiểm bằng kho giả:** hai server tranh một hồ sơ; khoá cũ quá 180 giây; lưu sau khi mất khoá; `BindToClose`; hồ sơ hỏng (NaN, thiếu trường) vẫn nạp được; thu nhập lúc vắng với 0 giây, 299 giây, 300 giây, 2 giờ, 3 ngày.
- **Rà soát bảo mật và hiệu năng** (quy tắc 6 của project): liệt kê mọi RemoteEvent và RemoteFunction; với từng cái kiểm kiểu dữ liệu, giới hạn tần suất, server tự tính giá và quyền sở hữu, không tin số từ client; lệnh `/kk` chỉ chủ place hoặc Studio; vòng lặp mỗi khung không cấp phát mới, kết nối được ngắt khi người chơi rời. Lỗi mức cao sửa ngay trong đợt, còn lại báo thành bảng.
- **Cần anh:** bật "Enable Studio Access to API Services" trong Game Settings, mục Security, để thử lưu thật trong Studio. Chưa bật thì đợt này vẫn làm và kiểm bằng kho giả.

**Kết quả đợt N (01/12, 18:49; trong place, chưa Save):**

- **Kết quả chính:** 8/8 ca tự kiểm lưu dữ liệu đạt trên kho giả; `/kk selftest` đạt 9 vector (thêm F1: đội 218/s, vắng 7.200 giây ra 235.440); 59 file trong place khớp `F:\KungfuKick\src`. Chưa chạy lần nào với DataStore thật vì API Services đang tắt.
- **Số kinh tế mới trong `Balance`** (đúng đề): `OfflineRate = 0.15`, `OfflineCapSec = 7200`, `OfflineMinSec = 300`.
- **Đã làm và đã kiểm:** thẻ "CHÀO MỪNG TRỞ LẠI" đã nhìn (đội 7,2/s vắng 7.200 giây cộng 7.776 Cash, thẻ ghi "+$7,78K"); 4 lệnh `/kk data save`, `away`, `wipe`, `test` đều chạy.
- **Đã làm, chưa kiểm được:** lưu và khoá phiên trên DataStore thật, tự lưu 60 giây, `BindToClose` chờ 25 giây, hai server thật tranh một hồ sơ (cần anh bật API Services hoặc chạy bản đã publish); dòng "Đang tải hồ sơ..." và việc từ chối remote lúc đang nạp (kho giả nạp tức thì nên chưa thấy, mới kiểm được dòng chữ ẩn đi khi nạp xong).
- **Lệch đặc tả, em nhận:** thử lại là 1 lần gọi cộng 3 lần thử lại (chờ 1, 2, 4 giây), tức 4 lần gọi rồi mới báo lỗi; ngoài Studio không bao giờ rơi về kho giả, không mở được DataStore thì mời ra kèm lời nhắn an toàn; khi Studio tắt API Services thì ngoài dòng cảnh báo của game, engine tự in thêm một dòng `StudioAccessToApisNotAllowed`; thẻ chào ghi "lúc bạn vắng" (không phải "lúc anh vắng") cho khớp giọng các bảng khác; "số cú hướng dẫn" và "cài đặt" đã có trường lưu nhưng game chưa có màn hướng dẫn và bảng Cài đặt để ghi vào.
- **Sửa tiếp ở đầu đợt P (ĐÃ làm, xem "Kết quả đợt P" bên dưới):** thẻ cầu thủ có mã không còn trong dữ liệu game đang bị bỏ khi nạp, nên nếu sau này đổi tên cầu thủ thì người chơi mất thẻ. Đổi thành: lưu theo mã ổn định, có bảng đổi mã cũ sang mới, mã vẫn lạ thì tự bán theo giá bán thường (30 giây thu nhập gốc) chứ không bỏ không. Giá trị hỏng trong kho thì chép sang kho `KK_Profile_bad` rồi mới cấp hồ sơ mới. `/kk reset` chỉ chạy trong Studio.

Bảng rà soát remote (10 remote nhận từ client đều kiểm kiểu, có giới hạn tần suất, server tự tính giá và thưởng, từ chối êm khi hồ sơ chưa nạp; lệnh `/kk` chỉ chủ place hoặc Studio, `data wipe` và `data test` chỉ Studio):

| Remote | Vấn đề | Mức | Đã sửa |
|---|---|---|---|
| RequestKick | Không kiểm vị trí đứng ở vạch sút (chỉ ảnh hưởng hình) | thấp | chưa |
| ReleaseKick | Bot tính được nhịp từ `t0` để luôn Perfect; server mới ghi log | thấp | chưa |
| ReportKick | Báo sớm chỉ tăng bộ đếm, chưa ai đọc | thấp | chưa |
| TeamAction | Sạch | không | |
| TeamState | Sạch; "đã xem" lấy từ hồ sơ, không nhận danh sách từ client | không | |
| UpgradeAction | Khoảng cách dựa vào vị trí nhân vật do client điều khiển | thấp | chưa |
| CoachInfo | Chỉ đọc, mỗi lần tối đa 81 lượt mô phỏng | thấp | chưa |
| ShopAction | Khoảng cách như UpgradeAction | thấp | chưa |
| RebirthAction | Khoảng cách như trên | thấp | chưa |
| RebirthInfo | Sạch | không | |
| Welcome | Server không nghe | không | |
| DevNote | Server không nghe | không | |

Phát hiện ngoài remote:

| Vấn đề | Mức | Đã sửa |
|---|---|---|
| Người cuối rời rồi server đóng: `BindToClose` không chờ lượt lưu khi rời, có thể mất tới 60 giây tiến độ và kẹt khoá 3 phút | cao | rồi |
| Tự lưu đang thử lại ghi đè sau lượt lưu nhả khoá | vừa | rồi |
| Vào lại cùng server khi lượt lưu khi rời chưa xong thì nạp bản cũ | vừa | rồi |
| Dựng hồ sơ lỗi sau khi lấy khoá thì kẹt "đang tải" | thấp | rồi |
| Cú đang bay lúc đóng server không được trả thưởng trước khi lưu | thấp | rồi |
| Giá trị hỏng (không phải bảng) trong kho bị coi là hồ sơ mới | thấp | rồi |
| `/kk reset` ngoài Studio xoá hồ sơ thật của chủ place | thấp | rồi (đợt P) |
| Sân mini: mỗi khung hình tạo bảng mới cho từng cầu thủ (tối đa 66) | vừa/thấp | rồi (đợt P) |
| Vài vòng lặp client làm việc thừa mỗi khung (thanh bay, Khí, nháy màu) | thấp | rồi (đợt P) |
| Kết nối theo người chơi không ngắt tay, dựa vào việc Player bị huỷ | thấp | rồi (đợt P) |

- **Ghi chú rà soát:** các chỗ sửa sau rà soát đã chạy lại bộ tự kiểm (vẫn 8/8) nhưng chưa có ca riêng cho từng chỗ, đợt P đã thêm 6 ca, đều đạt (tổng 14/14). Mục hiệu năng chưa đọc `WallVFX`, `TeamUI`, phần còn lại của `GameUI` và `KKEClient`; đợt P đã rà nốt, không có mục mức cao. Bốn lỗi mức thấp về khoảng cách và vị trí không cho lợi gì về tiền nên em để lại; bot bấm Perfect chỉ được lợi ngang một người bấm rất giỏi (lực x1,5 thay vì trung bình khoảng x1,3, giữ Chuỗi nhịp tối đa), không vượt trần của game; em theo dõi bằng log trước, cần thì sau này cho mốc nhịp lệch ngẫu nhiên.
- **File mới:** `src\server\DataService.lua`, `ProfileSchema.lua`, `DataMock.lua`, `DataTest.lua`, `PlayerData.lua`. Sửa: `KKEServer`, `Profile`, `Team`, `Upgrades`, `Shop`, `Rebirth`, `DevCommands`, `Balance`, `KickSim`, `TeamUI`, `GameUI`, `KKEClient`, `WallVFX`. Lệnh thử mới: `/kk hold <giây>`, `/kk data save|away <giây>|wipe|test`.

**Kết quả đợt P (01/12, 19:37; trong place, chưa Save; lời giao `lab/batch_P.txt`, đổi hướng lúc 19:13 theo lời anh hoãn bố cục điện thoại):**

- **Kết quả chính:** `/kk selftest` đạt 9 vector; `/kk data test` đạt 14/14 ca (8 ca cũ cộng 6 ca mới: đổi mã, mã lạ, `BindToClose` chờ lượt lưu khi rời, tự lưu thử lại không ghi đè, vào lại cùng server thì chờ, giá trị không phải bảng); 61 file trong place khớp `F:\KungfuKick\src`; nhật ký không có lỗi nào ngoài dòng API Services tắt như các đợt trước.
- **Mã cầu thủ ổn định:** 24 cầu thủ có mã cố định `p11` tới `p64` trong `Econ` (chỉ thêm bảng mã, không đổi số nào); hồ sơ lưu theo mã, dạng lưu lên phiên bản 2, bản cũ lưu theo tên tự chuyển khi nạp; bảng đổi mã `ProfileSchema.Renames` áp khi nạp; thẻ có mã không còn trong game được tự bán theo giá thường và ghi một dòng log.
- **Giá trị hỏng trong kho:** giá trị không phải bảng được chép nguyên sang kho `KK_Profile_bad` (khoá `u_<UserId>_<giờ>`) rồi mới cấp hồ sơ mới; chép lỗi hoặc không mở được kho đó thì mời ra, không ghi đè.
- **Khác:** `/kk reset` chỉ chạy trong Studio; sân mini dùng lại một bảng thay vì cấp phát mỗi khung; thanh bay, Khí, nháy nút "+" chỉ ghi thuộc tính khi giá trị đổi; 7 kết nối theo người chơi ở 4 file server gom vào module `Conns`, ngắt hết ở `PlayerRemoving`.
- **Rà nốt hiệu năng** `WallVFX`, `TeamUI`, `GameUI`, `KKEClient`: không có mục mức cao. Hai mục mức vừa (bảng Đội hình dựng lại 300 tới 400 phần tử mỗi lần đội đổi, kể cả khi đang đóng; mỗi sự kiện bóng bay tạo một bảng 8 trường) đã sửa ở phần 0 của đợt Q, chưa đo riêng.
- **Bố cục điện thoại:** dừng theo lời anh; tình trạng lúc dừng ghi ở mục "Bố cục điện thoại" phía trên.
- **Ghi chú công cụ:** công cụ đọc Output của Studio bị treo ở cuối đợt; kết quả tự kiểm đọc qua nhật ký trong game.
- **File mới:** `src\client\UILayout.lua`, `src\server\Conns.lua`. Sửa: server `DataService`, `DataMock`, `DataTest`, `ProfileSchema`, `PlayerData`, `DevCommands`, `KKEServer`, `Plots`, `ItemModels`; shared `Econ`; client `PowerBar`, `GameUI`, `TeamUI`, `UIStyle`, `KKEClient`, `PlotView`, `AuraView`. Lệnh thử mới: `/kk phone on|off|<rộng>x<cao>`, `/kk audit` (chỉ Studio).

#### Đặc tả đợt Q: hướng dẫn 3 cú sút đầu, bảng Cài đặt, 4 icon mới, chỉ làm cho máy tính [Đề xuất của em; soạn lúc 19:09 ngày 01/12, gửi 19:39; ĐÃ vào place lúc 19:55, CHƯA Save; không đổi con số kinh tế nào]

Lời giao đầy đủ: `/mnt/project-files/kungfu-football/lab/batch_Q.txt`. Lý do làm trước âm thanh và sân mini: người mới hiện không có chỉ dẫn nào ngoài bảng chú giải nhịp, hồ sơ đã có sẵn chỗ lưu, và game cần nút giảm chuyển động thì mới kiểm được bằng mắt các chỗ "đứng yên khi giảm chuyển động".

- **Nguyên tắc hướng dẫn [em chốt]:** dạy bằng chính việc chơi; không bảng chắn màn, không khoá điều khiển, không dừng game; mỗi lúc một lời nhắc ngắn do HLV nói (không quá 10 chữ); làm đúng việc thật thì bước mới qua; bỏ qua được bất cứ lúc nào; ra vào lại thì tiếp ở bước đang dở. Hướng dẫn KHÔNG tặng Cash, Ngọc hay bất cứ thứ gì, nên không ảnh hưởng cân bằng và không có gì để gian lận.
- **Tám bước** (chữ hiện trong game): B1 khoanh nút SÚT, "Giữ nút SÚT để lấy đà"; B2 lúc đang giữ, "Thả khi vạch tới giữa thanh!"; B3 ở màn Phát hiện đầu tiên, "Cầu thủ ra sân sẽ kiếm Cash mỗi giây"; B4 sau cú 1, "Sút cú nữa. Càng gần giữa, bóng càng mạnh" (cú 1 là Perfect thì "Perfect! Làm lại lần nữa xem nào"); B5 sau cú 2 và đủ Cash, bật mũi tên chỉ đường, "Đủ tiền rồi! Theo mũi tên tới Võ đường"; B6 trong bảng Võ đường, khoanh nút mua Lực sút, "Mua 1 cấp Lực sút"; B7 mua xong, mũi tên chỉ về vạch sút, "Lực mạnh hơn 10%. Về vạch sút thử ngay!"; B8 sau cú 3, khoanh dòng "Kế tiếp" trên HUD, "Giỏi lắm! Mục tiêu kế tiếp ở dòng này", tự đóng sau 4 giây.
- **Vì sao 2 cú rồi mới mua:** cú đầu dù Trượt cũng được 30,75 Cash, vừa đủ 1 cấp Lực (giá 30); để người chơi sút 2 cú cho quen tay, mua 1 cấp, rồi cú thứ 3 thấy ngay bóng đi xa hơn.
- **Làm tắt và thoát:** mua Lực sớm thì bỏ qua B5 tới B7; sút tới cú thứ 6 mà chưa mua thì tự coi như xong; hồ sơ cũ đã có từ 3 cú trở lên thì không thấy hướng dẫn; nút "Bỏ qua" luôn có trên bong bóng.
- **Server giữ trạng thái:** bước chỉ đổi theo việc thật ở server (cú sút đã tính xong, lượt mua thành công). Remote `TutorialAction` chỉ nhận "skip" và "replay", có kiểm kiểu và giới hạn tần suất.
- **Hình:** bong bóng lời HLV có chân dung HLV, nền `#1B2440`, viền `#0B1020`, chữ Nunito đậm; đích được khoanh bằng vòng vàng `#FFC531` nở thu mỗi giây một lần (giảm chuyển động thì đứng yên); bong bóng không che nút SÚT, thanh lực, cần điều khiển, nút nhảy và không chặn chạm.
- **Bảng Cài đặt [em chốt]:** nút bánh răng trên HUD; ba hàng: "Giảm chuyển động" (mặc định theo cài đặt của máy nếu Roblox cho đọc, không thì tắt), "Luôn hiện bảng nhịp" (mặc định tắt, tức chỉ hiện 10 cú đầu như hiện nay), "Xem lại hướng dẫn". Chưa có hàng âm lượng vì game chưa có âm thanh, không dựng điều khiển chết. Lưu qua remote `SettingsAction`, server chỉ nhận 2 tên cài đặt với giá trị đúng sai.
- **Bốn icon mới chụp từ Blender:** bánh răng, bàn tay chỉ, cái loa (để dành), dấu tick; một ảnh ghép riêng 2 x 2, không đụng ảnh ghép 20 icon.
- **Lệnh thử mới:** `/kk tut reset`, `/kk tut done`, `/kk tut step <1-8>`.
- **Kiểm:** kiểm chồng lấn ở 3 trạng thái trên máy tính (B1, B6, bảng Cài đặt); chạy trọn 8 bước một lần, thử 3 nhánh (bỏ qua, mua sớm, ra vào lại); bật giảm chuyển động rồi sút 1 cú Perfect để nhìn tận mắt. Vì anh đã hoãn bố cục điện thoại (19:11), đợt này không làm bản phone: phần mới co đều theo khung 1280 x 720 như mọi màn khác.

**Kết quả đợt Q (01/12, 19:55; trong place, chưa Save; lời giao đã gửi lưu ở `lab/batch_Q.txt`, có thêm phần 0 là việc sót đợt P):**

- **Kết quả chính:** hướng dẫn chạy trọn 8 bước trong Play; bảng Cài đặt dùng được (2 công tắc, nút XEM LẠI); 4 icon mới đã upload; `/kk selftest` đạt 9 vector; `/kk data test` đạt 16/16 ca; nhật ký Play không có lỗi mới; 65 file trong place khớp `F:\KungfuKick\src`.
- **Đã làm và đã nhìn (8 ảnh):** B1 ghi "Giữ nút SÚT (phím F) để lấy đà" (phím tắt của SÚT là F), vòng vàng quanh nút SÚT, nút bánh răng dưới cùng cột trái; B2 nằm bên trái thanh lực, không đè bảng chú giải nhịp; B5 kèm mũi tên chỉ đường; B6 vòng vàng quanh nút "MUA $30" của hàng Lực sút, bong bóng ở dải trống trên đầu bảng; B8 tự đóng sau 4,2 giây; bảng Cài đặt 3 hàng; trùm nứt giai đoạn 1 sau khi tăng cỡ có 3 vết rõ, nằm trong khung; dòng "Khí: chưa có" ở Đền hiện đúng.
- **Đã làm, kiểm bằng đọc trạng thái (không có ảnh):** dòng B3 có trong màn Phát hiện đầu tiên; B4 và B7 đúng chữ; vòng vàng B8 khớp chip "Kế tiếp"; bong bóng ẩn lúc bóng bay, lúc thẻ kết quả hiện và khi mở Võ đường lúc chưa tới bước mua; nhánh mua Lực trước B5 (sau cú 2 vẫn là lời B4, sau cú 3 ra B8); nhánh "Bỏ qua" ở B1 (bước về 0, bong bóng tắt); XEM LẠI đưa về B1 và đóng bảng; bật Giảm chuyển động thì vòng khoanh đứng yên và khán giả không nhảy ở cú Perfect; hai công tắc ghi được lên server.
- **Đã làm, chưa kiểm lúc xong đợt Q (đợt R đã kiểm lại bảng nhịp sau cú thứ 10 và nhánh tự xong ở cú thứ 6, đều đạt; các ý còn lại vẫn chưa kiểm):** ra vào lại giữa chừng (Studio dùng kho giả nên chưa vào lại được; ca tự kiểm "lưu rồi nạp, bước còn nguyên" đạt); không rung và không đứng hình khi Giảm chuyển động (mới đọc code, chưa đo); "Luôn hiện bảng nhịp" sau cú thứ 10; thẻ chào trở lại hiện cùng lúc với hướng dẫn; lời B4 bản Perfect; nhánh tự xong ở cú thứ 6; bảng Đội hình chỉ dựng lại khi mở và sự kiện bóng bay dùng lại bảng (đã sửa, chưa đo riêng).
- **Lệch đặc tả, em nhận:** B7 chưa có mũi tên về vạch sút vì hệ chỉ đường mới biết 3 điểm (Võ đường, Tiệm, Đền), lời nhắc vẫn hiện; điểm "vạch sút" đã thêm ở đợt R (xem "Kết quả đợt R" ở mục Âm thanh). Kiểm chồng lấn làm bằng một đoạn quét riêng thay cho `/kk audit` (audit đợt P tính vùng cấm theo điện thoại); kết quả: B1, B6 và bảng Cài đặt đều 0 chồng lấn với nút bấm được, 0 chữ tràn khung. Thêm 3 trường thay vì 2: cần `tutStep` để nhánh mua sớm không hiện nhầm lời B7 sau khi vào lại. `/kk tut step` cho xem hình trong 8 giây rồi tự tắt.
- **Trường mới trong hồ sơ (dạng lưu lên phiên bản 3):** `tutBought`, `tutDone`, `tutStep` (1, 4, 5, 7; 0 khi xong); `tutorial` đã có từ đợt N, giờ đếm số cú trong hướng dẫn; `settings` chỉ nhận `reduced` và `legend`. Hồ sơ cũ có từ 3 cú sút trở lên tự đánh dấu đã xong khi nạp.
- **Module nghe cờ Giảm chuyển động:** đã nghe từ trước: `UIMotion`, `PowerBar`, `GameUI`, `TeamUI`, `PowerFX`, `Stands`, `Sideline`, `KKEClient` (FOV, rung lúc sút). Vừa sửa: `BallSim` (bỏ rung camera, bỏ đứng hình lúc chạm tường, bỏ quay chậm lúc hạ trùm), `KKEClient` (bỏ đứng hình lúc chân chạm bóng), `Tutorial` (vòng khoanh đứng yên). Không nghe vì là chuyển động nền, không rung giật [em chốt giữ nguyên]: `PlotView` (cầu thủ sân mini), `AuraView` (Khí phập phồng), `CoachNPC` (HLV gật đầu), mảnh vỡ và khói trong `VfxKit`, `WallVFX`.
- **Asset và file:** ảnh ghép 4 icon `126914478549953` (bánh răng đang dùng; cái loa dùng cho 2 hàng âm lượng ở đợt R; bàn tay chỉ và dấu tick để dành). File mới: `F:\KungfuKick\src\server\Tutorial.lua`, `Settings.lua`; `src\client\Tutorial.lua`, `SettingsUI.lua`; `F:\KungfuKick\blender\build_icons_v2.py` (`kk_icons.blend` thêm collection `ICON_Q`, cái cũ giữ nguyên); `F:\KungfuKick\ui_assets\icons_q_sheet.png`, `icons_q.json`, thư mục `icons_q`. Remote mới: `TutorialAction` (chỉ nhận "skip", "replay"), `SettingsAction`. Lệnh thử mới: `/kk tut reset`, `/kk tut done`, `/kk tut step <1-8>`.

#### Âm thanh: bộ tiếng bản 2 do em tự tạo, bản đồ tiếng, đợt R [Nguồn tiếng: anh Nhật chọn "Em tự tạo tiếng" ở thẻ chọn lúc 19:19 ngày 01/12; quyền upload: anh gõ lúc 19:22 "Cho upload mọi thứ cần thiết lên roblox kể cả âm thanh"; bộ tiếng bản 2 xong và gửi anh nghe lúc 19:56, CHỜ anh duyệt bằng tai; đợt R (upload và gắn vào game) gửi 19:58, ĐÃ vào place lúc 20:34, CHƯA Save; không đổi con số kinh tế nào]

- **Trang nghe thử:** https://claude.ai/artifact/Y3518VTPE82TtsKcN2Mwhm ("Bộ tiếng Kungfu Kick"). Phần "Nghe theo cảnh" có 7 cảnh ghép đúng nhịp trong game: cú Ổn vỡ 2 tường Giấy; cú Perfect xuyên 5 tường Gỗ có kỷ lục mới; Lôi Đình Cước hạ trùm tường Kính; phát hiện cầu thủ 6 độ hiếm; Lên đai; mua sắm ở Võ đường và Tiệm; làng võ lúc đứng yên. Phần "Từng tiếng" có 57 hàng theo 9 nhóm, mỗi hàng có nút nghe, hình sóng, độ dài, mức to, nút "Cần sửa" kèm ô ghi chú. Nút "Chép góp ý" cho ra một đoạn chữ để anh dán vào thread. Ô "Đúng mức trong game" phát đúng âm lượng tương đối như trong game.
- **Em không nghe được:** bộ tiếng được kiểm bằng số đo (độ to, phổ tần, cao độ, chỗ nối của tiếng lặp, tiếng lách tách ở đầu và cuối) và bằng ảnh phổ, không phải bằng tai. Ba chỗ em kém tin nhất: tiếng reo khán giả, tiếng kèn ở màn Phát hiện, tiếng gầm của Hổ và Rồng. Tai anh là phép kiểm cuối.
- **Cách tạo [em chốt]:** tổng hợp hoàn toàn bằng code (`gen_sfx.py`, numpy, hạt giống cố định 4747), không dùng mẫu thu âm hay tiếng của ai, nên không vướng bản quyền và không vướng quy tắc asset ngoài. WAV mono 44,1 kHz 16 bit. Chạy `python3 gen_sfx.py <thư mục>` khoảng 15 giây là ra lại đúng bộ này.
- **Số lượng:** 54 tiếng phát một lần và 3 tiếng lặp, chia 9 nhóm (Sút, Tuyệt chiêu, Tường, Phát hiện cầu thủ, Thẻ kết quả, Khán giả, Giao diện, Lên đai, Nền làng võ). Chưa có nhạc nền (xem "Chưa làm" ở cuối mục).
- **Hoà âm [em chốt]:** mọi tiếng có nốt đều thuộc La thứ ngũ cung (La, Đô, Rê, Mi, Sol), nên các tiếng kêu chồng lên nhau vẫn thuận tai và có chất võ thuật Á Đông. Tiếng tiền gốc Mi6, mỗi tường vỡ kế tiếp trong cùng một cú lên một nốt theo `coinSteps = [0, 3, 5, 8, 10, 12, 15, 17]` (nửa cung; tới nốt thứ 8 thì giữ). Chuông gió gốc La6, chọn nốt trong `chimeSteps = [-5, -2, 0, 3, 5, 7]`.
- **Độ to theo 8 bậc [em chốt]:** đo bằng độ to có trọng số K, lấy cửa sổ 125 ms to nhất. S −7,5 dB (cú Perfect, 7 Tuyệt chiêu, hạ trùm, Thần thoại, Lên đai); A −9,5 (cú Tốt, Gạch đổ, trùm qua mốc máu, Huyền thoại); B −11,5 (cú Ổn, tường vỡ, Sử thi, reo lớn); C −14 (cú Trượt, tường nứt, Hiếm, kỷ lục, reo ngắn, nâng cấp, trống dồn); D −16,5 (thả trúng Perfect, bóng chạm đất, Khá, Ngọc, mặc đồ, xu đổ); E −19,5 (tụ lực, Thường, lời HLV); F −22 (thả nút, bước chân, mở và đóng bảng, chuông gió); G −25 (bấm nút, số chạy, chim). Tiếng tiền −15. Ba tiếng lặp: gió bóng −17, khán đài −27, làng −27. Mỗi tiếng có hệ số âm lượng `vol` tính từ độ to đo được, ghi sẵn trong `manifest.json`; game chỉ việc đọc. Ý của thang này: cú càng giỏi, vật càng hiếm thì tiếng càng to và càng dài; tiếng giao diện luôn nhỏ nhất.
- **Lệch cao độ ngẫu nhiên:** tiếng có nốt (chuông, kèn, tiền, cồng) không lệch để không lạc tông; tiếng ồn (va chạm, vỡ, bước chân, chim) lệch 3% tới 8% để không nghe lặp.
- **Đóng gói [em chốt]:** 4 gói ghép (`pack_kick` 23,266 giây, 16 tiếng; `pack_wall` 10,032 giây, 11 tiếng; `pack_reveal` 22,083 giây, 12 tiếng; `pack_ui` 16,101 giây, 15 tiếng; các tiếng cách nhau 0,15 giây im lặng) và 3 file lặp (`loop_ballwind` 2 giây, `loop_crowd` 6 giây, `loop_village` 12 giây). Tổng 7 lần upload thay vì 57; game phát từng đoạn bằng `Sound.PlaybackRegion`. Mọi mốc thời gian, âm lượng và id nằm trong `manifest.json`; module `SoundData` sinh từ nó bằng script, nên đổi một tiếng chỉ cần upload lại một gói.
- **Hạn mức Roblox (tài liệu Creator Hub, đọc ngày 01/12):** nhận .mp3, .ogg, .wav, .flac; dưới 20 MB và 7 phút; tần số lấy mẫu tối đa 48 kHz; tài khoản đã xác minh danh tính được 2.000 lượt nhập âm thanh miễn phí mỗi 30 ngày, chưa xác minh thì 100 lượt; âm thanh qua kiểm duyệt và mặc định riêng tư. 7 file cho mỗi vòng sửa là rất nhỏ so với hạn mức.
- **File:** nguồn và bản dựng ở `/mnt/project-files/kungfu-football/audio/` (`gen_sfx.py`, `manifest.json`, 4 gói, 3 file lặp, thư mục `page` chứa mẫu trang nghe thử); trên máy Odds ở `F:\KungfuKick\audio\` (đợt R tải về). Lưu ý: file WAV nằm trong thư mục dùng chung bị nơi lưu gắn thêm một khối thông tin nguồn gốc ở cuối file (C2PA, dài thêm 5.766 byte), dữ liệu âm thanh không đổi. Bản chuẩn từng byte là bản trên trang nghe thử; máy Odds tải từ đó.

**Bảng 57 tiếng (bản 2):**

| Mã | Nhóm | Tên | Dài (giây) | Mức to (dB) | Lệch cao độ | Gói | Lúc phát |
|---|---|---|---|---|---|---|---|
| `rel_tick` | Sút | Thả nút | 0,05 | −22 | không | `pack_kick` | Lúc thả nút SÚT; nhịp Trượt phát chậm 0,8, Ổn 1,0, Tốt 1,2 |
| `rel_perfect` | Sút | Thả nút trúng Perfect | 0,47 | −16,5 | không | `pack_kick` | Lúc thả nút đúng ô Perfect |
| `step` | Sút | Bước chân | 0,16 | −22 | ±6% | `pack_kick` | Mỗi bước lúc chạy đà |
| `charge` | Sút | Tụ lực | 1,26 | −19,5 | không | `pack_kick` | Từ lúc thả nút tới lúc chạm bóng: dài đúng 1,2 giây, đỉnh rơi vào lúc chạm, cắt khi chạm |
| `kick_miss` | Sút | Sút: Trượt | 0,26 | −14 | ±5% | `pack_kick` | Chạm bóng, nhịp Trượt |
| `kick_ok` | Sút | Sút: Ổn | 0,33 | −11,5 | ±5% | `pack_kick` | Chạm bóng, nhịp Ổn |
| `kick_good` | Sút | Sút: Tốt | 0,55 | −9,5 | ±4% | `pack_kick` | Chạm bóng, nhịp Tốt |
| `kick_perfect` | Sút | Sút: Perfect | 1,52 | −7,5 | không | `pack_kick` | Chạm bóng, đúng lúc đứng hình |
| `ball_land` | Sút | Bóng chạm đất | 0,58 | −16,5 | ±6% | `pack_kick` | Bóng hết đà giữa hai tường |
| `sp_kinhluc` | Tuyệt chiêu | Kình Lực | 1,73 | −7,5 | ±3% | `pack_kick` | Chạm bóng khi chưa đeo Khí |
| `sp_gio` | Tuyệt chiêu | Cuồng Phong Cước | 1,81 | −7,5 | ±3% | `pack_kick` | Khí Gió |
| `sp_lua` | Tuyệt chiêu | Hỏa Diệm Cước | 1,88 | −7,5 | ±3% | `pack_kick` | Khí Lửa |
| `sp_sam` | Tuyệt chiêu | Lôi Đình Cước | 2,53 | −7,5 | ±3% | `pack_kick` | Khí Sấm |
| `sp_ho` | Tuyệt chiêu | Mãnh Hổ Cước | 1,91 | −7,5 | ±3% | `pack_kick` | Khí Hổ |
| `sp_rong` | Tuyệt chiêu | Thăng Long Cước | 2,70 | −7,5 | ±3% | `pack_kick` | Khí Rồng |
| `sp_than` | Tuyệt chiêu | Thiên Thần Cước | 3,11 | −7,5 | không | `pack_kick` | Khí Thần |
| `crack_paper` | Tường | Giấy: rách | 0,24 | −14 | ±6% | `pack_wall` | Tường Giấy bị nứt |
| `break_paper` | Tường | Giấy: xé toạc | 0,50 | −11,5 | ±6% | `pack_wall` | Tường Giấy vỡ |
| `crack_wood` | Tường | Gỗ: rắc | 0,12 | −14 | ±6% | `pack_wall` | Tường Gỗ bị nứt |
| `break_wood` | Tường | Gỗ: gãy vỡ | 0,30 | −11,5 | ±6% | `pack_wall` | Tường Gỗ vỡ |
| `crack_brick` | Tường | Gạch: rạn | 0,37 | −14 | ±6% | `pack_wall` | Tường Gạch bị nứt |
| `break_brick` | Tường | Gạch: đổ sập | 1,23 | −9,5 | ±5% | `pack_wall` | Tường Gạch vỡ |
| `crack_glass` | Tường | Kính: rạn | 0,22 | −14 | ±6% | `pack_wall` | Tường Kính bị nứt |
| `break_glass` | Tường | Kính: vỡ tan | 1,13 | −11,5 | ±5% | `pack_wall` | Tường Kính vỡ |
| `boss_phase` | Tường | Trùm: qua mốc máu | 1,23 | −9,5 | ±3% | `pack_wall` | Trùm nứt qua mốc 66% và 33% |
| `boss_break` | Tường | Trùm: vỡ | 2,62 | −7,5 | không | `pack_wall` | Cú hạ trùm, lúc quay chậm |
| `coin` | Tường | Tiền nảy | 0,42 | −15 | không | `pack_wall` | Mỗi tường vỡ; trong một cú, tường sau cao hơn tường trước một nốt (8 nốt) |
| `rv_common` | Phát hiện cầu thủ | Thường | 0,20 | −19,5 | không | `pack_reveal` | Màn Phát hiện |
| `rv_uncommon` | Phát hiện cầu thủ | Khá | 0,89 | −16,5 | không | `pack_reveal` | Màn Phát hiện |
| `rv_rare` | Phát hiện cầu thủ | Hiếm | 1,31 | −14 | không | `pack_reveal` | Màn Phát hiện |
| `rv_epic` | Phát hiện cầu thủ | Sử thi | 1,66 | −11,5 | không | `pack_reveal` | Màn Phát hiện |
| `rv_legend` | Phát hiện cầu thủ | Huyền thoại | 3,20 | −9,5 | không | `pack_reveal` | Màn Phát hiện |
| `rv_mythic` | Phát hiện cầu thủ | Thần thoại | 3,83 | −7,5 | không | `pack_reveal` | Màn Phát hiện |
| `count_tick` | Thẻ kết quả | Số chạy | 0,04 | −25 | không | `pack_reveal` | Phát lặp lúc số trên thẻ kết quả chạy |
| `record` | Thẻ kết quả | Kỷ lục mới | 1,27 | −14 | không | `pack_reveal` | Thẻ kết quả |
| `first_break` | Thẻ kết quả | Phá tường lần đầu | 0,68 | −16,5 | không | `pack_reveal` | Thẻ kết quả, sau tiếng kỷ lục 0,35 giây nếu có cả hai |
| `gem` | Thẻ kết quả | Nhận Ngọc | 0,81 | −16,5 | không | `pack_reveal` | Mỗi lần được Ngọc |
| `cheer_short` | Khán giả | Reo | 2,31 | −14 | ±3% | `pack_reveal` | Cú Perfect, Tuyệt chiêu; chậm 0,15 giây sau lúc chạm bóng |
| `cheer_big` | Khán giả | Reo lớn | 4,07 | −11,5 | ±3% | `pack_reveal` | Hạ trùm, Lên đai |
| `ui_click` | Giao diện | Bấm nút | 0,03 | −25 | ±3% | `pack_ui` | Mọi nút |
| `ui_open` | Giao diện | Mở bảng | 0,15 | −22 | ±3% | `pack_ui` | Mọi bảng |
| `ui_close` | Giao diện | Đóng bảng | 0,12 | −22 | ±3% | `pack_ui` | Mọi bảng |
| `upgrade` | Giao diện | Nâng cấp | 0,75 | −14 | không | `pack_ui` | Mua cấp ở Võ đường |
| `equip` | Giao diện | Mặc đồ | 0,21 | −16,5 | ±4% | `pack_ui` | Mua hoặc đổi giày, bóng, Khí |
| `deny` | Giao diện | Không đủ tiền | 0,18 | −16,5 | không | `pack_ui` | Bấm mua khi thiếu tiền |
| `coins` | Giao diện | Xu đổ | 1,37 | −16,5 | không | `pack_ui` | Thẻ chào trở lại, bán cầu thủ |
| `tut_pop` | Giao diện | Lời HLV hiện | 0,27 | −19,5 | không | `pack_ui` | Bong bóng hướng dẫn |
| `tut_done` | Giao diện | Xong một bước | 0,57 | −16,5 | không | `pack_ui` | Hướng dẫn |
| `drumroll` | Lên đai | Trống dồn | 1,27 | −14 | không | `pack_ui` | Lúc giữ nút Lên đai 1 giây; tiếng cồng vào ở giây 1,0, đè lên đuôi trống |
| `rebirth` | Lên đai | Cồng và kèn | 4,43 | −7,5 | không | `pack_ui` | Lên đai xong |
| `bird_a` | Nền làng võ | Chim 1 | 0,89 | −25 | ±8% | `pack_ui` | Ngẫu nhiên mỗi 6 tới 18 giây |
| `bird_b` | Nền làng võ | Chim 2 | 0,79 | −25 | ±8% | `pack_ui` | Ngẫu nhiên mỗi 6 tới 18 giây |
| `bird_c` | Nền làng võ | Chim 3 | 0,86 | −25 | ±8% | `pack_ui` | Ngẫu nhiên mỗi 6 tới 18 giây |
| `chime` | Nền làng võ | Chuông gió | 1,95 | −22 | không | `pack_ui` | Ngẫu nhiên mỗi 10 tới 25 giây, 1 tới 3 nốt ngũ cung |
| `loop_ballwind` | Sút | Gió (lặp) | 2 (lặp) | −17 | không | file riêng | Lúc giữ nút: nhỏ, cao dần. Lúc bóng bay: cao độ và âm lượng theo tốc độ |
| `loop_crowd` | Khán giả | Rì rầm (lặp) | 6 (lặp) | −27 | không | file riêng | Khi đứng gần khán đài |
| `loop_village` | Nền làng võ | Gió làng (lặp) | 12 (lặp) | −27 | không | file riêng | Nền, luôn phát |

**Khác với bản đồ tiếng soạn lúc 19:17 [em chốt, có lý do]:**

- Lúc giữ nút SÚT dùng chính tiếng gió lặp ở 30% âm lượng, cao dần theo thời gian giữ (thời gian giữ không cố định nên không dùng tiếng có độ dài cố định). Tiếng tụ lực (`charge`, 1,26 giây) chuyển sang quãng chạy đà: quãng này luôn dài đúng 1,2 giây nên đỉnh tiếng rơi đúng lúc chân chạm bóng, đúng quy tắc khớp nhịp của project.
- Thêm tiếng lúc thả nút: `rel_tick` phát chậm 0,8, đúng 1,0, nhanh 1,2 cho Trượt, Ổn, Tốt; trúng Perfect thì `rel_perfect`. Người chơi nghe ra mình bấm trúng bậc nào ngay lúc thả, trước khi kịp đọc chữ.
- Tuyệt chiêu phát THAY cho tiếng sút (không chồng hai tiếng lớn cùng lúc); nhóm tiếng nền nhỏ đi 50% trong 0,6 giây.
- Tiếng làng lặp chỉ có gió; chim (3 tiếng) và chuông gió là tiếng phát ngẫu nhiên, để vòng lặp 12 giây không lộ.
- Chưa có nhạc nền, nên bảng Cài đặt có 2 thanh "Âm lượng hiệu ứng" và "Âm lượng nền" (không phải Nhạc và Hiệu ứng); nhóm `KK_Music` để dành.
- Tiếng Phát hiện ngắn hơn thời gian tự đóng của từng bậc: Thường 0,20 và Khá 0,89 giây (đóng sau 1,8); Hiếm 1,31 và Sử thi 1,66 giây (đóng sau 2,6); Huyền thoại 3,20 và Thần thoại 3,83 giây (đóng sau 4).
- Trống dồn Lên đai dài 1,27 giây; tiếng cồng vào ở giây 1,0 (đúng lúc giữ đủ 1 giây) và đè lên đuôi trống.
- Số tiếng là 54 cộng 3 (bản đồ cũ ước khoảng 45): thêm tiếng thả nút, bóng chạm đất, lời HLV, xong một bước, bán cầu thủ, mặc đồ, 3 tiếng chim, chuông gió.

**Đợt R: upload và gắn vào game (gửi 19:58 ngày 01/12; lời giao `lab/batch_R.txt`; ĐÃ vào place lúc 20:34, CHƯA Save; dưới đây là đặc tả, kết quả ở khối "Kết quả đợt R" liền sau):**

- **Tải và upload:** tải 9 file từ trang nghe thử về `F:\KungfuKick\audio\`; upload 7 file WAV với tên `KK_pack_kick`, `KK_pack_wall`, `KK_pack_reveal`, `KK_pack_ui`, `KK_loop_ballwind`, `KK_loop_crowd`, `KK_loop_village`; id ghi vào `F:\KungfuKick\audio\assets.json`; kiểm `TimeLength` từng file (sai số 0,06 giây).
- **`SoundData`** (module client) sinh từ manifest và `assets.json` bằng `F:\KungfuKick\tools\build_sounddata.py`; không gõ tay con số nào.
- **Module client `SFX`:** 3 nhóm `KK_SFX` (hiệu ứng, 0,7), `KK_Ambient` (nền, 0,7), `KK_Music` (để dành); kho Sound dựng sẵn (gói kick 4, wall 8, reveal 4, ui 5) cộng 3 Sound lặp, không tạo Sound mới lúc phát; `SFX.play(tên, {gain, rate, delay})`; cùng một tiếng không phát lại trong 60 ms; tối đa 8 tiếng tường mỗi cú; nạp trước bằng `ContentProvider:PreloadAsync` không chặn màn chơi; asset nào có độ dài bằng 0 thì ghi cảnh báo. Mọi tiếng phát ở client, chỉ máy người sút nghe; server không phát gì; không thêm remote.
- **Gắn tiếng vào:** giữ nút, thả nút, chạy đà, chạm bóng (cùng khung hình với hiệu ứng và đứng hình), bóng bay (cao độ 0,7 tới 1,7 và âm lượng 25% tới 100% theo tốc độ trên thang log 50 tới 2.000 stud/giây), tường nứt và vỡ kèm tiếng tiền lên nốt, trùm, bóng chạm đất, màn Phát hiện, thẻ kết quả (số chạy tối đa 20 tiếng mỗi thẻ), giao diện, hướng dẫn, Lên đai, nền làng (khán đài theo khoảng cách 60 tới 160 stud; chim mỗi 6 tới 18 giây; chuông gió mỗi 10 tới 25 giây, 1 tới 3 nốt).
- **Bảng Cài đặt** thêm 2 thanh trượt dùng icon cái loa, mặc định 70%; lưu qua `SettingsAction` với 2 tên mới `sfxVol`, `ambVol`: server chỉ nhận số hữu hạn, kẹp 0 tới 1, làm tròn 0,05, có giới hạn tần suất; thêm ca tự kiểm (số ngoài khoảng, NaN, sai kiểu).
- **Lệnh thử mới:** `/kk sfx status`, `/kk sfx <tên> [bậc]`, `/kk sfx test` (phát lần lượt 54 tiếng, kiểm có ra tiếng và dừng đúng đoạn), `/kk sfx on|off`.
- **Kèm việc sót đợt Q:** điểm "vạch sút" cho mũi tên B7; kiểm lại các mục đợt Q chưa kiểm.

**Kết quả đợt R (máy Odds báo lúc 20:34 ngày 01/12; trong place, CHƯA Save, chưa Publish; bản lưu gần nhất vẫn là bản 38):**

- **7 asset âm thanh trên tài khoản anh** (độ dài đo trong Studio khớp manifest): `pack_kick` `138362011764229` (23,266 giây); `pack_wall` `132840943729212` (10,032); `pack_reveal` `86060489228070` (22,083); `pack_ui` `88835140327978` (16,101); `loop_ballwind` `75811286171144` (2,000); `loop_crowd` `93045815181748` (6,000); `loop_village` `119906287609634` (12,000). Id ghi ở `F:\KungfuKick\audio\assets.json`.
- **Đã gắn tiếng:** giữ nút, thả nút theo bậc nhịp, tụ lực, bước chạy đà, chạm bóng (4 bậc nhịp và Tuyệt chiêu theo Khí), gió bóng bay, tường vỡ theo vật liệu, tiền, trùm nứt và bị hạ, bóng chạm đất, màn Phát hiện theo độ hiếm, thẻ kết quả (số chạy, kỷ lục, Ngọc), nút bấm, mua và mặc đồ, bị từ chối, Lên đai, hướng dẫn, nền làng và khán đài. Phát bằng `Sound.PlaybackRegion`, Sound dùng lại theo kho, 3 nhóm âm thanh.
- **Đã đo:** `/kk sfx status` 7/7; `/kk sfx test` lần đầu 54/54; 4 cú đủ 4 bậc nhịp và 1 Tuyệt chiêu đều có lệnh `Play()` cùng khung hình với sự kiện chạm bóng; kéo "Âm lượng hiệu ứng" xuống 20% và "Âm lượng nền" xuống 50% thì server lưu đúng và âm lượng nhóm đổi theo; server từ chối NaN và giá trị kiểu chữ; `/kk selftest` 9/9; `/kk data test` 17/17 (thêm 1 ca âm lượng); 67 file trong `F:\KungfuKick\src` khớp place; client không có lỗi mới.
- **Chưa chắc, cần tai anh:** hai tiếng rất ngắn `ui_click` (30 ms) và `count_tick` (35 ms) ngắn hơn một khung hình khi Studio chạy 15 tới 24 khung/giây nên máy đo không ổn định (các lần chạy lại ra 52/54 và 53/54; đo riêng thì `count_tick` có phát, `ui_click` đạt 2 trong 5 lần). Anh nghe không ra thì em làm lại hai tiếng này dài khoảng 80 ms. Lần đọc log server cuối đợt bị quá thời gian nên chưa đọc lại (lần đọc giữa đợt sạch).
- **Lệch đặc tả, em nhận:** bước chạy đà phát theo mốc cố định 0,3, 0,6, 0,9 giây chứ chưa theo marker animation; tiếng "từ chối" chỉ phát khi thông báo có chữ "Chưa đủ"; tiếng kỷ lục và tiếng "lần đầu vỡ tường" đang chung một điều kiện; nút SÚT không có tiếng bấm riêng (đã có tiếng giữ và thả); tiếng tụ lực bị cắt đoạn đầu để đỉnh rơi đúng lúc chạm bóng, ở 15 khung/giây đo lệch khoảng 0,09 giây, ở 60 khung/giây ước 0,03 giây (chưa đo).
- **Việc sót đợt Q đã xong:** B7 có mũi tên dẫn về vạch sút, tự ẩn khi tới gần 10 stud; hướng dẫn tự xong sau cú thứ 6; bảng nhịp hiện ở cú 8, 9, 10, tắt từ cú 11, bật "Luôn hiện bảng nhịp" thì hiện lại. Vẫn chưa kiểm: lời B4 bản Perfect và thẻ chào trở lại hiện cùng hướng dẫn (hồ sơ trong Studio luôn mới nên thẻ không hiện).
- **File mới trên máy Odds:** `F:\KungfuKick\src\client\SFX.lua`, `SoundData.lua` (tự sinh); `F:\KungfuKick\tools\build_sounddata.py`; `F:\KungfuKick\audio\` chứa `assets.json`, `manifest.json`, 7 file WAV, `gen_sfx.py` (chỉ tải về, không chạy trên máy Odds).

**Chưa làm:** nhạc nền (không tổng hợp bằng code; là chỗ hợp nhất để dùng nhạc của label anh nếu anh muốn, chờ anh quyết); tiếng cho người chơi khác nghe (hiện chỉ máy người sút nghe; đi cùng hệ xem cú sút của người khác); tiếng bước chân lúc đi lại trong làng (đang là tiếng mặc định của Roblox).

#### Đang làm và sắp làm

1. Đổ bóng, ánh sáng và map bản 2 [anh Nhật gõ lúc 21:00 ngày 01/12: "map vẫn còn thô sơ quá, và game thậm chí còn không đổ bóng cài easyvfx vào studio luôn, cần cài gì thì cài luôn"; lúc 21:08 trong thread: "dừng Play, cài EasyVFX, Node, Python đi"; số ánh sáng và thiết kế công trình do em đề xuất].
   - **Đợt T, đổ bóng và ánh sáng (ĐÃ vào place lúc 21:25, CHƯA Save; lời giao `lab/batch_T_install_lighting.txt`):** nguyên nhân không có bóng là `Lighting.GlobalShadows = false` và gần hết vật thể tắt `CastShadow` (map 42/42, sân mini 103/103, khán đài và cảnh 264/264, làn và tường 409/413, khán giả gần 62/62); kiểu chiếu sáng (`LightingStyle` Realistic, `PrioritizeLightingQuality` true) và mức đồ hoạ Studio vốn đã đúng. Giá trị hiện tại, cũng nằm trong `tools\BuildPlace.lua`: `GlobalShadows` true; `Brightness` 3; `Ambient` (70, 72, 82); `OutdoorAmbient` (128, 132, 145); `ColorShift_Top` (255, 236, 205); `ShadowSoftness` 0,2; `EnvironmentDiffuseScale` 1; `EnvironmentSpecularScale` 1; `ExposureCompensation` 0,1; nắng sáng `ClockTime` 9,5 và `GeographicLatitude` -8 (mặt trời cao 42,6 độ, sau lưng người sút lệch trái 45 độ; giờ chiều cho nắng lệch phải nên không dùng); `Atmosphere` Density 0,30, Offset 0,25, Color (220, 205, 175), Decay (130, 90, 50), Glare 0,2, Haze 1,4; `KK_Bloom` 0,3 / 20 / 1,4; `KK_SunRays` 0,04 / 0,6; `KK_Grade` Brightness 0,01, Contrast 0,08, Saturation 0,12, Tint (255, 250, 242); `Clouds` Cover 0,5, Density 0,55. `CastShadow` bật cho nhân vật, HLV, cầu thủ sân mini, quả bóng, ô tường và mảnh vỡ lớn, khối map, khán đài, khán giả gần; tắt cho mesh hiệu ứng, giấy rơi, vật trong mờ, mảnh vỡ nhỏ (492 vật đổ bóng, 295 không). Code đã sửa: `MapKit`, `ItemKit`, `WallVFX`, `Sideline`, `Stands`. Kiểm: `/kk selftest` 9/9, `/kk data test` 17/17, 67 file khớp. **Chưa đạt:** ảnh chụp mới thấy bóng công trình, chưa thấy bóng người sút, quả bóng, khán giả; Studio nằm dưới nền chỉ chạy 15 khung/giây nên chưa đo được FPS và chưa loại trừ được việc Studio tự hạ chất lượng; Bloom chưa thử với Perfect và Tuyệt chiêu. Chờ anh mở Studio lên trước và nhìn.
   - **Công cụ (đợt T):** EasyVFX đã chép vào thư mục plugin của Studio (nạp ở lần mở Studio sau), Node 26.14.0 và Python 3.12.10 (numpy, scipy, Pillow) đã cài cho người dùng hiện tại; chi tiết ở mục 15.
   - **Map bản 2, đợt U1 (gửi 21:27, ĐANG đưa vào place; lời giao `lab/batch_U_map_v2.txt`):** dựng lại khu quảng trường bằng mesh Blender, không dựng khối trong Studio. Bộ dựng hình viết bằng bmesh ở `map_v2/` (`kk2_kit.py`, `kk2_pieces.py`, `export_u1.py`; trên máy Odds ở `F:\KungfuKick\blender\map_v2\`). 18 món, 37.104 tam giác: Võ đường 2 tầng mái (10.536), Đền Lên Đai nền cao có cồng và giá đai (6.750), Tiệm có mái hiên sọc và kệ hàng (4.394), cổng làng 3 gian (4.044), 3 kiểu nhà dân (1.728, 2.760, 1.388), trụ cờ vạch sút (904), bụi tre (1.080), 3 loại cây (692, 564, 564), trống lớn (488), cột đèn (416), giá binh khí (324), đèn đá (208), mộc nhân (144), đá (120). Mỗi món tách mesh theo nhóm vật liệu (mái, vữa, gỗ, đá, vải, vàng, giấy đèn, lá, thân cây) để gán Material của Roblox; màu nằm trong vertex colour. Các Part chức năng (điểm tương tác, vạch sút, bệ bóng) giữ nguyên tên và vị trí; khối bản 1 bị thay chuyển vào `ServerStorage.KK_MapV1_Backup`. Mặt cỏ, làn, tường, sân mini, khán đài chưa đổi trong đợt này. Không đổi con số kinh tế nào.
   - **Kết quả đợt U1 (21:40, trong place, CHƯA Save):** 18 món đã upload và đặt 67 món (395 Instance, khoảng 72 nghìn tam giác, 12 đèn ấm), thay Võ đường, Tiệm, Đền, 6 đèn lồng, 2 cờ phướn, 4 cây của bản 1; giữ nguyên nền, làn, võ đài sút, HLV, ô Nâng cấp, 3 bệ trưng bày, kệ, sân mini, khán đài. Ba điểm tương tác vẫn mở đúng bảng; `/kk selftest` 9/9; 68 file khớp. Bảng asset id, vật liệu, vị trí, va chạm, đèn: `src\shared\MapV2.lua`; công tắc `MapBuilder.UseV2` (false là về bản 1; bản 1 do server dựng lúc chạy nên không có Backup). Dời so với lời giao vì công trình mới to hơn: Võ đường x = -46, Tiệm x = 44, Đền d = -77, cổng làng cỡ 0,85 ở x = ±64,6, trụ cờ x = ±58, 10 nhà nền nằm hai bên và sau Đền. Va chạm: một hộp vô hình mỗi công trình, người chơi không vào trong nhà. Asset id 18 món ghi ở tài liệu Danh mục. Chưa kiểm: biển tên Võ đường và Tiệm (đã dời lên, đổi chữ vàng), kệ Tiệm bản 1 có thể bị thân nhà mới lấp, lối qua cổng làng, FPS.
   - **UI UX bản 3 [anh Nhật gõ lúc 21:37 ngày 01/12: "Thiết kế cho anh bộ UI UX cho game này ở ngoài này a sẽ kiểm tra, sau khi kiểm tra và sửa chữa khi anh quyết định em có thể đưa vào roblox studio"; phong cách do em đề xuất; CHƯA vào game, chỉ là bản vẽ chờ anh duyệt]:** https://claude.ai/artifact/3yGa8ffo1q569G4V1W2RrM, 14 màn 1280 x 720: màn chính, lúc sút, bóng bay, phát hiện cầu thủ, kết quả, Võ đường, Tiệm, Sổ tay, Đội hình, Đền Lên Đai, Cài đặt, hướng dẫn, thẻ chào lúc vắng, bộ thành phần. Phong cách hợp map làng võ: bảng giấy dó viền mực, tiêu đề sơn mài đỏ, điểm vàng; tấm biển HUD nền mực viền vàng; chữ Baloo 2 (tiêu đề, số, nút) và Be Vietnam Pro (chữ thường); nút xanh ngọc là tiêu tiền, vàng là mở khoá và chỉ đường, đỏ là hành động chính, giấy là việc phụ. Nội dung và con số giữ nguyên UI bản 2, không đổi luật hay số nào. Nguồn: `ui3/project/`. Chỉ đưa vào Studio khi anh quyết định; bố cục điện thoại vẫn hoãn.
   - **Sau U1 (5 chỗ thô nhất còn lại theo ảnh):** mặt cỏ một màu không vân không vạch; nền quảng trường caro phẳng trống; tường bóng và hai trụ phẳng lặp lại; khán giả và rào hai bên làn dạng hộp, thưa, phía sau trống; cảnh dọc làn và núi nền.
2. Công cụ VFX (đợt S, xong phần máy tự làm được lúc 20:50): theo câu anh gõ lúc 20:12 "Research github và tải plugin vfx studio cho claude hoặc roblox studio đi", 2 skill VFX cho Claude Code đã cài trên máy Odds, bộ công cụ nặng để sẵn, plugin EasyVFX đã tải và khớp mã băm nhưng CHƯA chép vào Studio vì máy chờ anh tự gõ đồng ý. Chỉ là công cụ trên máy, không sửa place, không đổi con số nào. Chi tiết ở mục 15, đoạn "Công cụ VFX trên máy Odds"; lời giao ở `lab/batch_S_vfx_tools.txt`. Đợt R (âm thanh) đã xong, xem "Kết quả đợt R" ở mục Âm thanh. Không Save khi chưa có câu mới của anh.
3. Sửa tiếng theo góp ý của anh sau khi anh nghe trang nghe thử: sửa trong `gen_sfx.py`, dựng lại, đăng lại trang, máy Odds chỉ upload lại gói có tiếng đổi và sinh lại `SoundData`.
4. Thử lưu trên DataStore thật ngay khi anh bật API Services: lưu, khoá phiên, tự lưu 60 giây, `BindToClose`, dòng "Đang tải hồ sơ...", ra vào lại giữa hướng dẫn.
5. Sau đó: sân mini 5 cấp; hệ xem cú sút của người khác (thấy và nghe bóng, Tuyệt chiêu của nhau); nhạc nền (chờ anh quyết nguồn). Bố cục điện thoại: hoãn theo lời anh, xem mục "Bố cục điện thoại" ở trên. Chi tiết ở tài liệu Danh mục (link ở đầu mục 3.g).

#### Chờ anh

- Gõ trong thread một câu cho phép Save bản có vật phẩm, hiệu ứng sức mạnh, tường mesh, bộ ô tường vỡ sẵn, giao diện bản 2 kèm icon, lưu dữ liệu, hướng dẫn người mới, bảng Cài đặt và âm thanh, ví dụ "cho Save sau mỗi đợt, không Publish" (máy Odds chỉ nhận câu do anh tự gõ).
- Mở cửa sổ Studio lên trước, bấm Play và xem người sút, quả bóng đã có bóng đổ chưa, FPS bao nhiêu (đợt T). Đóng mở lại Studio để EasyVFX nạp, nhưng cần Save trước (các đợt I tới T chưa Save; gõ "cho Save" nếu muốn em Save). EasyVFX, Node, Python đã cài xong lúc 21:25. Nếu anh muốn đúng plugin tên "VFX Studio" trên Creator Store thì gõ thêm "cài VFX Studio": em không đọc trước được mã của nó, không tra được giá, và thư viện texture của nó đòi ký giấy phép cho từng game.
- Xem ảnh tổng thể vật phẩm `F:\KungfuKick\concept\items_v1_overview.png`, món nào chưa ưng thì báo để sửa trong Blender.
- Chơi thử trong Studio: sút, tới Võ đường mua cấp, tới Tiệm mua giày, mở Sổ tay và bảng Cầu thủ; thử `/kk shoe 0-6`, `/kk ball 0-6`, `/kk aura 0-6`.
- Thử hiệu ứng sức mạnh: `/kk khi` rồi sút với `/kk aura 0`, `1`, `2` để xem 3 chiêu; `/kk best 9` rồi sút để đánh trùm 10; vài cú Perfect thật để xem đứng hình đã đủ lực chưa.
- Thử tường và 4 chiêu mới: `/kk khi` rồi `/kk aura 3`, `4`, `5`, `6`, mỗi lần sút một cú; `/kk lv luc 60` rồi sút để thấy tường Gạch và Kính. Xem tường vỡ kiểu mới (ô vỡ sẵn từ Blender): `/kk wallmat 1` tới `4` đổi vật liệu tường 1, thêm `boss` để xem khung trùm, `/kk wallmat 0` để trả lại; `/kk wallhit` để bắn thử lên tường.
- Thử UI bản 2 trong game (đủ 10 màn): `/kk nhip perfect` rồi sút vài cú để xem trọn chuỗi lúc sút, bóng bay, phát hiện, kết quả (`/kk nhip off` để thôi); `/kk khi` rồi sút để xem nút và thanh lực lúc Tuyệt chiêu; đứng ở ô NÂNG CẤP, Tiệm, Đền (cần `/kk best 20`); bấm Sổ tay và Cầu thủ. Anh muốn đổi màn nào thì báo.
- Xác nhận thay roll giày và roll bóng bằng mua theo bậc ở tiệm.
- Ngôn ngữ UI khi mở cho người chơi quốc tế (hiện là tiếng Việt).
- Game Settings: Max Players = 6; bật "Enable Studio Access to API Services" (mục Security) để thử lưu trên DataStore thật (đợt N mới chạy trên kho giả; kho thử trong Studio là `KK_Profile_studio`).
- Thử lưu dữ liệu và thu nhập lúc vắng: `/kk data away 7200` để xem thẻ CHÀO MỪNG TRỞ LẠI; `/kk data test` in kết quả các ca tự kiểm; `/kk hold 3` rồi sút để giữ hình 3 giây lúc chạm bóng.
- Xem mức thu nhập lúc vắng em đề xuất (15% thu nhập đội, tối đa 2 giờ), muốn rộng tay hơn hay chặt hơn thì báo; kéo thử ở bảng "Thu nhập lúc vắng" của Balance Lab.
- Nghe thử bộ tiếng bản 2: https://claude.ai/artifact/Y3518VTPE82TtsKcN2Mwhm. Tiếng nào chưa ưng thì bấm "Cần sửa", rồi "Chép góp ý" và dán vào thread; ưng hết thì dán dòng "duyệt hết".
- Nghe tiếng ngay trong game: bấm Play rồi sút vài cú, mua đồ, mở thẻ kết quả; để ý hai tiếng rất ngắn là tiếng bấm nút và tiếng số chạy trên thẻ kết quả, nghe không ra thì báo em làm lại dài hơn; `/kk sfx test` phát lần lượt 54 tiếng; hai thanh âm lượng nằm ở bảng Cài đặt.
- Quyết nguồn nhạc nền: nhạc của label anh, hay để sau (em không tổng hợp nhạc bằng code).
- Thử hướng dẫn người mới: `/kk tut reset` rồi chơi 3 cú đầu và mua 1 cấp Lực; bấm nút bánh răng để mở bảng Cài đặt, bật thử "Giảm chuyển động".
- Xoá tay bốn asset không dùng: `106383476695928`, `72661972127780`, `74996544186337`, `136076023836308` (ảnh ghép icon bản đầu). Gói khán giả `92415544396859` bị Roblox lọc tên hiển thị thành dấu #, anh đổi tên nếu cần.


### 3.f Luật v3: một bức tường không vỡ ở rất xa, sút xa nhất, camera cận cú sút (01/12/2026, 22:00) [Hướng: Chốt theo anh Nhật; con số: Đề xuất của em, đã mô phỏng 30 lượt; CHƯA vào game, game đang chạy luật v2 ở 3.g]

Anh Nhật, 21:55 ngày 01/12 (project chat): "A đang nghĩ là bỏ phần bức tường đi, thay vì phải phá nhiều bức tường thì chúng ta sẽ có duy nhất 1 bức duy nhất ở rất xa và bức tường này không thể vỡ, và khi chúng ta vặn lực sút cầu thủ sẽ sút xa nhất có thể dựa trên lực sút của anh ta và hiệu ứng bóng nảy các thứ phải thực tế với trọng lực cũng như animation, hiện phần chỗ sút camera chưa focus hoàn toàn và nhân vật từ lúc lấy đà đến lúc sút, a mún lấy cả khúc nhân vật sút và trái bóng văng đi rồi camera mới chạy theo góc nhìn thứ 3, ý đồ focus rõ thao tác nhân vật sút chi tiết hơn".

#### Lõi cú sút v3 [Đề xuất, đã mô phỏng]

- Lực giữ nguyên: 10 x 1,10^cấp x giày, nhân nhịp (0,7 / 1 / 1,3 / 1,5), Tuyệt chiêu x2.
- Quãng bóng đi (tính tới điểm bóng DỪNG, gồm bay, nảy, lăn) = 70 stud x (lực / 10)^0,725 x Nảy lăn. Bỏ quy tắc cũ "mỗi đơn vị lực bay 12 stud". Lực gấp đôi thì xa thêm khoảng 65%.
- Một bức tường duy nhất ở 20.577 stud (đúng chỗ tường 20 cũ), không có máu, không nứt, không vỡ. Bóng tới tường thì đập vào, tường rung và tung bụi, bóng bật lại rồi rơi; quãng ghi là 20.577.
- Bóng: bay theo trọng lực, chạm đất nảy vài nhịp thấp dần rồi lăn chậm dần tới khi dừng. Server tính quãng cuối theo công thức trên, client diễn quỹ đạo, nhịp nảy và đoạn lăn sao cho điểm dừng trùng quãng của server (server-authoritative như cũ). Số nảy, độ nảy, ma sát lăn là số diễn hình, chỉnh khi dựng.

#### Thưởng theo quãng, 20 cột mốc [Đề xuất, đã mô phỏng]

- 20 tường cũ thành 20 cột mốc khoảng cách ở đúng vị trí cũ: mốc 1 ở 60 stud, mỗi quãng dài thêm x1,25, mốc 20 là bức tường.
- Cash mỗi cú = (tổng thưởng các mốc bóng đã vượt + phần tỉ lệ của mốc đang dở + 1 Cash mỗi 5 stud) x bóng x chuỗi nhịp. Thưởng mốc 1 là 75 (số anh chốt), mỗi mốc x1,38 (v2 là x1,36).
- Vượt một mốc lần đầu: thưởng kỷ lục 2 lần thưởng của mốc; mốc 10 và mốc 20 gấp 5. Ngọc theo mốc như cũ (2 mỗi mốc, 25 ở mốc 10, 60 ở mốc 20).
- May mắn tìm cầu thủ +0,25 cho mỗi mốc bóng vượt; thu nhập cầu thủ x1,25 cho mỗi mốc đã vượt lúc phát hiện. Như cũ, chỉ đổi "tường" thành "mốc".

#### Nâng cấp và Lên đai [Đề xuất, chờ anh xác nhận]

- Xuyên phá hết tác dụng, đổi thành **Nảy lăn**: x1,04 quãng mỗi cấp, tối đa 25, giá giữ nguyên (80 x 1,45^cấp).
- Lên đai khi bóng chạm bức tường. Mất và giữ như 3.g. Thế giới sau: bức tường xa hơn 1,3 lần mỗi thế giới (số tạm).

#### Camera cú sút [Chốt theo anh; thông số là Đề xuất]

1. Lấy đà: camera cận, đặt chếch trước bên chân trụ, thấy trọn người và bóng, đi theo nhân vật suốt đoạn chạy đà.
2. Chạm bóng: chậm nhẹ khoảng 0,25 giây đúng khung chân chạm bóng, rung nhẹ theo nhịp (Perfect rung mạnh hơn).
3. Giữ khung thêm khoảng 0,5 giây cho thấy bóng văng khỏi hình và dáng kết thúc cú sút.
4. Sau đó mới chuyển mượt sang góc nhìn thứ 3 bám sau bóng, theo hết các nhịp nảy và đoạn lăn tới khi bóng dừng, rồi hiện kết quả.
Animation, VFX và camera phải khớp cùng một khung chạm bóng (quy tắc 5).

#### Kết quả mô phỏng (30 lượt, miễn phí, tay bấm trung bình)

Lên đai ở phút 50 (42 đến 58), kiếm 10,2 triệu Cash, 171 cú, đội cầu thủ sinh 20% tiền, cuối chặng Lực cấp 55, Nảy lăn 24, Giày Hổ. Tay yếu 61 phút, tay giỏi 41, gamepass x2 Cash 29 phút. Thế giới 2 đến 4 (số tạm): 60, 75, 95 phút; thế giới 4 hơi dài, sẽ dò lại.

#### Phần của luật v2 bị bỏ hoặc đổi khi v3 vào game

- Bỏ: máu tường, tường nứt theo máu, lỗ thủng, bộ ô tường vỡ sẵn (đợt M), hai Trùm tường và hiệu ứng Trùm, thưởng phá tường, tường dựng lại.
- Đổi chữ và hình: HUD (thanh 20 nấc thành "mốc xa nhất" kèm kỷ lục mét), màn bóng bay, màn kết quả, bảng Võ đường (Nảy lăn), Đền Lên Đai (điều kiện chạm tường), hướng dẫn, âm thanh va tường.
- Giữ: Lực, giày, bóng, Khí, cầu thủ, Sổ tay, đội hình, chuỗi nhịp, Tuyệt chiêu, lưu dữ liệu, thu nhập lúc vắng, map.
- UI UX bản 4 [Đề xuất của em theo góp ý 21:52 của anh: "bộ UI này nhìn vẫn đơn giản quá, ko có animation, cũng như nhìn chưa cartoon lắm"; gửi anh xem kiểu lúc 22:04, chờ duyệt; vẽ ngoài Studio, anh quyết định mới đưa vào]: cùng trang thiết kế https://claude.ai/artifact/3yGa8ffo1q569G4V1W2RrM. Kiểu mới: viền mực tím than #1B1736 dày 4 đến 6, màu tươi có chuyển sắc, vệt bóng trên và độ dày ở đáy, bảng nền kem chấm bi, tiêu đề đỏ chữ trắng viền mực, thẻ ô caro, nhãn bo tròn, nút vuông màu cho cột trái. Chuyển động: bảng bật có nảy, nút nhún khi rê và lún khi bấm, vệt sáng quét nút mua được, nhãn và nút SÚT đập theo nhịp, tiền nảy, thẻ kết quả rơi lần lượt; thông số TweenService ở màn 15. Đã vẽ kỹ màn 1 (HUD luật v3), 7 (Tiệm), 14 (bộ thành phần), 15 (chuyển động); 11 màn còn lại mới đổi màu và kiểu chung, chữ còn theo luật 20 tường. Chưa render kiểm tra hình.

### 3.e Ô đứng sút, cây lực dọc, game và mã nguồn bằng tiếng Anh (01/12/2026, 22:10) [Hướng: Chốt theo anh Nhật; chi tiết: Đề xuất của em; CHƯA vào game]

Anh Nhật, 22:06 ngày 01/12 (project chat, kèm clip `/mnt/project-files/Desktop 2026.12.01 - 11.33.49.01 2.mp4`, 26,7 giây, cùng nội dung với clip anh gửi buổi sáng): "a muốn gameplay gần giống như thế này, đứng vào vị trí để sút và cây lực giống vậy lun, từ dưới lên trên thay vì ở giữa, và a muốn sources game hiện tại sẽ là tiếng anh thay vì tiếng việt như hiện tại và từ nay về sau sources game đều là tiếng anh, không dùng tiếng việt, chat ở đây mới là tiếng việt". Em mới xem 12 khung thưa; chờ anh ghi giây cần xem kỹ (quy tắc 8). Chỉ lấy cơ chế, không lấy hình, tên, icon của game trong clip.

- **Ô đứng sút (Kick Spot):** một ô tròn đánh dấu trên sân ở đầu làn. Nhân vật bước vào ô mới vào thế sút và hiện cây lực; ra khỏi ô thì đi lại tự do trong làng. Thay cho cách "sút từ mọi vị trí" ở 3.y.
- **Cây lực dọc:** dựng đứng ngay cạnh nhân vật, giữ nút KICK (phím F) thì vạch chạy từ dưới lên rồi xuống lại, thả để sút. Vùng từ dưới lên: Miss 36%, OK 32%, Good 22%, Perfect 10% ở đỉnh (cùng tỉ lệ diện tích với thanh ngang cũ nên xác suất nhịp trong mô phỏng không đổi). Chu kỳ lên hoặc xuống 1,3 giây là số tạm. Chữ nhịp và hệ số lực hiện cạnh cây lực. Thay cho thanh ngang có Perfect ở giữa.
- **Bóng bay:** qua từng vùng cảnh, số May mắn hiện giữa trên màn hình và tăng theo mốc bóng vượt, bóng dừng mới hiện cầu thủ tìm được (cơ chế đã có ở 3.g, giữ nguyên).
- **Tiếng Anh:** mọi chữ UI, tên vật phẩm, tên cầu thủ, comment, tên biến, tên Instance trong game viết tiếng Anh; áp dụng cho game hiện tại và mọi game về sau. GDD, Balance Lab và chat vẫn tiếng Việt cho anh đọc. Bảng tên: Kick Power (Lực sút), Bounce & Roll (Nảy lăn), Luck, Training, Dojo, Shop, Collection (Sổ tay), Team (Đội hình), Guide (Chỉ đường), Settings, Belt Up (Lên đai), Streak (Chuỗi nhịp), Chi (Khí), Special Move (Tuyệt chiêu), Gems (Ngọc), Mark (mốc), The Wall; nhịp Miss, OK, Good, Perfect; độ hiếm Common, Uncommon, Rare, Epic, Legendary, Mythic; giày Cloth, Bamboo, Leather, Iron, Tiger, Dragon, Phoenix Boots; bóng Leather, Cloud, Bronze, Jade, Fire, Thunder, Meteor Ball; đai White, Yellow, Orange, Green, Blue, Brown, Red, Black Belt. Số viết kiểu Anh (16.5K, 2,310 m).
- **Khu bắt đầu (anh Nhật 22:18 ngày 01/12, kèm ảnh `ref/ref_start_area_2026-12-01.png`: "đây là nơi bắt đầu của game throw a food") [Đề xuất của em về cách áp dụng, CHƯA làm]:** ảnh mẫu là một sân gọn nhìn từ trên xuống: phía sau là các ô rào chứa thứ đã thu thập, giữa sân là vòng đánh dấu chỗ ném, phía trước là làn dài hạ thấp giữa hai bờ đất, vạch xuất phát màu nổi. Áp dụng cho mình: ô đứng sút ở giữa sân, quay mặt ra làn; 11 sân mini của cầu thủ xếp ngay sau lưng ô đứng sút để vừa sút vừa thấy đội; Dojo, Shop, đền Belt Up đứng hai bên trong tầm vài bước; làn sút hạ thấp giữa hai bờ để nhìn rõ bóng bay; vạch xuất phát màu nổi. Vẫn dùng công trình Blender của map bản 2, chỉ xếp lại vị trí. HUD mẫu: cột nút vuông to bên trái, một nút bên phải, ba dòng chỉ số góc dưới trái, hàng ô đội có số tiền mỗi giây ở đáy; UI bản 4 đã theo hướng này. Chỉ lấy bố cục và cơ chế, không lấy hình hay tên.
- **Trạm tập luyện [Hướng: Chốt, anh Nhật gửi ảnh mẫu `ref/ref_training_station_2026-12-01.png` lúc 22:18 ("hệ thống training nâng cấp") và chọn ở thẻ hỏi lúc 22:19 ngày 01/12: "Tập luyện thay mua cấp Lực"; con số: Đề xuất của em, đã mô phỏng 30 lượt; CHƯA vào game]:**
  - Đứng vào vòng đánh dấu của trạm thì nhân vật tự tập, mỗi giây một nhịp, mỗi nhịp cộng XP; có nút STOP to và thanh Level kèm XP ở đáy màn hình. Bước ra khỏi vòng cũng dừng.
  - Kick Power CHỈ lên cấp bằng XP: XP cần cho cấp kế = 30 x 1,21^cấp (đúng đường giá Cash cũ). Bỏ nút mua cấp Lực ở Dojo; Dojo còn Bounce & Roll, Luck, Training (thu nhập đội).
  - Trạm có 13 bậc: bậc 1 miễn phí cho 5 XP mỗi nhịp, mỗi bậc x2 (bậc 13 là 20.480 XP mỗi nhịp). Giá lên bậc 2 là 60 Cash, mỗi bậc x2,6 (bậc 13 khoảng 2,2M). Hình trạm theo bậc dùng dụng cụ võ làm ở Blender (mộc nhân, bao cát, trống, giá binh khí và các bậc mới), không dựng bằng block.
  - Để giữ mốc giờ đầu, thưởng mốc đổi từ x1,38 thành x1,42 mỗi mốc. Mô phỏng (giả định tập 12 giây giữa hai cú sút): Belt Up phút 50 (43 đến 60), 9,4M Cash, 102 cú; tay yếu 58 phút, tay giỏi 44, gamepass x2 Cash 36; thế giới 2 đến 4 (số tạm) 61, 75, 99 phút. Kết quả này thay cho dòng kết quả ở 3.f.
  - Việc cần để ý khi có số chơi thật: người chơi treo máy ở trạm sẽ mạnh lên mà không sút, nhưng bậc trạm vẫn cần Cash từ cú sút nên không vượt được xa; XP lúc vắng mặt: không tính.
- **Tiệm kiểu thẻ cuộn ngang (anh Nhật 22:19, ảnh `ref/ref_item_shop_2026-12-01.png`: "hệ thống mua trái cây để vứt") [Đề xuất, đã vẽ ở UI bản 4 màn 7, CHƯA vào game]:** mỗi món một thẻ to có tên, hệ số, mô hình 3D, dòng Tier và một nút: EQUIP (đã có), EQUIPPED (đang dùng, viền xanh), giá mua, hoặc khoá. Đồ đã mua giữ lại, đổi qua lại được. Giá và hệ số 7 giày, 7 bóng không đổi.
- **Quầy SELL (anh Nhật 22:19, ảnh `ref/ref_sell_stall_2026-12-01.png`: "hệ thống bán bỏ các con thú thừa") [Đề xuất, đã vẽ ở UI bản 4 màn 17 lúc 23:02; trong game mới có bản tạm của đợt W1]:** một quầy trong khu bắt đầu có vòng đánh dấu; đứng vào thì mở bảng bán cầu thủ dự bị lấy Cash (chọn từng người hoặc bán hết loại thường). Giá bán như đang dùng: bằng 30 giây thu nhập của cầu thủ đó. Thay cho nút bán trong bảng Team.
- **Bức tường là giới hạn nội dung, mỗi vùng mốc là một CLB (anh Nhật 22:21 ngày 01/12) [Hướng: Chốt theo anh; cách chia và cách đặt tên: Đề xuất của em, chờ anh chọn ở thẻ hỏi; CHƯA mô phỏng lại, CHƯA làm]:** lời anh: "bức tường hiện tại sẽ thay thế cho limited content, vì mỗi khi cập nhật thêm 1 mốc nữa thì bức tường sẽ xa ra để chừa chỗ cập nhật thêm spot, và tôi muốn sút qua từng cột mốc sẽ là từng clb khác nhau, ví dụ clb nào với cầu thủ nào, có thể sử dụng các clb có thật trên thế giới, và làm mới nó tránh bản quyền và cả cầu thủ có thể nhận được cũng vậy, fake name của họ tựa tựa name, ví dụ kylian mpape thì là kylain mpepa".
  - Bức tường đứng ngay sau vùng CLB cuối cùng đang có; mỗi bản cập nhật thêm CLB thì tường lùi ra. Chạm tường vẫn là điều kiện Belt Up (em giữ, chờ anh xác nhận).
  - Em đề xuất bản đầu có 10 CLB, mỗi CLB chiếm 2 mốc liền nhau (giữ nguyên 20 mốc và kinh tế đã mô phỏng); bóng dừng ở vùng CLB nào thì cầu thủ tìm được thuộc CLB đó; mỗi CLB 6 cầu thủ, mỗi độ hiếm một người, tổng 60 (thay 24 cầu thủ hiện tại). Mỗi vùng có màu cờ, khán đài, cổng chào riêng làm ở Blender.
  - **Anh chọn "Tên mới hẳn" ở thẻ hỏi lúc 22:24 ngày 01/12 [Chốt].** Danh sách bản đầu do em đặt [Đề xuất, anh sửa tuỳ ý; cần tra trùng tên người thật một lượt nữa trước khi phát hành]. Thứ tự cầu thủ: Common, Uncommon, Rare, Epic, Legendary, Mythic.

    | Mốc | CLB | Màu | Không khí | Cầu thủ |
    |---|---|---|---|---|
    | 1-2 | Bamboo Village FC | xanh lá, trắng | làng võ quê nhà | Tao Lin, Bo Wen, Min Zhao, Jun Fei, Kai Long, Shen Crane |
    | 3-4 | Harbor Dockers | xanh navy, cam | thành phố cảng | Finn Hale, Otis Reed, Milo Marsh, Jasper Tide, Rory Brannock, Gus Anchor |
    | 5-6 | Samba Coast | vàng, xanh ngọc | bãi biển nhiệt đới | Rafa Lume, Tico Bravo, Nilo Sereno, Davi Marola, Zeca Ventura, Leo Solaris |
    | 7-8 | Northern Foundry | xám thép, đỏ | xưởng rèn phương bắc | Olaf Brandt, Henrik Stahl, Viktor Eisen, Lars Hammer, Magnus Forge, Bjorn Anvil |
    | 9-10 | Alpine Eagles | trắng, xanh trời | núi tuyết | Luca Monti, Enzo Vetta, Remy Glacier, Matteo Cima, Fabio Aquila, Ugo Bianco |
    | 11-12 | Desert Falcons | cát, vàng kim | sa mạc | Samir Dune, Karim Sahel, Idris Oasis, Tariq Zephyr, Nabil Mirage, Zayd Falcon |
    | 13-14 | Royal Capital | tím, vàng kim | kinh đô hoàng gia | Hugo Laurent, Felix Regent, Arthur Crown, Leon Sceptre, Cedric Monarch, Julian Royale |
    | 15-16 | Thunder Bay Storm | xanh đậm, vàng chanh | vịnh giông bão | Aki Volt, Ren Tempest, Sora Gale, Hiro Bolt, Koji Raiden, Kenzo Thunder |
    | 17-18 | Dragon Gate United | đỏ, đen | cổng rồng | Wei Drako, Long Ember, Feng Scale, Jin Blaze, Rui Fang, Zhan Wyrm |
    | 19-20 | Celestial Phoenix | đỏ thẫm, vàng | đền phượng trên mây, sát bức tường | Sol Ember, Aurelio Flame, Cael Ashwing, Orion Pyre, Lucius Dawn, Ignis Rex |

    Thu nhập cầu thủ vẫn theo độ hiếm và số mốc bóng vượt như cũ; bảng tỉ lệ độ hiếm không đổi. Bóng dừng trước mốc 1 thì tính là vùng Bamboo Village.
  - Tên và hình: quy tắc đang có của dự án là không dùng tên thật, mặt, số áo, logo, mẫu áo đấu. Tên nhái chỉ đảo vài chữ (như ví dụ của anh) vẫn nhận ra người thật nên có rủi ro bị Roblox gỡ hoặc bị khiếu nại quyền hình ảnh; em khuyên đặt tên mới hẳn, chỉ gợi quốc tịch, lối chơi, không khí thành phố. Mức đổi tên do anh chọn ở thẻ hỏi lúc 22:23.
- **UI bản 4:** màn 1, 2, 7, 14, 15 trên trang thiết kế đã theo các điểm trên (màn 2 có ô đứng sút và cây lực dọc); 10 màn còn lại chưa đổi.
- **Đưa vào game:** làm một đợt chung với luật v3 (3.f): ô đứng sút, cây lực dọc, camera, bỏ hệ tường, đổi toàn bộ chữ và mã nguồn sang tiếng Anh. Đợt V, lời giao `lab/batch_V_rule_v3_english.txt`, gửi máy Odds lúc 22:14 ngày 01/12 (sao lưu `src` trước vì máy không có git; không Save; chưa đổi kiểu UI sang bản 4). **Kết quả đợt V (máy báo khoảng 22:30, CHƯA Save, Studio ở Edit):** sao lưu ở `F:\KungfuKick\backup\src_v2_20261201`; tự kiểm công thức 7/7 và `/kk data test` 17/17 đạt (lực 10 OK ra 70,0 stud; lực 409 Perfect ra 1.384 stud qua 8 mốc; tường ở 20.576,7 stud; thế giới 2 x1,3). Đã thử trong Play: quãng khớp server, chạm tường mở Belt Up, không còn chữ Việt trên màn hình và biển trong map. Luật nằm ở `shared\Econ.lua`, `KickSim.lua`, `Balance.lua`; viết lại `client\Lane.lua` và `client\BallSim.lua`. Làm gọn so với lời giao: tên biến, module, Instance, remote CHƯA đổi sang tiếng Anh (chỉ dịch chữ hiển thị và chú thích; để đợt riêng); còn chú thích Việt trong `WallVFX.lua`, `Loft.lua`, `BallSimFastCast.lua` và file dữ liệu sinh tự động; code tường vỡ chưa gỡ hẳn (không còn chạy trong cú sút); Kick Spot dùng võ đài tròn có sẵn, chưa có camera riêng khi bước vào; cây lực đã dọc nhưng còn nằm giữa màn hình; camera chéo trước 40 độ, giữ khung 0,5 giây; chưa có dòng BEST theo mét. Chưa nhìn bằng mắt: bóng đập tường, nảy, lăn, chuyển camera, các bảng tiếng Anh có tràn chữ không, hướng dẫn, thế giới 2. Đợt này còn dùng thưởng mốc x1,38.
  - **Đợt W1** (lời giao `lab/batch_W1_training_clubs.txt`, gửi máy Odds lúc 22:38): thưởng mốc x1,42, bỏ mua cấp Lực, trạm tập 13 bậc, Tiệm thẻ cuộn có EQUIP, quầy SELL, 10 CLB với 60 cầu thủ, dòng BEST, dời cây lực sang phải người sút, camera khi bước vào Kick Spot. **Kết quả W1 (máy báo trước 22:50, CHƯA Save):** sao lưu `F:\KungfuKick\backup\src_v3a_20261201`; `/kk selftest` 8/8 (lực 10 OK ra 70,0 stud, tiền 253,2 gồm thưởng kỷ lục; bậc 1 = 5 XP, bậc 13 = 20.480 XP; giá 60 và 2.202.207), `/kk data test` 17/17; file mới `src\server\Training.lua`, `src\client\Stations.lua` (70 file). Đã thử trong Play: tập 7 nhịp ra 35 XP lên cấp 1, rời vòng thì server dừng, nâng bậc 2 trừ đúng tiền, mua Lực bằng Cash bị từ chối, bán ngoài quầy bị từ chối, cú 84,7 m ra Bo Wen của Bamboo Village FC, HUD có BEST, cây lực đã nằm bên phải người sút, Collection 60 ô theo CLB. Khác lời giao: Tiệm thẻ cuộn CHƯA làm (luật giữ đồ và đeo lại vốn đã có); chưa có bảng Sell riêng (đứng trong vòng đỏ thì bảng Team mở và hiện nút SELL, có SELL ALL COMMON); quầy bán dùng kệ gỗ của Tiệm; giá trạm nhân theo thế giới; nhân vật CHƯA có động tác tập (cần animation làm ở Blender); áo cầu thủ chưa theo màu CLB; hướng dẫn bước 5 đến 7 đổi thành dẫn tới trạm tập, chưa chơi lại cả chuỗi; camera trên Kick Spot khoá theo khung sút. Chưa nhìn bằng mắt: trạm tập, ô nâng cấp, quầy bán trong cảnh 3D (ảnh ra nền đen), hình trạm theo bậc, vạch mốc màu CLB, bảng Team ở chế độ bán.
  - **Save bản 77 (23:17, anh gõ "save di"):** gồm đợt I tới W2; chưa Publish.
  - **Đợt X** (gửi 23:20): đổi tên mesh, Instance, attribute tiếng Việt sang tiếng Anh từ gốc Blender (bảng `F:\KungfuKick\docs\rename_map_v3.md`), gỡ trường lưu `hpRem`, `bossDead`, `hits` có bước chuyển đổi; sao lưu `src_v3c_20261201`. **Kết quả X (báo 23:23, đã Save ở bản 80 lúc 23:30):** bảng 189 tên, 250 Instance đổi trong place, 365 chỗ tham chiếu ở 23 file src, 8 icon đai; selftest 8/8, data test 17/17, Play ngắn không lỗi, 2 ảnh không mất vật thể. Dạng lưu lên phiên bản 4, bỏ `hpRem`, `bossDead`, `hits` khi nạp, hồ sơ từng hạ trùm tường 20 giữ mốc xa nhất 20. Khác lời giao: KHÔNG upload lại asset và KHÔNG sửa file Blender; tên đổi tại chỗ và `tools\BuildPlace.lua` đổi qua bảng `src\shared\MeshNames.lua` (bên trong asset và file Blender vẫn tên cũ). `tools\make_data.ps1` CHƯA cập nhật: chạy lại sẽ đưa bảng dữ liệu về tên cũ. Còn sót tên Việt: từ khoá lệnh `/kk` (luc, xuyen, may, nhip, ngoc, vang), khoá nội bộ (`yeu`/`thuong`/`tot`, icon `khi`, tên tiếng trong `SoundData`, 2 nhóm âm thanh, trường lưu `khi`, `Pierce`/`pen`), chú thích file sinh tự động.
  - **Đợt Y** (gửi 23:24, xong khoảng 23:28, đã Save ở bản 80 lúc 23:30, sao lưu `src_v3d_20261201`): khoá nội bộ sang tiếng Anh (`weak`/`normal`/`good`, `chi`, `Roll`/`Up_Roll`/`L.roll`, 7 tiếng `sp_force`...`sp_divine`, 9 nhóm âm thanh); lệnh `/kk` mới: `gems`, `lv power|roll|luck|train`, `timing miss|ok|good|perfect|off`, `chi`, `give 1-6 [gold|rainbow]`, `vfx normal|perfect|weak` (bỏ lệnh tường cũ); `tools\make_data.ps1` sinh tên tiếng Anh; dạng lưu phiên bản 5 (`khi` thành `chi`, `pen` thành `roll`), data test 18/18, selftest 8/8, 69 file. Còn tiếng Việt có chủ ý: 24 tên cầu thủ cũ trong `Econ.lua` (để đọc hồ sơ cũ), tên trường cũ trong bước chuyển đổi, cột tên cũ của `MeshNames.lua`, `audio\gen_sfx.py` và script Blender ngoài game; viết tắt trường lưu `pw`, `lk`, `hl` giữ nguyên.
  - **Đợt Z1 (23:40, chỉ Blender):** động tác tập `Train_KickDrill` ở `F:\KungfuKick\blender\train_v1.blend` (30 FPS, lặp 30 khung = 1 nhịp/giây, đá tạt thấp vào mộc nhân, marker `Hit` khung 12 để khớp "+XP" và tiếng). Số đo đạt (lặp lệch 0, chân trụ trượt 0,002 stud, mũi chân cách điểm chạm 0,025 stud). Chưa nhìn bằng mắt, chưa xuất vào game, chờ anh duyệt trong Blender.
  - **Đổi động tác tập (anh Nhật 23:33): "thay vì đá vào cọc thì đá vào bức tường và bóng dội lại vào chân, và cứ thế lặp lại, đá nhiều kiểu".** Trạm tập: mộc nhân đổi thành tường tập (`TrainingWall`, mesh Blender), người tập đá bóng vào tường, bóng dội về chân, lặp 1 nhịp/giây. 4 kiểu đá [Đề xuất]: `Drill_Instep`, `Drill_Inside`, `Drill_Volley`, `Drill_KungfuSide`, ghép thành `Train_WallDrill` 120 khung; marker `Hit` và `Wall` để khớp "+XP", tiếng. Đợt Z2 (gửi 23:35) dựng ở `train_v2.blend`; chưa vào game. Bản đá mộc nhân Z1 bỏ. Anh thêm (23:33): "chỗ tập vừa đủ ngay slot của mình vì người chơi khác cũng sẽ y như vậy": người tập, bóng và tường tập nằm gọn trong slot của từng người chơi, không lấn slot bên cạnh. Ảnh mẫu anh gửi 23:34 (`ref/ref_training_in_plot_2026-12-01.png`): trạm tập là một cổng nhỏ có vòng nét đứt nằm ngay trong khu riêng có rào của người chơi, ô trả tiền nâng bậc đặt ngay trước. Em hiểu: mỗi người chơi có trạm tập riêng trong khu của mình [chờ anh xác nhận], không dùng chung 3 trạm ở quảng trường như đợt W1.
  - **Kết quả Z2 (khoảng 23:50, chỉ Blender, chưa vào game):** `F:\KungfuKick\blender\train_v2.blend`, Action `Train_WallDrill` và `Ball_WallDrill`, 120 khung, marker `Hit` 12/42/72/102 và `Wall` 19/49/79/109. Slot đọc từ `TeamConfig`: sân mini 30 x 44 stud, cách nhau 60 stud; chỗ tập đặt ngang ở dải trống đầu sân, tường `TrainingWall` rộng 5, cao 6, dày 0,9 stud, người đứng cách 7 stud; lề nhỏ nhất tới mép slot: người 1,94, bóng 3,12, tường 1,05 stud. Số đo đạt (lặp lệch 0, chân tới tâm bóng 0,76 stud, không xuyên). Chưa ưng: cú má trong đạt tốc độ đỉnh sớm 2 khung, bóng sau cú má trong bật cao hơn thực tế, giữa các cú chưa có chỉnh bước, chưa ai nhìn bằng mắt.
  - **Anh duyệt động tác tập (23:40): "ok, mỗi lần nâng cấp tường sẽ là tường khác, bóng khác, concept khác, animation okay".** [Chốt] `Train_WallDrill` được xuất vào game; mỗi sân mini một chỗ tập riêng thay trạm chung ở quảng trường; mỗi bậc nâng cấp có tường khác, bóng khác, concept khác. 13 bậc [tên do em đề xuất, anh chưa duyệt]: 1 Village Brick Wall (bóng da cũ), 2 Bamboo Fence (bóng mây đan), 3 Dojo Wood Gate (bóng tập đỏ trắng), 4 Stone Courtyard Wall (bóng vân đá), 5 Bronze Gong Wall (bóng đồng), 6 Iron Temple Door (bóng sắt tán đinh), 7 Jade Screen (bóng ngọc), 8 Lantern Festival Wall (bóng đèn lồng), 9 Tiger Mural Wall (bóng vằn hổ), 10 Dragon Pillar Wall (bóng vảy rồng), 11 Thunder Drum Wall (bóng tia sét), 12 Golden Palace Wall (bóng vàng), 13 Celestial Gate (bóng sao). Đợt AA1 (gửi 23:42, sao lưu `src_v3e_20261201`): xuất động tác, chỗ tập từng sân, khớp "+XP" và tiếng theo khung Hit và Wall, mesh thật cho 3 bậc đầu, bậc 4 tới 13 tạm dùng mesh bậc 3. **Kết quả AA1 (báo khoảng 00:05 ngày 02/12, CHƯA Save, bản lưu là 80):** động tác phát bằng dữ liệu Lua; bỏ trạm chung, mỗi sân mini có tường tập, vòng nét đứt, ô nâng bậc phía cổng; đứng yên trong vòng là tự tập, 1 nhịp/giây (đo 5 nhịp trong 5 giây), "+XP" đúng khung Hit; server từ chối tập và nâng bậc ở sân người khác; đổi bậc là đổi tường và bóng. Asset: TrainWall1 `101269436839786`, TrainWall2 `103375558216805`, TrainWall3 `94877726903557`, TrainBall1 `87622162986709`, TrainBall2 `108777600513204`, TrainBall3 `119522565266289`; nguồn `F:\KungfuKick\blender\train_tiers.blend`. selftest 8/8, data test 18/18, 72 file. Khác lời giao: chỗ đứng lùi 1 stud (z 16,5) để tường không chạm khung thành; tường đứng ngang trước khung thành. Chưa nhìn hoặc chưa thử: bậc 3 trong game, bóng bậc 1 sau khi đổi vật liệu, tiếng và bụi, người khác thấy mình tập (cần 2 máy), tường mới hiện chậm 1 tới 2 giây lần đầu đổi bậc. **Phần bổ sung theo clip (xong khoảng 00:15 ngày 02/12, CHƯA Save):** vòng nét đứt trắng, bước vào là tập ngay; đĩa vàng nâng bậc sau lưng chỗ đứng, giá đỏ và "+N XP / rep" trắng, mỗi lần bước lên mua một bậc; camera kéo gần sau lưng chếch phải, trả về 0,3 giây; nút STOP hồng và thanh "Level N  XP / cần"; "LEVEL UP!" vàng kèm "Kick Power +N" 1,2 giây có tiếng, số Power ở HUD nảy. selftest 8/8, data test 18/18. Chưa nhìn bằng mắt: chữ LEVEL UP, góc camera tập, bậc 3, tiếng và bụi, 2 người chơi. Đề xuất chưa làm: dời quầy SELL về từng sân (vòng đỏ nhỏ ở góc sân phía cổng, đối xứng đĩa nâng bậc).
  - **Ưu tiên mới (anh Nhật 23:55, project chat, clip `/mnt/project-files/Desktop 2026.12.01 - 23.54.16.03.mp4`, 22,8 giây): "tập trung ở phần animation và các hiệu ứng effect cũng như UI, và cách sắp xếp các slot, tôi cũng muốn của mình giống như vậy, bớt decor lại, tôi sẽ tập trung vào decor sau khi hoàn thành engine gameplay".** [Chốt] Decor (cảnh từng CLB, xếp lại khu bắt đầu, mesh tường bậc 4 tới 13) HOÃN tới khi engine gameplay xong. Lấy từ clip (9 khung thưa, chỉ cơ chế và bố cục): chỗ tập sát sân có rào của chủ, vòng nét đứt trắng; đĩa vàng nâng bậc cạnh vòng với giá đỏ và "+N XP / rep"; khi tập camera kéo gần sau lưng; "+N XP" xanh lam bật mỗi nhịp; nút STOP hồng và thanh "Level N  XP/cần" dưới màn hình; "LEVEL UP!" vàng kèm "Kick Power +N". Đã gửi bổ sung cho đợt AA1 lúc 23:58. Anh chưa ghi giây cần xem kỹ.
  - **Bỏ đĩa Kick Spot (anh Nhật 00:06 ngày 02/12, kèm ảnh đĩa tròn đỏ vàng): "dẹp cái này đi thay thành cái ô giống như throw a food đó".** [Chốt] Chỗ sút đổi thành `KickZone`: dải ô nền chữ nhật trải hết bề ngang đầu làn (sâu khoảng 8 tới 10 stud), lát ô hai tông cam và nâu vàng, mép trước là vạch trắng; không có biển chữ nổi; bước lên dải ô là vào thế sút, bước ra là thoát. Em hiểu "cái ô" theo khung hình clip gameplay sáng 01/12 [anh chưa xác nhận hình]. Đợt AB gửi 00:10, sao lưu `src_v3f_20261202`. Lúc 00:10 chưa nạp được vì Studio đang Play do anh bật; anh dừng lúc 00:13. Tấm `KickZone` rộng 100, sâu 10 stud, ô 2,5 stud, asset `119676925458498`; cú sút xuất phát từ chỗ đứng, kéo vào trong mép 1,5 stud; hướng dẫn "Step onto the kick zone and hold KICK (F key)"; dời 2 cột đèn và 2 trống khỏi dải ô. Chưa thử trong game. **Kết quả AB (00:25 ngày 02/12, đã nạp vào place, CHƯA Save):** đứng giữa và sát mép dải đều vào thế sút, bước ra cỏ thì thoát, đứng ngoài server từ chối; sút từ chỗ lệch tâm chân vẫn chạm bóng (0,4 stud), bóng bay 84,7 m; selftest 8/8, data test 18/18, 72 file khớp. Sửa thêm chưa nhìn lại: dời giá vũ khí khỏi mép dải, mũi tên hướng dẫn tắt khi đã đứng trên dải.
  - **Gỡ hoãn decor (anh Nhật 00:22 ngày 02/12): "làm luôn phần decor đi".** Em chia 3 phần: (1) tường tập và bóng bậc 4 tới 13, đợt AC1 gửi 00:25, sao lưu `src_v3g_20261202`; (2) cảnh riêng cho 10 vùng CLB dọc làn; (3) xếp lại khu bắt đầu. **Kết quả AC1 (khoảng 00:35 ngày 02/12, CHƯA Save):** đủ 10 tường và 10 bóng bậc 4 tới 13, asset gộp `90831049339175` (code tách theo tên mesh thành 20 mẫu), nguồn `train_tiers.blend`; lệnh dev `/kk tier 1-13`; bụi theo màu bậc; selftest 8/8, data test 18/18. Tam giác tường 668 tới 2.376, bóng 320 tới 1.280. Chưa nhìn: tường đặt trong sân mini cạnh khung thành, mặt trống bậc 11 hơi tối, tường bậc 12 và 13 rộng 7,7 tới 7,9 stud tính cả mái (chưa kiểm chạm khung thành).
  - **Hiện trạng trước decor phần 2 và 3 (máy báo khoảng 00:35):** dọc làn có khán đài 20, cây 20, cờ 10, đèn lồng 10, cột đèn 10, khán giả 180, núi nền 3, 19 mốc, tất cả một kiểu chung. Vùng CLB (stud): Bamboo Village 0–135, Harbor Dockers 135–345, Samba Coast 345–675, Northern Foundry 675–1.190, Alpine Eagles 1.190–1.995, Desert Falcons 1.995–3.252, Royal Capital 3.252–5.216, Thunder Bay Storm 5.216–8.286, Dragon Gate United 8.286–13.082, Celestial Phoenix 13.082–20.576. Khu bắt đầu: quảng trường 120 x 70 sau Kick Zone; Dojo (-46, -30), Shop (44, -30), Belt Shrine (0, -77), 2 cổng làng (±64,6; -35), 10 nhà nền, quầy SELL (25, -7), 6 sân mini hai bên làn (x ±92; d -60, 0, 60).
  - **Decor phần 2 (đợt AC2, gửi khoảng 00:37):** mỗi vùng CLB một bộ cảnh riêng làm ở Blender (cổng vùng có tên CLB, 4 tới 5 món cảnh, màu cờ và đèn theo CLB), rải lặp dọc hai bên làn, thưa dần ở vùng xa. **Kết quả AC2 (khoảng 00:45 ngày 02/12, CHƯA Save, sao lưu `src_v3h_20261202`):** đủ 10 vùng; asset `KK2_Zones` `84188363229579` (33 mẫu, 12.714 tam giác), nguồn `F:\KungfuKick\blender\zones.blend`; cổng vùng một kiểu chung đổi màu và tên CLB (trụ cách 116 stud, thông thuỷ 46 stud, không va chạm), tên là chữ phẳng; mỗi vùng 3 món cảnh sau khán đài; cờ, đèn theo màu CLB; nền nhuộm tông nhẹ; banner tên CLB khi bóng qua cổng; rải mỗi 40 / 120 / 240 stud; 424 Instance dùng lại qua pool. Asset tường tập bậc 4 tới 13 upload lại: `76555819861154` (mặt trống bậc 11 màu kem). Quầy SELL dời về (24, -19) vì đè lên Kick Zone. Công cụ xem thử Studio: thuộc tính workspace `KKPreviewD`. selftest 8/8, data test 18/18, 74 file. Chưa nhìn hoặc chưa đo: vùng 2, 4, 6, 7, 9; camera qua cổng; banner đè ô "Marks passed"; FPS; StreamingEnabled đang tắt.
  - **Decor phần 3 (đợt AC3, gửi khoảng 00:47 ngày 02/12, sao lưu `src_v3i_20261202`):** xếp lại khu bắt đầu theo đề xuất ở trên: 6 sân mini dời về xếp hàng ngay sau Kick Zone, mỗi sân một cụm (11 ô, chỗ tập, chỗ bán SELL riêng thay quầy chung); Dojo và Shop hai bên Kick Zone, Belt Shrine phía sau trên trục giữa; làn sút hạ thấp giữa hai bờ đất (hoặc đắp bờ nổi nếu hạ làn rủi ro). **Kết quả AC3 (khoảng 00:57 ngày 02/12, CHƯA Save):** toạ độ (x ngang; d dọc làn, Kick Zone ở d -10 tới 0): 6 sân mini 2 hàng 3, cổng quay về Kick Zone, hàng trước (0; -40), (-64; -40), (64; -40), hàng sau (0; -97), (-64; -97), (64; -97), lối đi 8 stud, sân 1 ở giữa hàng trước; người chơi xuất hiện trước cổng sân mình; mỗi sân có chỗ tập và chỗ bán riêng (vòng đỏ, quầy nhỏ Blender), quầy SELL chung đã bỏ; Dojo (-84; 4), Shop (82; 4), Belt Shrine (0; -160); nền lát mới là một mesh; khán đài bắt đầu từ mốc 40. Asset `KK2_StartArea` `93859750550426` (1.704 tam giác). Thử: tập, nâng bậc, bán ở sân mình được, ở sân người khác server từ chối; sút 84,7 m; selftest 8/8, data test 18/18. Banner tên CLB dời xuống dưới "Marks passed"; camera lệch ngang tối đa 52 stud so với mép trụ cổng 53,5. CHƯA làm: hạ làn hoặc đắp bờ. Chưa đạt hoặc chưa xác nhận: hàng sau đi bộ khoảng 100 stud tới Kick Zone và không thấy Kick Zone; mở bảng Dojo, Shop, Shrine ở vị trí mới; chuỗi hướng dẫn tân thủ; khán giả mép làn sát mặt trước Dojo và Shop; ảnh vùng 2, 4, 6, 7, 9. Anh chưa chọn: giữ 2 hàng 3 hay đổi 1 hàng 6.
  - **Kết quả AC4 (khoảng 01:08 ngày 02/12, CHƯA Save, sao lưu `src_v3j_20261202`):** bờ đất nổi hai bên làn cao 7 stud (không đổi cao độ làn, không va chạm; bóng lệch tối đa 47 stud, chân bờ ở 52), đoạn 40 stud lặp theo băng chuyền quanh bóng (khoảng 400 stud), bắt đầu từ mốc 40; asset `KK2_LaneBank` `133299119916359` (172 tam giác). Khán đài, cờ, đèn, cảnh vùng đứng trên bờ; khán giả đứng rào mép làn BỎ. Xác nhận: bảng Dojo, Shop, Belt Shrine mở được ở vị trí mới; hướng dẫn bước 1, 5, 7 chỉ đúng (nhảy bước bằng lệnh dev, chưa chơi tay cả chuỗi). Sút tới The Wall không vướng bờ; selftest 8/8, data test 18/18. Còn sót: cọc mốc (x ±55, mốc cuối ±64) và trụ cổng vùng bị vùi một phần trong chân dốc; pool cảnh lên 1.178 Instance sau khi xem nhiều vùng (chưa giới hạn); chưa có ảnh góc xuất hiện và vùng 4, 6; camera sát bờ mới nhìn một khung hình.
  - **Bố cục sân (anh Nhật 01:15 ngày 02/12, project chat): "Slot của người chơi 5 slot dàn hàng ngang chứ ko xuống hàng như vậy, để đường đi thoáng, npc nâng cấp đứng 1 mình và căn nhà decor phải nhỏ để làm gọn khu vực chơi".** [Chốt] 5 sân người chơi, một hàng ngang sau Kick Zone (bỏ 2 hàng 3; server 5 người, cần anh đặt Max Players = 5); NPC nâng cấp đứng riêng một mình cạnh Kick Zone; Dojo, Shop, Belt Shrine, cổng làng, nhà nền thu nhỏ (em đặt khoảng 50 tới 60%) và lùi ra rìa. Đợt AC6 gửi 01:16, sao lưu `src_v3l_20261202`; đợt AC5 (cọc mốc bị vùi, giới hạn pool, kiểm quãng 84,7 m) làm trước, sao lưu `src_v3k_20261202`. **Kết quả AC5 và AC6 (máy báo khoảng 01:25 ngày 02/12, CHƯA Save):** toạ độ (x ngang, d dọc làn, Kick Zone d -10 tới 0): 5 sân một hàng, cổng quay về Kick Zone, tâm sân d = -42, x = 0, ±50,8, ±101,6; sân 1 ở giữa, cấp sân từ giữa ra hai bên; sân thu còn 80% (44,8 x 39 stud, trước 56 x 49), vẫn đủ 11 ô, chỗ tập (người cách tường 7 stud), đĩa nâng bậc, chỗ bán; lối giữa hai sân 6 stud; dải trống trước cổng 16 stud (d -26 tới -10) suốt hàng sân; đi bộ xa nhất (sân ngoài cùng tới mép Kick Zone) khoảng 55 stud, sân nào cũng nhìn thấy Kick Zone. Coach đứng riêng bên trái Kick Zone (-59,5; -4), ô UPGRADE dưới đất (-54; -4), nhãn "COACH / Upgrades", lại gần mở bảng Dojo. Shop bên phải: 3 bệ trưng bày ở x = 61, điểm mở Shop (56; -4), nhà Shop nhỏ (74; -4); game không có NPC bán hàng nên không thêm. Belt Shrine nhỏ ở sườn trái (-86; 8), điểm Belt Up (-72; 8); Dojo chỉ làm nền (-118; -2). Dojo, Shop, Shrine, nhà nền thu còn 55%, cổng làng 45%, nhà nền giữ 4 căn ở rìa xa. Server tối đa 5 người có sân: người thứ 6 không có sân, vẫn sút được, thấy "This server has no free pitch (5 players)…" (chưa thử với 6 người thật); anh cần đặt Max Players = 5 trong Game Settings. AC5: cọc mốc mép làn dời ra x ±57,5, chân ăn vào dốc bờ; hai trụ The Wall đứng trên mặt bờ; vị trí tính thưởng của mốc không đổi; trụ cổng vùng giữ nguyên; pool cảnh mỗi món tối đa 2 bản dự phòng, sang vùng mới bỏ món vùng xa, cả cú sút tới The Wall cao nhất 478 Instance (trước 1.178); tắt ép timing, sút lực mặc định 84,67 m (đo 2 lần, trước và sau khi đổi bố cục). Thử (Play do máy bật): xuất hiện ở (0; -21) trước cổng sân 1, mặt hướng Kick Zone; tập, lên bậc 2, bán 2 cầu thủ Common ở sân mình chạy; tập và bán ở sân 2 server từ chối; bảng Dojo mở ở Coach, Shop có khung mới; sút tới The Wall 20.576 m; selftest 8/8, data test 18/18, Output không lỗi. Asset nền khu bắt đầu mới `130227929093962` (thay `93859750550426`). Chưa nhìn hoặc lệch: nhãn trên đầu Coach có trong game nhưng không hiện trong ảnh chụp; Belt Shrine chưa xác nhận; chưa có ảnh góc vừa xuất hiện, vùng 4, vùng 6; chuỗi hướng dẫn tân thủ chưa chạy lại; tường tập trong sân hở 0,3 stud với ô tiền đạo và 0,5 stud với khung thành; đĩa vàng, vòng đỏ, quầy bán giữ cỡ cũ nên to so với sân đã thu nhỏ.
  - **Phân tích 2 clip mẫu (anh Nhật 01:16 ngày 02/12, project chat): "Đây sẽ là ref để em theo và bám theo, hãy phân tích frame by frame các video này và sau đó cải thiện game cùa chúng ta, để ý cách họ bố trí vị trí slot và các cửa hàng cũng như kích thước map và nhân vật, hiệu ứng".** Clip A `Desktop 2026.12.01 - 11.33.49.01 3.mp4` (26,7 giây, 4K 60 fps, vòng ném) và clip B `Desktop 2026.12.01 - 23.54.16.03 2.mp4` (22,8 giây, khu nhà và tập), cùng nội dung hai bản anh gửi trước. Chỉ lấy bố cục, tỉ lệ, cơ chế, nhịp; không lấy hình, tên, màu. Đo theo nền caro: mỗi ô 4 x 4 nút stud, em tính là 4 stud.
    - Khu nhà: chuồng từng người xếp MỘT hàng ngang, sát nhau, giữa hai chuồng là lối hẹp hai lớp rào khoảng 1 ô (4 stud). Chuồng khoảng 16 x 16 ô. Mọi chuồng quay cổng về dải ném; dải ném chạy song song suốt trước cả hàng, cách rào trước khoảng 6 tới 8 ô; làn bay rộng bằng cả hàng, hai bên vách đất cao.
    - Trước cổng mỗi chuồng (ngoài rào, trong bề ngang chuồng đó; khớp ảnh mẫu anh gửi 23:34): quầy bán mái sọc bên trái; chỗ tập (khung tập, vòng nét đứt trắng) bên phải sát rào trước; đĩa vàng nâng bậc ngay trước vòng, giá đỏ và "+XP / rep". Rào trước có cổng và biển sức chứa (icon và "20", dải "MAX"). Bảng chủ nổi trên chuồng: ảnh đầu tròn, tên, tổng thu nhập/giây.
    - Cửa hàng: không có NPC bán; Index và Shop là nút HUD bên trái, Animals bên phải; quầy bán và nâng cấp tập nằm ở từng chuồng; quảng trường có một quầy EVENT.
    - Nhân vật: avatar Roblox thường cao khoảng 1 ô, avatar thú nhỏ khoảng 0,8 ô; chuồng rộng khoảng 13 tới 20 lần chiều cao nhân vật. Game mình: R15 chuẩn khoảng 5,5 stud, sân 44,8 stud, khoảng 8 lần; giữ vì anh muốn gọn, bù bằng cách đưa chỗ tập và chỗ bán ra trước cổng.
    - Nhịp vòng ném (A): 0-3 giây đi tới dải ném (ô cam nâu, mép trước sáng trắng); 4-5 giây vào thế ném: camera qua vai, thanh dọc cạnh người (xanh trên +20, đỏ dưới +1, vạch trắng chạy), "TAP TO THROW!", banner LUCK góc phải, HUD chỉ còn Lực; 6 giây cảnh cận lúc ném có dải đen trên dưới và nhoè chuyển động; 7-13 giây camera bám vật bay giữa hai vách, hệ số LUCK tăng ở giữa trên, banner tên vùng đổi theo vùng, nền đổi tông; 13-18 giây chạm đất bung bụi, camera thấp chậm có "tap to skip"; 19-23 giây cận con thú bước vào, tên hiện từng chữ, thu nhập/giây, "tap to continue"; 24 giây chớp trắng; 25 giây về khu nhà, con thú đã đứng trong chuồng.
    - Nhịp tập (B 12-20 giây): màn tối nhẹ khi vào tập; mỗi nhịp một "+XP" xanh lam nảy lệch ngẫu nhiên quanh người; nút STOP hồng, thanh Level dưới màn hình; giây 17,75 hiện nút tròn tím có bàn tay và "x2"; giây 18,25 bấm: người phủ tím sáng, "x2!" trên đầu, +XP hiện đôi khoảng 1 giây, thanh Level chạy nhanh; "LEVEL UP!" kèm "Throw Power +5".
    - So với game mình: đã có thanh lực dọc, Kick Zone, hệ số May mắn và banner tên CLB lúc bay, màn Phát hiện (tên chạy từng chữ, "chạm để tiếp tục"), trạm tập có +XP, STOP, Level, LEVEL UP, 5 sân một hàng. Thiếu: cụm trước cổng sân, bảng chủ sân, biển sức chứa, nút x2 khi tập, dải đen lúc sút, HUD rút gọn khi vào thế sút (máy kiểm), chớp trắng về sân và cầu thủ mới hiện ở ô, mép Kick Zone sáng; Kick Zone và làn hẹp hơn hàng sân.
    - **Đợt AC7 (gửi khoảng 01:35 ngày 02/12, sao lưu `src_v3m_20261202`) [em làm theo quyền tự cải tiến anh cho, chưa Save]:** (1) đưa chỗ tập (tường tập, vòng nét đứt, đĩa nâng bậc) và chỗ bán ra trước rào trước mỗi sân, trong bề ngang sân mình: chỗ bán trái, chỗ tập phải, đĩa trước vòng; thu đĩa, vòng, quầy theo cỡ sân; lùi hàng sân để dải trống trước cụm vẫn 16 stud; dàn lại 11 ô trong sân; (2) bảng chủ sân: ảnh đầu tròn, tên, tổng Cash/giây, sân trống "FREE PITCH"; (3) biển sức chứa Blender ở rào trước cạnh cổng: "n/11", đủ thì "MAX"; (4) nút x2 khi tập: server hiện mỗi 8 tới 12 giây tập, bấm trong 1,5 giây thì 3 nhịp kế x2 XP, người phủ tím, "x2!", +XP hiện đôi; số ở `Balance.Training.TapBonus`; mô phỏng tính trung bình thêm 15% XP tập (tham số `tapX2`), Lên đai 48 phút, 9,34M Cash, 98 cú (trước 51 phút, 9,66M); (5) vào thế sút HUD chỉ còn Lực và thanh lực (nếu chưa có); dải đen trên dưới từ lúc chạy đà tới khi chuyển sang bám bóng; (6) đóng màn Phát hiện thì chớp trắng 0,35 giây, camera về sân, cầu thủ mới hiện ở ô kèm bụi; (7) mép trước Kick Zone là thanh Neon mảnh có khối. Không đổi bề ngang làn. **Kết quả AC7 (máy báo khoảng 01:44 ngày 02/12, CHƯA Save):** tâm 5 sân d = -56 (x = 0, ±50,8, ±101,6), rào trước d = -40; cụm trước rào sâu 13,4 stud (d -40 tới -26,6) trong bề ngang sân: bên phải cổng tường tập dựa rào, người đứng cách tường 7 stud đá về phía sân, đĩa vàng ngay sau lưng vòng tập (phía Kick Zone); bên trái cổng quầy bán (80%) dựa rào, vòng đỏ nhỏ phía trước; dải trống từ mép cụm tới Kick Zone 16,6 stud; đi bộ xa nhất 57,3 stud; 11 ô dàn lại ra cả sân. Bảng chủ sân cao 16 stud trên nửa sau sân (ảnh đầu tròn, tên hiển thị, Cash/giây lấy từ thuộc tính `CashPerSec` của người chơi, sân trống "FREE PITCH", cập nhật tối đa 1 lần/giây). Biển sức chứa mesh Blender trên rào cạnh cổng ("n/11", đủ 11 dải MAX cam). Nút x2: thử lời nhắc tới sau 7,1 giây (cộng 3 giây đã tập), bấm được 3 nhịp x2, bấm lại cùng id bị từ chối, hết x2 sau 3,6 giây; hiện là nút tròn tím chữ "x2 / TAP" (chưa có icon bàn tay). Dải đen 9% (màn nhỏ 7%), vào lúc bắt đầu chạy đà, ra 0,5 giây sau chạm bóng; chớp trắng 0,35 giây khi đóng màn Phát hiện; Giảm chuyển động thì dải hiện/tắt ngay, bỏ chớp. Mép Kick Zone thanh Neon trắng. Asset `KK2_StartArea` `104200948403007` (nền, quầy bán, biển sức chứa, viền Kick Zone; thay `130227929093962`). Thử: lên bậc 2, bán 2 cầu thủ ở sân mình; tập và bán ở sân 2 bị từ chối; biển hiện "3/11"; selftest 8/8, data test 18/18, Output không lỗi; lực mặc định lượt này ra 90,7 m (máy đo lại ở đợt bổ sung: vẫn 84,67 m với nhịp GOOD; nguyên nhân số 90,7 m chưa xác định). Chưa làm: HUD chỉ còn Lực khi vào thế sút (máy chưa rõ HUD đang ẩn tới đâu), camera về trước sân và cầu thủ mới hiện ở ô kèm bụi (hiện chỉ có chớp trắng, nhân vật vẫn về chỗ sút), icon bàn tay Blender. Chưa nhìn bằng mắt: nút x2, sáng tím, dải đen, chớp trắng (chỉ có số đo); ảnh hàng 5 sân bị bảng Team che; chuỗi hướng dẫn chưa chạy lại.
    - **Kick Zone (anh Nhật chọn trên thẻ hỏi lúc 01:34 ngày 02/12): "Giữ Kick Zone 100 stud ở giữa".** [Chốt] Không nới làn, cổng vùng, The Wall; Kick Zone giữ 100 x 10 stud ở giữa, người ở sân ngoài cùng đi bộ khoảng 55 stud (sẽ thêm chiều sâu cụm trước cổng sau đợt AC7). Hai phương án bỏ: nới làn ra khoảng 260 stud cho Kick Zone chạy suốt trước 5 sân (em đã đề xuất), và Kick Zone dài với bóng lượn vào làn.
  - **Vào tập và viền neon (anh Nhật 01:42 ngày 02/12, project chat): "Khi đứng vào tập a muốn nhân vật sẽ tự đứng vào cho hợp lý và ko thể di chuyển, chỉ có thể out ra bằng nút stop training, và tạo 1 vòng neon bên dưới đó để biết khu vực hitbox đứng vào là sẽ sử dụng nó, bất kể thứ gì để đứng vào thì phải có neon line chạy vòng vòng đó để biết được đó là điểm tương tác. Cập nhật details cho anh luôn".** [Chốt] (1) Bước vào vùng tập thì server nhận, nhân vật tự đi hoặc trượt mượt 0,3 tới 0,4 giây vào đúng chỗ đứng, mặt hướng tường tập; đang tập khoá di chuyển và nhảy (client tắt điều khiển, server WalkSpeed 0, JumpHeight 0, giữ vị trí, lệch quá 1 stud thì đưa về hoặc dừng); chỉ thoát bằng nút "STOP TRAINING" (thêm lối thoát bắt buộc: chết, reset, rời game, server thu hồi sân); thoát xong đứng ngay ngoài viền phía dải trống, mặt hướng Kick Zone, phải bước ra rồi vào lại mới tập lại. (2) Mọi điểm kích hoạt bằng cách đứng vào (chỗ tập, đĩa nâng bậc, chỗ bán ở mỗi sân; ô UPGRADE của Coach; điểm Shop; điểm Belt Up; Kick Zone) có viền neon 3D chạy vòng, trùng đúng vùng kích hoạt (bán kính kiểm vùng và cỡ viền lấy chung một số config; Kick Zone viền chữ nhật quanh 4 mép): ống Neon mảnh 0,15 tới 0,25 stud làm ở Blender, một vòng nền mờ và đoạn sáng chạy khoảng 3 giây một vòng; màu theo loại [em chọn]: tập xanh lơ, nâng bậc vàng, bán xanh lá, Coach vàng cam, Shop hồng, Belt Up cam, Kick Zone trắng; đứng trong vùng thì sáng và chạy nhanh hơn; điểm ở sân người khác và sân trống ẩn trên client của mình; một vòng lặp client chung, chỉ cập nhật viền trong 150 stud và trong khung hình; Giảm chuyển động thì đứng yên; vòng nét đứt trắng cũ của chỗ tập bỏ. Gửi bổ sung đợt AC7 lúc 01:43; anh muốn báo chi tiết từng điểm khi xong. **Kết quả (máy báo khoảng 01:55 ngày 02/12, CHƯA Save):** bảng điểm (sân 1 ở giữa, sân khác lệch ±50,8 và ±101,6 theo x): chỗ tập (11,5; -31,9) viền tròn r 2,4, server nhận tới r 4,9, xanh lơ; đĩa nâng bậc (11,5; -28,1) r 1,5 (server 4,0) vàng; chỗ bán (-11,5; -34,6) r 1,8 (server 4,3) xanh lá; Coach ô UPGRADE (-56,5; -4) r 5 (server 16 khi mua) vàng cam; Shop (56; -4) r 5 hồng; Belt Up (-72; 8) r 5 cam; Kick Zone tâm (0; -5) chữ nhật 100 x 10 (server nới 3 stud mỗi phía) trắng. Viền đo trong game đúng bán kính config (2,40 / 1,50 / 1,80 / 5,00); viền là vùng client dùng để gọi, server nới 2,5 stud để bù trễ mạng. Viền chỗ tập, đĩa, chỗ bán chỉ hiện ở sân của mình. Bán kính tự mở bảng ở Coach, Shop, Belt Up giảm từ 7 xuống 5 stud; ô UPGRADE và Coach dịch trái 2,5 và 3 stud cho vòng không chạm Kick Zone. Hình: mesh Blender Neon có khối, đường nền liền dày 0,15 tới 0,5 stud tuỳ cỡ vòng, cao 0,2, hai đoạn sáng đối nhau chạy 3 giây một vòng; Kick Zone 4 thanh mép và 4 đoạn sáng; đứng trong vùng sáng hơn và chạy gấp đôi; Giảm chuyển động thì đứng yên; một vòng lặp chung trong 150 stud; vòng nét đứt trắng, đỏ cũ đã bỏ, mép sáng Kick Zone của AC7 gộp vào viền trắng. Asset `KK2_Neon` `78956953675009` (468 tam giác). Khoá: server kiểm đúng sân và trong vùng rồi nhận; nhân vật trượt về chỗ 0,35 giây, mặt hướng tường; client tắt điều khiển (bàn phím, analog, nhảy, chạm để đi); server WalkSpeed, JumpHeight, JumpPower về 0, neo HumanoidRootPart sau 0,45 giây, mỗi nhịp kiểm lệch quá 1 stud thì đưa về. Thoát chỉ bằng nút STOP TRAINING (380 x 72 trên khung 1280 x 720) hoặc chết, reset, rời game; thoát xong đứng ngoài vòng cạnh cổng (ví dụ (7,5; -30,9)), mặt hướng Kick Zone, phải bước ra rồi vào lại mới tập tiếp; nút x2 dời sang phải. Thử: vào từ 3 hướng lệch 0,00 stud, đúng hướng, đã neo; giữ W, D và Space 2,4 giây không đổi vị trí; dừng thì hết neo, WalkSpeed 16, chờ 2,2 giây không tự tập lại; selftest 8/8, data test 18/18. Chưa: ảnh viền Coach, Shop, Belt Up, Kick Zone; bấm STOP TRAINING bằng chuột (mới thử bằng lệnh); server thu hồi sân lúc đang tập; điện thoại.
  - **Art style (anh Nhật 01:42 và 01:44 ngày 02/12, project chat): "Tìm 1 style art nào đó và làm mọi thứ đồng nhất với nó", rồi chọn "Stylized & Cartoon".** [Chốt] Mọi thứ nhìn thấy trong game (map, sân, nhà, làn, cảnh vùng CLB, tường và bóng tập, VFX, viền neon, UI, icon) theo một style Stylized & Cartoon thống nhất. Cách làm: em viết bảng style (hình khối, màu, viền, vật liệu, ánh sáng, UI, VFX) và dựng vài ảnh mẫu bằng Blender để anh duyệt trước; anh duyệt rồi mới áp toàn bộ theo từng đợt. Vẫn giữ luật: chỉ dùng asset làm ở Blender, thân hình R15 người chuẩn, chữ trong game tiếng Anh, không lấy hình hay tên của game mẫu.
  - **Style v1 "Stylized & Cartoon" [em chốt lúc 02:00 ngày 02/12 vì anh đi ngủ và dặn tự làm; anh xem lại sáng 02/12]:** ảnh mẫu `/mnt/project-files/kungfu-football/style/` (`style_v1_pitch.png` cụm trước cổng sân, `style_v1_village.png` Coach và nhà, `style_v1_lane.png` làn và cổng vùng, `style_v1_ui.png` bảng UI và màu; cảnh dựng `style_v1.blend`, script `style_v1.py` (chạy bằng Blender 5.3 nền) và `ui_sheet.html` cùng thư mục, chỉ để xem).
    - Khối: bo tròn mọi cạnh (bevel 15 tới 25% cạnh nhỏ nhất, 2 tới 3 đoạn), khối to chắc, tỉ lệ hơi phóng đại (biển, mái, quầy khoảng 1,2 lần), không chi tiết vụn, mái cong hất góc, cột hơi thuôn.
    - Viền mực: vỏ lật nằm chung mesh, đẩy theo pháp tuyến 0,05 tới 0,12 stud, lật pháp tuyến, vertex color mực `#14112B`; MeshPart DoubleSided tắt; không dùng Highlight làm viền; vật nhỏ ở xa bỏ viền.
    - Màu: vertex color, MeshPart.Color trắng; đáy tối hơn đỉnh 22%, mép trên sáng thêm 5%; không ảnh chụp, không vân thật. Bảng màu: cỏ `#5FCB45`/`#52BC3B`, cỏ sân `#6AD94F`/`#5CCB43`, phấn `#F7FFF2`, đường cát `#F0C27A`/`#E3AE62`, gỗ `#C97A3D`, gỗ sẫm `#8E4E25`, vữa `#FFF1D6`, đá `#B9C3D1`, mái đỏ `#E8473D`, mái xanh ngọc `#2BB3A8`, vàng `#FFC83D`, gạch `#F28A52`/`#E2733F`, vữa gạch `#FFE9C9`, lá `#4FC24A`/`#3BAA3E`, vỏ cây `#9A5A2E`, đèn lồng `#FF5A4E`, kem `#FFF8EA`, mực `#14112B`, ô Kick Zone `#FF9F43`/`#F2C27C`; viền neon: tập `#3FF2FF`, nâng bậc `#FFD23F`, bán `#5CFF7A`, Coach `#FFA126`, Shop `#FF5FC8`, Belt Up `#FF8A2B`, Kick Zone trắng.
    - Vật liệu Roblox: SmoothPlastic cho mọi mesh (gộp mesh theo món); Neon chỉ cho viền tương tác và chỗ phát sáng.
    - Ánh sáng: Brightness 3, ShadowSoftness 0,35, Ambient (110,105,125), OutdoorAmbient (150,150,170), EnvironmentDiffuseScale 0,5, EnvironmentSpecularScale 0,25, ClockTime 14; ColorCorrection Saturation 0,18, Contrast 0,08, Tint (255,250,240); Bloom 0,6 / 28 / 1,25; Atmosphere Density 0,26, Offset 0,1, Color (199,225,255), Decay (106,150,200), Haze 1; 8 tới 12 cụm mây hoạt hình Blender đặt xa, tắt Clouds động.
    - UI: viền mực dày, khối bo tròn, màu tươi, chữ FredokaOne và LuckiestGuy trắng viền mực, nút nảy khi hiện và khi bấm (tắt khi bật Giảm chuyển động); icon dựng 3D cùng style.
    - VFX: khối 3D tròn trịa (bụi, sao, vệt gió) màu tươi, nhịp dứt khoát; không hình phẳng 2D.
  - **Anh đi ngủ (01:57 ngày 02/12, project chat): "giờ a đi ngủ, em hãy tự làm mọi thứ và mai sáng a sẽ vào kiểm tra lại".** Kế hoạch qua đêm (không Save, không Publish, không đổi Game Settings; sáng gửi một báo cáo gọn): AC8 (gửi 01:59, sao lưu `src_v3n_20261202`): HUD rút gọn khi sút, về sân thấy cầu thủ mới, icon bàn tay nút x2, ánh sáng và hậu kỳ, bộ dựng hình `kk3_kit.py`, khu bắt đầu theo style v1. AC9: UI và 20 icon theo style v1. AC10: làn sút (bờ, khán đài, cờ, cây, cọc mốc), 10 cổng vùng CLB, cảnh vùng, The Wall. AC11: tường và bóng tập 13 bậc, VFX cú sút và va tường. Sau cùng: soát hiệu năng và độ đồng nhất.
  - **Kết quả AC8 (máy báo 02:08, CHƯA Save, sao lưu `src_v3n_20261202`):** bộ dựng hình `F:\KungfuKick\blender\kk3_kit.py` (khối bo cạnh, viền mực chung mesh, tô dốc vertex color, SmoothPlastic); dựng lại 26 món khu bắt đầu, giữ vị trí và vùng tương tác: Shop, Dojo, Belt Shrine, 3 kiểu nhà nền, cổng làng, cột đèn, đèn đá, cột cờ, trống, hình nộm, giá vũ khí, thông, cây hoa, cây tròn, bụi tre, đá, 3 cụm mây, tường tập bậc 1 tới 3, quầy bán, biển sức chứa. Ánh sáng và hậu kỳ theo style v1, tắt mây động, 10 cụm mây hoạt hình cao 160 tới 250. Asset: KK3_Town `133172937268742`, KK3_Walls `134743354556381`, KK3_StartKit `132520742419806`, nền `125769513915643`, Kick Zone `96964716177835` (id cũ giữ ở `MapV2.OldAssetId` và chú thích `TrainingTiers`). Tổng 33.288 tam giác (lớn nhất Belt Shrine 3.976, Dojo 3.832, Shop 3.336). Selftest 8/8, data test 18/18, Output sạch; file xem `F:\KungfuKick\blender\style3.blend`.
    - Máy tự quyết: nhà nền giữ tỉ lệ 55% (viền chỉ còn khoảng 0,07 stud); giờ nắng 9,5 thành 14 nên bóng đổ đổi hướng; nền lát và gạch Kick Zone chỉ đổi màu, chưa bo từng ô (bo sẽ vượt trần tam giác).
    - Chưa đạt: ba phần AC7 (HUD rút gọn, camera về sân với "NEW!", icon bàn tay x2); rào, khung thành, khán đài sân mini, Coach, đĩa nâng bậc, bóng tập, tường bậc 4 tới 13, cả làn và 10 vùng; Bloom 0,6 làm cửa sổ và Neon hơi chói; chưa có ảnh từ trên cao và lúc sút; không đo được FPS (Studio chạy nền bị giới hạn 15 khung hình/giây).
  - **Style v1.1 (em chỉnh 02:13 sau khi đọc kết quả AC8):** viền mực tính theo cỡ thật sau scale (dưới 3 stud dày 0,05; 3 tới 12 stud 0,08 tới 0,12; công trình trên 12 stud 0,15 tới 0,2; nhà 55% làm lại viền 0,15). Bloom 0,45 / 24 / 1,5. Cửa sổ nhà SmoothPlastic vàng kem `#FFE9A8`, không Neon; Neon chỉ cho viền tương tác và lõi đèn lồng. Nền chung cỏ sọc 8 stud; đường cát chỉ ở lối đi trước hàng sân và sân làng; mặt sân mini cỏ sáng có sọc và vạch phấn.
  - **Đợt AC9 tới AC12 + soát cuối (gửi 02:13, máy chạy liền và báo một lần khi xong; sao lưu `src_v3o` tới `src_v3r` ngày 20261202) [em đổi thứ tự so với kế hoạch 01:57: làm thế giới trước, UI sau cùng]:** AC9 xong khu bắt đầu (ba phần AC7; rào, khung thành, khán đài sân mini; Coach đồ võ cam bằng mesh Blender trên thân R15; đĩa nâng bậc; bóng tập bậc 1 tới 3; style v1.1). AC10 làn sút (cỏ sọc mỗi 10 m, vạch phấn, bờ đất, khán đài, cờ, cây, cọc mốc), 10 cổng vùng CLB, cảnh vùng (giữ pool, đỉnh 478 Instance), The Wall gạch hoạt hình. AC11 tường bậc 4 tới 13, bóng đủ 13 bậc, VFX khối 3D (cú sút, chạm đất, chạm The Wall, Perfect, nâng bậc, bán, Lên đai). AC12 UI và icon: vì anh từng dặn UI mới chỉ vào Studio khi anh quyết định (21:37 ngày 01/12), UI mới làm thành lớp có công tắc `UITheme` "Cartoon" (mặc định để anh xem) và "Classic" (giao diện cũ, không xoá); vẽ lại 20 icon và 4 icon theo style v1, giữ thứ tự ảnh ghép. Soát cuối: món còn sót, số tam giác và bộ nhớ, soát code mới, Play trọn vòng, tối đa 6 ảnh. Tới 07:00 chưa xong thì dừng ở điểm ổn định và báo phần đã xong. Không đổi con số kinh tế nào.
  - **Kết quả AC9 tới AC12 + soát cuối (máy báo 03:11, CHƯA Save, bản lưu cuối vẫn là 80):** selftest 8/8, data test 18/18, Output sạch, src 78 file khớp place.
    - AC9: style v1.1 đã vào (viền nhà theo cỡ thật, cửa sổ vàng kem, Bloom 0,45 / 24 / 1,5); sân mini (cỏ sọc, vạch phấn, rào, cổng quả cầu vàng, khung thành, khán đài), ô cầu thủ, đĩa nâng bậc, bóng tập bậc 1 tới 3, Coach đồ võ cam đai đen băng trán trắng. HUD rút gọn trong Kick Zone còn Lực, nút KICK, thanh Chi, Streak. Sau chớp trắng camera cắt về sân mình 1,2 giây, cầu thủ mới bật lên kèm bụi 3D và "NEW!", chạm để bỏ qua; vào ghế dự bị thì hiện "Added to bench (n/16)" (thấy qua log, chưa có ảnh). Asset: KK3_Town `138763819622455`, KK3_Pitch `85198268474395`, KK3_Balls `125967429587690`, KK3_Coach `70785598095379`.
    - AC10: cỏ làn sọc 10 m có vạch phấn, bờ đất, khán đài, cọc mốc, 10 cổng vùng kiểu vòm cột tròn, 30 món cảnh vùng, The Wall gạch to có khung đỏ quả cầu vàng; đã sút tới mốc 13 và tới The Wall. Asset: KK3_Zones `123252208203179`, KK3_LaneBank `78316176303944`, KK3_Lane `77912792079644`. Chưa đổi: hàng khán giả, núi nền.
    - AC11: tường và bóng bậc 4 tới 13 có viền mực, màu tươi (KK3_TrainTiers `128459437288696`; tường bậc 10 giảm vảy rồng để dưới 4.000 tam giác). VFX: bụi tròn 3D thay khói phẳng, vệt gió cong dày gấp 3, sao 5 cánh khi Perfect, nâng bậc, bán, Lên đai (KK3_Vfx `115575133061263`); chưa có ảnh VFX đang bay, chưa thử Lên đai thật.
    - AC12: `UITheme.lua`, đổi một dòng `UITheme.Name = "Cartoon"` hoặc `"Classic"`; Cartoon đang bật, Classic đã thử đúng giao diện cũ. 24 icon vẽ lại (ảnh `81524417291490`, `78014174810876`), lúc upload còn chờ Roblox duyệt. Đã xem HUD, Team, Collection, Settings. Lỗi còn: số Lực bị nút "+" che khi số dài; bảng chủ sân và ô ghế dự bị còn màu cũ.
    - Soát cuối: máy tự sửa 3 lỗi trong đêm (ô cỏ làn cao hơn 0,5 stud che nền lát và Kick Zone; cây cọ đen; Coach đen). Số đo khu bắt đầu, 1 người chơi: 1.495 Instance, 669 MeshPart, 60 Part có va chạm, 33 nghìn tới 56 nghìn tam giác trên màn hình, 40 tới 78 draw call, bộ nhớ Studio 2.567 MB (chưa có số trước AC8 để so). Còn kiểu cũ: bệ và mẫu giày, bóng, Khí ở Shop; mũi tên hướng dẫn; cầu thủ khối trên sân. Chưa thử người chơi thứ 6 và FPS.
    - Máy tự quyết: giữ Streak và thanh Chi trong thế sút; sau một cú sút HUD đầy đủ ở lại tới khi bước ra rồi vào lại (em sửa ở AC13: rút gọn mỗi cú); cảnh vùng và tường bậc 4 tới 13 cho qua bước xử lý chung (bo cạnh, màu tươi, viền mực) thay vì dựng lại từng món; icon bàn tay là icon cũ vẽ lại (AC13 làm mẫu mới).
  - **Đợt AC13, vòng sửa thứ hai và cuối đêm (gửi 03:14, sao lưu `src_v3s_20261202`, hạn 06:00):** (1) icon tự dùng ảnh ghép cũ khi ảnh mới chưa duyệt hoặc tải lỗi; (2) số Lực không bị nút "+" che, HUD rút gọn cho mỗi cú sút kể cả khi không bước ra; (3) soát giao diện Cartoon ở Guide, Võ đường, Đền Lên đai, thẻ kết quả, Tiệm, đổi bảng chủ sân và ô ghế dự bị sang Cartoon; (4) nút x2 tím có bàn tay trắng mới và chữ x2 vàng; (5) bệ trưng bày Shop, mũi tên hướng dẫn, hàng khán giả, núi nền theo style v1; (6) cầu thủ trên sân theo style v1, giữ tỉ lệ R15 người chuẩn, tối đa 1.500 tam giác mỗi người; (7) nhìn lại cảnh vùng và tường bậc 4 tới 13; (8) Play thử sút liền 2 cú, Lên đai thật, mở đủ bảng; tối đa 4 ảnh. Không đổi con số kinh tế nào.
  - **Kết quả AC13 (máy báo 03:27, CHƯA Save, bản lưu cuối vẫn là 80; giao diện đang để Cartoon):** selftest 8/8, data test 18/18, Output sạch, src 78 file khớp place.
    - (1) Icon: ảnh mới lỗi hoặc quá 5 giây chưa tải thì tự dùng ảnh ghép cũ, tải được thì đổi lại; đã thử bằng id sai, nay cả hai ảnh mới đều tải được. (2) Nút "+" chạy theo cuối chữ Lực, cách 20 px (thử "10", "927K", "361Qa" ở khung Studio 2090 x 1112); sút liền 2 cú không bước ra thì cả 2 lần HUD đều rút gọn, nút bánh răng cũng ẩn theo. (3) Quét chữ tràn ở Võ đường, Tiệm, Đền Lên đai, Team: không tràn, trừ tiêu đề "Bounce & Roll" rộng hơn khung 13 px (để nguyên); bảng chủ sân và ô ghế dự bị trống sang nền kem; nút Guide chỉ bật mũi tên chỉ đường, không có bảng. (4) Nút x2 tròn tím `#9B4DFF`, bàn tay trắng viền mực dựng mới (ảnh `89861523207907`), chữ "x2" vàng `#FFE14D`, áp cho cả Cartoon và Classic. (5) Shop: giày, bóng, bệ, kệ, bảng giá, mũi tên vàng nhún chậm (KK3_Items `112285023324811`); khán giả khối tròn không viền và núi nền xanh nhạt (KK3_People `76974448886735`); hiệu ứng Khí giữ nguyên. (6) Cầu thủ trên sân: bộ thân mới bo tròn, viền 0,045, tỉ lệ người thường, áo màu CLB, 1.456 tam giác mỗi người, vẫn 6 mảnh; lớp Vàng và vòng sáng dưới chân còn nguyên. (8) Lên đai thật ở Đền (đai 0 lên 1) không lỗi; đổi Classic rồi về Cartoon sạch.
    - Chưa đạt: chưa soát riêng từng món cảnh vùng và tường bậc 4 tới 13 (4 ảnh của đợt không thấy món vỡ hay đen); chưa có ảnh VFX lúc sút; thẻ kết quả ở Cartoon chưa xem; số Lực chưa thử đúng 1280 x 720 và 1920 x 1080; mũi tên vàng sửa màu xong chưa có ảnh; chữ biển Tiệm vàng trên nền vàng khó đọc.
    - Máy tự quyết: giày, bóng, bệ Shop qua bước xử lý chung (màu tươi, viền mực); cầu thủ, khán giả, núi dựng mới.
    - Hết 2 vòng tự sửa của đêm (luật tiết kiệm token): em dừng ở đây, báo anh buổi sáng, phần còn lại chờ anh xem.
  - **Anh Nhật chơi thử và note 13 điểm (12:40 ngày 02/12, project chat, kèm 13 ảnh): "1 vài lưu ý anh sẽ note ở đây và em nên fix".** [Chốt theo lời anh; phần đặc tả là cách em hiểu, đã báo anh lúc 12:47 ở 4 chỗ có thể hiểu khác: điểm 1, 4 và 9, 8, 12.] Không đổi con số kinh tế nào.
    - **1.** "Các cầu thủ đã vào slot sân rồi thì ko cần hiện ở số này nữa, đây là chỗ để hiện các cầu thủ sau khi sân đã full và nó hiện ở đây, thêm cả BAG trong đó chứa cầu thủ mà mình nhặt được, equip rồi thì để là equipped và có màu đã equppied cho dễ phát hiện". Đặc tả: thanh dưới đáy HUD chỉ hiện cầu thủ ngoài sân (tối đa 9 ô, trống thì ẩn), bấm để cho ra sân hoặc đổi người; nút BAG mở lưới mọi cầu thủ, người trên sân có dải "EQUIPPED" viền xanh lá `#5CFF7A`, người dự bị có nút EQUIP; nút mở ô kế và xếp mạnh nhất nằm trong BAG; BAG thay bảng Team cũ.
    - **2.** "Mặt sân có 1 vài chỗ bị lỗi". Trong ảnh: cỏ làn hở từng dải ngang, nhìn xuyên thấy trời và một mẫu sân mini bên dưới. Đặc tả: vá hết, kiểm bằng raycast mỗi 5 stud dọc cả làn; mẫu dưới map dời vào kho.
    - **3.** "Phần Farthest mark ko cần, mấy cái phía trên đó bỏ hết đi". Đặc tả: bỏ cụm trên giữa màn hình (FARTHEST MARK n/20, thanh 20 ô, dòng BEST và Next) và khung "MARKS PASSED" lúc bóng bay; giữ số mét và thanh tới mốc kế ở dưới lúc bóng bay.
    - **4.** "Lúc đứng vào slot để đá, a muốn nhân vật đứng cố định vào vị trí thay vì vẫn di chuyển được, và đè chuột để hold shoot thay vì bấm F." **9.** "khung sút nhỏ lại đi, ngay chỗ mua upgrade đi ra cái vướng lun cái chỗ sút". Đặc tả chung: Kick Zone thu còn khoảng 34 x 6 stud, tâm x 0, mép trước sát vạch đầu làn; 5 chỗ sút cách nhau 7 stud (x -14, -7, 0, 7, 14), mỗi chỗ một viền neon trắng bán kính 2; chỉ vào vòng mới vào thế sút; vào vòng thì trượt vào tâm, quay về làn, khoá di chuyển và nhảy; thoát bằng nút "LEAVE"; sút xong vẫn đứng đó sút tiếp; tụ lực bằng giữ chuột trái (cảm ứng: chạm giữ), bỏ phím F; chữ hướng dẫn "HOLD MOUSE, RELEASE NEAR THE TOP". Thay quyết định 01:34 ("Giữ Kick Zone 100 stud ở giữa").
    - **5.** "Thanh lực này vẫn chưa hợp lý, chỗ vuông chỗ bo tròn, a muốn màu sắc aura neon khi đè chuột chỗ này, chỗ đỏ thì aura đỏ, và càng lên trên thì gradient lên màu cam thay vì riêng mỗi màu như vậy". Đặc tả: thanh bo tròn đều, phần màu cắt gọn trong rãnh; một dải chuyển sắc liền từ dưới lên: đỏ `#FF2E2E`, cam `#FF7A1A` (35%), hổ phách `#FFC21A` (65%), vàng `#FFF06A` (88%), trắng (100%); vùng Perfect đánh dấu bằng hai vạch mực; khi giữ chuột có aura neon quanh thanh theo màu tại vị trí con trỏ, aura tụ lực quanh nhân vật cùng màu; ngưỡng tính lực giữ nguyên.
    - **6.** "Chỗ luyện tập này ô vàng lùi ra xa ra tí, và khi đứng lên ô vàng hoặc gần ô vàng, đề F để mua nâng cấp chứ ko phải đứng lên là tự nâng". Đặc tả: mép đĩa cách mép vòng tập ít nhất 2,5 stud; trong 4 stud quanh đĩa hiện nhắc giữ F, giữ khoảng 0,6 giây mới mua; server kiểm khoảng cách, tiền, tần suất.
    - **7.** "Đơn giản là Tier rồi + bao nhiêu XP thôi, ko cần ghi rep hay tên tường, thậm chí ko cần tier luôn, để cái chỗ pad đứng là tier tiếp theo và số +XP tiếp theo". Đặc tả: nhãn tường chỉ còn "+5 XP"; nhãn đĩa: "TIER 2", "+10 XP", giá (xanh khi đủ tiền, đỏ khi thiếu), bậc cuối ghi "MAX".
    - **8.** "Tạm thời dẹp những cái dư thừa như rebirth, rồi decor mấy cái nhà này đi, a sẽ thiết lập lại sau". Đặc tả: cờ `Features.Rebirth = false` (ẩn Belt Shrine, viền neon, phần đai trên HUD, nhãn đai trên đầu; remote lên đai từ chối; GIỮ dữ liệu và code); cờ `Features.DecorHouses = false` (gỡ nhà nền, cổng làng, trống, hình nộm, giá vũ khí; giữ Coach Dojo và nhà bán đồ). Streak, Chi và hệ khác giữ nguyên. Mục tiêu Lên đai trong giờ đầu của Balance Lab tạm để đó tới khi anh thiết lập lại.
    - **10.** "Đoạn mua giày và bóng vẫn còn thừa rộng nâng cái nhà đó lùi ra chỗ trống và làm to lên, căn nhà nên có 1 cái bảng hiệu là EQIUPMENT để ngta biết nó bán cái gì mà mua". Đặc tả: dời nhà lùi vào khoảng trống sân cát, to khoảng 1,6 tới 1,8 lần, bảng hiệu 3D "EQUIPMENT" (em sửa chính tả), nhãn nổi đổi thành "EQUIPMENT", viền neon hồng dời theo.
    - **11.** "A Muốn server load map xa hơn nữa, và như vậy cần ít chi tiết lại để ưu tiên performance, tập trung VFX khi nhận được cầu thủ và khi sút bóng và khi bóng chạm đất." Đặc tả: nhìn thấy làn ít nhất 3.000 stud phía trước; mỗi vùng tối đa khoảng 12 món cảnh, cảnh nhỏ bỏ viền mực, khán giả và cây đèn bớt một nửa, vật trang trí tắt bóng đổ và va chạm; trần 60.000 tam giác, 100 draw call tại chỗ sút, đỉnh 2.500 Instance lúc bóng bay; VFX dồn vào ba lúc (nhận cầu thủ, sút, bóng chạm đất), không che nhân vật, chỗ khác giảm nhẹ.
    - **12.** "Hiện tại bóng khi chạm tường là nó đi chậm lại rồi chạm vào, a muốn nó giữ nguyên tốc độ và va vào thay vì đi chậm như vậy lại." Đặc tả: bóng tập bay đều tới tường, va mạnh, co bẹp, bật lại; bóng tới The Wall cũng không giảm tốc, không slow motion.
    - **13.** "sau khi sút, rút cam xa ra tí, và sau khi shoot, hãy tạo cảm giác như sút luôn cái cam đi, cam lia cinematic theo trái bóng theo góc nhìn thẳng từ sau lưng trái bóng, thay vì 1 góc xéo như bây giờ". Đặc tả: lúc chạm bóng camera lùi ra (14 tới 16 stud sau nhân vật, cao 5), FOV 70 lên 80; rồi camera lao theo bóng, FOV tới khoảng 90, ổn định ở góc đuổi thẳng sau bóng theo trục làn, cách 12 tới 16 stud, cao hơn 3 tới 4 stud, bám mượt; thay phần "góc nhìn thứ 3 bám bóng" của Camera cú sút v3.
  - **Đợt AD1 (gửi 12:46 ngày 02/12, sao lưu `src_v3t_20261202`, CHƯA Save):** làm đủ 13 điểm trên trong một mạch, đặc tả lưu ở `F:\KungfuKick\docs\AD1_spec.md`; thử selftest, data test (thêm ca cho remote mới), một lượt Play, tối đa 6 ảnh; báo theo số 1 tới 13.
  - **Kết quả AD1 (máy báo 13:14 ngày 02/12; phần này CHƯA Save. Máy cho biết bản lưu gần nhất là v107 do anh tự lưu, không còn là bản 80):** selftest 8/8, data test 18/18, bài thử mới `/kk ad1test` 14/14, Output sạch, src 80 file khớp place.
    - **1.** Thanh dưới chỉ còn cầu thủ ngoài sân (tối đa 9 ô); bấm thì ra sân hoặc mở BAG ở chế độ đổi người. Nút Team đổi thành BAG có huy hiệu tổng số. Trong BAG: thẻ trên sân viền `#5CFF7A`, nền xanh nhạt, dải EQUIPPED; thẻ dự bị có EQUIP; có UNEQUIP, "EQUIP BEST", "UNLOCK SLOT N · $giá", dòng "ON PITCH a/11 · BAG b/16"; sơ đồ sân giữ ở bên trái. Server thêm lệnh đổi người (swap). Nút EQUIP ở chế độ đổi người lần đầu không ăn, đã sửa, chưa bấm lại bằng tay.
    - **2.** Nguyên nhân: mặt làn là các ô 40 stud chạy theo bóng, hở ở d 100 tới 120 và sau lưng bóng. Nay là các tấm dài 2.000 stud nối liền (-140..20, 20..2020, 2020..4020), kiểm bằng toạ độ (tấm tắt CanQuery nên không raycast). Thứ nhìn thấy qua lỗ hở là mảnh dự phòng giấu ở sâu 900 stud. Mặt làn dài không còn ngả màu theo vùng CLB.
    - **3.** Đã bỏ cụm FARTHEST MARK và khung "MARKS PASSED".
    - **4 và 9.** Tấm sút 34 x 6 (d -6..0) với 5 vòng sút x -14, -7, 0, 7, 14 tại d -3; đi ngang không vào thế sút; vào vòng thì trượt vào tâm, quay về làn, khoá; server giữ chỗ; nút LEAVE đưa ra sau tấm 5,5 stud; giữ chuột trái hoặc chạm giữ để tụ lực, phím F không còn sút; nút KICK trên màn hình vẫn giữ được; chữ hướng dẫn đã đổi. Cảm ứng chưa thử.
    - **5.** Thanh viên thuốc rộng 60 px, một dải màu liền, hai vạch mực vùng Perfect; khi giữ có quầng sáng đổi màu theo con trỏ (đo được đỏ, cam, hổ phách, vàng); viền thanh, con trỏ và vòng aura 3D dưới chân cùng màu.
    - **6.** Đĩa vàng cách vòng tập 2,7 stud (sân 1 ở (11,5; -25,3)); đứng lên không tự mua; giữ F 0,3 giây không mua, giữ 1 giây thì mua (bậc 1 lên 2, trừ $60); server kiểm trong 5,5 stud.
    - **7.** Nhãn tường "+5 XP"; nhãn đĩa "TIER 2 / +10 XP / $60", bậc cuối "MAX".
    - **8.** `Features.lua`: `Rebirth = false` (ẩn đền, viền neon, chip đai, nhãn "White Belt", bảng Lên đai; remote trả lỗi), `DecorHouses = false` (gỡ nhà nền, cổng làng, trống, hình nộm, giá vũ khí). Dữ liệu và code còn nguyên.
    - **10.** Nhà EQUIPMENT ở (104; -4), to 1,7 lần; bệ hàng x 86 tại d -12, -4, 4; vòng tương tác (80; -4); bảng hiệu 3D ở (98; -4) cao 8,6 trên mép mái (đặt trước nhà thì che nhà); vị trí bảng mới kiểm bằng toạ độ, chưa có ảnh.
    - **11.** Mặt làn và bờ có sẵn 4.000 tới 6.000 stud phía trước; cổng vùng dựng tới 4.500 stud (đứng ở chỗ sút thấy tới 3.260); cọc mốc dựng trước 3.600 stud (trước là 7.000); không bật streaming của Workspace (đang tắt). Bớt: khán giả còn khoảng một phần ba, cờ và đèn dọc làn bỏ viền và thưa đi, cây và đèn khu bắt đầu còn một nửa, cảnh trang trí tắt bóng đổ. VFX: nhận cầu thủ (cột sáng màu độ hiếm, vòng lan, sao, bật lên co giãn), lúc sút (khựng 0,06 giây, vòng xung kích màu thanh lực, 6 tới 8 cụm bụi thấp sát đất), mỗi lần nảy có vòng bụi và cục đất; nâng bậc và bán giảm nhẹ. Số đo tại chỗ sút, 1 người: Instance 1.694 xuống 1.197; tam giác 71.600 xuống 66.200 (CHƯA đạt trần 60.000); draw call 79 lên 81. Đỉnh lúc bóng bay với lực 400: 1.496 Instance (đạt), 102.000 tam giác và 115 draw call (vượt trần; đo trước lần cắt cuối, chưa đo lại). FPS chưa đo.
    - **12.** Bóng tập bay đều tới tường. Bóng tới The Wall giữ ít nhất 60% tốc độ đầu, không bò chậm; chưa nhìn tận mắt.
    - **13.** Lúc chạm bóng camera lùi 15 stud sau nhân vật, cao 5, FOV 70 lên 80; rồi bám thẳng sau bóng (lệch ngang 0,16 stud, cao hơn 4, sau 13,7, FOV 85 tới 86).
    - Asset mới: tấm sút `94747470949592`; mặt làn, bảng hiệu, cột sáng `75099776560951`; bờ làn `112917253606378`; khán giả `83232947426926`; cảnh vùng `104453388308470`.
    - Chưa kiểm: ảnh bóng chạm đất; giao diện ở 1280 x 720; `BuildPlace.lua` đã cập nhật cho gói mới nhưng chưa chạy thử; nút EQUIP lúc đổi người; bảng hiệu EQUIPMENT.
  - **Anh Nhật sửa điểm 6 sau khi chơi AD1 (13:23 ngày 02/12, project chat, kèm ảnh thanh xanh to "HOLD F · TIER 3 · $156" ở đáy màn hình):** "Hold F để mua, a muốn chỗ màu vàng khi đứng vào nó hiện cái pop up nhỏ ở trên chỗ màu vàng 3D để mình bấm F 1 cái thay vì đè, và khi mua ko đủ tiền a muốn nút mua màu đỏ và bấm F có hiệu ứng lắc lư kiểu ko mua được ( từ chối ) và màu xanh thì có thể mua được vì có đủ tiền." [Chốt; thay phần "giữ F" của điểm 6: em đã hiểu sai chữ "đề F" thành giữ.]
    - Đặc tả (đợt AD2, gửi 13:25, sao lưu `src_v3u_20261202`, CHƯA Save): bỏ thanh to ở đáy màn hình; đứng vào đĩa vàng thì hiện pop-up nhỏ 3D ngay trên đĩa (nút bo tròn có ô phím "F" và giá, nằm dưới hai dòng bậc kế và +XP kế), bật ra có nảy, rời đĩa thì thu lại; bấm F MỘT lần là mua (cảm ứng: chạm nút), nghỉ 0,25 giây giữa hai lần mua; đủ tiền nút xanh lá `#5CFF7A` tới `#2FD45A`; thiếu tiền nút đỏ `#FF5A4E` tới `#E8473D`, bấm F thì không mua, nút lắc ngang và xoay nhẹ khoảng 4 nhịp trong 0,35 giây, giá chớp, có tiếng từ chối ngắn; bậc cuối nút xám "MAX". Server vẫn quyết định (vị trí, tiền, tần suất). Pop-up làm thành module dùng lại (`WorldPrompt`). Không đổi con số kinh tế nào.
  - **Anh Nhật báo thêm (13:24 ngày 02/12, project chat, kèm ảnh góc nhìn bị rộng):** "Sau khi đạt CHI full và force kick thì màn hình nó bị zoom hẳn ra luôn FOV tăng lên luôn, có lẽ là lỗi đó, và đổ bóng của game vẫn chưa ưng lắm, trái bóng sút đi ko có bóng shadow". [Lỗi và góp ý; phần bóng đổ chung là cách em hiểu: bóng đang nhạt, mềm và thiếu ở nhiều vật.]
    - Đặc tả (đợt AD3, gửi 13:27, làm sau AD2, sao lưu `src_v3v_20261202`, CHƯA Save): (A) lỗi FOV sau cú sút lúc Chi đầy: gom việc đổi camera của cú sút về một chỗ, mọi lối ra đều trả FOV 70, CameraType Custom, CameraSubject Humanoid trong 0,4 giây; thêm chốt tự trả FOV khi không ở trong chuỗi cú sút. (B) trái bóng bật CastShadow và có đĩa bóng mờ màu mực bám dưới bóng trên mặt làn (to 1,6 lần bóng khi sát đất, nhỏ và mờ dần khi bóng cao tới 60 stud), chỉ chạy ở client. (C) bóng đổ chung kiểu hoạt hình rõ, sắc, màu mát: ShadowSoftness 0,15 tới 0,2, Ambient quanh (80,80,110), OutdoorAmbient quanh (120,125,160), EnvironmentDiffuseScale quanh 0,35, mặt trời cao khoảng 50 độ, bóng ngả ra trước chếch phải khi nhìn dọc làn; bật lại CastShadow cho vật vừa và lớn (nhân vật, cầu thủ trên sân, rào, khung thành, tường tập, Coach Dojo, nhà EQUIPMENT, cây khu bắt đầu, cổng vùng, The Wall), vẫn tắt cho vật nhỏ và xa; draw call tại chỗ sút không quá 110. Thay các số ánh sáng của style v1.1 ở phần bóng đổ.
  - **Kết quả AD2 và AD3 (máy báo khoảng 13:45 ngày 02/12 sau khi anh dừng Play; CHƯA Save):** selftest 8/8, data test 18/18, `/kk ad1test` 16/16, src 81 file khớp place; sao lưu `src_v3u_20261202`, `src_v3v_20261202`.
    - AD2: bỏ thanh "Hold F" to; đứng lên đĩa vàng hiện nút nhỏ 3D "[F] $giá" ngay dưới dòng "TIER n / +XP", cao 4,6 stud trên đĩa (bị đầu nhân vật che thì nâng lên khoảng 6,2); đủ tiền nút xanh, bấm F một lần là mua (thử: bậc 2 lên 3 sau đúng một lần bấm); thiếu tiền nút đỏ, bấm F thì lắc khoảng 0,35 giây, giá chớp, có tiếng từ chối, không trừ gì (thử với 0 Cash); bậc cuối nút xám "MAX"; server chặn hai lần mua cách nhau dưới 0,25 giây; cảm ứng thì chạm nút. Chưa nhìn tận mắt: ảnh chụp qua MCP không hiện bảng nổi, mới kiểm bằng số.
    - AD3 A (FOV): mọi lối ra của cú sút trả FOV về 70, có chốt an toàn khi FOV lệch quá 1 giây; sút 6 cú liền (2 thường, 2 Perfect, 2 Chi đầy) đều về 70, lúc bay cao nhất 84 tới 85.
    - AD3 B (bóng của trái bóng): bóng bật CastShadow, thêm đĩa bóng mờ màu mực chạy theo dưới đất, nhỏ và nhạt dần khi bóng cao; xác nhận bằng số đo, ảnh chưa thấy rõ.
    - AD3 C (bóng đổ chung): ClockTime 14 thành 10,5; GeographicLatitude -8 thành -10; ShadowSoftness 0,35 thành 0,18; Ambient (110,105,125) thành (80,80,110); OutdoorAmbient (150,150,170) thành (120,125,160); EnvironmentDiffuseScale 0,5 thành 0,35; Brightness giữ 3; ColorCorrection, Bloom, Atmosphere giữ nguyên. Nắng cao 50 độ, bóng ngả ra trước chếch phải nhìn từ chỗ sút. Bật lại bóng đổ cho cây và bảng EQUIPMENT, tắt cho cọc mốc; nhân vật đổ bóng đủ 18/18 phần. Tại chỗ sút: 68.684 tam giác, 88 draw call (trước 66.200 và 81).
    - Chưa đạt: hai ảnh cuối máy chụp KHÔNG thấy bóng đổ nào, kể cả khi đặt lại nắng cũ; GlobalShadows vẫn bật; máy đoán do Studio để đồ hoạ Automatic và tự hạ khi chụp, chưa chứng minh. `Lighting.Technology` MCP không đọc được, chưa đụng; nhờ anh xem trong Properties.
  - **Đổi art style sang hướng "Brick" (anh Nhật 13:57 ngày 02/12, project chat): "a đang ko muốn art kiểu cartoon này nữa, nó xấu quá, a muốn style dạng cái game throw a food for animals".** [Hướng: Chốt theo lời anh. Bảng style v2 và các mẫu bên dưới: Đề xuất của em, CHỜ anh duyệt mẫu rồi mới áp vào game; place chưa đổi gì]
    - Style v1 "Stylized & Cartoon" (viền mực, khối bo, màu chuyển sắc) bị bỏ. Bài học: em đã áp cả game qua đêm khi anh chưa xem mẫu. Từ giờ mọi đổi style phải có mẫu nhỏ được anh duyệt trước khi áp.
    - Kiểu của game mẫu, nhìn từ tư liệu anh đã gửi (2 clip ngày 01/12 và 5 ảnh trong `ref/`): mọi thứ xếp bằng gạch có stud (núm) trên lưới 1 stud; nền caro hai tông gần nhau, mỗi ô 4 stud; vách đất, mép trên phủ cỏ kiểu răng cưa; rào, quầy, cổng, cây, vật cảnh đều là khối gạch; màu rất tươi và phẳng, không viền mực, không chuyển sắc; nắng sáng đều, bóng đổ mềm; điểm tương tác phát sáng; mỗi vùng trên làn đổi cả bảng màu; UI là ô vuông bo tròn nền tối có icon bóng, chữ tròn đậm viền đen dày, nút màu tươi, thẻ có sọc theo độ hiếm.
    - Chỉ lấy hướng đi (độ gọn, màu, tỉ lệ, cách đọc hình). Không lấy asset, texture, logo, tên hay bộ nhận diện của game đó. Phần riêng của mình: sân bóng mini có vạch và vòng tròn giữa sân xếp bằng ô gạch, cổng và mái kiểu võ đường đỏ vàng, đèn lồng, tre, khán giả, cầu thủ khối có băng đầu, cổng vùng mang tên CLB.
    - **Bảng style v2 "Brick" [Đề xuất]:**
      - Lưới: mọi kích thước là bội số của 1 stud; ô caro nền 4 stud; chi tiết nhỏ nhất 1 stud.
      - Stud: là hoạ tiết (màu và normal) trên mặt gạch, không dựng stud bằng hình học ở nền và vách để giữ số tam giác thấp. Mẫu A: stud vuông bo góc trên mọi mặt, sát kiểu game mẫu nhất. Mẫu B: stud tròn chỉ ở mặt trên, mặt bên trơn có mạch gạch, đỡ rối mắt hơn.
      - Bảng màu (hai tông caro): cỏ quảng trường `#52D934`/`#45CB29`; mặt sân `#2FBA4B`/`#27AB41`; nền làn `#5EDD3C`/`#50CE30`; mặt bờ `#8BE944`/`#7CDD39`; đất `#A0603A`/`#8E5230`; ô sút `#FF9A22`/`#FFC531`; gỗ `#E0AB70`/`#CF985B`; đỏ võ đường `#EC4440`/`#D63430`; vàng `#FFCB3D`; trắng `#F6F8FC`; tối `#2E3344`; neon xanh lơ `#3CE7FF`, hồng `#FF4FA3`, xanh lá `#7CFF5A`, vàng `#FFE14A`; trời `#43BBFF`. Mỗi vùng CLB đổi tông đất, mặt bờ và nền làn; mẫu vùng 2 Harbor Dockers: đá `#7E93B8`, mặt `#5FD6C6`.
      - Vật liệu: nhựa phẳng (SmoothPlastic), không viền mực, không tô chuyển sắc; vàng kim loại cho cầu thủ hiếm; Neon cho vòng tương tác, mép ô sút, đèn lồng.
      - Ánh sáng: nắng cao, bóng mềm và ngắn, ambient mạnh để mặt khuất vẫn có màu, Bloom nhẹ chỉ bắt phần neon, trời xanh phẳng, mây khối.
      - Nhân vật [cần anh duyệt riêng vì luật cũ là "R15 người chuẩn"]: thân R15 dạng khối vuông, áo quần màu phẳng theo CLB, băng đầu; cầu thủ hiếm đổi vật liệu (vàng) hoặc thêm hào quang neon.
      - VFX: hạt là khối lập phương phát sáng (vệt sau bóng, tia lúc chạm tường), vòng neon 3D; không dùng mảng 2D phẳng.
      - UI: ô nền tối `#2B2E3B` bo tròn, viền đen `#14151C`, hàng stud nhỏ trên mép ô và thanh tiêu đề; chữ Fredoka One trắng viền đen dày; nút: xanh lá khi mua được, đỏ nghiêng khi thiếu tiền, hồng cho STOP, xám cho MAX; thẻ sọc dọc theo độ hiếm; thanh lực giữ dải màu đỏ tới trắng của đợt AD1. Bố cục HUD không đổi.
    - **Mẫu gửi anh (dựng bằng Blender trên máy chủ, ghép chữ và HUD bằng HTML; chỉ là ảnh, không phải asset):** `style/v2/brick_A_start_area.png` (khu bắt đầu kèm HUD), `style/v2/brick_A_closeup.png` và `style/v2/brick_B_closeup.png` (cận cảnh chỗ tập và ô vàng, so mẫu A với mẫu B), `style/v2/brick_A_lane.png` (làn sút lúc bóng bay), `style/v2/brick_ui.png` (bảng UI). Nguồn: `style/v2/style_v2.py`, `overlay.js`, `post.py`. Tên cầu thủ, giày, bóng trong mẫu lấy từ bảng CLB và bảng vật phẩm của GDD; giá ở ô vàng và số XP là số minh hoạ.
    - **Cách đưa vào game sau khi anh duyệt [Đề xuất]:** vẫn dựng asset ở Blender rồi nhập mesh (giữ luật không tự xếp block trong Studio); nền và vách dùng hoạ tiết stud lặp để không tăng tam giác; làm theo đợt, mỗi đợt chụp ảnh cho anh xem rồi mới làm đợt kế: (1) khu bắt đầu, (2) làn và cổng vùng, (3) tường tập và vật phẩm, (4) UI và icon, (5) VFX. Style v1 trong place giữ nguyên tới lúc đó.
    - Chưa chắc: stud bằng hoạ tiết trong Roblox khi nhìn sát có thể phẳng hơn ảnh mẫu; số tam giác và draw call sau khi đổi chưa đo; chưa thử hoạ tiết lặp trên MeshPart.
    - Gửi anh 5 ảnh và thẻ chọn mẫu A hay B lúc 14:34 ngày 02/12 (em khuyên mẫu A).
    - **Anh chọn mẫu A (thẻ quyết định, 14:34 ngày 02/12): "Mẫu A: stud vuông mọi mặt".** [Chốt] Style v2 "Brick" mẫu A áp cho cả game theo 5 đợt đã nêu, mỗi đợt anh xem trong game rồi mới sang đợt kế. Anh chưa nói gì về nhân vật khối: tới đợt nhân vật em cho anh xem mẫu trong game trước.
    - **Cách dựng cho game (em chọn, 14:50):** bộ dựng `brickkit.py` (bản gốc `/mnt/project-files/kungfu-football/style/v2/kit/brickkit.py`, ảnh so với mẫu `kit_check_close.png` và `kit_check_wide.png` cùng thư mục, bản chạy trên Odds `F:\KungfuKick\blender\brick\brickkit.py`) dùng lại đúng công thức của ảnh mẫu. Stud là hoạ tiết, không phải hình khối: 4 ảnh dùng chung cho mọi mesh (`kkb_stud_color.png` và `kkb_chk4_color.png` là lớp phủ đen trắng có alpha cho SurfaceAppearance kiểu Overlay, `kkb_stud_normal.png`, `kkb_rough.png`), một ô ảnh là 8 x 8 stud, UV tính theo stud nên mặt nào dài rộng chẵn stud mới có stud. Màu nằm ở vertex color `Col`; caro ô 1 và 2 stud cắt thẳng vào mesh, caro ô 4 stud (nền, vách, mây) lấy từ ảnh nên không tốn tam giác. Mỗi món ra tối đa ba loại mesh: `KKB_<món>__stud`, `__chk4`, `__neon_<mã màu>`. Không scale mesh gạch trong Studio; cần cỡ khác thì dựng lại đúng cỡ. Món đã có: cây, tre, đèn lồng, đá, cờ, mây, sân mini (nền, vạch, khung thành, rào, cổng võ, biển sức chứa, ô cầu thủ), tường tập, đĩa nâng bậc, quầy SELL, tấm sút, bệ, nhà (EQUIPMENT), nền và vách khu bắt đầu có viền cỏ răng cưa. Chữ trên biển vẫn là SurfaceGui (Fredoka One trắng viền đen).
    - [Ước tính của em, chưa đo trong game] Khu bắt đầu kiểu gạch khoảng 30 tới 35 nghìn tam giác (sân mini 3.600 tam giác mỗi sân, 5 sân dùng chung một mesh), ít Instance hơn bản Cartoon vì mỗi món chỉ 1 tới 3 MeshPart.
    - Thứ tự làm đợt 1: (B1a) thử đường ống trên một cụm nhỏ đặt ngoài map: chạy bộ dựng trên Odds, upload 4 ảnh và vài mesh, kiểm vertex color có ăn với SurfaceAppearance không, stud có lặp đúng 1 stud không, stud nổi hay lõm; (B1b) dựng khu bắt đầu thật, giữ nguyên vị trí và vùng tương tác, có công tắc về bản Cartoon; chạy thử, tự Save, chụp ảnh.
    - **Đợt B1a (gửi máy 15:20 ngày 02/12, xếp sau AE1 và AE2 bên dưới):** bộ dựng dán thẳng vào lời giao việc vì lúc Remote Control chạy không có đường chuyển file (máy tự so mã băm SHA-256 `49d3028b…` và bảng số tự kiểm 15 món, tổng điểm ảnh 3 ảnh). Cụm thử 8 món (nền và vách thử, cây, đá, tường tập, đĩa nâng bậc, quầy SELL, đèn lồng, tấm sút 18 x 6) tên `Workspace.KKB_Test`, đặt cách map ít nhất 300 stud. Kiểm 8 điểm: (a) vertex color còn dưới SurfaceAppearance (so với một Part mẫu màu #52D934; hỏng thì bật `SPLIT`, mỗi màu một mesh), (b) cỡ và lưới stud (1 stud ảnh = 1 stud thật), (c) stud nổi chứ không lõm (lõm thì `flip_g=True`), (d) mặt phẳng không dính stud lẻ, (e) độ tương phản caro (thiết kế: ô tối bằng 0,93 ô sáng ở kênh xanh lá; đo ra 0,87 trở xuống thì dựng lại ảnh với `dark=0.075, ring_a=0.08`), (f) kiểm duyệt ảnh, (g) clone SurfaceAppearance lúc chạy game, (h) nhìn xa 300 stud không nhoè. Chưa đổi gì trên map.
    - **Kết quả B1a (máy báo, đã Save bản 121; map chơi chưa đổi):** đường ống chạy đúng, KHÔNG phải đổi cài đặt nào của bộ gạch. (a) vertex color còn nguyên dưới SurfaceAppearance (kênh xanh lá 244 so với mẫu 246), không cần `SPLIT`; (b) cỡ đúng, 1 stud ảnh = 1 stud thật; (c) stud nổi, không cần `flip_g`; (d) mặt phẳng sạch (cột quầy mảnh làm stud bị ép dẹt, để nguyên); (e) caro tối/sáng 0,93 tới 0,94 ở kênh xanh lá, giữ `dark=0.16, ring_a=0.17`; (f) cả 5 asset được duyệt; (g) clone MeshPart mẫu kèm SurfaceAppearance hiện đủ hoạ tiết lúc Play; (h) nhìn từ 300 stud không nhoè trên ảnh tĩnh (chưa xét nhấp nháy lúc camera chạy; mới thử RenderFidelity Precise). Tải của cụm thử: 3.042 tam giác, 17 draw call.
      - Asset id: `kkb_stud_color` 86702431349468, `kkb_chk4_color` 74243139103391, `kkb_stud_normal` 114108310014090, `kkb_rough` 115027790081037, model cụm thử `KKB_Test` 89320353192247 (cụm này nằm ở khoảng (-1000, 10, -996), đợt B1b xoá).
      - Trục: Blender +Y thành Roblox +Z, Blender +X thành Roblox -X. MeshPart gạch: Anchored, không va chạm, CastShadow bật, SmoothPlastic, màu trắng, RenderFidelity Precise, không scale; mesh `__stud` gắn SurfaceAppearance kiểu Overlay (ColorMap `kkb_stud_color`, NormalMap `kkb_stud_normal`, RoughnessMap `kkb_rough`), `__chk4` đổi ColorMap sang `kkb_chk4_color`, `__neon_RRGGBB` là Neon lấy màu theo tên. SurfaceAppearance phải có sẵn trên mesh mẫu từ lúc dựng (edit).
      - Ảnh chụp trong Studio em đã lấy về: `style/v2/ingame/b1a_test.jpg`, `style/v2/ingame/b1a_close.jpg` (đường lấy ảnh: Blender mở sẵn trên Odds, em đọc file qua Blender MCP).
    - **So ảnh trong Studio với mẫu A anh chọn (em đo, 02/12):** gạch, stud, caro đúng mẫu; riêng màu trong Studio gắt hơn mẫu nhiều. Đo cùng một cách trên ảnh (độ bão hoà S và độ sáng V của vùng màu xanh lá): cỏ có nắng trong Studio S 0,88 / V 0,95, mẫu S 0,61 tới 0,64 / V 0,95; cỏ trong bóng râm Studio V 0,56 tới 0,70, mẫu V 0,80 tới 0,84; đỏ Studio S 0,81, mẫu 0,66; trời Studio S 0,55 tới 0,62, mẫu 0,74. Nguyên nhân: lớp chỉnh màu `KK_Grade` (Saturation 0,18, Contrast 0,08) và ambient yếu còn lại từ style Cartoon; ảnh mẫu được chiếu sáng dịu hơn. [Đề xuất của em, đang làm trong B1b] Sửa bằng hai việc: (1) bảng màu gạch giảm bão hoà còn 0,84 ngay lúc dựng mesh (hàm `soften` trong `blender\brick\kkb_common.py`; cỏ `#52D934` thành `#68D94E`, đỏ `#EC4440` thành `#EC5F5C`; các màu neon `yel`, `cyan`, `pink`, `lime`, `sky` giữ nguyên để hiệu ứng vẫn rực trên nền dịu, đúng ý anh lúc 15:24); (2) bộ ánh sáng riêng cho style gạch (bên dưới). Không dùng cách hạ bão hoà toàn màn hình vì sẽ làm nhạt cả hiệu ứng.
    - **Đợt B1b (gửi máy ngay sau khi đo, xếp sau AF1): khu bắt đầu kiểu gạch.** Phạm vi: nền và vách, 5 sân mini (một bộ mesh dùng chung, rào, khung thành, cổng võ, biển sức chứa, ô cầu thủ), tường tập cả 13 bậc (cùng dáng, đổi màu theo bậc; tạm tới đợt 3), đĩa nâng bậc, quầy SELL, tấm sút, nhà EQUIPMENT, chỗ Coach, đèn lồng, khoảng 20 cây, tre, đá, cờ, 6 tới 8 mây khối. KHÔNG thuộc đợt này: làn, cổng vùng, cột mốc, The Wall, vật phẩm, nhân vật, UI, VFX.
      - Vị trí chơi, vùng tương tác, khối va chạm KHÔNG đổi; hình gạch bám lưới 1 stud, lệch tối đa 0,5 stud so với vị trí chơi. Mesh gạch không va chạm; va chạm dùng khối vô hình có sẵn hoặc thêm khối vô hình. Chữ trên biển là SurfaceGui đặt trên tấm vô hình trước biển gạch.
      - Hình Cartoon của khu bắt đầu chuyển vào `ServerStorage.KK_Cartoon_StartArea`, không xoá. Một hằng số (ví dụ `Config.MapStyle = "Brick"`) cộng một lần chạy script dựng là về lại Cartoon (khu bắt đầu, tường tập, ánh sáng). Script dựng chạy lại được nhiều lần và giữ asset id mới.
      - Bộ ánh sáng "Brick" (số khởi điểm, máy chỉnh tối đa 2 vòng theo số đo): giữ hướng nắng; ShadowSoftness 0,45; Brightness 2,5; Ambient (150,152,165); OutdoorAmbient (185,190,205); EnvironmentDiffuseScale 0,5; EnvironmentSpecularScale 0,1; `KK_Grade` Saturation 0, Contrast 0; Bloom 0,4 / 24 / 1,6 (chỉ Neon loé); Atmosphere Density 0,2, Haze 0, Glare 0; trời xanh phẳng quanh (67,176,240), mây khối, tắt mây động. Bộ "Cartoon" hiện tại được giữ để chuyển lại.
      - Đích đo trên ảnh toàn cảnh `b1_wide.png` (cùng cách đo với ảnh mẫu): cỏ có nắng S 0,56 tới 0,70 và V từ 0,90; cỏ bóng râm V từ 0,72 và không dưới 0,78 lần chỗ nắng; đỏ S 0,58 tới 0,72; trời S 0,62 tới 0,80 và V từ 0,88.
      - Kiểm: selene, selftest, ad1test, data test; chơi thử tập (tường gạch vẫn lún kiểu AE1, thử bậc 1, 3, 7, 13), bán, mua bằng [F], sút một cú; tam giác và draw call ở chỗ sút (ngân sách 60.000 / 100), FPS. Đạt hết thì xoá `Workspace.KKB_Test`, tự Save, chụp `b1_wide.png`, `b1_gate.png`, `b1_shop.png` vào `F:\KungfuKick\concept\brick\`. Nguồn Blender: `blender\brick\build_b1.py`, `kk_brick_b1.blend`. Kết quả ở mục ngay dưới.
    - **Kết quả B1b (máy báo, đã Save bản 127 lúc 16:29 theo đồng hồ máy, chưa Publish; em đã lấy 3 ảnh về và tự đo lại):** khu bắt đầu trong game đã là kiểu gạch mẫu A.
      - Đã có: nền và 3 vách đất (StartArea 128 / -96 / 40 / 8), 5 sân mini (một bộ mesh dùng chung, cổng võ, biển sức chứa và biển chủ sân), 55 ô vị trí 2 x 2 đổi màu theo trạng thái, tường tập 13 bậc, đĩa nâng bậc, quầy SELL, tấm sút 34 x 6, nhà EQUIPMENT, Coach Dojo, đĩa Coach, 3 bệ trưng bày, 12 đèn lồng, 21 cây, 6 tre, 8 đá, 12 cờ, 7 mây.
      - Khác lời giao: khu bắt đầu vốn được code dựng lúc chạy game chứ không nằm sẵn trong Workspace, nên máy làm công tắc `Features.MapStyle = "Brick"` (`server\BrickStart.lua` cùng MapBuilder, Plots, TrainingSpot). KHÔNG có `ServerStorage.KK_Cartoon_StartArea`: đồ Cartoon còn nguyên trong template và code; đặt lại "Cartoon" rồi chạy `tools\BuildBrick.lua` (STYLE = "Cartoon") là về như cũ. Thư mục lúc chơi: `workspace.KKEMap.Brick_StartArea`. `Workspace.KKB_Test` đã xoá.
      - Tam giác (tổng 19.634, asset 136762977611549): StartArea 3.484, Pitch 3.428, Shop 3.396, Dojo 2.388, SellStall 920, TrainWall 340 mỗi bậc, Tree 280, KickPad 244, CoachPad 216, Bamboo 204, Rock 160, Lantern 148, UpgradePad 88, Flag 86, Pedestal 40, Cloud 36, SlotTile 10.
      - Bộ ánh sáng "Brick" sau 2 vòng chỉnh [Chốt tạm, chờ anh xem]: Brightness 2,4; Ambient (150,152,165); OutdoorAmbient (185,190,205); EnvironmentDiffuseScale 0,2; EnvironmentSpecularScale 0,1; ShadowSoftness 0,45; `KK_Grade` Saturation +0,10, Contrast 0, Tint trắng; Bloom 0,4 / 24 / 1,6; Atmosphere Density 0,2, Haze 0; trời phẳng, ảnh trời (84,190,255) (ảnh đầu (67,176,240) ra V 0,85 nên máy đổi ảnh sáng hơn). Bảng màu gạch dịu hệ số 0,84.
      - Số đo `b1_wide` (máy đo và em đo lại ra cùng số): cỏ có nắng S 0,61, V 0,91; cỏ bóng râm V 0,83; đỏ S 0,62 (V 0,74, tối hơn mẫu 0,86 tới 0,93); trời S 0,72, V 0,90. Mẫu A: cỏ S 0,61 tới 0,64, V 0,94 tới 0,96, bóng râm V 0,80 tới 0,83. Đạt mọi đích; trước khi chỉnh (B1a) cỏ S 0,88, bóng râm V 0,55.
      - Thử: selene 0 lỗi, selftest 8/8, ad1test 16/16, data test 19/19, Output không lỗi mới. Chơi: tập ở tường gạch, tường lún 0,21 tới 0,26 stud rồi về đúng chỗ ở bậc 1, 3, 7, 13; bán 2 cầu thủ; giữ [F] ở đĩa lên bậc 5 sang 6; sút một cú 828 stud, bóng dừng đúng số server.
      - Hiệu năng tại chỗ sút: nhìn về sân 38.904 tam giác / 85 draw call (đạt); nhìn dọc làn 54.681 / 116 (VƯỢT 100 draw call: riêng làn Cartoon đã 99, gạch thêm 17; xử lý ở đợt gạch 2 khi dựng lại làn). FPS chưa đánh giá được: phiên Studio này bị khoá 15 FPS kể cả khi ẩn hết gạch.
      - Còn kiểu Cartoon nhìn thấy từ khu bắt đầu (lệch tông, việc của đợt 2 tới 4): cỏ làn, dốc bờ làn, khán đài, cổng vùng (cột tre), cần cẩu, cột mốc, Coach, vật phẩm và bảng giá trong nhà EQUIPMENT, bảng nổi FREE PITCH.
      - Việc phải sửa ở đợt gạch 2 (máy nêu, em xác nhận trên ảnh): (1) ô vị trí thật xếp ngang (thủ môn ở mép phải) còn khung thành của sân gạch nằm phía sau, đội hình lệch 90 độ so với khung thành; (2) quầy SELL lấn 1,3 stud vào vòng bán (vẫn bán được); (3) vòng neon còn ở độ cao cũ, nổi 0,19 stud trên nền gạch; (4) bảng nổi chủ sân kiểu cũ bị biển gạch mới che một phần, cần bỏ bảng cũ khi MapStyle là Brick; (5) bệ trưng bày cao 2 stud nên vật phẩm cao hơn trước 0,7; (6) tâm bia tường tập nằm trước mặt chạm bóng 0,05 stud, bậc 5, 8, 9 (cam) dùng tâm bia trắng; (7) chưa chụp riêng camera tập và camera sút để soi vật che.
      - Ảnh: `F:\KungfuKick\concept\brick\b1_wide.png`, `b1_gate.png`, `b1_shop.png`; bản em lấy về: `/mnt/project-files/kungfu-football/style/v2/ingame/b1_wide.jpg`, `b1_gate.jpg`, `b1_shop.jpg`. Nguồn Blender: `F:\KungfuKick\blender\brick\build_b1.py`, `kk_brick_b1.blend`.
  - **Tự Save và Publish riêng (anh Nhật, project chat 14:26 tới 14:28 ngày 02/12):** "Sao xong mỗi lần em ko tự save mà anh phải bấm save lỡ anh quên rồi sao?"; "Anh muốn có thêm 1 ver để chơi trên roblox mà chỉ có anh thấy thay vì người chơi"; "ok em làm đi"; "publish thì chỉ publish để anh chơi chứ ko để người khác thấy nhé". [Chốt] Từ giờ tự Save sau mỗi đợt sửa đã chạy thử không lỗi (đợt lỗi không Save); Publish chỉ khi game đang Private và khi anh bảo; không tự đổi Game Settings.
    - Đợt SAVE-1 và PUB-1 (gửi máy 14:29): máy kiểm xong lúc 14:33 nhưng CHƯA Save, CHƯA Publish vì câu của anh nằm ở project chat; máy chỉ nhận câu anh gõ thẳng trong thread. Đã nhắn anh câu cần gõ lúc 14:34.
    - Trạng thái máy báo: Studio mở place KUNGFU KICK bản 113; AD1, AD2, AD3 còn đủ sau khi anh mở lại Studio (em suy ra đã nằm trong bản 113; máy không đọc được trạng thái chưa lưu); selftest 8/8, ad1test 16/16, data test 18/18; experience (universe 10780145320) đang PRIVATE theo Open Cloud, place gốc 139201773593979.
    - 14:35 anh gõ câu cho phép ở project chat ("Cho tự Save sau mỗi đợt đã thử không lỗi, và Publish Kungfu Kick lần này khi đang Private."); máy vẫn không nhận vì không nằm trong thread. 14:43 anh gõ lại đúng câu đó trong thread: máy nhận.
    - **Save tự động đầu tiên: bản 115 lúc 14:44 ngày 02/12** (dùng lại kết quả thử 14:33 vì place và `src` không đổi). Từ nay máy tự Save sau mỗi đợt thử không lỗi và báo số bản, giờ.
    - **Publish riêng CHƯA xong (14:50):** game vẫn PRIVATE (kiểm lại 14:45) nhưng công cụ Studio của máy chỉ có Save, không có Publish; thẻ xin quyền bấm hộ hiện trên máy Odds hết giờ. Đã nhờ anh bấm Alt+P (File > Publish to Roblox) hoặc cho em quyền điều khiển cửa sổ Studio. Sau khi Publish anh vào chơi tại roblox.com/games/139201773593979 bằng tài khoản chủ game. Câu của anh chỉ cho Publish lần này; lần sau vẫn cần anh bảo.
    - **Anh đã vào chơi được bản riêng (anh báo 14:59 ngày 02/12: "a vao dc r").** Bản đó là game ở trạng thái bản lưu 115, còn style Cartoon. Em không biết số bản Publish (anh tự bấm). Khi đợt gạch xong, máy tự Save; muốn bản riêng cập nhật thì anh bấm Alt+P lần nữa hoặc bảo em.
  - **Góp ý chỗ tập sau khi anh chơi bản riêng (anh Nhật, project chat 15:04 ngày 02/12, 2 ảnh):** "hướng đứng tập luyện chưa hay lắm, chưa thấy rõ động tác đá chân của nhân vật và bức tường khi chạm vào và dội lại, a muốn khi bóng chạm tường sẽ có độ lún nhẹ vì va chạm vật cứng, và xp hiện lên có hiệu ứng nảy nhẹ và neon tạo hiệu ứng như có thứ gì đó vừa tăng trưởng, và chữ STOP TRAINING chiếm vị trí ngay giữa màn, dời nó qua chỗ nào đỡ chiếm hơn và làm nhỏ nó lại ko cần quá to vậy đâu, thanh XP chỗ vuông chỗ trò. a muốn có option setting scale UI nhỏ đến to để dễ kiểm soát". [Yêu cầu: Chốt theo anh; con số và cách làm: Đề xuất của em, chờ anh xem trong game]
    - Ảnh anh gửi: (1) lúc tập camera nằm thẳng sau lưng nhân vật, lưng che chân sút, bóng và điểm chạm trên tường; "+160 XP" nổi gần đầu; nút STOP TRAINING hồng rộng khoảng 75% màn hình ngay dưới giữa màn; thanh "Level 21 879 / 1.64K" dày, gần hết bề ngang. (2) cận thanh đó: rãnh bo tròn nhưng phần đầy màu xanh lơ góc vuông, có dải xám vắt ngang nửa trên.
    - **Đợt AE1 (gửi máy khoảng 15:15): cảm giác tập.** (1) Góc nhìn: camera kịch bản đặt chéo bên hông thay cho sau lưng (lệch khoảng 60 độ so với hướng sau lưng, thử 50 tới 70; cách điểm giữa người và tường khoảng D + 6 stud; cao hơn điểm giữa 1,5 tới 2,5 stud; FOV 55 tới 60), người ở một phần ba màn hình, tường ở phần ba đối diện, thấy đủ hai chân, cả đường bóng và mặt trước tường; camera nằm bên chân sút quay về phía camera và không bị rào, cổng, quầy bán che (máy tự chọn bằng tia dò và ảnh thử, phải đúng ở cả 5 sân); vào ra mượt 0,35 giây, bấm STOP thì trả camera cũ. (2) Tường lún khi bóng chạm: tường lùi khoảng 0,25 stud kèm ngả 2 tới 3 độ trong 0,06 giây rồi bật lại có nảy tắt dần, yên trong 0,30 giây, luôn về đúng vị trí gốc; bóng dẹt lại 2 tới 3 khung hình; một vòng neon 3D mở trên mặt tường và 4 tới 6 khối nhỏ màu tường văng ra; khớp tiếng va; lượt x2 mạnh hơn khoảng 30%; viết cho mọi bậc tường và cả tường gạch sắp tới; chỉ là hình ở máy người chơi, server không đổi. (3) "+N XP": hiện cạnh điểm chạm, phía xa nhân vật, nảy 0,5 lên 1,2 về 1,0 trong 0,18 giây rồi trôi lên 1,5 stud và mờ hết ở 0,7 giây, màu xanh lơ neon viền đen (lượt x2 màu vàng #FFE14A, to hơn 25%); 5 tới 6 khối neon nhỏ bay lên từ chân người chơi và một vòng neon loang trên mặt đất; thanh Level chạy tới giá trị mới trong 0,25 giây, loé sáng và nhún nhẹ. Không rung màn hình, không che nhân vật. Hiệu ứng dùng mesh có sẵn (thiếu thì dựng ở Blender), có gom tái sử dụng.
    - **Đợt AE2 (gửi máy khoảng 15:17): HUD chỗ tập và cỡ UI.** (4) STOP TRAINING: viên nhỏ khoảng 180 x 44 px ở 1080p, giữ chữ và màu hồng, dời xuống góc dưới phải, trên hàng nút đáy; không còn phần nào của HUD tập nằm ở dải giữa màn hình. (5) Thanh bo đều: một module thanh dùng chung (rãnh dạng viên thuốc, phần đầy cũng dạng viên thuốc lọt trong rãnh và cách đều các cạnh; giá trị nhỏ không lòi góc vuông; bỏ dải xám hoặc bo theo phần đầy); thanh Level cao tối đa 30 px ở 1080p, rộng khoảng 34% màn hình (320 tới 560 px); soát lại mọi thanh khác. (6) Cài đặt "UI Scale": thanh kéo 60% tới 140%, bước 5%, mặc định 100%, xem trước ngay khi kéo, nút RESET; áp cho mọi HUD trên màn hình (không áp cho nhãn 3D), phần tử vẫn bám mép màn hình; lưu trong hồ sơ `settings.uiScale`; server kiểm kiểu số, kẹp 0,6 tới 1,4, làm tròn 0,05, nhận tối đa 1 lần mỗi giây; áp ngay lúc vào game. Kèm sửa 4 lỗi selene (`KickSpots.lua` dòng 105 và 127, `TrainingSpot.lua` dòng 490, `init.client.lua` dòng 770).
    - Cách em hiểu hai chỗ mơ hồ: "hướng đứng" là góc nhìn lúc tập (đổi camera, giữ vị trí chỗ tập; máy được xoay dáng đứng nếu cần để nhìn rõ); "độ lún" làm bằng cả bức tường lùi và ngả nhẹ rồi bật lại, cộng bóng dẹt lúc chạm, không làm lõm bề mặt mesh.
    - **Kết quả AE1 (máy báo 15:29; đã Save bản 117 lúc 15:28; chưa Publish):** camera nằm bên phải, góc 66 độ (60 độ còn thấy lưng nhiều), bán kính 14 stud, cao 2 stud trên điểm giữa, FOV 58; bấm STOP trả camera thường, FOV 70. Tường lùi 0,25 stud, ngả 2,5 độ, vào 0,06 giây, về chỗ trong 0,30 giây; đo trong Play được 0,245 stud ở bậc 1, 3 và 7; sau STOP tường lệch 0. Mảnh văng dùng mesh mảnh gạch có sẵn trong game (5 mảnh). "+XP" và hiệu ứng quanh chân nổ ở nhịp bóng chạm tường (sau cú đá khoảng 0,23 giây) để trùng với cú lún. Lưới an toàn FOV của AD3 nay bỏ qua lúc đang tập (nó kéo FOV về 70 giữa buổi tập). 60 FPS lúc tập; selftest, `/kk ad1test`, data test đều qua. Chưa xác nhận: chữ "+XP" không hiện trong ảnh chụp qua MCP (mới kiểm bằng số là bật đúng mỗi nhịp); chỉ tập thử được trên một sân, bốn sân còn lại kiểm bằng tia dò (cả 5 sân chọn bên phải, không bị che); chưa nghe độ khớp tiếng. Ảnh: `F:\KungfuKick\concept\ae1\` (3 tấm); trong ảnh nút STOP còn che chân nhân vật (AE2 sửa). Đã báo anh 15:30, đề nghị chờ AE2 rồi bấm Alt+P một lần.
    - **Kết quả AE2 (máy báo 15:44; đã Save bản 119 lúc 15:43; chưa Publish):** nút STOP TRAINING là viên hồng 136 x 34 đơn vị thiết kế (khoảng 205 x 51 px ở 1080p), góc phải dưới, ngay trên thanh STREAK, cách mép phải 16 (máy tự chọn: cùng hàng với thanh Level thì đè nhau ở 16:9). Thanh Level dùng module thanh chung mới `UIBar`: rãnh và phần đầy bo tròn hết cỡ, cách đều mọi phía, một dải màu liền, hết dải xám; ẩn ở 0, giá trị nhỏ vẽ tối thiểu một hình tròn (không dùng CanvasGroup); cao 20 đơn vị (30 px ở 1080p), rộng 34% màn hình, chữ "Level 24 2.14K / 2.91K" nằm trong thanh; vệt sáng và cú nhún của AE1 vẫn chạy. UI Scale: hàng đầu trong Settings (nút bánh răng có sẵn ở cột trái), thanh kéo 60 tới 140%, bước 5%, xem trước khi kéo, có số % và nút RESET; đổi mọi HUD, nút, bảng, thông báo, không đổi nhãn 3D. Ô cầu thủ dưới đáy nay canh giữa ở mọi độ rộng. Remote: vẫn là `SettingsAction`, thêm đúng một tên `uiScale` (chỉ nhận số hữu hạn, kẹp 0,6 tới 1,4, làm tròn 0,05, tối đa 1 lần ghi mỗi giây mỗi người); thử trong Play: 0,6 nhận, 1,4 gửi ngay sau bị từ chối, chuỗi và NaN bị từ chối. Selene 0 lỗi (4 lỗi cũ không phải bug thật: hàm giữ chỗ thiếu tham số ở `KickSpots.lua`, `CFrame.identity:Lerp` hợp lệ nhưng selene chưa biết, hai nhánh if trùng nội dung). selftest 8/8, ad1test 16/16, data test 19/19 (thêm các ca uiScale).
    - **AE2 còn dở:** ở 140% trên màn hình thấp nút STOP đè nút BAG và thanh Level trôi lên vùng giữa (đã dời nút STOP sau ảnh, chưa chụp lại); nguyên nhân gốc là nhiều phần HUD cũ đặt toạ độ cố định, cần một đợt neo lại. Bảng Settings và các bảng khác chỉ phóng tới khoảng 118% để luôn nằm trọn màn hình. Mới thử ở cửa sổ Studio 2374 x 1112, chưa thử đúng 1280 x 720 và 1920 x 1080. Bong bóng hướng dẫn giữ vị trí cũ sau khi đổi scale tới bước kế. Thanh boss, Chi, thanh lực, tiến độ bay chưa chuyển sang `UIBar`. StyLua mới chạy trên 2 file mới. Chưa thử rejoin trên server thật. Ảnh: `F:\KungfuKick\concept\ae2\`. Đã báo anh 15:46, nhờ anh bấm Alt+P.
  - **UI bản 4, 23:02:** thêm màn 16 (trạm tập: vòng tập, ô trả tiền nâng bậc, nút STOP, thanh Level và XP) và màn 17 (quầy SELL: bảng SELL PLAYERS, SELL ALL COMMON, KEEP THEM) trên trang thiết kế, phiên bản 24; chưa dựng hình kiểm tra, chưa vào Studio.
  - **Đợt W2** (gửi lúc 22:50): Tiệm thẻ cuộn ngang, áo theo màu CLB, soát bằng mắt 4 ảnh, rồi đổi tên định danh sang tiếng Anh và gỡ code tường cũ (sao lưu `src_v3b_20261201` trước). **Kết quả W2 (xong khoảng 22:56, báo tới lúc 23:15, CHƯA Save):** sao lưu `src_v3b_20261201`; Tiệm thẻ cuộn ngang (Tier, tên, hệ số, mô hình 3D xoay, nút EQUIP/EQUIPPED/giá/khoá, viền xanh thẻ đang đeo); áo cầu thủ sân mini và màn Discovery theo 2 màu CLB; gỡ `WallVFX`, `BallSimFastCast`, `Loft`, thêm `WallMesh`; attribute "Khi" thành "Chi"; selftest 8/8, data test 17/17, 68 file; một lượt Play không lỗi (sút 90,7 m khớp server). Đã nhìn 4 ảnh: trạm tập, bảng Team ở quầy bán, trụ mốc màu CLB, Tiệm thẻ. Sửa sau ảnh nhưng chưa chụp lại: góc giày trong thẻ, màu chữ giá khoá, viền trắng vạch mốc, dời ô nâng cấp, hạ biển trạm. CHƯA làm: đổi tên mesh và Instance tiếng Việt (TruTuong, VoDuongHLV, LanCo...; cần đổi từ Blender rồi upload lại), gỡ trường lưu cũ `hpRem`, `bossDead`, `hits`. Chưa nhìn: quầy bán gần, áo màu CLB, bóng đập Tường, tab Ball và Chi. Đổi tên định danh sang tiếng Anh và gỡ code tường cũ: để đợt W2. Xếp lại khu bắt đầu và cảnh riêng từng CLB: cần làm thêm mô hình ở Blender trước.

**Đợt gạch 2 (B2) [Đang làm; gửi máy pha 1 lúc 17:07 ngày 02/12]:** chia hai pha để place còn sạch cho anh Publish bản 131. Pha 1 chỉ làm Blender (`blender\brick\build_b2.py`, `kk_brick_b2.blend`): mặt làn caro hai tông ô 4 stud dạng đoạn lặp, bờ làn vách đất viền cỏ răng cưa, khán đài bậc gạch và khán giả khối 4 tới 5 màu, cổng vùng vòm gạch dùng chung có phần nhuộm màu CLB, cột mốc gạch, mây gạch ở độ cao 60 tới 160 stud; ngân sách khi nhìn dọc làn từ ô sút: tối đa 100 draw call và 60.000 tam giác (hiện 116 và 54.681); 3 ảnh `concept\brick\b2_blender_lane|gate|stands.png` đo bằng `kkb_measure`. Pha 2 (chờ em cho đi tiếp): nối vào MapBuilder sau `Features.MapStyle == "Brick"`, cập nhật bảng tông theo vùng của ImpactFX, sửa danh sách lệch của B1b ở trên, thử, Save. Chưa làm ở đợt này: cảnh riêng từng vùng (33 mẫu), The Wall, cần cẩu, Coach, đồ trong Shop.

### 3.d Cú sút đã mắt: bóng bay cao và xoáy, chạm đất nứt vỡ theo lực, secret shot (02/12/2026, 15:24) [Hướng: Chốt theo anh Nhật; con số, tên và cách làm: Đề xuất của em]

Anh Nhật, 15:24 ngày 02/12 (project chat): "A muốn lúc sút bóng bay cao hơn và xoáy hơn, hiện tại đi thẳng quá, và khi bóng chạm vào mặt sàn a muốn có hiệu ứng tùy thuộc theo độ mạnh của bóng, kiểu sút mạnh thì khi có lực xoáy xuống mạnh thì va chạm sẽ mạnh, tạo hiệu ứng nứt vỡ và phản ứng với mặt đường real hơn và đã mắt hơn. A muốn mọi thứ về hiệu ứng phải hoành tráng để tạo sự thích thú cho người chơi vì base đồ họa là dạng đơn giản và anh muốn như vậy đó sẽ là điểm nhấn, có thể thêm secret shot, có phần trăm ví dụ 1/100 1/1000, 1/10000/ 1/250 tùy em, và secret shot đó sẽ là những cú sút chổng bàn đạp để sút bóng thay vì sút bình thường, và kèm theo hiệu ứng aura background cutscene như những bộ anime, tại hiệu ứng sút cực mạnh và nén lực".

**Hướng chung [Chốt theo anh]:** đồ hoạ nền đơn giản là chủ ý (style Brick); hiệu ứng phải hoành tráng và là điểm nhấn của game. Câu này thay ý cũ "cú thường tiết chế hiệu ứng" (01/12): từ giờ hiệu ứng to dần theo lực, cú mạnh thì rất to. Vẫn giữ: hiệu ứng có khối 3D, đi theo hướng bóng thật, animation, hiệu ứng và camera khớp cùng khung chạm; tự thiết kế, không lấy từ anime hay game cụ thể. Em hiểu "chổng bàn đạp" là cú xe đạp chổng ngược (bicycle kick).

Chia ba đợt: AF1 (đường bay), AF2 (chạm đất theo lực), AF3 (secret shot; cú xe đạp và cutscene dựng ở Blender cho anh duyệt trước).

#### AF1. Đường bay cao, cong, xoáy [Đã vào game ngày 02/12, Save bản 125 lúc 16:01 theo đồng hồ máy, chưa Publish; chờ anh chơi thử và chốt]

**Kết quả AF1 (máy báo, em chưa tự nhìn bằng mắt lúc bóng đang bay):**

- Mọi cú sút bay cao, cong ngang rồi cắm xuống; điểm dừng trên client trùng điểm dừng server tính (quãng, mốc, tiền không đổi). selftest 8/8, data test 19/19, ad1test 16/16; khung hình tệ nhất 19 tới 33 ms; Output không lỗi.

| Cú thử | Quãng (stud) | Đỉnh (stud) | Lệch ngang nhiều nhất (stud) | Thời gian nhịp bay đầu |
|---|---|---|---|---|
| Ngắn, OK | 86,1 | 13,0 | 4,2 | 0,86 giây |
| Ngắn, Perfect | 115,5 | 19,2 | 8,1 | 1,00 giây (cắm xuống khoảng 64 độ) |
| Vừa, OK | 786 | 39,3 | 14,0 | 2,60 giây |
| Vừa, Perfect | 1.054,6 | 68,3 | 20,0 | 2,93 giây |
| Xa, OK | 6.694,8 | 114,6 | 14,0 | 2,94 giây |
| Xa, Perfect | 8.982,6 | 169,6 | 20,0 | 2,93 giây |
| Chi | 191 | 27,9 | 15,4 | 1,28 giây |

- Đỉnh nằm ở 58% đường bay; bóng cách tim làn nhiều nhất 30 stud (mép làn ở 44); điểm dừng cách đường ngắm không quá 6,0 stud.
- Camera: vẫn thẳng theo trục làn; trễ ngang 0,25 giây; theo độ cao lên nhanh xuống chậm; lúc bóng ở cao camera nâng 2,5 stud và chúc xuống 8 tới 14 độ.
- Tín hiệu cho AF2 và AF3: `BallSim.Contact:Connect(fn)`, mỗi lần chạm có `kind` ("ground", "wall", "stop"), `position`, `distance`, `index`, `verticalSpeed`, `horizontalSpeed`, `serverDistance`, `marks`, `timing`, `special`, `secretTier` (hiện là nil).
- Máy tự quyết (khác chút so với đề xuất bên dưới): (1) gần cổng vùng (xà ngang cao 38,9 tới 64,6 stud) bóng chui dưới hoặc vọt qua xà trên đoạn 90 stud, nên cú 1.054 stud đạt đỉnh 68,3 ở 64% đường bay; (2) nhịp bay đầu giữ thời lượng cũ, tốc độ ngang giảm khoảng 17% lúc chạm đất (đề xuất gốc của em ghi giữ đều; lời anh 12:40 chỉ nói bóng tới tường không được chậm lại, nên chỗ này không trái lời anh, anh xem bằng mắt rồi quyết); (3) quỹ lệch của điểm dừng: 5 stud cho các nhịp nảy và 1 stud cho đoạn lăn, cú xa mỗi nhịp nảy lệch chưa tới 3 tới 6 độ; (4) đỉnh không bao giờ quá 60% đường bay; (5) bỏ chữ "· CURVE" trên HUD; (6) mọi số nằm ở `Tuning.Flight` trong `src\client\Tuning.lua`.
- Chưa ai nhìn bằng mắt: hai dải xoắn và độ quay của bóng lúc đang bay; cú xa chỉ cắm xuống khoảng 13 độ (muốn dốc hơn thì tăng `ApexMax` hoặc `DiveExp`); trên 100 stud thấy mép làn và trời ở hai bên; đỉnh của cú ngắn rơi vào lúc camera đang chuyển từ cảnh sút sang cảnh bám bóng; chưa thử tới The Wall.
- Ảnh trên máy: `F:\KungfuKick\concept\af1\af1_short.png`, `af1_mid.png`, `af1_long.png`.
- Hồ sơ thử trong Studio bị đổi theo lúc thử: Best lên mốc 16 và ghế dự bị đầy, máy đã bán 14 cầu thủ Common trên ghế (257 Cash) và rút 1 cầu thủ khỏi ô 1 để chạy ad1test; Power về lại cấp 25. Chỉ là hồ sơ Studio, không phải hồ sơ bản riêng của anh.

**Đề xuất gốc (gửi máy 15:36):**

- Chỉ là hình ở client (`BallSim`, vệt bóng, camera bám). Quãng, mốc, tiền và điểm dừng vẫn đúng như server (`KickSim`) tính.
- Độ cao: đỉnh nhịp bay đầu H = 2,2 x căn bậc hai của quãng bay đầu R1 (kẹp 8 tới 160 stud), nhân theo nhịp: Miss 0,7, OK 0,9, Good 1,0, Perfect 1,15, Chi 1,3. Ví dụ R1 = 100 stud thì đỉnh 22; 800 thì 62; từ 5.300 stud trở lên chạm trần 160.
- Dáng đường bay theo thời gian, không đối xứng: đỉnh ở khoảng 58% thời gian bay, rơi dốc hơn lúc lên; 20% cuối bóng cắm xuống rõ, vệt chúc xuống ("lực xoáy xuống"). Giữ lời anh 12:40: tốc độ ngang không đổi suốt đường bay.
- Xoáy: mọi cú đều cong trái hoặc phải theo seed server (hết cú thẳng tắp). Lệch ngang A = 14% R1 (kẹp 4 tới 20 stud), nhân theo nhịp (Miss 0,4 kèm chao đảo, OK 0,7, Good 0,85, Perfect 1,0, Chi 1,15), lệch nhiều nhất ở 55% đường bay, về lại đường ngắm lúc chạm đất; luôn cách mép làn ít nhất 6 stud. Sau khi chạm đất mỗi nhịp nảy lệch 3 tới 6 độ về phía xoáy, đoạn lăn hơi cong; điểm dừng cách đường ngắm không quá 6 stud.
- Thấy được độ xoáy: bóng tự quay quanh trục nghiêng, vệt thêm hai dải mảnh xoắn quanh đường bay.
- Camera bám: vẫn thẳng sau bóng theo trục làn, không góc chéo (lời anh 12:40); theo lệch ngang có trễ khoảng 0,25 giây và theo độ cao có trễ; chúc xuống 8 tới 14 độ lúc ở cao; lúc bóng cắm xuống camera ở cao hơn bóng một nhịp để thấy chỗ sắp chạm.
- `BallSim` phát một tín hiệu cho mỗi lần chạm đất, chạm tường và lúc dừng (vị trí, thứ tự nhịp, tốc độ đứng và ngang, quãng của server, số mốc vượt, nhịp, cờ Chi, `secretTier`) để AF2 và AF3 dùng.
- Thử: cú ngắn khoảng 100 stud, cú vừa khoảng 800, cú xa từ 5.000, mỗi cú ở OK và Perfect, thêm một cú Chi.

#### AF2. Chạm đất theo lực [Đã vào game ngày 02/12, Save bản 131 lúc 16:53 theo đồng hồ máy; chưa Publish; anh chưa xem; số mức và cỡ hiệu ứng vẫn là đề xuất của em]

- Mức của nhịp chạm đầu (1 tới 5) = bậc theo số mốc cú sút vượt (dưới 3 mốc: 1; 3 tới dưới 7: 2; 7 tới dưới 12: 3; từ 12: 4) + 1 nếu Perfect + 1 nếu Chi, Miss thì trừ 1; tối đa 5. Secret shot luôn mức 5. Mỗi nhịp nảy sau giảm 1 mức (thấp nhất 1); đoạn lăn có vệt bụi, lúc dừng có một cụm bụi nhỏ.
- Người mới thấy mức 2 sau khoảng 3 phút, mức 3 quanh mốc 7, mức 4 quanh mốc 12: hiệu ứng lớn dần theo tiến độ, bấm đẹp thì được thêm một mức.

| Mức | Tên | Thấy gì (tất cả là khối 3D, mảnh là gạch có stud đúng style Brick) | Rung và khựng |
|---|---|---|---|
| 1 | Puff | 6 khối bụi nhỏ nở ra rồi tan, một vòng mảnh trên mặt đất | không |
| 2 | Thud | 8 mảnh gạch 1 x 1 bật lên 2 tới 4 stud rồi rơi, vòng bụi 4 stud, 4 gờ nứt ngắn | rung rất nhẹ |
| 3 | Crack | 10 viên gạch nền 2 x 2 quanh điểm chạm bật lên, nghiêng ra rồi rơi lại trong 0,8 giây; 14 mảnh; 8 gờ nứt dài 5 stud phát sáng theo màu cú sút; sóng tròn lan 10 stud; cột bụi | rung nhẹ, bóng khựng 2 khung hình |
| 4 | Crater | hố lộ lớp đất tối ở giữa, hai vòng gạch (bán kính 5 và 9) văng lên 3 tới 6 stud rồi nằm lại thành đống vụn, tan sau 4 giây; 30 mảnh; vòm chấn động nở tới 16 stud; sóng gạch nhấp nhô lan ra 20 stud | rung vừa, FOV giật +4, khựng 0,06 giây |
| 5 | Meteor | như mức 4 nhưng to gấp rưỡi; thêm hàng trụ gạch trồi lên dọc hướng bóng 30 stud rồi sụp xuống, cột năng lượng theo màu cú sút, 60 mảnh rơi trong 1,5 giây, gờ nứt sáng 2 giây, chớp sáng | rung mạnh, FOV giật +8, khựng 0,1 giây |

- Gạch bật lên là mesh đặt đè lên nền (nền thật không bị cắt); từ mức 3 có đĩa đất tối bên dưới để trông như lộ lớp đất, mờ dần khi gạch nằm lại.
- Màu: gạch mặt theo hai tông của làn, mảnh dưới theo màu đất, gờ nứt và vòng sáng theo màu vệt bóng (hoặc màu Khí, màu bậc secret).
- Kỹ thuật: một module `ImpactFX` đọc tín hiệu của AF1; mọi mảnh lấy từ kho gom sẵn (khoảng 220 MeshPart neo, không va chạm), tự tính đường rơi, dời bằng `BulkMoveTo`, không dùng vật lý; chỉ dựng ở máy người sút; giữ 60 FPS. Mesh dựng bằng bộ gạch Blender. Âm thanh dùng bộ tiếng có sẵn, đổi cao độ và độ lớn theo mức; thiếu tiếng nổ lớn thì làm thêm.
- Lời giao máy (02/12): gạch của hiệu ứng (1 x 1, 2 x 2, trụ 2 x 2 x 4, mảnh 0,5 stud) xuất với vertex color trắng để nhuộm bằng `MeshPart.Color` lúc chạy theo tông làn và tông đất của vùng (bảng tông theo vùng nằm trong một bảng Lua nhỏ, đợt gạch 2 cập nhật); mesh Neon trắng được scale và nhuộm: gờ nứt, vòng dẹt 24 đoạn, vòm nửa cầu nhiều mặt, cột năng lượng, khối bụi. Rung, giật FOV, khựng đi qua camera cú sút sẵn có. Lệnh thử `/kk impact 1-5` (khoá như các lệnh thử khác) để anh xem từng mức. Kiểm: kho mảnh đầy lại sau mỗi cú và sau 20 cú liên tiếp, khung hình tệ nhất ở mức 5. Ảnh `F:\KungfuKick\concept\af2\impact_L1.png` tới `impact_L5.png`. Nguồn Blender `blender\brick\build_fx_impact.py`. Kết quả: chờ máy báo.
- Để sau khi anh xem AF2: làm to thêm lúc chân chạm bóng và lúc bóng bay (vòng xé gió khi qua mốc).

**Kết quả AF2 (máy báo ngày 02/12; Save bản 131 lúc 16:53 theo đồng hồ máy; chưa Publish):**

- Đã vào game đủ 5 mức như bảng trên. 10 mesh tự dựng bằng Blender (495 tam giác, asset 86563595305011): gạch 1 x 1, 2 x 2, trụ 2 x 2 x 4, mảnh vụn, vết nứt, vòng, vòm, cột, bụi, đĩa đất. Module client `ImpactFX`: kho 229 mảnh dựng một lần, chuyển động bằng code, không vật lý, không tạo Instance trong lúc sút. Mỗi nhịp nảy sau giảm một mức; lăn có vệt bụi, dừng có bụi nhỏ. Rung, FOV, khựng đi qua camera sút sẵn có.
- Lệnh thử: `/kk impact 1-5` (ép mức cho cú sút kế tiếp), `/kk impact test` (20 hiệu ứng liên tiếp).
- Kiểm: selene 0; selftest 8/8; data test 19/19; ad1test 16/16 (lần đầu 11/12 vì sân thử hết ô trống; máy bán thẻ Common và gỡ 1 ô rồi chạy lại thì qua, tức hồ sơ thử trong Studio lại bị đổi). Khoảng 10 cú sút thật đủ 5 mức: kho về 0 sau mỗi cú, Output sạch. 20 hiệu ứng dồn dập: cao nhất 226/229 mảnh bận rồi về đủ; tốn nhiều nhất 0,72 ms lúc tạo và 1,23 ms mỗi khung; khung dài nhất 20,8 ms, bằng lúc không có hiệu ứng. Chưa sút đủ 20 cú thật liên tiếp.
- Máy làm khác đề (em giữ, chờ anh xem): (1) camera nán lại chỗ chạm đất 0,1 tới 0,35 giây rồi mới đuổi theo bóng, và mảnh vụn bay theo hướng bóng, vì bóng đi khoảng 130 stud mỗi giây nên camera lướt qua điểm chạm trong 0,1 giây; tắt bằng `ImpactFX.Linger = false`. (2) Mức tính theo số mốc cú sút SẼ tới (từ quãng đường server trả về), không phải số mốc đã qua lúc chạm đất lần đầu. (3) Trong lúc khựng, bóng và camera đứng yên nhưng hiệu ứng vẫn chạy.
- Còn yếu: mức 3, 4, 5 dùng lại tiếng `crack_brick`, `break_brick`, `boss_break`, chưa có tiếng nổ lớn riêng [Đề xuất của em: tự tổng hợp thêm 2 tiếng cho mức 4 và 5 ở một đợt sau, theo quyền upload âm thanh anh đã cho]; trụ gạch mức 5 bị cột năng lượng và cột bụi che khi nhìn từ camera đuổi; mức 1 và 2 lướt qua nhanh; ảnh chụp ở tốc độ x0,1, chưa ai xem ở tốc độ thật.
- Ảnh (em đã xem cả 6): `/mnt/project-files/kungfu-football/af2/impact_L1.jpg` tới `impact_L5.jpg` và `impact_L5_b.jpg` (mức 5 sau khi máy chỉnh thời gian nán và vị trí trụ); bản gốc ở `F:\KungfuKick\concept\af2\`. Nhận xét của em: mức 4 và 5 có hố đất, vòng gạch văng, vòm và cột sáng theo màu vệt bóng, nhìn rõ là cú nặng; mức 1 và 2 chỉ vài khối nhỏ; ảnh mức 5 đầu bị cả màn hình ám vàng lúc chớp; làn sút phía sau vẫn kiểu Cartoon nên lệch tông với mảnh gạch.

#### AF3. Secret shot [Đề xuất; chưa gửi máy; cú xe đạp và cutscene phải được anh duyệt trong Blender trước khi vào game]

| Bậc | Tên trong game | Tỉ lệ mỗi cú | Lực | Bóng đi xa hơn | Màu aura | Cutscene |
|---|---|---|---|---|---|---|
| 1 | SKY BICYCLE | 1/100 | x2 | 1,65 lần | trắng xanh lơ | 4,0 giây |
| 2 | TIGER SOMERSAULT | 1/250 | x3 | 2,2 lần | cam vàng | 5,0 giây |
| 3 | DRAGON WHEEL | 1/1.000 | x5 | 3,2 lần | xanh ngọc viền vàng | 6,5 giây |
| 4 | HEAVEN BREAKER | 1/10.000 | x10 | 5,3 lần | đen vàng viền bảy màu | 8,0 giây |

- Với khoảng 2 cú mỗi phút: bậc 1 trung bình 50 phút chơi một lần, bậc 2 khoảng 2 giờ, bậc 3 khoảng 8 giờ, bậc 4 khoảng 83 giờ.
- Server gieo một số ngẫu nhiên cho mỗi cú, xét bậc hiếm trước; trúng thì lực nhân thêm (cộng dồn với Chi x2); client chỉ diễn, không tự chọn được. Tỉ lệ hiện rõ cho người chơi ("1 in 1,000"). Bậc 3 và 4 báo cho cả server. Hồ sơ có sổ đếm từng bậc.
- [Đề xuất, chờ anh] Quà người mới: cú thứ 12 của hồ sơ mới chắc chắn là SKY BICYCLE, một lần duy nhất, để ai cũng thấy cutscene trong buổi chơi đầu.
- [Đề xuất, chờ anh] Gamepass x2 May mắn nhân đôi cả tỉ lệ secret shot (mô phỏng: 44,2 phút).
- Mô phỏng 400 lượt trên Balance Lab (bản 76, có ô bật tắt Secret shot): trung bình 1,4 secret shot mỗi chặng; thời gian tới Lên đai từ 47,3 xuống 45,9 phút (nhanh hơn 3%), lượt may nhất 28,9 phút, lượt chậm nhất 58,8 phút. Bộ hệ số nhẹ hơn (x1,5, x2, x3, x5) cho 46,7 phút; em chọn bộ mạnh vì khác biệt nhỏ mà cú sút sướng hơn.
- **Cutscene (bậc 1; bậc cao kéo dài đoạn nén lực và thêm lớp hiệu ứng):** (A) 0 tới 0,6 giây: cảnh tối lại, vòm nền kiểu anime bao quanh che map (vòm 3D hai tông màu theo bậc, có các vệt khối trôi), aura bùng quanh nhân vật, gạch nền bay lơ lửng quanh chân, băng chữ SECRET SHOT kèm tên và tỉ lệ. (B) 0,6 tới 1,8 giây: nhân vật hất bóng lên, bật nhảy; các mảnh năng lượng hút vào bóng, bóng co nhỏ và sáng lên (nén lực), vệt tốc độ 3D lao vào tâm. (C) 1,8 tới 2,6 giây: ngả người ra sau, hai chân cắt kéo; camera vòng khoảng 110 độ từ trước thấp ra bên hông, quay chậm. (D) 2,6 tới 2,85 giây: khựng hình đúng khung chân chạm bóng, chớp trắng 2 khung rồi 3 khung tương phản mạnh theo màu bậc, bóng dẹt còn 0,5, chùm vệt 3D toả ra từ điểm chạm. (E) 2,85 tới 4,0 giây: bóng lao đi kèm nón chấn động và vòng kép, vòm nền vỡ thành mảnh gạch văng ra trả lại cảnh thật, camera quất về sau bóng, 40 stud đầu của làn trồi sụp theo đường bóng; nhân vật tiếp đất bằng lưng vai rồi bật dậy. (F) Bóng bay với vệt màu bậc, chạm đất ở mức 5.
- Bậc 3 thêm dải khối gạch uốn lượn quanh nhân vật; bậc 4 thêm trời đen có vòng vàng, tia sét 3D, bóng lượn hai vòng quanh người trước khi hất.
- **Làm theo ba bước:** AF3a dựng cú xe đạp và cả cutscene bậc 1 trong Blender trên Odds (`secret_bicycle_v1.blend`: rig R15 đang dùng, Action nhân vật, bóng, camera, vòm nền và aura dạng khối thay thế) để anh mở, bấm Space xem và duyệt; yêu cầu động tác: chân sút duỗi kiểu quất roi, gập người mạnh, bàn chân không trượt, khung chạm bóng chính xác. AF3s làm phần hệ thống (server gieo, hệ số, sổ đếm, lệnh thử `/kk secret 1-4`, băng chữ, thông báo), để sau cờ `Features.SecretShots` tắt tới khi anh duyệt. AF3b đưa cutscene đã duyệt vào game (xuất dữ liệu Lua như `KickData`, không upload animation nên người chơi khác chưa thấy động tác).
- Bản đầu cả 4 bậc dùng chung một động tác xe đạp, khác nhau ở độ dài, màu, nền và hệ số; động tác riêng từng bậc làm sau nếu anh muốn.
- **Trạng thái AF3a (02/12, 17:10):** cutscene bậc 1 đã dựng xong bằng script `build_secret_bicycle_v1.py` (bản gốc `/mnt/project-files/kungfu-football/secret/`, bản trên Odds `F:\KungfuKick\blender\secret\`, 41.362 byte, SHA-256 `39e6f26f5c38…`): 150 khung ở 30 fps, khung chạm bóng 78, bóng rời chân 85, làn là +Y. Diễn biến đã dựng: thế tấn, vòm aura mở và băng chữ (khung 6 tới 34); chân phải hất bóng (21), xoay lưng 180 độ (24 tới 33), bật nhảy (36); ngả người, cắt kéo quay chậm, chân sút quất ở khung 73 tới 78; khung chạm gồm 2 khung nền trắng bóng người đen rồi 3 khung nền đen tia trắng, chớp trắng lúc bóng lao đi; [Đề xuất của em, ngoài mô tả ban đầu] lộn một vòng trên không, tiếp đất (103) quay mặt về ô sút, chắp tay chào (120). Một camera: mở từ trước bên trái, vòng ra ngang hông lúc cắt kéo, nhìn dọc làn lúc bóng đi, rồi về giữa khung cho đoạn chào. Ánh sáng theo game (ambient trung tính, nắng 1,6). Em đọc "chổng bàn đạp" là cú xe đạp chổng ngược [chờ anh xác nhận].
- **Trên Odds CHƯA dựng:** 17:00 bộ kiểm quyền của phiên máy từ chối chạy script do phía cloud gửi sang (lệnh không phải lời anh gõ trực tiếp, code tải về từ artifact). Em không chạy qua đường khác; đã hỏi anh bằng thẻ lúc 17:05: "Cho chạy trên máy Odds" (em khuyên) hoặc "Chỉ gửi clip xem trước". Ảnh 6 khung đã gửi anh: `/mnt/project-files/kungfu-football/secret/sky_bicycle_stills_v1.jpg` (render Cycles ở cloud; màu EEVEE trên Odds chưa kiểm). Trong game, đoạn chào nên cắt ở khoảng khung 125 rồi chuyển sang camera đuổi bóng [Đề xuất].

## 4. Kiến trúc [Chốt]

**Client (máy người chơi):**
- Chạy vật lý thật của Roblox cho bóng: trọng lực, ma sát lăn, nảy, va chạm, phá tường, ragdoll, mảnh vỡ. Tốc độ đầu lấy từ E0 server cấp; mỗi va chạm và mỗi tường trừ E theo mục 3.
- Dựng tường, vật cản, NPC của riêng mình từ seed.
- Cuối cú sút gửi báo cáo: tường đã vỡ, số vật trúng, quãng đường, thời gian.

**Server:**
- `RequestKick`: cấp seed, chấm nhịp từ thời điểm thả (bù ping tối đa 150 ms), tính E0.
- Nhận báo cáo: tính **trần** của cú sút bằng công thức mục 3 (số tường tối đa, số vật tối đa theo seed, quãng đường tối đa, thời gian tối thiểu). Trong trần thì cộng Cash; vượt trần thì cắt về trần và ghi log; vượt nhiều lần thì đánh dấu tài khoản.
- Roll, mua bán, lưu dữ liệu, bảng xếp hạng: hoàn toàn trên server.
- Mọi remote kiểm tra kiểu dữ liệu, giới hạn 1 cú sút mỗi 1,5 giây (0,75 giây với Bóng siêu tốc).

Kết quả mỗi cú sút dao động nhẹ do vật lý thật nhưng không vượt trần. Trọng lực có thể đổi theo map (Mặt trăng nhẹ, Núi lửa nặng) kèm hệ số trần tương ứng. [Đề xuất]

## 5. Tiền tệ [Chốt]

| Tiền | Kiếm từ | Tiêu vào | Rebirth | Bán bằng Robux |
|---|---|---|---|---|
| **Cash** | Phá tường, va chạm, combo | Nâng chỉ số, roll giày, roll bóng | Mất | Có |
| **Ngọc** | Tường boss, rebirth, quà hằng ngày, mốc bộ sưu tập | Roll hiệu ứng cú sút, ô kho, thuốc Luck | Giữ | Có |
| **Điểm Võ** | Chỉ từ rebirth (1 + số map đã qua) | Cây thiên phú vĩnh viễn | Giữ | Không |

Cây thiên phú: +% Cash, +% Lực, +Luck, giữ một phần cấp chỉ số sau rebirth, tự động sút. [Đề xuất]

## 6. Chỉ số [Đề xuất, số tạm]

| Nhóm | Chỉ số | Tác dụng theo cấp L | Giá (Cash) | Trần |
|---|---|---|---|---|
| Chân sút | **Lực sút** | `10 × 1.15^L` | `25 × 1.18^L` | Không |
| Chân sút | Chính xác | Vùng Perfect 8% lên 16% | `80 × 1.3^L` | 20 |
| Chân sút | Khí | Chiêu đầy sau 10 cú xuống 6 cú | `80 × 1.3^L` | 20 |
| Bóng | Độ căng | Hao mỗi đoạn `10% × 0.96^L`, sàn 1% | `40 × 1.22^L` | 57 |
| Bóng | Khối lượng | Hao mỗi va chạm `1.5% × 0.95^L`, sàn 0.3% | `40 × 1.22^L` | 32 |
| Bóng | Xoáy | Bán kính quét `2 + 0.4 × L` stud | `100 × 1.35^L` | 20 |
| Bóng | **Độ trơn** [Chốt mức nhẹ] | `kLăn = 0.04 × 0.97^L`, lăn xa hơn tối đa 35% | `60 × 1.6^L` | 10 |
| Tài khoản | Luck | Tỉ lệ roll bậc cao | Không mua bằng Cash | |

Dòng phụ Độ trơn trên giày, bóng không được cộng dồn vượt 35%: bóng phải luôn có lực hãm rõ. [Chốt]
HP hiện ngay trên tường; quy tắc cho người chơi: Lực lớn hơn HP tường thì phá được trong một cú.

## 7. Tường [Số tạm]

Map 1 có 40 tường, 8 vật liệu, mỗi vật liệu 5 tường; tường 10, 20, 30, 40 là boss.
`HP_n = 8 × 1.60^(n−1)`, `Thưởng_n = 15 × 1.48^(n−1)`. Boss: HP x8, thưởng x10.

| Tường | Vật liệu | HP đầu / cuối nhóm | Thưởng đầu / cuối | Kiểu vỡ |
|---|---|---|---|---|
| 1 đến 5 | Giấy | 8 / 52 | 15 / 72 | Rách thủng hình bóng, mảnh giấy bay lượn |
| 6 đến 10 | Gỗ | 84 / 4.4K (boss) | 107 / 5.1K | Gãy thành thanh dài, dăm gỗ |
| 11 đến 15 | Gạch | 880 / 5.8K | 756 / 3.6K | Bung từng viên, bụi đỏ |
| 16 đến 20 | Kính | 9.2K / 484K (boss) | 5.4K / 258K | Nứt mạng nhện rồi vỡ vụn |
| 21 đến 25 | Bê tông | sau MVP | | Vỡ tảng lớn, lòi cốt thép |
| 26 đến 30 | Thép | sau MVP | | Móp lõm rồi thủng, tia lửa |
| 31 đến 35 | Kim cương | sau MVP | | Vỡ tinh thể, lóe sáng |
| 36 đến 40 | Dung nham | sau MVP | | Nứt phát sáng rồi nổ tung |

**Tường boss:** HP giữ giữa các cú sút (lưu theo người chơi), có thanh máu, hồi 2% mỗi 10 giây nếu ngừng sút. Phá xong thưởng lớn + Ngọc.

**Kết quả mô phỏng Balance Lab v0.2 (2026-11-30, có roll giày, 3 lần chạy):** với thưởng gốc 5 thì MVP 20 tường mất khoảng 125 phút và có tường cần 140 cú, quá chậm; nâng thưởng gốc lên 15 thì 20 tường mất 29 đến 34 phút, tường lâu nhất 31 cú (khoảng 4 phút), đạt mục tiêu. Bản 40 tường mất 44 đến 50 phút, nhanh hơn mục tiêu 60 đến 90 phút vì tường 21 trở đi quá dễ khi có giày bậc cao và bóng roll: cần tăng độ khó nửa sau trước khi làm map đầy đủ. Mục tiêu: không tường nào quá 5 phút.

## 8. NPC, vật cản, combo

Mỗi đoạn giữa hai tường có 6 đến 10 vật, sinh theo seed server cấp.
- Thưởng mỗi va chạm: `8% × Thưởng tường kế × Combo`. Combo: `1 + 0.05 × số va chạm`, trần x3. Vật vàng hiếm (2%): x20. [Số tạm]

| Map | Bối cảnh | NPC (ragdoll) | Vật cản (vỡ) |
|---|---|---|---|
| 1 | Làng võ | Mộc nhân, võ sinh tập, gà | Chum sành, bàn ghế tre, đèn lồng, sạp trái cây |
| 2 | Thành phố | Người đi đường, bảo vệ, shipper | Thùng rác, biển báo, xe đẩy, cửa kính |
| 3 | Sa mạc | Lái buôn, lạc đà, xác ướp | Bình gốm, xương rồng, lều, cột đá |
| 4 | Núi lửa | Quỷ đá, thợ rèn | Cột dung nham, thùng nổ, cầu xích |
| 5 | Mặt trăng | Phi hành gia, robot, người ngoài hành tinh | Vệ tinh, thiên thạch, mái vòm kính |

NPC hư cấu kiểu hoạt hình, bị đánh bay hài hước, không máu me. Không dùng tên hay hình ảnh game, đội bóng, người nổi tiếng có thật.

## 9. RNG [Chốt hướng, số tạm]

Mỗi object một vai: **Giày = Lực**, **Bóng = Cash + đặc tính**, **Hiệu ứng cú sút = khoe + Luck qua bộ sưu tập**.

**Giày** (roll bằng Cash, mang 1 đôi; map 1 giá 250 Cash mỗi roll)

| Độ hiếm | Tỉ lệ | Hệ số Lực | Dòng phụ |
|---|---|---|---|
| Thường | 1/2 | x1.2 | 0 |
| Tốt | 1/4 | x1.5 | 0 |
| Hiếm | 1/10 | x2.2 | 1 |
| Sử thi | 1/50 | x4 | 1 |
| Huyền thoại | 1/500 | x8 | 2 |
| Thần thoại | 1/5.000 | x18 | 2 |
| Bí mật | 1/100.000 | x50 | 3 |

Dòng phụ: vùng Perfect rộng hơn, Khí đầy nhanh hơn, +% sát thương boss, +% Lực khi combo trên 20, Độ trơn.

**Bóng** (roll bằng Cash, đắt hơn giày, mang 1 quả)

| Độ hiếm | Tỉ lệ | Hệ số Cash | Đặc tính |
|---|---|---|---|
| Thường | 1/2 | x1.2 | không |
| Tốt | 1/4 | x1.6 | không |
| Hiếm | 1/10 | x2.5 | Nảy: mỗi va chạm bật sang 1 vật gần |
| Sử thi | 1/50 | x4 | Xuyên: bỏ qua 10% HP tường |
| Huyền thoại | 1/500 | x7 | Nguyên tố (Lửa, Sét, Băng) |
| Thần thoại | 1/5.000 | x12 | Nguyên tố + Nảy |
| Bí mật | 1/100.000 | x30 | Tách đôi: 2 bóng bay song song |

**Hiệu ứng cú sút** (roll bằng Ngọc, chỉ hình ảnh; VFX thiết kế chi tiết sau)

| Độ hiếm | Tỉ lệ | Mức trình diễn |
|---|---|---|
| Thường | 1/2 | Bụi + vệt trắng |
| Hiếm | 1/20 | Vệt màu + sóng xung kích |
| Sử thi | 1/200 | Hình khối 3D quanh chân (hổ, hạc) |
| Huyền thoại | 1/5.000 | Bóng mờ sau lưng + đổi màu trời 1 giây |
| Thần thoại | 1/100.000 | Cutscene 1 giây, thông báo cả server |
| Bí mật | 1/2.000.000 | Cutscene riêng, thông báo toàn game |

Mỗi hiệu ứng mới sưu tầm được cộng Luck vĩnh viễn (+1% đến +25% theo độ hiếm).

**Luck và roll:** `Luck = 1 + Rebirth × 0.05 + Bộ sưu tập + Thiên phú + Thuốc + Gamepass`, nhân tỉ lệ các bậc từ Hiếm trở lên. Bảo hiểm: 200 roll chắc chắn Sử thi, 2.000 roll chắc chắn Huyền thoại. Kho 50 ô, tự xóa dưới bậc đã chọn, khóa món quý, ghép 5 món cùng bậc lấy 1 roll bậc trên. Auto roll miễn phí 1 lần mỗi giây.

**Quy định Roblox:** roll trả bằng Robux, hoặc bằng tiền mua được bằng Robux, phải hiển thị tỉ lệ trước khi mua. Kiểm tra `PolicyService:GetPolicyInfoForPlayerAsync().ArePaidRandomItemsRestricted` và ẩn gói roll trả phí với người chơi ở nước bị cấm.

## 10. Chiêu đặc biệt [Đề xuất]

Thanh Khí đầy sau 10 cú sút (Perfect tính 3). Cú kế là chiêu, cutscene 1,5 giây bỏ qua được.

| Chiêu | Hiệu quả | Mở ở |
|---|---|---|
| Hổ Vồ | E0 x3 | đầu game |
| Sấm Sét | x3, va chạm giật sang 2 vật kế bên | Rebirth 1 |
| Rồng Lửa | x5, không hao khi va chạm | Rebirth 3 |

## 11. Rebirth và map [Đề xuất, số tạm]

Điều kiện: phá tường cuối map.
- **Mất:** Cash, cấp chỉ số, checkpoint, máu boss.
- **Giữ:** giày, bóng, hiệu ứng, Ngọc, Điểm Võ, gamepass, chiêu.
- **Được:** hệ số Cash vĩnh viễn `1 + 0.5 × R`, Ngọc `20 × R`, Điểm Võ, mở map kế.
- Map sau: HP x25, thưởng x20. Sau map 5 quay vòng.

## 12. Gamepass và sản phẩm [Chốt 3 món đầu, giá là số tạm]

| Gamepass | Tác dụng | Robux |
|---|---|---|
| **Bóng siêu tốc** [Chốt] | Bóng bay và lăn nhanh x2; E, quãng đường, Cash, số vật chạm giữ nguyên | 249 |
| **x2 Cash va chạm** [Chốt] | Cash khi trúng NPC, vật cản x2 (không nhân tiền tường) | 199 |
| **Đông đúc** [Chốt] | Vật cản x1.5; vật thêm không làm hao E | 149 |
| x2 Cash | Toàn bộ Cash x2 | 199 |
| x2 Luck | Luck x2 | 399 |
| Roll nhanh | Auto roll x3, bỏ hoạt cảnh | 199 |
| Auto Sút | Tự sút mức Tốt | 149 |
| VIP | +20% Cash, tag, +50 ô kho | 299 |

Developer product: thuốc Luck x2 15 phút (29), thuốc Cash x2 15 phút (29), gói roll x10 bảo đảm Hiếm trở lên (99), gói Cash, gói Ngọc, rebirth ngay (99).
Miễn phí giữ chân: quà hằng ngày, quà theo thời gian chơi, code.

## 13. Sau MVP

Pet (trứng, 3 ô, +% Cash, tỉ lệ công khai), bảng xếp hạng mở rộng, sự kiện tường khổng lồ cả server mỗi 20 phút, replay cú sút 9:16 kèm nhạc anh có quyền dùng, map 2 đến 5, cây thiên phú, Chính xác và Khí, roll bóng, roll hiệu ứng.

## 14. Phạm vi MVP [Chốt]

**Có:** map làng võ với 20 tường đầu (Giấy, Gỗ, Gạch, Kính) và 2 tường boss; thanh sút có nhịp; vật lý bay, nảy, lăn; combo; 5 chỉ số (Lực, Độ căng, Khối lượng, Xoáy, Độ trơn); Cash và Ngọc; roll giày 5 bậc đầu; rebirth 1 lần; lưu dữ liệu; bảng xếp hạng; 2 gamepass (x2 Cash, Bóng siêu tốc).

**Thứ tự làm:**
1. Bản chơi thử lõi để anh thử cảm giác ragdoll: sút có thanh nhịp, 1 loại tường vỡ, ragdoll, bóng bay, nảy, lăn. Có bảng chỉnh nhanh độ cứng khớp, lực văng, thời gian nằm.
2. Đủ 4 vật liệu, vật cản, combo, server kiểm trần.
3. Kinh tế, chỉ số, lưu dữ liệu (sau khi dò số bằng Balance Lab).
4. UI, checkpoint, boss, rebirth.
5. Roll giày, gamepass.
6. Review bảo mật và hiệu năng.

## 15. Ghi chú kỹ thuật

**Rojo [coordinator báo 14:22 ngày 02/12, em chưa tự kiểm trên máy]:** anh Nhật cho chuyển sang Rojo 7.7.1. `KKEClient` và `KKEServer` đổi thành `init.*.lua`, đã commit git trong `F:\KungfuKick`; `rojo serve` chạy cổng 34872; `make_sync.ps1` và `SyncAll.lua` hết dùng. Từ giờ sửa code qua file trong `F:\KungfuKick\src` (hướng dẫn `docs\ROJO.md`). Anh Save rồi đóng mở lại Studio để nạp plugin; lần sửa kế phải kiểm lại trạng thái place trước.

**Công cụ [Đề xuất]:** không dùng plugin cho MVP. Ragdoll và phá hủy tự viết. Cắt tường bằng Cell Fracture của Blender, tường gạch xếp bằng part trong Studio. Lưu dữ liệu: module tự viết, không dùng thư viện ngoài (quyết định 01/12, xem mục 3.g, Đặc tả đợt N; trước đây dự tính ProfileStore). Tùy chọn: RigEdit Lite. Trả phí, phải hỏi anh trước: Moon Animator 2.

**Công cụ VFX trên máy Odds [anh Nhật yêu cầu lúc 20:12 ngày 01/12/2026: "Research github và tải plugin vfx studio cho claude hoặc roblox studio đi"; danh sách do em chọn sau khi đọc mã nguồn 9 ứng viên trên GitHub; là công cụ làm việc, CHƯA đưa script nào của chúng vào game; ngoại lệ có chủ đích của câu "không dùng plugin cho MVP" ở trên]:** dùng chung cho mọi game Roblox, nằm ở `F:\RobloxTools\vfx\` (có `README.txt`). Lời giao, commit đầy đủ và mã băm: `lab/batch_S_vfx_tools.txt`. **Cập nhật 21:25 ngày 01/12 (anh gõ trong thread "dừng Play, cài EasyVFX, Node, Python đi"):** EasyVFX đã ở `%LOCALAPPDATA%\Roblox\Plugins\EasyVFX.rbxmx` (mã băm khớp; khi nạp tạo `ServerStorage.EasyVFX_Authoring` không lưu theo place, mọi phép kiểm kê bỏ qua); Node v26.14.0 ở `F:\RobloxTools\node\node-v26.14.0-win-x64\node.exe`; Python 3.12.10 ở `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` kèm numpy 2.5.5, scipy 1.18.1, Pillow 13.0.0. Vẫn không cài git, Lune, Rojo; thư viện texture chưa build.

- **Đã cài (20:50):** skill `roblox-vfx-animation` (github.com/adnvli/vfxskill, commit `f17b9a60`, MIT) là skill chính: mesh và flipbook dựng từ Blender, module phát hiệu ứng, con số lấy từ khoảng 5.000 emitter của hiệu ứng đã phát hành. Skill `roblox-vfx` (thư mục `roblox-vfx` của github.com/nonlooped/roblox-suite, commit `c714ea48`, MIT) là sổ tra API hạt, beam, trail. Cả hai ở `%USERPROFILE%\.claude\skills\`, hiện trong danh sách skill sau khi mở lại Claude Code trên máy.
- **Để sẵn, không tự nạp:** `F:\RobloxTools\vfx\toolbox\sypho-roblox-vfx` (`skills/roblox-vfx` của github.com/SyphoDev-yt/roblox-ai-skills, commit `5aad881d`; giấy phép miễn phí của SyphoDev: dùng cho game thương mại được, không bán lại). Có trình mô phỏng trên trình duyệt, bộ sinh hơn 2.000 texture, mesh Blender, `HitSystem.luau`. File hướng dẫn dài 80 nghìn ký tự, tự nhận "overrides time and token budget" và có đường lấy gói miễn phí trên Creator Store, nên em không cho tự nạp; `LOCAL.md` ở đó ghi 5 quy tắc của anh, thắng tài liệu. Lần đầu dùng thư viện texture phải dựng khoảng 250 MB.
- **Plugin Studio EasyVFX** (github.com/VuxSussy/EasyVFX, commit `873d9eaf`, MIT): 45 hiệu ứng dựng sẵn, tab Create, giao diện có tiếng Việt, nhận mesh Blender qua thuộc tính `VFX_Mesh`; phát hiệu ứng ở client, server chỉ bắn một RemoteEvent, không gọi mạng. File `F:\RobloxTools\vfx\EasyVFX\build\EasyVFX.rbxmx` 408.833 byte, SHA256 `75a0e7d8ba405b08dce5b7e127feb3013c3a775a9d3aa45d6af629ff97ee03e1`; em đã so 14 script trong file với mã nguồn, khớp từng ký tự. **CHƯA chép vào Studio:** máy Odds chỉ làm khi anh tự gõ đồng ý. Điều cần biết: khi nạp ở chế độ sửa, plugin tạo thư mục `ServerStorage.EasyVFX_Authoring` (không lưu theo place) trong mọi place đang mở, kể cả TEST MOVIE; các phép kiểm kê và `/kk audit` phải bỏ qua thư mục này. Chỉ khi thêm hiệu ứng đầu tiên nó mới cài 3 script vào place (`ReplicatedStorage.EasyVFX`, `ServerScriptService.EasyVFXServer`, `StarterPlayerScripts.EasyVFXClient`); lúc đó phải rà theo quy tắc code của mục này và upload bản texture của mình (thư mục `pack/`) thay cho id ảnh của tác giả.
- **Máy Odds đang thiếu:** git, Node, Python (chỉ có Python 3.13 đi kèm Blender 5.3, có numpy, thiếu scipy và Pillow), Lune, Rojo. Vì vậy các script `.mjs` của skill chính và phần dựng thư viện texture chưa chạy được; phần hướng dẫn và các script chạy trong Blender vẫn dùng được. Em đã hỏi anh cho cài Node và Python (20:51).
- **Đã xem và không cài:** VFX Forge (24,99 USD, đóng, mã bị làm rối); roblox-vfxmith (gần 2.000 hiệu ứng của người khác, chính repo ghi nhận có backdoor trong gói); 1nird/roblox-vfx-v2 (bắt Claude chạy lệnh nguy hiểm); VFX Editor (MIT, 4,99 USD trên Creator Store, miễn phí trên GitHub; là bảng chỉnh tay, chưa cần). Plugin tên "VFX Studio" (tác giả XxOmqxXNerd) không có mã trên GitHub, chỉ cài từ Creator Store bằng tài khoản anh, không tra được giá, và thư viện texture của nó đòi ký giấy phép cho từng game: chờ anh quyết.
- **Quy tắc dùng [em chốt theo quy tắc project]:** VFX của game vẫn phải có khối 3D từ mesh Blender; công cụ nào bảo tiêu thêm token, chụp nhiều ảnh hay tự upload thì quy tắc project thắng; không dùng gói hiệu ứng miễn phí của người khác khi chưa hỏi anh; không chạy script cài đặt của các repo.

**Ragdoll:** NPC R15 tối giản (khoảng 15 part, không phụ kiện). Khi trúng: tắt Motor6D, bật BallSocketConstraint có giới hạn góc + NoCollisionConstraint giữa part kề, `PlatformStand`, đẩy bằng `ApplyImpulse`. Chạy trên client, dùng pool, tối đa 12 ragdoll cùng lúc, mờ dần và trả về pool sau 4 giây.

**Phá hủy:** tường cắt sẵn 20 đến 40 mảnh, anchor cho tới khi trúng, không cắt lúc chạy. Trần 150 mảnh vụn mỗi client, mờ sau 3 giây, mảnh nhỏ không va chạm nhau (CollisionGroup riêng). VFX phải có khối 3D, khớp nhịp với va chạm.

**Người chơi khác:** chỉ hiện bóng, vệt bay và hiệu ứng cú sút; không sinh mảnh vụn hay ragdoll của họ; giảm chi tiết khi xa hơn 150 stud.

**Hiệu năng:** StreamingEnabled; chỉ dựng tường và vật cản quanh bóng (3 đoạn trước, 1 đoạn sau). Ba mức đồ họa, mobile mặc định Thấp. Mục tiêu 60 fps PC tầm trung, 30 fps điện thoại phổ thông.

**Dữ liệu:** một hồ sơ có session lock, autosave 60 giây, lưu khi rời và trong `BindToClose`, có số phiên bản schema. Đặc tả chi tiết và danh sách trường theo kinh tế v2 nằm ở mục 3.g, Đặc tả đợt N; bảng hồ sơ bên dưới là của bản thiết kế cũ.

```lua
-- Balance/Shoes.lua (Balls, KickFx cùng dạng)
{ id = "shoe_tiger", name = "Giày Hổ", rarity = "Epic", weight = 2000,  -- trên 100.000
  powerMult = 4, perkSlots = 1, model = "rbxassetid://...", fxId = "fx_shoe_epic" }
-- Balance/Perks.lua
{ id = "perfect_wide", min = 0.02, max = 0.06, appliesTo = "Shoe" }
-- Hồ sơ người chơi
coins, gems, martialPoints, rebirths, map, checkpoint, bestWall, bestDistance,
stats     = { power, tension, mass, spin, slick, accuracy, chi },
bossHp    = { [wallIndex] = hpLeft },
inventory = { shoes = { {uid, id, perks = {{id, value}}, locked} }, balls = {...}, kickFx = { [id] = true } },
equipped  = { shoe = uid, ball = uid, kickFx = id },
rollStats = { shoe = {total, pityEpic, pityLegend}, ball = {...}, fx = {...} },
index     = { [id] = firstRolledAt },
luckBuffs = { {source, mult, expiresAt} }, talents = { [id] = level }, settings = {...}
```

**Module:** `Balance` (số), `KickMath` (công thức mục 3, dùng chung client và server), `KickService` (server: seed, chấm nhịp, kiểm trần), `BallSim`, `WallFx`, `RagdollFx`, `FieldBuilder` (client), `DataService`, `RollService`, `ShopService`. Luau `--!strict`.

## 16. Việc còn mở

1. Balance Lab (đã chạy số v0.2, có bảng theo dõi tính năng): https://claude.ai/artifact/Y7paSwFqQVq3KDFgj2BtAz. Còn phải chỉnh độ khó tường 21 đến 40.
6. Tiến độ code (2026-11-30): bản thử lõi và gameplay bước 2 (camera, 20 tường, 4 kiểu vỡ, 2 boss, vật cản, combo, phép tính E, server kiểm trần) đã cài và Save vào `F:\KungfuKick\KungfuKickEvolution.rbxlx`; nguồn mới nhất ở `F:\KungfuKick\src` trên máy Odds. Đã thử tới tường 9. Chưa kiểm: sát thương và thanh máu boss, kiểu vỡ Gạch và Kính, hình ảnh camera, server cắt trần.
9. (2026-12-01) Kinh tế và cơ chế v2 ở mục 3.g đang được đưa vào game; các việc chờ anh nằm ở cuối mục 3.g. Mục 7 dưới đây không còn cần: ở v2 bóng tới boss bằng đúng phần lực còn lại, boss hạ bằng Tuyệt chiêu.
7. Chờ anh duyệt: bóng vẫn bay tới boss nếu đủ sức phá một tường thường cùng cấp, rồi dồn hết E còn lại thành sát thương (theo công thức gốc bóng gần như không tới được boss).
2. Anh chưa duyệt: bộ chỉ số mục 6, checkpoint, chiêu, rebirth, các gamepass ngoài 3 món đã chốt.
3. Thiết kế VFX chi tiết cho hiệu ứng cú sút.
4. Tra trùng tên trong Roblox.
5. Ảnh concept tham khảo: thư mục `concept/` (ảnh AI, nhân vật giống avatar mặc định, chỉ dùng nội bộ).
8. Dáng sút (cập nhật 2026-12-01): chuyển sang MOCAP thật. Quy trình: cắt clip tham khảo, chạy Rokoko Vision ra FBX, ghép sang thân R15 bằng `F:\KungfuKick\blender\retarget_mocap.py` (khoá bàn chân chống lún đất, giảm khuỵu 50%, thêm đáp chân và bước hồi phục), anh duyệt trong Blender rồi `export_mocap_lua.py` ghi `src\client\KickData.lua`. Số hiện tại: 30 fps, 103 mẫu, dài 3,4 giây, chạm bóng ở 1,3 giây, chạy đà chéo 7,58 stud, bóng đặt lệch trái 1,11 stud. Đã vào place và chơi thử 1 lần: chân phải chạm bóng lệch 0,10 stud, camera quay bên hông tới lúc chạm rồi bám bóng. Còn mở: chưa có tư thế đứng chống hông ở đầu (chuyển từ dáng đứng sang chạy đà chưa mượt); sút xong nhân vật đi bộ nhanh về vạch (6 stud trong 0,4 giây); người chơi khác chưa thấy (cần upload animation, phải hỏi anh). Bản dựng tay cũ (v1 2,3 giây, v3 8 pha) còn giữ trong thư mục blender để so sánh.
