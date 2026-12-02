# AD1 brief (coordinator note received 2026-12-02T05:47:45Z, copied verbatim)

ĐỢT AD1: 13 ĐIỂM ANH NHẬT NOTE SAU KHI CHƠI THỬ (12:40 ngày 02/12, kèm 13 ảnh em đã xem và tả lại bên dưới), Kungfu Kick Evolution. Làm đủ 13 điểm trong một mạch, báo MỘT lần khi xong. Chỗ nào đặc tả chưa đủ thì tự chọn hợp lý và ghi vào báo cáo.

BƯỚC 0: chép nguyên văn tin này vào F:\KungfuKick\docs\AD1_spec.md, đọc lại trước mỗi nhóm việc. Ghi tiến độ vào F:\KungfuKick\docs\AD1_log.md.

LUẬT (giữ nguyên): chỉ place KUNGFU KICK (PlaceId 139201773593979), kiểm trước khi ghi, không động vào Frogloria. KHÔNG Save, KHÔNG Publish, KHÔNG đổi Game Settings (Max Players để anh tự đặt); không dừng Play do anh bật. Sao lưu trước: F:\KungfuKick\backup\src_v3t_20261202. Hình làm ở Blender (kk3_kit.py, style v1.1), không dựng block Roblox; upload được, không upload animation; giữ id cũ. Chữ game và tên biến tiếng Anh. Server-authoritative: remote mới phải kiểm kiểu, khoảng cách, quyền sở hữu, tần suất. Mỗi món tối đa 2 vòng tự sửa; cả đợt tối đa 6 ảnh. Không đổi con số kinh tế nào.

NGUYÊN VĂN ANH NHẬT VÀ ĐẶC TẢ

1. "Các cầu thủ đã vào slot sân rồi thì ko cần hiện ở số này nữa, đây là chỗ để hiện các cầu thủ sau khi sân đã full và nó hiện ở đây, thêm cả BAG trong đó chứa cầu thủ mà mình nhặt được, equip rồi thì để là equipped và có màu đã equppied cho dễ phát hiện" (ảnh: thanh 11 ô dưới đáy HUD, ô 1 có cầu thủ và "$0.75/s", ô 4 ghi "$400", ô 5 tới 11 khoá).
   - Thanh dưới đáy KHÔNG hiện cầu thủ đang ở trên sân, không hiện ô khoá hay giá mở ô nữa. Nó chỉ hiện cầu thủ đang ở ngoài sân (ghế dự bị), tối đa 9 ô đánh số 1 tới 9; không có ai thì ẩn cả thanh. Bấm một cầu thủ trên thanh: còn ô trống trên sân thì cho ra sân; sân đầy thì mở BAG ở chế độ đổi người.
   - Thêm nút BAG trên HUD (có huy hiệu tổng số cầu thủ). BAG là lưới mọi cầu thủ mình có (trên sân và dự bị): thẻ có chân dung, tên, màu độ hiếm, $/s. Cầu thủ đang ở trên sân có dải "EQUIPPED" và viền xanh lá #5CFF7A, nền thẻ ngả xanh nhạt; cầu thủ dự bị có nút EQUIP; bấm thẻ EQUIPPED thì có UNEQUIP. Giữ trong BAG hai nút đã có: mở ô kế ("UNLOCK SLOT N · $giá") và xếp mạnh nhất ("EQUIP BEST"), cùng dòng "ON PITCH a/11 · BAG b/16". BAG thay cho bảng Team cũ (một bảng, không để hai bảng trùng việc); dùng lại remote và kiểm tra server của Team.

2. "Mặt sân có 1 vài chỗ bị lỗi" (ảnh nhìn từ trên xuống làn và ảnh lúc bóng bay: mặt cỏ làn bị hở từng dải ngang, nhìn xuyên thấy nền trời xanh; qua lỗ hở còn thấy một mẫu sân mini nằm bên dưới).
   - Vá hết lỗ hở mặt cỏ dọc cả làn (các đoạn cỏ không liền nhau), kể cả đoạn giữa các cổng vùng đầu. Kiểm bằng raycast thẳng xuống mỗi 5 stud dọc cả làn ở x = -50, 0, 50: không được trượt. Mẫu (template) để dưới map thì dời vào ReplicatedStorage hoặc ServerStorage, không để nhìn thấy.

