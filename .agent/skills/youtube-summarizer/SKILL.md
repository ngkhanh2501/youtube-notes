---
name: youtube-summarizer
description: >-
  Đọc danh sách video mới từ pending_videos.json (do GitHub Actions tải sẵn RSS
  và transcript), tóm tắt tối ưu token, lưu Markdown vào summaries/{slug}/,
  cập nhật processed.json, xóa mục đã xử lý khỏi pending_videos.json và tự động
  commit & push lên GitHub. Sử dụng skill này khi người dùng yêu cầu kiểm tra,
  cập nhật hoặc tóm tắt video YouTube mới trong repository này.
---

# YouTube Summarizer (Token-Optimized, GitHub Actions Bridge)

Quy trình chuẩn để tóm tắt video YouTube mới và lưu trữ trên repository GitHub `ngkhanh2501/youtube-notes` với mức tiêu thụ token tối thiểu, **không kết nối mạng tới YouTube** từ sandbox Remote Agent.

## Nguyên tắc cốt lõi

- **Không gọi mạng tới YouTube**: Toàn bộ việc quét RSS và tải transcript do GitHub Actions (`.github/workflows/fetch-youtube.yml` → `scripts/fetch_youtube.py`) đảm nhận trước đó và ghi sẵn vào `pending_videos.json`.
- **Tiết kiệm tối đa token**: Dùng trực tiếp `transcript` có sẵn trong `pending_videos.json`, không in toàn bộ raw JSON dài ra hội thoại.
- **Không xử lý trùng lặp**: Bỏ qua mọi `video_id` đã tồn tại trong `processed.json`.
- **Dừng sớm (Fast Exit)**: Nếu `pending_videos.json` rỗng `[]`, dừng lập tức và không chạy thêm bước nào.

---

## Bước 1: Kiểm tra `pending_videos.json` (KHÔNG kết nối mạng)

1. Đọc trực tiếp file `pending_videos.json` ở thư mục gốc của repository.
2. **KHÔNG** tải RSS feed hay truy cập YouTube bằng `curl`, `python`, hay bất kỳ công cụ mạng nào.
3. **Điều kiện dừng ngay lập tức**:
   - Nếu `pending_videos.json` là mảng rỗng `[]`: **DỪNG NGAY LẬP TỨC**.
   - Không sửa file, không chạy phân tích, không `git commit/push`.
   - Trả về đúng một dòng duy nhất:
     ```text
     7:00 AM check: Không có video YouTube mới.
     ```
4. Đọc `processed.json` để lọc bỏ (nếu có) những `video_id` đã được xử lý trước đó.

---

## Bước 2: Đọc nội dung video từ dữ liệu có sẵn

Với mỗi video chưa xử lý trong `pending_videos.json` (gồm `channel_name`, `slug`, `video_id`, `title`, `published`, `url`, `has_transcript`, `transcript`):

1. **Ưu tiên #1 — Transcript có sẵn (`has_transcript: true` và `transcript` không rỗng)**:
   - Dùng ngay trường `transcript` đã được GitHub Actions tải sẵn kèm mốc thời gian `[HH:MM:SS]`.
2. **Fallback — Khi `has_transcript: false` hoặc `transcript` rỗng**:
   - Tóm tắt ngắn gọn dựa trên `title`, `channel_name`, `published`, `url` (và metadata sẵn có trong repo nếu có).
   - Ghi chú rõ trong file Markdown: `> Nguồn tóm tắt: Metadata (video chưa có phụ đề/transcript)`.

---

## Bước 3: Đặt tên file & tạo ghi chú Markdown

### Quy tắc đường dẫn

```text
summaries/{slug}/{YYYY-MM-DD}-{slug-tieu-de}.md
```

