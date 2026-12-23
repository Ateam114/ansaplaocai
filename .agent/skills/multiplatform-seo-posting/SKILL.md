---
name: multiplatform-seo-posting
description: Tiêu chuẩn đăng bài đa nền tảng chuẩn SEO (Facebook Reels, Instagram, Threads, YouTube Shorts, TikTok) cho dự án Ăn Sập Lào Cai / Yên Bái Ăn Gì.
---

# Skill: Đăng Bài Đa Nền Tảng Chuẩn SEO (Lào Cai Mới)

## 1. Quy trình chuẩn cho mỗi quán mới
1. **Check & Setup Google Maps:** Trước khi đăng, kiểm tra quán đã có ghim trên Google Maps chưa; nếu chưa có thì thêm địa điểm lên Maps.
2. **Chuẩn hóa `thong_tin_quan.txt`:** Ghi rõ `Tên quán:` (có dấu tiếng Việt chuẩn theo Google Maps), `Địa chỉ:`, `SĐT:`, `Khu vực:`.
3. **Bỏ ảnh/clip thô vào `01_Anh_Tho` hoặc `02_Quay_Tho`:** Chạy `DANG_BAI_NGAY.bat` (hoặc `python 00_Automation\auto_watch_youtube.py`).

## 2. Cấu trúc Caption chuẩn SEO (Facebook / Instagram / Threads / TikTok)
- **Dòng 1 (Hook + Từ khóa chính):** Chứa đúng **Tên quán có dấu** + khu vực (`Yên Bái` / `Lào Cai`).
- **Dòng 2 (Điểm nổi bật):** Mô tả ngắn gọn món tủ / hương vị / không gian (1–2 dòng).
- **Dòng 3 (Kéo Google Trends):** `🔍 Gõ "[Tên quán]" trên Google Maps hoặc TikTok để xem vị trí chuẩn nhất nhé!`
- **Bình luận đầu tiên (Facebook):** Tự động ghim địa chỉ + SĐT để giữ tương tác và giúp khách tìm đường nhanh.
- **Hashtag chuẩn khu vực:** `#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai`

## 3. Tiêu chuẩn Video & Chống bóp tương tác (Shadowban)
- **Khung hình:** Dọc `1080x1920`, giữ nguyên tỷ lệ ảnh/clip gốc (`force_original_aspect_ratio=decrease` + `pad`), **không cắt xén** món ăn, **không chèn chữ đè** gây rối mắt.
- **Chất lượng:** Full HD bitrate cao (`-crf 16 -b:v 8M`).
- **Chuyển động & Chống trùng lặp:**
  - Tự động xáo trộn thứ tự ảnh/clip (`random.shuffle`) mỗi lần dựng.
  - Áp dụng hiệu ứng **Ken Burns** (zoom vào / lùi ra nhẹ ngẫu nhiên cho từng ảnh) để tạo video mới hoàn toàn.
  - Chọn ngẫu nhiên nhạc nền sôi động trong `00_Automation\nhac_nen\`.
