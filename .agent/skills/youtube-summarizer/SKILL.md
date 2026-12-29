---
name: youtube-summarizer
description: >-
  Theo dõi RSS feed các kênh YouTube trong channels.json, lọc video mới chưa có
  trong processed.json, tóm tắt ưu tiên theo transcript để tiết kiệm tối đa
  token, lưu Markdown vào summaries/{slug}/ và tự động commit & push lên GitHub.
  Sử dụng skill này khi người dùng yêu cầu kiểm tra, cập nhật hoặc tóm tắt video
  YouTube mới trong repository này.
---

# YouTube Summarizer (Token-Optimized)

Quy trình chuẩn để kiểm tra, tóm tắt video YouTube mới và lưu trữ trên repository GitHub `ngkhanh2501/youtube-notes` với mức tiêu thụ token tối thiểu.

## Nguyên tắc cốt lõi

- **Tiết kiệm tối đa token**: Không in toàn bộ raw XML RSS hay raw transcript dài ra hội thoại. Luôn dùng script/lệnh cục bộ để lọc và chuẩn hóa trước khi đọc phần cần thiết.
- **Không xử lý trùng lặp**: Mọi `video_id` đã tồn tại trong `processed.json` phải bị bỏ qua ngay từ bước quét RSS.
- **Dừng sớm (Fast Exit)**: Không có video mới thì dừng lập tức, không chạy thêm bước nào.

---

## Bước 1: Kiểm tra RSS feed & lọc video mới (Tối ưu token)

1. Đọc `channels.json` và **chỉ lấy** các kênh có `"enabled": true` và `channel_id` hợp lệ (không rỗng, không phải placeholder).
2. Đọc `processed.json` để lấy tập `video_id` đã xử lý.
3. Với mỗi kênh bật, tải RSS feed tại:
   `https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}`
4. Parse XML cục bộ (khuyến nghị dùng 1 lệnh `python3` ngắn với `urllib.request` + `xml.etree.ElementTree`) để trích ra duy nhất danh sách các video có `<yt:videoId>` **CHƯA** nằm trong `processed.json`, chỉ giữ các trường cần thiết: `channel_name`, `slug`, `video_id`, `title`, `published` (`YYYY-MM-DD`), `url`.
5. **Điều kiện dừng ngay lập tức**:
   - Nếu không tìm thấy video mới nào (`0` video): **DỪNG NGAY LẬP TỨC**.
   - Không đọc transcript, không đọc metadata/mô tả, không sửa file, không `git commit/push`.
   - Trả về đúng một dòng duy nhất:
     ```text
     Không có video mới hôm nay
     ```

---

## Bước 2: Đọc nội dung video (Ưu tiên Transcript)

Xử lý từng video mới theo thứ tự ưu tiên sau:

1. **Kiểm tra thư viện `youtube-transcript-api`**:
   - Trước khi lấy phụ đề, kiểm tra xem môi trường hiện tại đã cài `youtube-transcript-api` chưa:
     ```bash
     python3 -c "import youtube_transcript_api" 2>/dev/null || pip install youtube-transcript-api
     ```
2. **Ưu tiên #1 — Transcript / Phụ đề bằng `youtube-transcript-api` (bắt buộc thử trước)**:
   - Dùng `youtube-transcript-api` để lấy phụ đề trực tiếp kèm mốc thời gian (chuyển `start` sang `[HH:MM:SS]`), giúp giảm tối đa lượng token và chạy nhanh.
   - Ưu tiên phụ đề thủ công (ngôn ngữ gốc / tiếng Anh / tiếng Việt), sau đó mới đến auto-generated captions.
   - Làm sạch dòng thừa/ký tự đặc biệt bằng script cục bộ trước khi đọc và tóm tắt (không in raw JSON/XML dài ra hội thoại).
3. **Fallback — Chỉ khi video KHÔNG có phụ đề / transcript**:
   - Chỉ khi `youtube-transcript-api` báo video không có phụ đề (hoặc không lấy được transcript), mới fallback sang đọc metadata, tiêu đề, phần mô tả (`description`) và chapters (nếu có).
   - Nếu vẫn thiếu thông tin cốt lõi và môi trường hỗ trợ, mới chuyển sang xử lý đa phương thức (audio/video).
   - Ghi chú ngắn trong file tóm tắt (ví dụ: `> Nguồn tóm tắt: Metadata/Mô tả (video chưa có transcript)`).

---

## Bước 3: Đặt tên file & tạo ghi chú Markdown

### Quy tắc đường dẫn

```text
summaries/{slug}/{YYYY-MM-DD}-{tieu-de-video-khong-dau}.md
```

- `{slug}`: lấy chính xác từ `slug` trong `channels.json`. Tự tạo thư mục `summaries/{slug}/` nếu chưa có.
- `{YYYY-MM-DD}`: ngày đăng video từ trường `published` của RSS (UTC).
- `{tieu-de-video-khong-dau}`: chuẩn hóa từ tiêu đề video:
  - Chuyển sang chữ thường, bỏ dấu tiếng Việt (kể cả `đ` -> `d`).
  - Thay mọi ký tự không phải `[a-z0-9]` bằng `-`, gộp nhiều dấu `-` liên tiếp thành một `-`, bỏ `-` ở đầu/cuối.
  - Giới hạn độ dài hợp lý (khoảng 60–80 ký tự, không cắt giữa từ nếu tránh được).

### Cấu trúc bắt buộc của file Markdown

```markdown
# {Tiêu đề video}

- **Kênh**: {Tên kênh}
- **Ngày đăng**: {YYYY-MM-DD}
- **Link video gốc**: https://www.youtube.com/watch?v={video_id}

## Tóm tắt nhanh

- {Ý cốt lõi 1}
- {Ý cốt lõi 2}
- {Ý cốt lõi 3}
- (Tổng cộng 3–5 gạch đầu dòng súc tích nhất)

## Các ý quan trọng chi tiết

- **[HH:MM:SS] {Chủ đề / Luận điểm 1}**: {Diễn giải ngắn gọn, rõ ràng, sát nội dung}
- **[HH:MM:SS] {Chủ đề / Luận điểm 2}**: {Diễn giải ngắn gọn, rõ ràng, sát nội dung}
- *(Bỏ phần `[HH:MM:SS]` nếu nguồn fallback không có mốc thời gian)*

## Ghi chú / Ứng dụng thực tế

- {Cách áp dụng cụ thể, checklist hành động, công cụ hoặc bài học rút ra}
```

---

## Bước 4: Cập nhật `processed.json`, kiểm tra & đẩy code lên GitHub

1. Sau khi tạo xong toàn bộ file tóm tắt, thêm từng video đã xử lý vào mảng trong `processed.json` theo đúng định dạng gọn nhẹ:
   ```json
   {
     "video_id": "{video_id}",
     "processed_at": "{YYYY-MM-DD}"
   }
   ```
   *(Lưu ý: Chỉ thêm sau khi file Markdown tương ứng đã được tạo thành công. Nếu video nào lỗi không xử lý được, KHÔNG thêm vào `processed.json` để lần sau thử lại.)*
2. Kiểm tra lại cú pháp JSON hợp lệ trước khi commit:
   ```bash
   python3 -m json.tool channels.json > /dev/null && python3 -m json.tool processed.json > /dev/null
   ```
3. Commit và push lên nhánh chính (`main`):
   ```bash
   git add summaries/ processed.json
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
