# Google Antigravity Just Built Me an AI Agent Team for Work

- **Kênh**: Grace Leung
- **Ngày đăng**: 2026-12-25
- **Link video gốc**: https://www.youtube.com/watch?v=7biuovOF5b8

> ⚠️ Cảnh báo: Video hiện chưa có transcript/phụ đề (`has_transcript: false`). Bản tóm tắt này chỉ dựa trên metadata và mô tả (description) của video.

Video hướng dẫn cách dùng các mô hình Gemini mới nhất bên trong **Google Antigravity** để xây dựng một đội ngũ AI Agent phục vụ công việc thực tế **mà không cần viết code** — từ một agent đơn lẻ, phối hợp nhiều agent trên dự án thực (short clips, landing page, page reviews, lịch làm việc hằng tuần) cho tới chạy tự động hóa ([00:00]–[18:02], nguồn: https://www.youtube.com/watch?v=7biuovOF5b8). Lưu ý từ mô tả: một số tính năng như **Orchestrator mode** và **scheduled cloud automations** yêu cầu gói trả phí (ví dụ: Google AI Pro).

## Nội dung chi tiết (theo khung TIMESTAMPS từ mô tả video)

### 1. Xây dựng AI Agents với các mô hình Gemini & lý do chọn Antigravity
- **Build AI Agents with Gemini Models** `[00:00]`: Mở đầu bài toán tự xây dựng AI Agent bằng các mô hình Gemini mới mà không cần lập trình.
- **Why Antigravity and not Gemini app?** `[00:28]`: So sánh/lý giải lý do nên dùng Google Antigravity thay vì chỉ dùng ứng dụng Gemini thông thường để dựng agent.

### 2. Làm quen không gian làm việc và cách chọn model
- **The Agent Workspace** `[02:15]`: Giới thiệu giao diện không gian làm việc (workspace) của agent trong Antigravity.
- **How to Pick Gemini Models?** `[04:31]`: Hướng dẫn lựa chọn mô hình Gemini phù hợp; mô tả cũng nhấn mạnh **Claude và Gemini có thể làm việc cùng trong một đội**.

### 3. Tác vụ thực tế đầu tiên & đóng gói quy trình thành Skills
- **The First Real Task** `[05:24]`: Triển khai tác vụ công việc thực tế đầu tiên với agent (mô tả liệt kê các ví dụ dự án: short clips, landing page, page reviews, weekly routine).
- **Create Gemini Skills** `[07:29]`: Tạo các **Gemini Skills** để tái sử dụng quy trình.

### 4. Mở rộng thành Custom Agent & hiểu các Agent Patterns
- **When Skill Isn't Enough: Custom Agent** `[08:15]`: Phân biệt thời điểm Skill không còn đủ và cần nâng cấp lên **Custom Agent**.
- **Understanding Agent Patterns** `[10:21]`: Tổng quan các mô hình/kiến trúc phối hợp agent (agent patterns) khi nhiều agent cùng làm việc.

### 5. Tự động hóa bằng Browser Agent, chạy độc lập & Remote Agents
- **Use Browser Agent** `[14:33]`: Cách sử dụng **Browser Agent** trong Antigravity.
- **Let Your Agent Run on Its Own** `[16:02]`: Cho phép agent tự vận hành độc lập.
- **Antigravity Remote Agents** `[16:44]`: Giới thiệu **Antigravity Remote Agents** (lưu ý: scheduled cloud automations cần gói trả phí như Google AI Pro).

### 6. Mẹo tiết kiệm token
- **Tips to Save Token Usage** `[18:02]`: Phần cuối video chia sẻ các mẹo tối ưu lượng token khi sử dụng agent.

## Tài nguyên được nhắc tới trong mô tả

- Google Antigravity Desktop App: https://antigravity.google/download
- Gemini Marketing Setup Kit: https://www.graceleung.com/gemini-marketing-setup-kit/
- Video liên quan:
  - *Gemini Agent Is Your NEW Way to Work (Gemini Tasks)*: https://youtu.be/Dr222Xcx1xM
  - *Finally Understand AI Agents & Skills*: https://youtu.be/Pbn-i8GBU2E
- Playlist *Google AI for Marketing*: https://www.youtube.com/playlist?list=PLgvqWBt14woLjBrW5UMP-njvC8DhTJNvq

## Ứng dụng thực tế

- Đối chiếu trực tiếp mô hình **Skill → Custom Agent → Multi-Agent Pattern** (`[07:29]`–`[10:21]`) với cấu trúc `.agent/skills/` và quy trình tự động hóa hiện có trong repo `youtube-notes`.
- Khi cần xây luồng làm việc đa agent, cân nhắc phối hợp thế mạnh giữa Gemini và Claude thay vì giới hạn trong một mô hình duy nhất.
- Xem trực tiếp các mốc `[16:44]` (Remote Agents) và `[18:02]` (mẹo tiết kiệm token) nếu bạn đang chạy lịch tự động hằng ngày trên Remote Agent.
