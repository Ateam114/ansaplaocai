# Đưa hệ thống báo cáo lên GitHub và chạy Telegram bot

## Những gì được đưa lên GitHub

Đưa source Python, `requirements.txt`, tài liệu `.md`, `.gitignore`, workflow `.github/workflows/daily-report.yml` và `render.yaml` lên một repository **Private**. `.gitignore` loại cấu hình chứa khóa, token, dữ liệu runtime, video, ảnh, nhạc và danh bạ.

Không bỏ qua `.gitignore` để ép thêm bất kỳ file cấu hình bí mật nào lên GitHub. Các khóa đã từng được lưu trong thư mục dự án nên cần thay mới trước khi triển khai.

## Báo cáo tự động hàng ngày trên GitHub Actions

Trong repository, vào **Settings → Secrets and variables → Actions → New repository secret**. Tạo bốn secrets với nội dung JSON tương ứng:

- `FACEBOOK_CONFIG_JSON`: nội dung cấu hình Facebook, gồm danh sách ba Page và Page Access Token mới.
- `TELEGRAM_CONFIG_JSON`: cấu hình bot Telegram và chat ID.
- `YOUTUBE_CLIENT_SECRET_JSON`: nội dung OAuth client secret.
- `YOUTUBE_TOKEN_JSON`: nội dung OAuth token YouTube mới/đang dùng.

Workflow gửi báo cáo hằng ngày lúc **22:00 giờ Việt Nam**. Chạy thử ngay tại **Actions → Daily channel report → Run workflow**.

## Telegram bot nhận lệnh `/baocao`

Tạo một background worker trên Render từ repository. Blueprint `render.yaml` khai báo worker. Thêm cùng bốn biến môi trường như trên trong phần Environment của Render. Không bật đồng thời một tiến trình polling Telegram thứ hai bằng cùng bot token; chỉ một poller được dùng `getUpdates`.

Sau khi worker chạy, nhắn `/start` hoặc `/baocao` cho bot. Bot chỉ nhận lệnh từ chat ID đã đặt trong `TELEGRAM_CONFIG_JSON`.

## Lưu ý

- Actions chỉ chạy theo lịch hoặc khi bấm chạy thủ công; Render worker mới giữ bot chạy liên tục.
- YouTube token phải còn refresh token hợp lệ. Nếu hết quyền, tạo OAuth token mới rồi cập nhật secret.
- Bài đăng và quyền Page phụ thuộc vào quyền của các access token.
- Kiểm tra log triển khai sau lần chạy đầu; không dán token/secret vào issue, chat hoặc log.