- `{slug}`: lấy chính xác từ `slug` của video trong `pending_videos.json`. Tự tạo thư mục `summaries/{slug}/` nếu chưa có.
- `{YYYY-MM-DD}`: ngày đăng video từ trường `published`.
- `{slug-tieu-de}`: chuẩn hóa từ `title`:
  - Chuyển sang chữ thường, bỏ dấu tiếng Việt (kể cả `đ` -> `d`).
  - Thay mọi ký tự không phải `[a-z0-9]` bằng `-`, gộp nhiều dấu `-` liên tiếp thành một `-`, bỏ `-` ở đầu/cuối.
  - Giới hạn độ dài hợp lý (khoảng 60–80 ký tự, không cắt giữa từ nếu tránh được).

### Cấu trúc bắt buộc của file Markdown

```markdown
# {Tiêu đề video}

- **Kênh**: {channel_name}
- **Ngày đăng**: {published}
- **Link video gốc**: {url}

## Tóm tắt nhanh

- {Ý cốt lõi 1}
- {Ý cốt lõi 2}
- {Ý cốt lõi 3}
- (Tổng cộng 3–5 gạch đầu dòng súc tích nhất)

## Các ý quan trọng chi tiết

- **[HH:MM:SS] {Chủ đề / Luận điểm 1}**: {Diễn giải ngắn gọn, rõ ràng, sát nội dung}
- **[HH:MM:SS] {Chủ đề / Luận điểm 2}**: {Diễn giải ngắn gọn, rõ ràng, sát nội dung}
- *(Bỏ phần `[HH:MM:SS]` nếu video không có transcript)*

## Ghi chú / Ứng dụng thực tế

- {Cách áp dụng cụ thể, checklist hành động, công cụ hoặc bài học rút ra}
```

---

## Bước 4: Cập nhật `processed.json`, dọn `pending_videos.json` & đẩy code lên GitHub

1. Sau khi tạo xong toàn bộ file tóm tắt Markdown:
   - Thêm từng `video_id` đã xử lý thành công vào `processed.json`:
     ```json
     {
       "video_id": "{video_id}",
       "processed_at": "{YYYY-MM-DD}"
     }
     ```
   - Xóa các mục đã xử lý khỏi `pending_videos.json` (nếu đã xử lý hết thì ghi lại mảng rỗng `[]`).
   *(Lưu ý: Nếu video nào gặp lỗi khi tạo tóm tắt, KHÔNG thêm vào `processed.json` và giữ lại trong `pending_videos.json` để lần sau thử lại.)*
2. Kiểm tra lại cú pháp JSON hợp lệ trước khi commit:
   ```bash
   python3 -m json.tool channels.json > /dev/null && python3 -m json.tool processed.json > /dev/null && python3 -m json.tool pending_videos.json > /dev/null
   ```
3. Commit và push lên nhánh chính (`main`):
   ```bash
   git add summaries/ processed.json pending_videos.json
   git commit -m "docs(summaries): add {N} new YouTube video summary(ies) ({YYYY-MM-DD})"
   git push origin main
   ```

---

## Bước 5: Xuất thông báo cuối phiên (Tối ưu cho Antigravity Mobile Notification)

- Ở cuối phiên chạy, xuất **duy nhất** bản tóm tắt siêu gọn **tối đa 5 dòng** (không viết thêm lời mở đầu/kết thúc dài dòng) để hiển thị trọn vẹn trên thông báo điện thoại:
  - Dòng 1: Số lượng video mới đã tóm tắt.
  - Các dòng tiếp theo (tối đa 4 dòng còn lại): `Tên kênh — Tiêu đề video | đường dẫn file trên GitHub`.
  - Nếu có hơn 4 video trong một lần chạy, liệt kê 3 video mới nhất và dòng cuối ghi `+ {K} video khác tại https://github.com/ngkhanh2501/youtube-notes/tree/main/summaries`.

### Mẫu đầu ra chuẩn (≤ 5 dòng)

```text
✅ Đã tóm tắt 1 video YouTube mới:
• Grace Leung — Tiêu đề video mẫu
https://github.com/ngkhanh2501/youtube-notes/blob/main/summaries/grace-leung/2026-12-29-tieu-de-video-mau.md
```
