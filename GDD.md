# Kungfu Kick Evolution: GDD v0.2

Ngày: 2026-11-30. Bản gộp các quyết định của anh Nhật trong ngày. Bản cũ: `GDD_v0.1.md`. Chưa code.
Thư mục dự án vẫn tên `kungfu-football`. Trước khi publish cần tra trùng tên trong ô tìm kiếm Roblox (trên web có game "Kick Evolution").

Ký hiệu: **[Chốt]** anh đã duyệt. **[Đề xuất]** chưa duyệt. **[Số tạm]** con số chưa dò bằng mô phỏng hay playtest. Mọi con số nằm trong module `Balance`.

## 1. Tóm tắt [Chốt]

Simulator sút bóng phá hủy, phong cách kungfu. Người chơi sút bóng bay xuyên NPC và vật cản (ragdoll, vỡ nát), phá liên tiếp các bức tường từ yếu đến cứng, bóng chậm dần rồi rơi, nảy, lăn và dừng. Xu kiếm được dùng nâng chỉ số và roll giày, bóng; phá tường cuối thì rebirth sang map mới.

- Không có PvP. Phiên chơi 5 đến 15 phút, hợp mobile. Server 10 người.
- **Chung sân, tường riêng:** cả server đứng cạnh nhau trên một sân rộng, chung vạch sút và hướng sút. Tường, vật cản, NPC do máy từng người tự dựng theo tiến độ và seed riêng. Bóng và hiệu ứng của người khác chỉ là hình ảnh, không va chạm. Tường dùng chung thật chỉ có ở sự kiện server.

## 2. Vòng lặp chính [Chốt]

1. **Sút:** giữ nút, thanh lực chạy qua lại, thả đúng vùng để lấy hệ số nhịp.
2. **Bay, nảy, lăn:** bóng đâm vật thể (combo), phá tường, chậm dần, rơi xuống, nảy, lăn, dừng.
3. **Nhận Xu:** tiền tường + tiền va chạm x combo.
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

- Bóng đang lăn vẫn húc đổ vật thể và có Xu, không phá được tường thường; chạm tường boss vẫn gây sát thương bằng E còn lại. [Đề xuất]
- Tường cách nhau 100 stud. Cú sút tính ra dài hơn 12 giây thì tua nhanh phần giữa. [Số tạm]
- Ví dụ: E0 = 1.000, tường HP 100, 160, 256, 410. Bóng bay 134, phá tường 1, còn 101, phá tường 2, còn 70, phá tường 3, rơi ở tốc độ 31 và lăn 50 stud. Tổng 350 stud trong khoảng 5,4 giây.

## 4. Kiến trúc [Chốt]

**Client (máy người chơi):**
- Chạy vật lý thật của Roblox cho bóng: trọng lực, ma sát lăn, nảy, va chạm, phá tường, ragdoll, mảnh vỡ. Tốc độ đầu lấy từ E0 server cấp; mỗi va chạm và mỗi tường trừ E theo mục 3.
- Dựng tường, vật cản, NPC của riêng mình từ seed.
- Cuối cú sút gửi báo cáo: tường đã vỡ, số vật trúng, quãng đường, thời gian.

**Server:**
- `RequestKick`: cấp seed, chấm nhịp từ thời điểm thả (bù ping tối đa 150 ms), tính E0.
- Nhận báo cáo: tính **trần** của cú sút bằng công thức mục 3 (số tường tối đa, số vật tối đa theo seed, quãng đường tối đa, thời gian tối thiểu). Trong trần thì cộng Xu; vượt trần thì cắt về trần và ghi log; vượt nhiều lần thì đánh dấu tài khoản.
- Roll, mua bán, lưu dữ liệu, bảng xếp hạng: hoàn toàn trên server.
- Mọi remote kiểm tra kiểu dữ liệu, giới hạn 1 cú sút mỗi 1,5 giây (0,75 giây với Bóng siêu tốc).

Kết quả mỗi cú sút dao động nhẹ do vật lý thật nhưng không vượt trần. Trọng lực có thể đổi theo map (Mặt trăng nhẹ, Núi lửa nặng) kèm hệ số trần tương ứng. [Đề xuất]

