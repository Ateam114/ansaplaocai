"""Gửi thông báo trạng thái đăng bài / lỗi về Telegram."""
import os
import requests


def send_telegram(message: str, enabled: bool = True) -> bool:
    if not enabled:
        return False
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("[Telegram] Bỏ qua vì chưa cấu hình TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID.")
        return False
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        resp = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=15)
        resp.raise_for_status()
        return True
    except Exception as exc:
        print(f"[Telegram] Gửi thông báo thất bại: {exc}")
        return False