3. "Phần Farthest mark ko cần, mấy cái phía trên đó bỏ hết đi" (ảnh: cụm trên giữa màn hình gồm chữ "FARTHEST MARK 1/20", thanh 20 ô, dòng "BEST 108 m · Next: Mark 2 at 135 m · The Wall at 20,577 m").
   - Bỏ cả cụm đó. Lúc bóng bay cũng bỏ khung "MARKS PASSED: n" ở trên. Giữ số mét to và thanh tới mốc kế ở phía dưới lúc bóng bay.

4. "Lúc đứng vào slot để đá, a muốn nhân vật đứng cố định vào vị trí thay vì vẫn di chuyển được, và đè chuột để hold shoot thay vì bấm F." và 9. "khung sút nhỏ lại đi, ngay chỗ mua upgrade đi ra cái vướng lun cái chỗ sút" (ảnh: Kick Zone ô cam vàng trải rất rộng trước làn).
   - Thu Kick Zone thành một tấm nhỏ khoảng 34 x 6 stud, mép trước vẫn sát vạch đầu làn, tâm x = 0. Trên tấm có 5 chỗ sút cách nhau 7 stud (x = -14, -7, 0, 7, 14), mỗi chỗ một viền neon trắng chạy vòng bán kính 2 (đúng vùng kích hoạt, chung số config). Đi ngang qua tấm mà không vào vòng thì KHÔNG vào thế sút. Viền neon quanh cả khung cũ bỏ, thay bằng vạch phấn.
   - Vào một vòng còn trống: nhân vật trượt vào tâm, quay mặt về làn, khoá di chuyển và nhảy như lúc tập (dùng lại module khoá của chỗ tập); server giữ ai đang chiếm chỗ nào, nhả khi rời, chết hoặc thoát game. Thoát bằng nút "LEAVE" (kiểu nút STOP TRAINING); thoát xong đứng ngoài vòng. Sút xong vẫn đứng khoá ở chỗ đó để sút tiếp.
   - Tụ lực bằng GIỮ chuột trái ở bất kỳ đâu trên màn hình (không tính lúc bấm vào nút UI), thả ra là sút; chạm giữ trên màn hình cảm ứng cũng vậy. Bỏ phím F cho việc sút. Sửa chữ hướng dẫn thành "HOLD MOUSE, RELEASE NEAR THE TOP" (cảm ứng: "HOLD THE SCREEN, RELEASE NEAR THE TOP") và các bước hướng dẫn liên quan.

5. "Thanh lực này vẫn chưa hợp lý, chỗ vuông chỗ bo tròn, a muốn màu sắc aura neon khi đè chuột chỗ này, chỗ đỏ thì aura đỏ, và càng lên trên thì gradient lên màu cam thay vì riêng mỗi màu như vậy" (ảnh: khung viên thuốc bo tròn nhưng phần màu bên trong là các khối chữ nhật vuông góc trắng, vàng, xanh, đỏ thò ra khỏi chỗ bo).
   - Thanh lực dọc bo tròn đều: khung, rãnh và phần màu cùng bo (bán kính bằng nửa bề rộng), phần màu bị cắt gọn trong rãnh (CanvasGroup hoặc cách tương đương), không còn góc vuông. Rộng 56 tới 64 px, viền mực 4 px.
   - Màu là MỘT dải chuyển sắc liền từ dưới lên: đỏ #FF2E2E, cam #FF7A1A (35%), hổ phách #FFC21A (65%), vàng #FFF06A (88%), trắng nóng #FFFFFF (100%); không chia khối. Vùng Perfect ở đỉnh đánh dấu bằng hai vạch mực nhỏ. Ngưỡng tính lực giữ nguyên.
   - Khi đang giữ chuột: thanh có aura neon (quầng sáng mềm quanh thanh, nhịp đập nhẹ) mang đúng màu của dải tại vị trí con trỏ: ở vùng đỏ thì đỏ, lên cao ngả cam, vàng, trắng; viền thanh và con trỏ cũng sáng theo màu đó. Aura tụ lực 3D quanh nhân vật dùng cùng màu. Không giữ thì không có quầng.