## 5. Tiền tệ [Chốt]

| Tiền | Kiếm từ | Tiêu vào | Rebirth | Bán bằng Robux |
|---|---|---|---|---|
| **Xu** | Phá tường, va chạm, combo | Nâng chỉ số, roll giày, roll bóng | Mất | Có |
| **Ngọc** | Tường boss, rebirth, quà hằng ngày, mốc bộ sưu tập | Roll hiệu ứng cú sút, ô kho, thuốc Luck | Giữ | Có |
| **Điểm Võ** | Chỉ từ rebirth (1 + số map đã qua) | Cây thiên phú vĩnh viễn | Giữ | Không |

Cây thiên phú: +% Xu, +% Lực, +Luck, giữ một phần cấp chỉ số sau rebirth, tự động sút. [Đề xuất]

## 6. Chỉ số [Đề xuất, số tạm]

| Nhóm | Chỉ số | Tác dụng theo cấp L | Giá (Xu) | Trần |
|---|---|---|---|---|
| Chân sút | **Lực sút** | `10 × 1.15^L` | `25 × 1.18^L` | Không |
| Chân sút | Chính xác | Vùng Perfect 8% lên 16% | `80 × 1.3^L` | 20 |
| Chân sút | Khí | Chiêu đầy sau 10 cú xuống 6 cú | `80 × 1.3^L` | 20 |
| Bóng | Độ căng | Hao mỗi đoạn `10% × 0.96^L`, sàn 1% | `40 × 1.22^L` | 57 |
| Bóng | Khối lượng | Hao mỗi va chạm `1.5% × 0.95^L`, sàn 0.3% | `40 × 1.22^L` | 32 |
| Bóng | Xoáy | Bán kính quét `2 + 0.4 × L` stud | `100 × 1.35^L` | 20 |
| Bóng | **Độ trơn** [Chốt mức nhẹ] | `kLăn = 0.04 × 0.97^L`, lăn xa hơn tối đa 35% | `60 × 1.6^L` | 10 |
| Tài khoản | Luck | Tỉ lệ roll bậc cao | Không mua bằng Xu | |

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

Mỗi object một vai: **Giày = Lực**, **Bóng = Xu + đặc tính**, **Hiệu ứng cú sút = khoe + Luck qua bộ sưu tập**.

**Giày** (roll bằng Xu, mang 1 đôi; map 1 giá 250 Xu mỗi roll)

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

**Bóng** (roll bằng Xu, đắt hơn giày, mang 1 quả)

| Độ hiếm | Tỉ lệ | Hệ số Xu | Đặc tính |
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
- **Mất:** Xu, cấp chỉ số, checkpoint, máu boss.
- **Giữ:** giày, bóng, hiệu ứng, Ngọc, Điểm Võ, gamepass, chiêu.
- **Được:** hệ số Xu vĩnh viễn `1 + 0.5 × R`, Ngọc `20 × R`, Điểm Võ, mở map kế.
- Map sau: HP x25, thưởng x20. Sau map 5 quay vòng.

## 12. Gamepass và sản phẩm [Chốt 3 món đầu, giá là số tạm]

| Gamepass | Tác dụng | Robux |
|---|---|---|
| **Bóng siêu tốc** [Chốt] | Bóng bay và lăn nhanh x2; E, quãng đường, Xu, số vật chạm giữ nguyên | 249 |
| **x2 Xu va chạm** [Chốt] | Xu khi trúng NPC, vật cản x2 (không nhân tiền tường) | 199 |
| **Đông đúc** [Chốt] | Vật cản x1.5; vật thêm không làm hao E | 149 |
| x2 Xu | Toàn bộ Xu x2 | 199 |
| x2 Luck | Luck x2 | 399 |
| Roll nhanh | Auto roll x3, bỏ hoạt cảnh | 199 |
| Auto Sút | Tự sút mức Tốt | 149 |
| VIP | +20% Xu, tag, +50 ô kho | 299 |

Developer product: thuốc Luck x2 15 phút (29), thuốc Xu x2 15 phút (29), gói roll x10 bảo đảm Hiếm trở lên (99), gói Xu, gói Ngọc, rebirth ngay (99).
Miễn phí giữ chân: quà hằng ngày, quà theo thời gian chơi, code.

