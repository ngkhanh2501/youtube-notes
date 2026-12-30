# Khác Biệt Quá Lớn Giữa 2 Model Mạnh Nhất Của ChatGPT và Claude

- **Kênh**: Dũng Lại Lập Trình
- **Ngày đăng**: 2026-12-27
- **Link video gốc**: https://www.youtube.com/watch?v=9WUkpg6FXlA

> ⚠️ Cảnh báo: Video hiện chưa có transcript/phụ đề (`has_transcript: false`). Bản tóm tắt này chỉ dựa trên metadata và mô tả (description) của video.

Video so sánh trực tiếp hai mô hình AI mạnh nhất của OpenAI và Anthropic — **ChatGPT Astra 6.3** và **Claude Opus 5.6** — trên cùng một quy trình tạo video AI quảng cáo (lên kịch bản, viết prompt và đạo diễn biên kịch, nguồn: https://www.youtube.com/watch?v=9WUkpg6FXlA).

## Nội dung chi tiết (theo mô tả video)

### 1. Bài toán so sánh 2 mô hình
- **Đối tượng so sánh**: **ChatGPT Astra 6.3** (OpenAI) vs **Claude Opus 5.6** (Anthropic).
- **Tiêu chí thử nghiệm**: Chạy cùng một workflow sản xuất video quảng cáo AI để đối chiếu chất lượng lên kịch bản, viết prompt và vai trò đạo diễn biên kịch.

### 2. Quy trình 7 bước tạo video AI của Dũng
1. Lên ý tưởng và danh sách cảnh quay với **Claude**.
2. Dùng ảnh và giọng thật của chính tác giả làm dữ liệu tham chiếu (reference).
3. Tạo thử **3 cảnh 5 giây** để kiểm tra độ giống gương mặt và giọng nói trước khi sản xuất dài.
4. Tạo **3 cảnh dài 30 giây** bằng **Muse Video 2**.
5. Phân tích video đầu ra, chọn đoạn đạt chất lượng và loại bỏ đoạn lỗi.
6. Dựng phim, chỉnh màu, thêm hạt phim (film grain), nhạc nền và âm thanh.
7. Xem lại tổng thể và làm lại những cảnh chưa đủ chân thực.

### 3. Bộ công cụ & tài nguyên được nhắc tới
- **Claude Opus 5.6**: Lên kịch bản, viết prompt và hỗ trợ dựng phim.
- **Muse Video 2** (trên Higgsfield): Tạo hình ảnh và giọng nói.
- **ElevenLabs Music** (trên Higgsfield): Tạo nhạc nền.
- **FFmpeg**: Cắt ghép, chỉnh màu và trộn âm thanh.
- **Skill `higgsfield-muse-director`**: https://film.dunglailaptrinh.com

## Ứng dụng thực tế

- Áp dụng bước **test ngắn 3 cảnh 5 giây** với ảnh & giọng mẫu trước khi render cảnh dài 30 giây để tránh lãng phí credit.
- Kết hợp **FFmpeg** cho khâu hậu kỳ (cắt ghép, chỉnh màu, trộn âm thanh) để chuẩn hóa chất lượng đầu ra sau khi sinh video bằng AI.
- Tham khảo skill `higgsfield-muse-director` tại https://film.dunglailaptrinh.com nếu muốn thử lại workflow tương tự.