6. "Chỗ luyện tập này ô vàng lùi ra xa ra tí, và khi đứng lên ô vàng hoặc gần ô vàng, đề F để mua nâng cấp chứ ko phải đứng lên là tự nâng" (ảnh: đĩa vàng nằm sát, chạm vào vòng neon xanh lơ của chỗ tập).
   - Dời đĩa vàng ra, mép đĩa cách mép vòng tập ít nhất 2,5 stud, không chắn cổng sân và lối đi; lúc bấm STOP TRAINING không được đặt người lên đĩa.
   - Không tự mua khi đứng lên nữa. Đứng trên hoặc gần đĩa (trong 4 stud) thì hiện nhắc giữ F, giữ khoảng 0,6 giây mới mua (kiểu nhắc theo giao diện Cartoon; cảm ứng thì chạm giữ). Server kiểm khoảng cách, tiền, tần suất.

7. "Đơn giản là Tier rồi + bao nhiêu XP thôi, ko cần ghi rep hay tên tường, thậm chí ko cần tier luôn, để cái chỗ pad đứng là tier tiếp theo và số +XP tiếp theo" (ảnh: nhãn trên tường "Village Brick Wall / Tier 1 · +5 XP / rep"; nhãn trên đĩa "$60 / +10 XP / rep").
   - Nhãn tường tập chỉ còn "+5 XP" (bậc hiện tại): không tên tường, không "/ rep", không chữ Tier.
   - Nhãn đĩa vàng: "TIER 2" (bậc kế), "+10 XP" (XP bậc kế), giá "$60" (xanh khi đủ tiền, đỏ khi thiếu). Bậc cao nhất thì ghi "MAX".

8. "Tạm thời dẹp những cái dư thừa như rebirth, rồi decor mấy cái nhà này đi, a sẽ thiết lập lại sau".
   - Tắt Rebirth (Belt Up) bằng một cờ config, ví dụ Features.Rebirth = false: ẩn Belt Shrine và viền neon của nó, phần đai trên HUD, nhãn "White Belt" trên đầu, không mở được bảng Lên đai; remote lên đai trả lỗi khi cờ tắt. GIỮ nguyên dữ liệu và code để bật lại sau.
   - Gỡ nhà trang trí khỏi map (các nhà nền, cổng làng, trống, hình nộm, giá vũ khí) bằng cờ Features.DecorHouses = false; giữ Coach Dojo và nhà bán đồ. Không gỡ Streak, Chi hay hệ khác.

10. "Đoạn mua giày và bóng vẫn còn thừa rộng nâng cái nhà đó lùi ra chỗ trống và làm to lên, căn nhà nên có 1 cái bảng hiệu là EQIUPMENT để ngta biết nó bán cái gì mà mua" (ảnh: nhà Shop mái đỏ nhỏ giữa sân cát rộng, viền neon hồng cạnh mấy bệ hàng).
   - Dời nhà bán giày và bóng lùi vào khoảng trống của sân cát (xa mép làn hơn), phóng to khoảng 1,6 tới 1,8 lần, bệ hàng trải rộng ra trước nhà. Gắn bảng hiệu 3D to trên mặt trước ghi "EQUIPMENT" (đúng chính tả; chữ kem viền mực trên nền gỗ sẫm hoặc mực, đọc rõ từ chỗ sút). Nhãn nổi "BOOTS & BALL SHOP" đổi thành "EQUIPMENT". Viền neon hồng và vùng tương tác dời theo, vẫn trùng nhau. Báo toạ độ mới.