## 13. Sau MVP

Pet (trứng, 3 ô, +% Xu, tỉ lệ công khai), bảng xếp hạng mở rộng, sự kiện tường khổng lồ cả server mỗi 20 phút, replay cú sút 9:16 kèm nhạc anh có quyền dùng, map 2 đến 5, cây thiên phú, Chính xác và Khí, roll bóng, roll hiệu ứng.

## 14. Phạm vi MVP [Chốt]

**Có:** map làng võ với 20 tường đầu (Giấy, Gỗ, Gạch, Kính) và 2 tường boss; thanh sút có nhịp; vật lý bay, nảy, lăn; combo; 5 chỉ số (Lực, Độ căng, Khối lượng, Xoáy, Độ trơn); Xu và Ngọc; roll giày 5 bậc đầu; rebirth 1 lần; lưu dữ liệu; bảng xếp hạng; 2 gamepass (x2 Xu, Bóng siêu tốc).

**Thứ tự làm:**
1. Bản chơi thử lõi để anh thử cảm giác ragdoll: sút có thanh nhịp, 1 loại tường vỡ, ragdoll, bóng bay, nảy, lăn. Có bảng chỉnh nhanh độ cứng khớp, lực văng, thời gian nằm.
2. Đủ 4 vật liệu, vật cản, combo, server kiểm trần.
3. Kinh tế, chỉ số, lưu dữ liệu (sau khi dò số bằng Balance Lab).
4. UI, checkpoint, boss, rebirth.
5. Roll giày, gamepass.
6. Review bảo mật và hiệu năng.

## 15. Ghi chú kỹ thuật

**Công cụ [Đề xuất]:** không dùng plugin cho MVP. Ragdoll và phá hủy tự viết. Cắt tường bằng Cell Fracture của Blender, tường gạch xếp bằng part trong Studio. Lưu dữ liệu bằng thư viện mã nguồn mở ProfileStore (đọc mã trước khi đưa vào). Tùy chọn: RigEdit Lite. Trả phí, phải hỏi anh trước: Moon Animator 2.

**Ragdoll:** NPC R15 tối giản (khoảng 15 part, không phụ kiện). Khi trúng: tắt Motor6D, bật BallSocketConstraint có giới hạn góc + NoCollisionConstraint giữa part kề, `PlatformStand`, đẩy bằng `ApplyImpulse`. Chạy trên client, dùng pool, tối đa 12 ragdoll cùng lúc, mờ dần và trả về pool sau 4 giây.

**Phá hủy:** tường cắt sẵn 20 đến 40 mảnh, anchor cho tới khi trúng, không cắt lúc chạy. Trần 150 mảnh vụn mỗi client, mờ sau 3 giây, mảnh nhỏ không va chạm nhau (CollisionGroup riêng). VFX phải có khối 3D, khớp nhịp với va chạm.

**Người chơi khác:** chỉ hiện bóng, vệt bay và hiệu ứng cú sút; không sinh mảnh vụn hay ragdoll của họ; giảm chi tiết khi xa hơn 150 stud.

**Hiệu năng:** StreamingEnabled; chỉ dựng tường và vật cản quanh bóng (3 đoạn trước, 1 đoạn sau). Ba mức đồ họa, mobile mặc định Thấp. Mục tiêu 60 fps PC tầm trung, 30 fps điện thoại phổ thông.

**Dữ liệu:** một hồ sơ có session lock, autosave 60 giây, lưu khi rời và trong `BindToClose`, có số phiên bản schema.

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
6. Code bản thử lõi đã viết ở `src/` (chưa kiểm cú pháp, chưa chạy trong Studio).
2. Anh chưa duyệt: bộ chỉ số mục 6, checkpoint, chiêu, rebirth, các gamepass ngoài 3 món đã chốt.
3. Thiết kế VFX chi tiết cho hiệu ứng cú sút.
4. Tra trùng tên trong Roblox.
5. Ảnh concept tham khảo: thư mục `concept/` (ảnh AI, nhân vật giống avatar mặc định, chỉ dùng nội bộ).
