import datetime
import json
import os
import sys

BASE = r"D:\02_Video_Nội dung _ Content _ 视频内容\AN_SAP_YEN_BAI"
sys.path.insert(0, os.path.join(BASE, "00_Automation"))
import upload_facebook as uf

with open(os.path.join(BASE, "00_Automation", "facebook_config.json"), "r", encoding="utf-8") as f:
    pages = json.load(f).get("pages", [])

schedule = [
    ("Quan_03_Bun_Ca_Cay_Hai_Phong", "2026-12-23 06:30", 'Bún Cá Cay Hải Phòng – Đặc Sản Ngon Nhức Nách! | Yên Bái Ăn Gì\n\n🔍 Gõ "Bún Cá Cay Hải Phòng" trên Google Maps hoặc TikTok để xem vị trí chuẩn nhất nhé!\n#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai'),
    ("Quan_10_Banh_Trang_271_Hoang_Hoa_Tham", "2026-12-24 06:30", 'Bánh tráng Huỳnh Như Yên Bái – Quán Ăn Vặt 5 Sao Tại 271 Hoàng Hoa Thám!\n\n🔍 Gõ "Bánh tráng Huỳnh Như" trên Google Maps hoặc TikTok để xem vị trí chuẩn nhất nhé!\n📞 0796 783 386\n#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai'),
    ("Quan_04_Long_Lon_Chao_Long_Cua_Thanh_K5", "2026-12-25 06:30", 'Lòng Lợn Cháo Lòng Cửa Thành K5 – Chuẩn Vị Yên Bái!\n\n📍 156 Trần Phú, TP. Yên Bái | 📞 0342.900.225\n🔍 Gõ "Lòng Lợn Cháo Lòng Cửa Thành K5" trên Google Maps hoặc TikTok để xem đường đi nhé!\n#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai'),
    ("Quan_01_Goi_Ca_Ong_Nat", "2026-12-26 06:30", 'Gỏi cá Ông Nát Yên Bái – Đặc Sản Nhất Định Phải Thử!\n\n🔍 Gõ "Gỏi cá ông Nat Yên Bái" trên Google Maps hoặc TikTok là ra ngay vị trí chuẩn nhất nhé!\n#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai'),
    ("Quan_09_Banh_Chuoi_Luc_Yen", "2026-12-27 06:30", 'Bánh Chuối Lục Yên — Đặc Sản Dân Dã Ngon Quên Lối Về!\n\n🔍 Gõ "Bánh Chuối Lục Yên" trên TikTok hoặc Facebook, hoặc gọi 0382.310.241 (có ship TP. Yên Bái) nhé!\n#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai'),
]

for q, dt_str, desc in schedule:
    vid = os.path.join(BASE, q, "04_Xuat_Video", f"{q}_7ngay.mp4")
    ts = int(datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M").timestamp())
    for p in pages:
        try:
            res = uf.upload_video_to_page(p["page_id"], p["access_token"], vid, desc, schedule_time=ts)
            print("SCHEDULED:", q, p["name"], dt_str, res.get("id"))
        except Exception as e:
            print("ERR:", q, p["name"], e)
