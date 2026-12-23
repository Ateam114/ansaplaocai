# Hướng dẫn thiết lập đăng video YouTube tự động

## Bước 1: Cài đặt thư viện Python (chỉ làm 1 lần)
Mở terminal tại thư mục dự án và chạy:
```powershell
pip install -r 00_Automation\requirements.txt
```

## Bước 2: Lấy file `client_secret.json` (chỉ làm 1 lần)
1. Vào [Google Cloud Console](https://console.cloud.google.com/), tạo hoặc chọn 1 Project.
2. Vào **APIs & Services → Library**, tìm **YouTube Data API v3** và bấm **Enable**.
3. Vào **APIs & Services → OAuth consent screen**, chọn **External**, điền tên app (vd: `An Sap Yen Bai Uploader`) và thêm email của bạn vào mục **Test users**.
4. Vào **APIs & Services → Credentials → Create Credentials → OAuth client ID** → chọn **Desktop app**.
5. Tải file JSON về, đổi tên thành `client_secret.json` và đặt vào thư mục `00_Automation\`.

## Bước 3: Chạy lệnh đăng video
Lần đầu chạy, trình duyệt sẽ mở ra để bạn đăng nhập tài khoản YouTube và bấm Cho phép. Các lần sau sẽ tự động hoàn toàn (không cần đăng nhập lại):

```powershell
python 00_Automation\upload_youtube.py `
  --video "Quan_01_Goi_Ca_Ong_Nat\04_Xuat_Video\Goi_Ca_Ong_Nat.mp4" `
  --title "Gỏi Cá Ông Nát Yên Bái - Đặc Sản Tây Bắc Ngon Nhức Nách! | Ăn Sập Yên Bái" `
  --desc "Khám phá món Gỏi Cá Ông Nát trứ danh tại Yên Bái! #shorts #AnSapYenBai #GoiCaOngNat" `
  --privacy private
```

*(Đổi `--privacy private` thành `--privacy public` khi bạn muốn đăng công khai ngay.)*

Trước khi tải lên, công cụ kiểm tra âm thanh. Nếu video không có tiếng hoặc tiếng quá nhỏ, nhạc nền từ `00_Automation\nhac_nen` sẽ được thêm/pha vào và chuẩn hóa. Nếu thư viện nhạc trống, công cụ báo lỗi thay vì đăng video thiếu tiếng.
