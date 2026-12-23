import csv
import json
import os
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
MAPS_CONFIG = os.path.join(BASE_DIR, "google_maps_config.json")
TG_CONFIG = os.path.join(BASE_DIR, "telegram_config.json")
OUTPUT_CSV = os.path.join(ROOT_DIR, "Danh_Sach_Quan_An_Lao_Cai_Moi.csv")

QUERIES = [
    "đặc sản Lào Cai",
    "quán ăn ngon Sa Pa",
    "thắng cố Bắc Hà",
    "đặc sản Yên Bái",
    "quán ăn ngon Nghĩa Lộ",
]


def load_api_key() -> str:
    if not os.path.exists(MAPS_CONFIG):
        return ""
    with open(MAPS_CONFIG, "r", encoding="utf-8") as f:
        return json.load(f).get("api_key", "").strip()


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


def api_get(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url), timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_existing_ids(csv_path: str) -> set[str]:
    seen = set()
    if not os.path.exists(csv_path):
        return seen
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            pid = row.get("Place_ID", "").strip()
            if pid:
                seen.add(pid)
    return seen


def main():
    api_key = load_api_key()
    if not api_key:
        print("Chưa có api_key trong 00_Automation/google_maps_config.json. Vui lòng điền key rồi chạy lại.")
        return

    seen_ids = load_existing_ids(OUTPUT_CSV)
    new_rows = []

    for q in QUERIES:
        search_url = (
            "https://maps.googleapis.com/maps/api/place/textsearch/json"
            f"?query={urllib.parse.quote(q)}&language=vi&key={urllib.parse.quote(api_key)}"
        )
        res = api_get(search_url)
        for place in res.get("results", []):
            pid = place.get("place_id", "")
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)

            detail_url = (
                "https://maps.googleapis.com/maps/api/place/details/json"
                f"?place_id={urllib.parse.quote(pid)}"
                f"&fields=name,formatted_address,formatted_phone_number,rating,url"
                f"&language=vi&key={urllib.parse.quote(api_key)}"
            )
            detail = api_get(detail_url).get("result", {})
            phone = detail.get("formatted_phone_number", "").strip()
            if not phone:
                continue

            new_rows.append({
                "Place_ID": pid,
                "Tu_Khoa": q,
                "Ten_Quan": detail.get("name", ""),
                "So_Dien_Thoai": phone,
                "Dia_Chi": detail.get("formatted_address", ""),
                "Danh_Gia": detail.get("rating", ""),
                "Link_Maps": detail.get("url", ""),
            })

    file_exists = os.path.exists(OUTPUT_CSV)
    fieldnames = ["Place_ID", "Tu_Khoa", "Ten_Quan", "So_Dien_Thoai", "Dia_Chi", "Danh_Gia", "Link_Maps"]
    with open(OUTPUT_CSV, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(new_rows)

    print(f"Đã quét xong Google Maps! Tìm thấy {len(new_rows)} quán có SĐT mới. Lưu tại: {OUTPUT_CSV}")
    if new_rows:
        lines = [f"📍 <b>GOOGLE MAPS: TÌM THẤY {len(new_rows)} QUÁN CÓ SĐT MỚI</b>"]
        for r in new_rows[:15]:
            lines.append(f"• <b>{r['Ten_Quan']}</b> — {r['So_Dien_Thoai']} ({r['Danh_Gia']}⭐)")
        lines.append("\n💾 Đã lưu đầy đủ vào: <code>Danh_Sach_Quan_An_Lao_Cai_Moi.csv</code>")
        send_telegram("\n".join(lines))


if __name__ == "__main__":
    main()
