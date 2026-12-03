# Room Tidy Pack

Game dọn phòng (HTML) kèm tool làm level (Level Build).

## Mở nhanh để chơi thử

Mở `dist/roomsort_test.html` bằng Chrome. File này đã chứa sẵn mọi ảnh và các level.

## Chạy tool làm level trên máy khác

Cần Python 3.

```
git clone https://github.com/dungnguyenkhac-hub/roomsort.git
cd roomsort
python .forge/ai_room.py serve . 8123
```

Sau đó mở http://localhost:8123/index.html.

- **Level có sẵn:** 21 level được gắn trong `index.html` (`SEED_BUILD`). Trình duyệt chưa từng mở game sẽ tự nạp 21 level này.
- **Nơi lưu khi sửa:** level bạn sửa và lưu nằm trong bộ nhớ của trình duyệt đó. Muốn mang sang máy khác thì gắn lại vào `index.html` rồi push.
- **Bản sao dữ liệu level:** `levels/levels_2026-12-03.json`.
- **Nút 🤖 AI phân tích nền (không bắt buộc):** cần key Gemini trong biến môi trường `GOOGLE_API_KEY` hoặc trong file `%APPDATA%/agent-sprite-forge/config.json`. Key không bao giờ được đưa lên git.

## Đóng gói lại file chơi thử

Cần thư viện Pillow (`pip install pillow`). Lệnh dưới mất khoảng 15 phút.

```
python .forge/build_single.py . dist/roomsort_test.html
```

## Tài liệu cho dev

- `LEVEL_JSON_RULES.md`: cấu trúc file JSON xuất level.
- `GAME_FEEL_SPEC.md`: cảm giác chạm, bay, hộp.
