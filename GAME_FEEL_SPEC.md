# Room Tidy Pack: game feel khi chạm và bay

Tài liệu cho dev: chạm món → món nảy → bay lên hàng chờ hoặc vào hộp → hộp nhún. Số liệu lấy từ bản test HTML (`roomsort/index.html`), làm theo clip game gốc `demo effect.mp4`.

Mọi khoảng cách tính bằng **px CSS trên màn 375px ngang**. Sang Unity thì quy theo bề ngang màn hình: `px / 375` = tỉ lệ bề ngang (ví dụ 70px ≈ 18,7% bề ngang).

## 1. Tổng quan

```
chạm xuống ──► (giữ tay) món to 1.05 + sáng hơn
thả tay ─────► nảy tại chỗ 1 → 1.12 (90ms) ─► bay vòng cung 420ms, vừa bay vừa thu nhỏ ─► đáp
                                                                                          ├─ vào ô hàng chờ: icon hiện đúng cỡ, nhãn tên bật ra dưới ô
                                                                                          └─ vào hộp: hộp nhún 240ms + 6 sao trắng bắn ra
```

| Mốc | Thời điểm (tính từ lúc thả tay) |
|---|---|
| Món bắt đầu nảy | 0 ms |
| Đỉnh nảy (×1.12), bắt đầu bay | 90 ms |
| Món đã lên được ~74px | 140 ms |
| Đáp vào ô / hộp | 510 ms |
| Nhãn tên dưới ô hiện xong | 510 + 220 ms |
| Hộp nhún xong | 510 + 240 ms |

## 2. Từng bước

### 2.1 Giữ tay trên món (press)

- Đặt ngón tay lên món **nhặt được** (không bị món khác đè).
- Món to dần tới **×1.05** trong **90 ms**, phóng **quanh tâm món**, không phải quanh chân món.
- Món sáng hơn một chút: `brightness ×1.1`.
- **Huỷ** khi ngón tay rời chỗ hơn **8px**, hoặc khi chạm ngón thứ 2 (chuyển sang zoom/kéo màn hình).
- **Thả tay** là nhặt. Món bay đi từ đúng cỡ đang hiển thị lúc đó, kể cả khi đang to ×1.05.
- Chạm món **bị đè**: món lắc ngang 300 ms (biên độ 4px, 3 lần, nhỏ dần) và hiện thông báo. Phần này giữ như cũ.

### 2.2 Nảy (pop)

- Ngay khi thả tay, món biến khỏi cảnh. Một bản sao của món hiện ngay tại chỗ, **trên mọi UI**, cùng vị trí, cỡ, góc xoay và chiều lật.
- Bản sao nảy tại chỗ: scale **1 → 1.096 → 1.12** tại các mốc 0%, 50%, 100% của **90 ms**.
- Tới đỉnh thì **bay luôn**, không đứng chờ co về. Món co dần trong lúc bay.

### 2.3 Bay (flight)

Thời gian bay **420 ms**. Gọi `u` = tiến độ thời gian từ 0 tới 1.

**Đường đi:** đường cong Bézier bậc hai, tính theo độ dời so với tâm món lúc bắt đầu.

```
P0 = (0, 0)                                  // tâm món lúc bắt đầu bay
P2 = (dx, dy)                                // tâm đích − tâm món
P1 = (0.1 * dx,  min(dy, 0) − ARC)           // ARC = 70px: đỉnh vòng cung cao hơn đích 70px
pos(e) = 2(1−e)·e·P1 + e²·P2
```

Vì P1 nằm gần cột dọc của món và cao hơn đích, món **bay thẳng lên trước**, vòng sang ngang, rồi **hạ xuống** vào đích.

**Tốc độ:** rời chỗ ngay, tăng tốc, rồi chậm lại khi vào đích.

```
e(u) = 0.5 · easeInOutQuad(u) + 0.5 · easeOutQuad(u)
easeInOutQuad(u) = u < 0.5 ? 2u² : 1 − 2(1−u)²
easeOutQuad(u)   = 1 − (1−u)²
```

**Cỡ:** thu nhỏ suốt đường bay, đầu đường thu nhanh hơn một chút (đo từ clip).

```
scale(u) = s0 + (k − s0) · (1 − (1−u)^1.4)
s0 = 1.12   (cỡ ở đỉnh nảy)
k  = cỡ cuối, để món trùng khít icon ở đích:
     - ô hàng chờ: icon = 80% cạnh ô (cách mép 10%), giữ tỉ lệ → k = min(0.8·ôW / mónW, 0.8·ôH / mónH)
     - hộp: hình vuông 30–44px (theo chiều cao vùng icon trên miệng hộp) → k = min(S / mónW, S / mónH)
```

**Góc xoay:** từ góc của món trên map về 0, theo `e(u)`: `rot(u) = rot0 · (1 − e)`.

**Chiều lật:** giữ nguyên cả đường bay.

### 2.4 Đáp vào ô hàng chờ

