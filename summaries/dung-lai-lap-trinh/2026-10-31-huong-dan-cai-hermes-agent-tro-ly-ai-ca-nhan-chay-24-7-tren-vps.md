# Hướng Dẫn Cài Hermes Agent: Trợ lý AI Cá Nhân Chạy 24/7 Trên VPS

- **Kênh**: Dũng Lại Lập Trình
- **Ngày đăng**: 2026-10-31
- **Link video gốc**: https://www.youtube.com/watch?v=LfajepQtTrc

> ⚠️ Cảnh báo: Video hiện chưa có transcript/phụ đề (`has_transcript: false`). Bản tóm tắt này chỉ dựa trên metadata và mô tả (description) của video.

Video hướng dẫn từng bước (không cần biết lập trình) cách dựng **Hermes Agent** chạy 24/7 trên VPS Hostinger để mỗi sáng lúc 7 giờ tự động theo dõi 10 kênh AI trên YouTube, tóm tắt ý chính bằng tiếng Việt và gửi thẳng vào Telegram (`[00:00]`–`[13:35]`, nguồn: https://www.youtube.com/watch?v=LfajepQtTrc).

## Nội dung chi tiết (theo khung TIMESTAMPS từ mô tả video)

### 1. Bài toán & giới thiệu Hermes Agent
- **Ý tưởng dùng AI agent tự động hóa** `[00:00]`: Giải quyết vấn đề theo dõi quá nhiều kênh AI (10 kênh) không kịp xem hết bằng cách giao cho AI Agent tự động tóm tắt lúc 7h sáng hằng ngày.
- **Hermes Agent là gì & sự khác biệt** `[00:45]`: Giới thiệu bản chất của Hermes Agent và điểm khác biệt so với cách dùng chatbot thông thường.

### 2. Thuê VPS & triển khai Hermes Agent
- **Bước 1: Thuê VPS chạy 24/7 (Hostinger)** `[02:43]`: Hướng dẫn thuê gói VPS **KVM 2** trên Hostinger (có chính sách hoàn tiền 30 ngày).
- **Bước 2: Triển khai Hermes Agent** `[05:16]`: Triển khai nhanh bằng **template Hermes Agent cài sẵn** chỉ với một cú nhấp chuột.
- **Cấu hình Gemini API Key** `[06:05]`: Kết nối mô hình **Gemini** thông qua API Key.

### 3. Kết nối Telegram, kỹ năng đọc YouTube & lập lịch tự động
- **Bước 3: Kết nối Telegram** `[07:41]`: Nối agent với Telegram để nhận bản tóm tắt trực tiếp trên điện thoại.
- **Dạy agent kỹ năng đọc video YouTube** `[10:06]`: Hướng dẫn trang bị kỹ năng (skill) xử lý video YouTube cho agent.
- **Lấy dữ liệu video từ YouTube** `[11:50]`: Cách agent thu thập dữ liệu video mới từ các kênh theo dõi.
- **Lên lịch tự động - Cron Job** `[12:39]`: Cài đặt **Cron Job** để agent tự động chạy đều đặn mỗi sáng.
- **Tổng kết** `[13:35]`: Tác giả nhấn mạnh lưu ý quan trọng: *bản tóm tắt không thay thế video — hãy dùng nó để lọc ra video đáng xem rồi xem kỹ*.

## Tài nguyên được nhắc tới trong mô tả

- VPS Hostinger: https://hostinger.com/dung10 (mã giảm giá trong mô tả: `DUNG10`)

## Ứng dụng thực tế

- So sánh trực tiếp mô hình **Hermes Agent trên VPS + Cron Job + Telegram** (`[02:43]`–`[12:39]`) với hệ thống `youtube-notes` hiện tại (GitHub Actions + Cloudflare Pages) để chọn điểm mạnh phù hợp nhu cầu cá nhân.
- Áp dụng tư duy dùng bản tóm tắt như một **bộ lọc ưu tiên** (`[13:35]`): đọc nhanh tóm tắt buổi sáng để chọn đúng 1–2 video chất lượng nhất xem chi tiết.
