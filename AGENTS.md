# Project Rules — `youtube-notes`

## Execution & Tool Policy

1. **CLI-First:** Ưu tiên sử dụng CLI (PowerShell / Node.js scripts / `git` / `gh` / `supabase`) để thực thi tác vụ nhằm tiết kiệm token và xử lý nhanh.
2. **Fallback:** Chỉ sử dụng MCP hoặc hướng dẫn người dùng thao tác trên GUI (Dashboard) khi công cụ đó không có CLI tương ứng, hoặc khi lệnh CLI bị giới hạn quyền/thất bại.
3. **Safe Verification (Dry-run):**
   - Với các lệnh chỉ đọc dữ liệu (read-only như `git status`, `ls`, `grep`, đọc log): chạy trực tiếp, nhưng lọc output ngắn gọn (không in quá 30–50 dòng log thừa).
   - Với các lệnh có rủi ro thay đổi dữ liệu, xóa file, đẩy code hoặc tác động database/production (như `db push`, `migrate`, `rm`, `deploy`, gọi API ghi dữ liệu): **bắt buộc** chạy kiểm tra trước bằng cờ `--dry-run` (nếu có) hoặc in rõ câu lệnh + phạm vi tác động và chờ người dùng xác nhận trước khi chạy chính thức.
