import json
import os
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FB_CONFIG = os.path.join(BASE_DIR, "facebook_config.json")
STATE_FILE = os.path.join(BASE_DIR, "replied_comments.json")
BIO_LINK = "https://ateam114.github.io/ansaplaocai/"

KEYWORDS = ("ở đâu", "o dau", "địa chỉ", "dia chi", "sđt", "sdt", "số điện thoại", "đặt", "ship", "giá", "gia", "maps", "link", "quán nào", "quan nao")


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


def main():
    if os.getenv("FB_CONFIG_JSON", "").strip():
        pages = json.loads(os.getenv("FB_CONFIG_JSON")).get("pages", [])
    elif os.path.exists(FB_CONFIG):
        with open(FB_CONFIG, "r", encoding="utf-8") as f:
            pages = json.load(f).get("pages", [])
    else:
        print("Không tìm thấy cấu hình Facebook.")
        return

    replied = load_replied()
    reply_text = f"Bạn xem địa chỉ, Google Maps và bấm gọi đặt món trực tiếp tại đây nhé: {BIO_LINK} 😊"
    count = 0

    for p in pages:
        pid = p.get("page_id", "").strip()
        tok = p.get("access_token", "").strip()
        if not pid or not tok:
            continue
        try:
            vids_url = f"https://graph.facebook.com/v21.0/{pid}/videos?fields=id,comments{{id,message,from}}&limit=5&access_token={tok}"
            vids = json.loads(urllib.request.urlopen(vids_url, timeout=15).read().decode("utf-8")).get("data", [])
            for v in vids:
                for c in v.get("comments", {}).get("data", []):
                    cid = c.get("id", "")
                    msg = (c.get("message") or "").lower()
                    sender_id = c.get("from", {}).get("id", "")
                    if not cid or cid in replied or sender_id == pid:
                        continue
                    if any(kw in msg for kw in KEYWORDS):
                        post_url = f"https://graph.facebook.com/v21.0/{cid}/comments"
                        data = urllib.parse.urlencode({"message": reply_text, "access_token": tok}).encode("utf-8")
                        urllib.request.urlopen(urllib.request.Request(post_url, data=data, method="POST"), timeout=15)
                        replied.add(cid)
                        count += 1
                        print(f"✅ Đã trả lời comment {cid}: {msg[:40]}")
        except Exception as e:
            print(f"⚠️ Lỗi Page {pid}: {e}")

    save_replied(replied)
    print(f"Hoàn tất! Đã trả lời {count} bình luận mới.")


if __name__ == "__main__":
    main()
