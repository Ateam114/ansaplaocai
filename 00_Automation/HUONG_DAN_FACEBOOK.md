# Hướng dẫn thiết lập tự động đăng Facebook Fanpage

## Bước 1: Lấy Page Access Token (làm 1 lần)
1. Vào [Meta Graph API Explorer](https://developers.facebook.com/tools/explorer/).
2. Chọn App của bạn (hoặc tạo 1 App mới loại **Business**).
3. Ở mục **Permissions**, thêm quyền: `pages_manage_posts`, `pages_read_engagement`, `pages_show_list`.
4. Bấm **Generate Access Token**, chọn các Fanpage bạn muốn đăng (**YÊN BÁI ĂN GÌ?**, **ĂN SẬP YÊN BÁI**, **Ăn Là Nghiện Yên Bái**).
5. Copy **Page Access Token** của từng trang.

## Bước 2: Tạo file `00_Automation\facebook_config.json`
Tạo file `00_Automation\facebook_config.json` với nội dung mẫu:
```json
{
  "pages": [
    {
      "name": "YÊN BÁI ĂN GÌ?",
      "page_id": "61577671465878",
      "access_token": "DAN_TOKEN_CUA_BAN_VAO_DAY"
    }
  ]
}
```

## Bước 3: Chạy lệnh đăng thử
```powershell
python 00_Automation\upload_facebook.py --video "Quan_02_Goi_Cuon_Ba_Tieu\04_Xuat_Video\Quan_02_Goi_Cuon_Ba_Tieu.mp4" --desc "Gỏi Cuốn Bà Tiều Yên Bái! #AnSapYenBai #YenBaiAnGi"
```

Trước khi tải lên, công cụ kiểm tra âm thanh. Nếu video không có tiếng hoặc tiếng quá nhỏ, nhạc nền từ `00_Automation\nhac_nen` sẽ được thêm/pha vào và chuẩn hóa. Nếu thư viện nhạc trống, công cụ báo lỗi thay vì đăng video thiếu tiếng.
