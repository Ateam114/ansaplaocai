import csv
import json
import os
import re
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
FB_CONFIG = os.path.join(BASE_DIR, "facebook_config.json")
TG_CONFIG = os.path.join(BASE_DIR, "telegram_config.json")
OUTPUT_CSV = os.path.join(ROOT_DIR, "Danh_Sach_SDT_Comment_FB.csv")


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

PHONE_REGEX = re.compile(r"(?:\+84|84|0)(?:[\s.\-]*\d){9,10}")


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("84") and len(digits) >= 11:
        digits = "0" + digits[2:]
    return digits if (digits.startswith("0") and len(digits) in (10, 11)) else ""


def extract_phones(text: str) -> list[str]:
    found = []
    for match in PHONE_REGEX.findall(text or ""):
        norm = normalize_phone(match)
        if norm and norm not in found:
            found.append(norm)
    return found


def load_pages() -> list[dict]:
    if not os.path.exists(FB_CONFIG):
        raise FileNotFoundError(f"Không tìm thấy {FB_CONFIG}")
    with open(FB_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    if "pages" in cfg and isinstance(cfg["pages"], list):
        return cfg["pages"]
    if "page_id" in cfg and "access_token" in cfg:
        return [cfg]
    return []


def fb_get(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url), timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_existing_phones(csv_path: str) -> set[str]:
    seen = set()
    if not os.path.exists(csv_path):
        return seen
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            phone = row.get("So_Dien_Thoai", "").strip()
            if phone:
                seen.add(phone)
    return seen


def main():
    pages = load_pages()
    if not pages:
        print("Chưa cấu hình Page trong facebook_config.json")
        return

    seen_phones = load_existing_phones(OUTPUT_CSV)
    new_rows = []

    for page in pages:
        page_id = page.get("page_id", "").strip()
        token = page.get("access_token", "").strip()
        page_name = page.get("page_name", page_id)
        if not page_id or not token:
            continue

        posts_url = (
            f"https://graph.facebook.com/v20.0/{page_id}/posts"
            f"?fields=id,created_time,permalink_url&limit=25&access_token={urllib.parse.quote(token)}"
        )
        try:
            posts_data = fb_get(posts_url)
        except Exception as e:
            print(f"Lỗi đọc bài viết của Page {page_name}: {e}")
            continue

        for post in posts_data.get("data", []):
            post_id = post.get("id", "")
            post_link = post.get("permalink_url", "")
            comments_url = (
                f"https://graph.facebook.com/v20.0/{post_id}/comments"
                f"?fields=id,from,message,created_time&limit=100&access_token={urllib.parse.quote(token)}"
            )
            try:
                comments_data = fb_get(comments_url)
            except Exception as e:
                print(f"Lỗi đọc bình luận bài {post_id}: {e}")
                continue

            for cmt in comments_data.get("data", []):
                msg = cmt.get("message", "")
                phones = extract_phones(msg)
                if not phones:
                    continue
                author = (cmt.get("from") or {}).get("name", "Ẩn danh")
                cmt_time = cmt.get("created_time", "")
                for phone in phones:
                    if phone in seen_phones:
                        continue
                    seen_phones.add(phone)
                    new_rows.append({
                        "Page": page_name,
                        "Ten_Nguoi_Binh_Luan": author,
                        "So_Dien_Thoai": phone,
                        "Noi_Dung_Binh_Luan": msg.replace("\n", " ").strip(),
                        "Thoi_Gian": cmt_time,
                        "Link_Bai_Viet": post_link,
                    })

    file_exists = os.path.exists(OUTPUT_CSV)
    fieldnames = [
        "Page",
        "Ten_Nguoi_Binh_Luan",
        "So_Dien_Thoai",
        "Noi_Dung_Binh_Luan",
        "Thoi_Gian",
        "Link_Bai_Viet",
    ]
    with open(OUTPUT_CSV, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(new_rows)

    summary = f"Đã quét xong! Tìm thấy {len(new_rows)} số điện thoại mới. Lưu tại: {OUTPUT_CSV}"
    print(summary)
    if new_rows:
        lines = [f"📞 <b>TÌM THẤY {len(new_rows)} SĐT MỚI TỪ COMMENT PAGE:</b>"]
        for r in new_rows[:20]:
            lines.append(f"• <b>{r['So_Dien_Thoai']}</b> - {r['Ten_Nguoi_Binh_Luan']} ({r['Page']})")
        lines.append(f"\n💾 Đã lưu đầy đủ vào: <code>Danh_Sach_SDT_Comment_FB.csv</code>")
        send_telegram("\n".join(lines))
    else:
        send_telegram("📞 Đã quét bình luận trên các Page: chưa có số điện thoại mới nào.")


if __name__ == "__main__":
    main()
