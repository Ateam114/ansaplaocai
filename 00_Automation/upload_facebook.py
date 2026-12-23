import argparse
import json
import os
import urllib.parse
import urllib.request

from video_audio import ensure_audible_audio

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "facebook_config.json")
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


def upload_video_to_page(page_id: str, access_token: str, video_path: str, description: str, schedule_time: int | None = None):
    """Upload a video (.mp4) to a Facebook Fanpage via Graph API (supports scheduling)."""
    import mimetypes
    import uuid

    ensure_audible_audio(video_path)
    url = f"https://graph-video.facebook.com/v20.0/{page_id}/videos"
    boundary = uuid.uuid4().hex
    mime_type = mimetypes.guess_type(video_path)[0] or "video/mp4"

    with open(video_path, "rb") as f:
        video_data = f.read()

    fields = [("access_token", access_token), ("description", description)]
    if schedule_time:
        fields.extend([("published", "false"), ("scheduled_publish_time", str(schedule_time))])

    parts = []
    for key, val in fields:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{val}\r\n".encode("utf-8"))

    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"{os.path.basename(video_path)}\"\r\n"
        f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8")
        + video_data
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )

    body = b"".join(parts)
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

    print(f"Đang đăng lên Fanpage {page_id}: {video_path} ...")
    with urllib.request.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        print(f"Đăng Facebook thành công! Video ID: {result.get('id')}")
        return result


def comment_on_video(access_token: str, video_id: str, message: str):
    """Post a comment (e.g. address & phone number) on a newly uploaded Facebook video."""
    import urllib.parse

    url = f"https://graph.facebook.com/v20.0/{video_id}/comments"
    data = urllib.parse.urlencode({"access_token": access_token, "message": message}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        print(f"Đã bình luận địa chỉ/SĐT lên video {video_id}: {result.get('id')}")
        return result


def main():
    parser = argparse.ArgumentParser(description="Tự động đăng video lên Facebook Fanpage")
    parser.add_argument("--video", required=True, help="Đường dẫn file .mp4")
    parser.add_argument("--desc", default="", help="Caption bài viết")
    args = parser.parse_args()

    if not os.path.exists(CONFIG_FILE):
        raise FileNotFoundError(
            f"Chưa có {CONFIG_FILE}. Xem hướng dẫn trong 00_Automation/HUONG_DAN_FACEBOOK.md"
        )

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    results = []
    for page in cfg.get("pages", []):
        res = upload_video_to_page(page["page_id"], page["access_token"], args.video, args.desc)
        results.append(f"• Page <code>{page['page_id']}</code> → ID: <code>{res.get('id')}</code>")
    if results:
        send_telegram(f"📘 <b>ĐÃ ĐĂNG FACEBOOK:</b> {os.path.basename(args.video)}\n" + "\n".join(results))


if __name__ == "__main__":
    main()
