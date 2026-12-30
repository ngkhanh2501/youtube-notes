---
name: youtube-summarizer
description: >-
  Đọc danh sách video mới từ pending_videos.json (do GitHub Actions tải sẵn RSS,
  description và transcript bằng youtube-transcript-api + yt-dlp fallback), tóm
  tắt chi tiết theo từng phần có timestamp, lưu Markdown vào summaries/{slug}/,
  cập nhật processed.json, dọn pending_videos.json và tự động commit & push lên
  GitHub. Sử dụng skill này khi người dùng yêu cầu kiểm tra, cập nhật hoặc tóm
  tắt video YouTube mới trong repository này.
---

# YouTube Summarizer (Detailed & Token-Optimized, GitHub Actions Bridge)

Quy trình chuẩn để tóm tắt chi tiết video YouTube mới và lưu trữ trên repository GitHub `ngkhanh2501/youtube-notes` với mức tiêu thụ token tối thiểu, **không kết nối mạng tới YouTube** từ sandbox Remote Agent.

## Nguyên tắc cốt lõi

- **Không gọi mạng tới YouTube**: Toàn bộ việc quét RSS, lấy `description` và tải `transcript` do GitHub Actions (`.github/workflows/fetch-youtube.yml` → `scripts/fetch_youtube.py`) đảm nhận trước đó và ghi sẵn vào `pending_videos.json`.
- **Tiết kiệm tối đa token**: Dùng trực tiếp `transcript` và `description` có sẵn trong `pending_videos.json`, không in toàn bộ raw JSON dài ra hội thoại.
- **Không xử lý trùng lặp**: Bỏ qua mọi `video_id` đã tồn tại trong `processed.json`.
- **Dừng sớm (Fast Exit)**: Nếu `pending_videos.json` rỗng `[]`, dừng lập tức và không chạy thêm bước nào.
- **Trung thực tuyệt đối**: Nếu `has_transcript: false`, tuyệt đối **không bịa** nội dung hay mốc thời gian không có thật.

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

Với mỗi video chưa xử lý trong `pending_videos.json` (gồm `channel_name`, `slug`, `video_id`, `title`, `published`, `url`, `description`, `has_transcript`, `transcript`):

1. **Ưu tiên #1 — Transcript có sẵn (`has_transcript: true` và `transcript` không rỗng)**:
   - Dùng `transcript` (kèm mốc `[MM:SS]` / `[HH:MM:SS]`) kết hợp `description` (chứa chapters/timestamps, link công cụ) để viết bản tóm tắt chi tiết theo dòng chảy video.
2. **Fallback — Khi `has_transcript: false` hoặc `transcript` rỗng**:
   - **Tuyệt đối KHÔNG bịa nội dung.**
   - Bắt buộc ghi rõ cảnh báo ngay đầu file Markdown:
     `> ⚠️ Cảnh báo: Video hiện chưa có transcript/phụ đề (`has_transcript: false`). Bản tóm tắt này chỉ dựa trên metadata và mô tả (description) của video.`
   - Tận dụng tối đa trường `description` (đặc biệt là danh sách TIMESTAMPS / chapters, mô tả tổng quan, công cụ và tài nguyên được liệt kê) để dựng khung nội dung rõ ràng nhất có thể.

---

## Bước 3: Đặt tên file & tiêu chuẩn viết ghi chú Markdown chi tiết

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

### Cấu trúc bắt buộc (KHÔNG viết chung chung 3 dòng)

```markdown
# {Tiêu đề video}

- **Kênh**: {channel_name}
- **Ngày đăng**: {published}
- **Link video gốc**: {url}

> *(Nếu `has_transcript: false`, chèn dòng cảnh báo thiếu transcript ở đây)*

{Mở đầu: 1–2 câu nêu rõ video hướng dẫn hoặc giải quyết bài toán gì, kèm link video gốc và mốc thời gian tổng quan (nếu có trong transcript/description).}

## Nội dung chi tiết

### 1. {Tiêu đề phần / chủ đề 1 theo dòng chảy video}
- **Công cụ / Khái niệm**: {Tên công cụ hoặc khái niệm được nhắc tên} `[MM:SS]`
- **Quy trình / Chi tiết**: {Các bước thực hiện, ví dụ, con số cụ thể} `[MM:SS]`
- **Mẹo thực chiến / Lưu ý**: {Kinh nghiệm, bẫy cần tránh, điểm quan trọng} `[MM:SS]`

### 2. {Tiêu đề phần / chủ đề 2}
- ...

### 3. {Tiêu đề phần / chủ đề 3}
- ...

## Ứng dụng thực tế

- {Gợi ý áp dụng trực tiếp 1 — hành động cụ thể có thể làm ngay}
- {Gợi ý áp dụng trực tiếp 2 — gắn với công cụ / quy trình công việc}
- {Gợi ý áp dụng trực tiếp 3 (nếu phù hợp)}
```

- Khi có `transcript`: luôn giữ mốc thời gian `[MM:SS]` (hoặc `[HH:MM:SS]` nếu video dài ≥ 1 giờ).
- Khi `has_transcript: false`: chỉ dùng mốc thời gian nếu có sẵn trong `description` (mục TIMESTAMPS/Chapters); không tự suy diễn thêm chi tiết ngoài `description` và `title`.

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
2. Cập nhật `index.json` cho website tĩnh và kiểm tra cú pháp JSON hợp lệ trước khi commit:
   ```bash
   python3 scripts/build_index.py
   python3 -m json.tool channels.json > /dev/null && python3 -m json.tool processed.json > /dev/null && python3 -m json.tool pending_videos.json > /dev/null && python3 -m json.tool index.json > /dev/null
   ```
3. Commit và push lên nhánh chính (`main`) — **KHÔNG** chạy `gh auth setup-git` để giữ nguyên credential helper mặc định của Remote Agent:
   ```bash
   git add summaries/ processed.json pending_videos.json index.json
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
