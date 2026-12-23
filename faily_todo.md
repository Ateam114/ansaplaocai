# Faily Todo – Dự án Ăn Sập Yên Bái / Yên Bái Ăn Gì

## Việc cần bổ sung sau
- [ ] **Facebook Graph API – Bổ sung quyền tự động bình luận (`pages_manage_engagement`):**
  - Hiện tại `upload_facebook.py` đã đăng video thành công lên cả 3 Fanpage, nhưng bước tự động bình luận địa chỉ & SĐT quán dưới bài đăng đang báo lỗi `HTTP 403: Forbidden`.
  - **Cách xử lý sau:** Vào [Meta Graph API Explorer](https://developers.facebook.com/tools/explorer/) (App `iCast TiengTrung_1`), thêm quyền `pages_manage_engagement`, bấm **Generate Access Token** lại rồi đổi sang Page Access Token vĩnh viễn cập nhật vào `00_Automation\facebook_config.json`.