- Bản sao biến mất, icon thật hiện trong ô **đúng cỡ đó**. **Không nảy**: icon không có hiệu ứng nảy riêng.
- **Nhãn tên** hiện dưới ô:
  - Có mũi nhọn chỉ lên ô, cách đáy ô 7px.
  - Animation: scale **0.3 → 1.1 → 1**, độ mờ **0 → 1**, **220 ms ease-out**. Đạt ×1.1 ở mốc 65%.
  - Nhãn đứng yên tới khi món khác đáp vào ô, thì nhãn cũ biến mất, nhãn mới hiện ở ô mới. Nhãn cũng biến mất khi món rời ô.
  - Kiểu chữ: nền kem `#fff8ec`, viền nâu cam `#c9853e` dày 2.5px, chữ nâu `#6b3f12` đậm 12px, bo tròn hết cỡ, bóng `0 2px 0 #a8692c`.
  - Bản test hiện **tên nhóm** (vd "Electronics"). Game gốc hiện **tên món** (vd "Quần dài") nên cần bảng tên cho từng món.

### 2.5 Đáp vào hộp

Món khớp hộp đang mở thì bay thẳng vào hộp, cũng nảy rồi bay như trên. Lúc món chạm hộp:

**Hộp nhún:** 240 ms, `ease-out`. Hộp phóng **từ giữa đáy hộp**: đáy đứng yên, miệng hộp nảy lên.

| Mốc | 0% | 35% | 70% | 100% |
|---|---|---|---|---|
| Scale | 1 | 1.1 | 0.97 | 1 |

**6 ngôi sao trắng ✦** bắn ra từ miệng hộp:

- **Vị trí:** giữa hộp, cách mép trên 6% chiều cao hộp.
- **Hướng:** xoè hình quạt lên trên, góc `π·(1.1 + 0.8·i/5)` với i = 0…5, tức từ 198° tới 342° (trục y hướng xuống).
- **Quãng bay:** mỗi sao bay 26–40px (ngẫu nhiên), tới cuối thì ×1.2 quãng đó.
- **Animation:** 420 ms ease-out. Scale 0.4 → 1 (mốc 60%) → 0.6. Độ mờ giữ 1 tới mốc 60% rồi mờ hết.
- **Kiểu:** cỡ 15px, trắng, glow `0 0 4px #ffe9a8`.

**Số đếm "n/N"** trên hộp: tăng 1 và nảy ×1.3 (đổi màu xanh) trong 250 ms. Phần này có từ trước.

### 2.6 Món đi từ hàng chờ vào hộp

Khi hộp mới mở ra khớp với món đang nằm ở hàng chờ:

- **Không nảy**, vòng cung thấp hơn: ARC = **35px**.
- Bay trong **400 ms**, cùng công thức tốc độ và cỡ, với s0 = 1.
- Nếu hộp vừa mới xuất hiện thì chờ **650 ms** cho hộp hiện xong rồi mới bay.
- Đáp vào hộp thì hộp nhún và bắn sao như 2.5.

### 2.7 Hộp đủ món: đóng nắp và đổi hộp

Ví dụ hộp 6 món. T0 = lúc **món thứ 6 bay tới nơi**, không phải lúc chạm.

| Bước | Thời điểm | Diễn gì |
|---|---|---|
| 1 | T0 | Món thứ 6 được tính: số đếm 6/6, hộp nhún, bắn sao (như 2.5) |
| 2 | T0 + 240 ms | Chữ **Good / Nice** bật lên trên hộp (`text_good.png` / `text_nice.png`, đổi luân phiên), 1 s, chạy song song với các bước sau |
| 3 | T0 + 400 ms | **Nắp rơi** từ cao 90px xuống miệng hộp, 220 ms, `ease-in`. 25% đầu hiện dần |
| 4 | T0 + 620 ms | Nắp đập xuống, **hộp bẹp** (giữ đáy): scale 1 → (1.06, 0.88) → (0.98, 1.04) → 1, 260 ms |
| 5 | T0 + 880 ms | Hộp và nắp **thu nhỏ biến mất**: scale 1 → 1.05 → 0, mờ dần, 260 ms, `ease-in` |
| 6 | T0 + 1140 ms | **Hộp mới phóng ra** từ đúng chỗ đó: scale 0 → 1.12 → 0.96 → 1, 400 ms |
| 7 | T0 + 1540 ms | Món trên hàng chờ thuộc hộp mới bay lên, mỗi món cách nhau 80 ms, theo 2.6 |

Bản test vẽ nắp bằng code: thanh xanh ngọc bo góc, viền xanh đậm `#2c5850`, mép dưới màu kem `#fad29c`, có quai kem ở giữa. Bên game nên thay bằng ảnh nắp thật.

### 2.8 Luật thứ tự