11. "A Muốn server load map xa hơn nữa, và như vậy cần ít chi tiết lại để ưu tiên performance, tập trung VFX khi nhận được cầu thủ và khi sút bóng và khi bóng chạm đất." (ảnh nhìn từ xa: map chỉ hiện tới khoảng hai cổng vùng đầu rồi hết).
   - Mục tiêu: đứng ở chỗ sút và lúc bóng bay, nhìn thấy làn (mặt cỏ, bờ, cổng vùng, cọc mốc) ít nhất 3.000 stud phía trước, không hở, không bật hiện đột ngột ở gần. Tự chọn cách: nâng bán kính streaming của Workspace nếu đang bật, cho mặt làn, bờ và cổng luôn có mặt (mảnh dài, rất ít tam giác), tăng tầm dựng trước của pool cảnh vùng.
   - Bớt chi tiết để giữ hiệu năng: mỗi vùng tối đa khoảng 12 món cảnh; cảnh nhỏ dọc làn bỏ viền mực; khán giả còn một nửa; cây, đèn ở khu bắt đầu bớt một nửa; vật trang trí tắt CastShadow, tắt va chạm, RenderFidelity Performance. Trần: tại chỗ sút nhìn dọc làn không quá 60.000 tam giác trên màn hình, 100 draw call; đỉnh Instance lúc bóng bay không quá 2.500. Báo số đo trước và sau.
   - Dồn VFX vào ba lúc, làm cho đã mắt, khớp nhịp, toàn khối 3D: (a) nhận cầu thủ: cột sáng 3D màu độ hiếm, vòng lan trên mặt sân, sao khối bung ra, cầu thủ bật lên có co giãn, độ hiếm càng cao càng lớn; (b) lúc sút: khựng hình 0,06 giây, vòng xung kích 3D mang màu mức lực, 6 tới 8 cụm bụi nhỏ (mỗi cụm tối đa 1,2 stud) toả hình quạt sau bóng, 3 vệt gió cong theo hướng bóng, sao khi Perfect; (c) bóng chạm đất: mỗi lần nảy có vòng bụi và vài cục đất nảy lên, lớn nhỏ theo tốc độ, lần dừng cuối lớn nhất. Hiệu ứng lúc sút hiện che gần hết nhân vật (trong ảnh anh chụp cục bụi to bằng nửa màn hình): không cụm nào được nằm giữa camera và nhân vật, tổng hiệu ứng không che quá khoảng một phần tư màn hình. Hiệu ứng ở chỗ khác (nâng bậc, bán) giảm nhẹ lại.

12. "Hiện tại bóng khi chạm tường là nó đi chậm lại rồi chạm vào, a muốn nó giữ nguyên tốc độ và va vào thay vì đi chậm như vậy lại."
   - Bóng tập bay tới tường tập với tốc độ đều (không ease chậm dần), va mạnh vào tường, có co bẹp và bật ngược lại. Áp tương tự cho bóng khi tới The Wall cuối làn: không giảm tốc, không slow motion trước khi chạm.

13. "sau khi sút, rút cam xa ra tí, và sau khi shoot, hãy tạo cảm giác như sút luôn cái cam đi, cam lia cinematic theo trái bóng theo góc nhìn thẳng từ sau lưng trái bóng, thay vì 1 góc xéo như bây giờ" (ảnh lúc sút: camera sát lưng nhân vật; ảnh lúc bay: camera nhìn bóng theo góc chéo, đường chân trời nghiêng).
   - Lúc chân chạm bóng: camera lùi ra (khoảng 14 tới 16 stud sau nhân vật, cao 5), FOV 70 lên 80 kèm rung nhẹ.
   - Ngay sau đó camera như bị sút đi cùng bóng: tăng tốc gấp theo bóng, FOV lên tới khoảng 90 theo tốc độ, rồi ổn định ở góc đuổi THẲNG sau lưng bóng theo trục làn (không lệch ngang, đường chân trời nằm ngang), cách bóng 12 tới 16 stud, cao hơn 3 tới 4 stud, nhìn hơi vượt trước bóng, bám mượt có trễ nhẹ; bóng rơi thì cúi dần; chạm đất rung nhẹ.

THỬ
- selftest, data test (thêm ca cho remote mới: vào và rời chỗ sút, mua bằng giữ F, EQUIP và UNEQUIP trong BAG, lên đai khi cờ tắt).
- Một lượt Play: vào tập và thoát; đứng lên đĩa không tự mua, giữ F thì mua; vào vòng sút bị khoá, giữ chuột tụ lực thấy aura đổi màu, thả sút, camera, bóng chạm đất, nhận cầu thủ, sút cú thứ hai, LEAVE; mở BAG, EQUIP và UNEQUIP; xem nhà EQUIPMENT; không còn Belt Shrine và nhà trang trí. Output không lỗi; src khớp place.
- Soát code mới: rò kết nối, vòng lặp mỗi khung, kiểm tra remote.
- Ảnh (tối đa 6): chỗ sút lúc đang giữ chuột có thanh lực và aura; camera sau bóng lúc bay; bóng chạm đất; chỗ tập có đĩa và nhãn mới; nhà EQUIPMENT; bảng BAG.

BÁO LẠI MỘT LẦN, tiếng Việt, ngắn, theo đúng số 1 tới 13: đã làm gì, cái chưa đạt; thêm số đo hiệu năng trước và sau, asset id mới, toạ độ mới (chỗ sút, đĩa, nhà EQUIPMENT), lựa chọn em tự quyết.
