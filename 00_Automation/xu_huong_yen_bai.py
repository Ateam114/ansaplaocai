import json
import os
import urllib.parse
import urllib.request
from pytrends.request import TrendReq

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TG_CONFIG = os.path.join(BASE_DIR, "telegram_config.json")


def send_telegram(text: str):
    if not os.path.exists(TG_CONFIG):
        return
    with open(TG_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    token = cfg.get("bot_token", "").strip()
    chat_id = str(cfg.get("chat_id", "")).strip()
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    urllib.request.urlopen(urllib.request.Request(url, data=data, method="POST"), timeout=15)


def fetch_trends(pytrends, kw: str, timeframe: str, geo: str):
    try:
        pytrends.build_payload([kw], cat=71, timeframe=timeframe, geo=geo)
        related = pytrends.related_queries().get(kw, {})
        top_df = related.get("top")
        rising_df = related.get("rising")
        top_list = top_df["query"].head(5).tolist() if (top_df is not None and not top_df.empty) else []
        rising_list = rising_df["query"].head(5).tolist() if (rising_df is not None and not rising_df.empty) else []
        return top_list, rising_list, None
    except Exception as e:
        return [], [], str(e)


def main():
    pytrends = TrendReq(hl="vi-VN", tz=420)
    lines = ["🔥 BÁO CÁO NGHIÊN CỨU SÂU XU HƯỚNG ẨM THỰC — LÀO CAI MỚI"]

    # 1. Quét cấp tỉnh (30 ngày & 90 ngày để đủ dữ liệu địa phương)
    regions = [("Lào Cai", "VN-02"), ("Yên Bái", "VN-06")]
    lines.append("\n📍 1. CẤP TỈNH (30–90 ngày qua):")
    for region_name, geo_code in regions:
        region_hits = []
        for kw in ["ăn gì", "quán ngon", "lẩu", "cà phê"]:
            top_l, rising_l, _ = fetch_trends(pytrends, kw, "today 3-m", geo_code)
            if top_l or rising_l:
                part = f"  • '{kw}': "
                if top_l:
                    part += "Tìm nhiều [" + ", ".join(top_l[:3]) + "] "
                if rising_l:
                    part += "Đang tăng [" + ", ".join(rising_l[:3]) + "]"
                region_hits.append(part)
        if region_hits:
            lines.append(f"▶ {region_name} ({geo_code}):")
            lines.extend(region_hits)
        else:
            lines.append(f"▶ {region_name} ({geo_code}): Chưa đủ lượng tìm kiếm cấp tỉnh.")

    # 2. Quét từ khóa địa phương trên toàn quốc (7 ngày = đang hot, 90 ngày = đã & đang phát triển)
    lines.append("\n🌏 2. TỪ KHÓA ĐỊA PHƯƠNG (7 ngày & 90 ngày):")
    local_kws = ["đặc sản lào cai", "đặc sản yên bái", "quán ngon lào cai", "quán ngon yên bái", "sapa ăn gì"]
    for kw in local_kws:
        top_7, rising_7, _ = fetch_trends(pytrends, kw, "now 7-d", "VN")
        top_90, rising_90, _ = fetch_trends(pytrends, kw, "today 3-m", "VN")
        if top_7 or rising_7 or top_90 or rising_90:
            lines.append(f"▶ '{kw}':")
            if rising_7:
                lines.append("  • Đang bùng nổ (7 ngày): " + ", ".join(rising_7[:4]))
            if top_7:
                lines.append("  • Tìm nhiều (7 ngày): " + ", ".join(top_7[:4]))
            if rising_90:
                lines.append("  • Đang phát triển (90 ngày): " + ", ".join(rising_90[:4]))
            if top_90 and not top_7:
                lines.append("  • Bền vững (90 ngày): " + ", ".join(top_90[:4]))

    # 3. Ngành hàng F&B đang tăng trưởng chung (7 ngày)
    lines.append("\n🚀 3. MÓN / NGÀNH HÀNG ĐANG HOT (7 ngày):")
    hot_dishes = []
    for kw in ["lẩu", "nướng", "ăn vặt"]:
        top_l, rising_l, _ = fetch_trends(pytrends, kw, "now 7-d", "VN")
        if rising_l or top_l:
            lines.append(f"▶ '{kw}':")
            if rising_l:
                lines.append("  • Tăng mạnh: " + ", ".join(rising_l[:4]))
                hot_dishes.extend(rising_l[:1])
            if top_l:
                lines.append("  • Tìm nhiều: " + ", ".join(top_l[:4]))
                if not rising_l:
                    hot_dishes.extend(top_l[:1])

    # 4. Link bấm-là-ra-ngay cho Google Maps, TikTok, Facebook (khu vực Lào Cai mới)
    if not hot_dishes:
        hot_dishes = ["lẩu cá tầm", "gà nướng"]
    lines.append("\n🔗 <b>4. MỞ NHANH TRÊN MAPS / TIKTOK / FACEBOOK (Lào Cai mới):</b>")
    for dish in hot_dishes[:2]:
        q_lc = urllib.parse.quote_plus(f"{dish} Lào Cai")
        q_yb = urllib.parse.quote_plus(f"{dish} Yên Bái")
        lines.append(f"🍽 <b>Món: {dish}</b>")
        lines.append(f'  • <a href="https://www.google.com/maps/search/{q_lc}">Maps Lào Cai</a> | <a href="https://www.google.com/maps/search/{q_yb}">Maps Yên Bái</a>')
        lines.append(f'  • <a href="https://www.tiktok.com/search?q={q_lc}">TikTok</a> | <a href="https://www.facebook.com/search/top?q={q_lc}">Facebook</a>')

    # 5. Gợi ý bài đăng tìm quán & mẫu liên hệ xin phép dùng ảnh
    top_dish = hot_dishes[0]
    lines.append("\n✍️ <b>5. GỢI Ý BÀI ĐĂNG TÌM QUÁN (Copy-paste):</b>")
    lines.append(
        f"<i>[GÓC HỎI THẬT] Tìm quán {top_dish} / đặc sản Lào Cai mới chuẩn vị người bản địa hay ăn! "
        f"Bác nào biết quán ruột ngon thật, giá hợp lý khu vực Lào Cai - Sa Pa - Bắc Hà - Yên Bái "
        f"comment tên quán + địa chỉ giúp mình nhé, mình xin phép liên hệ review lan tỏa giúp quán ạ!</i>"
    )
    lines.append("\n📩 <b>MẪU TIN NHẮN XIN PHÉP QUÁN:</b>")
    lines.append(
        f"<i>Chào anh/chị chủ quán, em đang làm kênh chia sẻ đặc sản Lào Cai mới. "
        f"Thấy quán mình được khen món {top_dish}, anh/chị cho phép em dùng vài ảnh món ăn của quán "
        f"(ghi rõ nguồn & địa chỉ) để đăng bài giới thiệu tới khách du lịch nhé!</i>"
    )

    report = "\n".join(lines)
    print(report)
    send_telegram(report)


if __name__ == "__main__":
    main()
