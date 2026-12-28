import html
import json
import os
import sys
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TG_CONFIG = os.path.join(BASE_DIR, "telegram_config.json")


def load_telegram_creds() -> tuple[str, str]:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if (not token or not chat_id) and os.path.exists(TG_CONFIG):
        with open(TG_CONFIG, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        token = token or cfg.get("bot_token", "").strip()
        chat_id = chat_id or str(cfg.get("chat_id", "")).strip()
    return token, chat_id


def send_video_for_review(video_path: str, tiktok_caption: str) -> bool:
    token, chat_id = load_telegram_creds()
    if not token or not chat_id:
        print("Thiếu cấu hình TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID.")
        return False
    if not os.path.exists(video_path):
        print(f"Không tìm thấy video: {video_path}")
        return False

    # 1. Gửi video dạng file đính kèm (sendDocument) để tải trực tiếp về điện thoại
    doc_url = f"https://api.telegram.org/bot{token}/sendDocument"
    with open(video_path, "rb") as vf:
        r1 = requests.post(
            doc_url,
            data={"chat_id": chat_id},
            files={"document": (os.path.basename(video_path), vf, "video/mp4")},
            timeout=120,
        )
    r1.raise_for_status()

    # 2 & 3. Gửi Caption + Hashtag TikTok trong thẻ <pre>...</pre> (parse_mode="HTML") + thông báo duyệt
    safe_cap = html.escape(tiktok_caption.strip())
    msg = (
        f"<pre>{safe_cap}</pre>\n\n"
        "Xin mời bạn xem. Nếu ok thì nhấn duyệt đăng"
    )
    msg_url = f"https://api.telegram.org/bot{token}/sendMessage"
    r2 = requests.post(
        msg_url,
        json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"},
        timeout=30,
    )
    r2.raise_for_status()
    print(f"✅ Đã gửi video duyệt & caption TikTok lên Telegram: {os.path.basename(video_path)}")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Cách dùng: python send_review_telegram.py <duong_dan_mp4> <caption_tiktok>")
        sys.exit(1)
    send_video_for_review(sys.argv[1], " ".join(sys.argv[2:]))