1. **Món chỉ tính là đã vào hộp khi bay tới nơi.** Lúc chạm, game chỉ **giữ chỗ** trong hộp để lần chạm sau biết hộp còn chỗ hay không. Số đếm, nhún và kiểm tra hộp đầy đều chạy lúc món tới.
2. **Trong một cột hộp, animation diễn lần lượt.** Từ bước 1 tới bước 6 của 2.7, cột đó coi như đang bận: không nhận món mới, không kéo món từ hàng chờ. **Các cột khác vẫn chạy song song.**
3. **Món trên hàng chờ của hộp kế tiếp chỉ bay sau khi hộp mới đã phóng ra xong.** Ô hàng chờ trống ra lúc món nhấc lên. Món đang bay vào hàng chờ mà hộp của nó vừa mở thì đáp xong sẽ bay vào hộp luôn.
4. **Khoá lần chạm có thể dẫn tới thua.** Khi còn bất kỳ animation nào đang chạy (món đang bay, hộp đang đổi), chạm vào một món **không có hộp đang mở** trong lúc hàng chờ **chỉ còn 1 ô trống** thì **không nhận**: món lắc nhẹ 300 ms và không bay. Chạm món vào được hộp đang mở thì luôn nhận.
5. **Thắng và thua chỉ xét khi không còn animation nào.** Thắng là hết hộp trong hàng đợi và mọi cột đã trống. Thua là hàng chờ đầy. Vì vậy không bao giờ thua lúc một hộp sắp kéo bớt món khỏi hàng chờ.

### 2.9 Giảm chuyển động

Máy bật "reduce motion" thì bỏ toàn bộ animation: món tới đích ngay, hộp không nhún, nhãn không nảy.

## 3. Bảng thông số để chỉnh

Trong `index.html`, các số này nằm trong `FEEL`. Bên Unity nên gom vào một chỗ tương tự, ví dụ một ScriptableObject.

| Tên | Giá trị | Ý nghĩa |
|---|---|---|
| `press` | 1.05 | Giữ tay: món to ra |
| `pop` | 1.12 | Nảy khi thả tay |
| `popMs` | 90 | Thời gian nảy, tới đỉnh là bay |
| `flyMs` | 420 | Bay từ phòng lên hàng chờ hoặc vào hộp |
| `moveMs` | 400 | Bay từ hàng chờ vào hộp |
| `arc` | 70 px | Đỉnh vòng cung cao hơn đích (hàng chờ → hộp dùng một nửa) |
| `boxHit` | 1.1 | Hộp phồng khi món rơi vào |

## 4. Số đo từ clip gốc và chỗ cố ý làm khác

Đo từ `demo effect.mp4` (720×1600, 60 khung/giây) bằng cách tách từng khung hình và so điểm ảnh.

| | Clip gốc | Bản test | Lý do |
|---|---|---|---|
| Nảy khi chạm | ~×1.04–1.05, lên ~70 ms, co về ~150 ms rồi mới bay | ×1.12 trong 90 ms, bay ngay ở đỉnh | Món trong game nhỏ hơn cái quần trong clip nên cần nảy mạnh hơn mới thấy. Bỏ đoạn đứng chờ co về vì bị phản hồi là delay |
| Thời gian bay | ~0.32 s | 0.42 s | Theo yêu cầu bay chậm hơn |
| Đường bay | Lên trước, sang ngang sau, vượt cao hơn ô ~15px rồi hạ | Giống | |
| Cỡ khi bay | Thu nhỏ đều từ đầu | Giống | |
| Đáp ô | Không nảy, nhãn bật ra ~60 ms sau | Không nảy, nhãn bật ngay khi đáp | |
| Hộp nhún | ~×1.1 trong ~0.2 s, sao trắng ở miệng hộp | Giống | |

## 5. Chưa làm

- **Đuôi lấp lánh** (chấm hồng, vàng) theo món khi bay vào hộp.
- **Tên từng món** trên nhãn: cần bảng tên cho 397 món.
- **Cảnh báo "Chỉ còn một ô!"** khi hàng chờ sắp đầy.
- **Món bị lật ngang** vẫn lật tới lúc đáp, rồi icon trong ô hiện chiều gốc, nên có một cú giật nhẹ. Nên lật về chiều gốc trong lúc bay.

## 6. Code tham chiếu (index.html)

| Phần | Chỗ trong code |
|---|---|
| Giữ tay | Các handler `pointerdown` / `pointermove` / `pointerup` ngay sau `screenRectOf()`, và nhánh `st.press` trong `placeOf()` |
| Nảy + bay | `fly(fromRect, toEl, src, delay, done, lift)` |
| Hộp nhún + sao | `boxHit(el)`, gọi từ `land(box)` |
| Món tới hộp (mới tính) | `land(box)` |
| Đóng nắp, đổi hộp | `closeBox(b, box)`, `spawnBox(b, grow)` |
| Kéo món từ hàng chờ | `pullTray()` |
| Khoá chạm, xét thắng thua | đầu `pick()`; `busy()`, `settle()`, `checkEnd()` |
| Nhãn dưới ô | CSS `.slot-tag` + `@keyframes tagpop`; tạo trong callback đáp ô của `pick()` |
| Thông số | `const FEEL = { … }` |
