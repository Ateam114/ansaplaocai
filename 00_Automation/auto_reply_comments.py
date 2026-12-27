import json
import os
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FB_CONFIG = os.path.join(BASE_DIR, "facebook_config.json")
STATE_FILE = os.path.join(BASE_DIR, "replied_comments.json")
BIO_LINK = "https://ateam114.github.io/ansaplaocai/"
API_VER = "v19.0"

KEYWORDS = (
    "ở đâu", "o dau", "địa chỉ", "dia chi", "sđt", "sdt", "số điện thoại",
    "đặt", "ship", "giá", "gia", "maps", "link", "quán nào", "quan nao",
)


def load_replied() -> set[str]:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()


def save_replied(replied: set[str]):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(replied), f, indent=2, ensure_ascii=False)


def get_page_access_token(page_id: str, system_token: str) -> str:
    url = f"https://graph.facebook.com/{API_VER}/{page_id}?fields=access_token&access_token={urllib.parse.quote(system_token)}"
    data = json.loads(urllib.request.urlopen(url, timeout=15).read().decode("utf-8"))
    return data.get("access_token", "").strip()


def main():
    system_token = os.getenv("FB_SYSTEM_TOKEN", "").strip()
    pages = []

    if os.getenv("FB_CONFIG_JSON", "").strip():
        cfg = json.loads(os.getenv("FB_CONFIG_JSON"))
        system_token = system_token or cfg.get("system_user_token", "").strip()
        pages = cfg.get("pages", [])
    elif os.path.exists(FB_CONFIG):
        with open(FB_CONFIG, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        system_token = system_token or cfg.get("system_user_token", "").strip()
        pages = cfg.get("pages", [])
    else:
        print("Không tìm thấy cấu hình Facebook.")
        return

    replied = load_replied()
    reply_text = f"Bạn xem địa chỉ, Google Maps và bấm gọi đặt món trực tiếp tại đây nhé: {BIO_LINK} 😊"
    count = 0

    for p in pages:
        pid = p.get("page_id", "").strip()
        if not pid:
            continue
        try:
            if system_token:
                page_tok = get_page_access_token(pid, system_token)
            else:
                page_tok = p.get("access_token", "").strip()
            if not page_tok:
                continue

            posts_url = (
                f"https://graph.facebook.com/{API_VER}/{pid}/posts"
                f"?fields=id,comments.limit(10){{id,from,message,comments.limit(10){{from}}}}&limit=5"
                f"&access_token={urllib.parse.quote(page_tok)}"
            )
            posts = json.loads(urllib.request.urlopen(posts_url, timeout=15).read().decode("utf-8")).get("data", [])

            for post in posts:
                for c in post.get("comments", {}).get("data", []):
                    cid = c.get("id", "")
                    msg = (c.get("message") or "").lower()
                    sender_id = c.get("from", {}).get("id", "")
                    if not cid or cid in replied or sender_id == pid:
                        continue
                    # Kiểm tra trực tiếp trên Facebook xem Page đã trả lời bình luận này chưa (tránh lặp khi chạy GitHub Actions)
                    existing_replies = c.get("comments", {}).get("data", [])
                    if any(r.get("from", {}).get("id") == pid for r in existing_replies):
                        replied.add(cid)
                        continue
                    if any(kw in msg for kw in KEYWORDS):
                        reply_url = f"https://graph.facebook.com/{API_VER}/{cid}/comments"
                        data = urllib.parse.urlencode({
                            "message": reply_text,
                            "access_token": page_tok,
                        }).encode("utf-8")
                        urllib.request.urlopen(urllib.request.Request(reply_url, data=data, method="POST"), timeout=15)
                        replied.add(cid)
                        count += 1
                        print(f"✅ Đã trả lời comment {cid}: {msg[:40]}")
        except Exception as e:
            print(f"⚠️ Lỗi Page {pid}: {e}")

    save_replied(replied)
    print(f"Hoàn tất! Đã trả lời {count} bình luận mới.")


if __name__ == "__main__":
    main()
