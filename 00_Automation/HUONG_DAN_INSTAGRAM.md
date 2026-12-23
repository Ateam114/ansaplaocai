# Đăng video lên Instagram Reels

Luồng đăng tải video dùng Cloudinary để tạo URL HTTPS mà Instagram có thể truy cập. Video được lưu trong tài khoản Cloudinary của bạn; xóa asset trên Cloudinary khi không cần lưu nữa.

## Thiết lập Cloudinary

1. Tạo hoặc đăng nhập tài khoản Cloudinary.
2. Trong Dashboard, lấy **Cloud name**, **API Key** và **API Secret**.
3. Tạo file `00_Automation\cloudinary_config.json`:

```json
{
  "cloud_name": "CLOUD_NAME_CUA_BAN",
  "api_key": "API_KEY_CUA_BAN",
  "api_secret": "API_SECRET_CUA_BAN"
}
```

Giữ file cấu hình này riêng trên máy, không gửi API Secret qua chat hoặc đưa vào mã nguồn công khai.

## Đăng Reels thủ công

Đảm bảo `00_Automation\ig_threads_config.json` đã có `ig_user_id` và Instagram access token, sau đó chạy từ thư mục dự án:

```powershell
python 00_Automation\upload_instagram_threads.py --video "Quan_03_Bun_Ca_Cay_Hai_Phong\04_Xuat_Video\Quan_03_Bun_Ca_Cay_Hai_Phong.mp4" --caption "Caption của bài đăng"
```

Luồng tự động trong `auto_watch_youtube.py` cũng dùng cấu hình Cloudinary này khi đăng Instagram Reels.
