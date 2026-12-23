import argparse
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IG_CONFIG_FILE = os.path.join(BASE_DIR, "ig_threads_config.json")
CLOUDINARY_CONFIG_FILE = os.path.join(BASE_DIR, "cloudinary_config.json")


def upload_video_to_cloudinary(video_path: str) -> str:
    with open(CLOUDINARY_CONFIG_FILE, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    cloud_name = cfg.get("cloud_name", "").strip()
    api_key = cfg.get("api_key", "").strip()
    api_secret = cfg.get("api_secret", "").strip()
    if not cloud_name or not api_key or not api_secret:
        raise ValueError(
            f"Cloudinary settings are incomplete in {CLOUDINARY_CONFIG_FILE}"
        )

    timestamp = str(int(time.time()))
    signature_base = f"timestamp={timestamp}{api_secret}"
    signature = hashlib.sha1(signature_base.encode("utf-8")).hexdigest()
    boundary = uuid.uuid4().hex
    with open(video_path, "rb") as f:
        video_data = f.read()

    parts = []
    for key, value in (
        ("api_key", api_key),
        ("timestamp", timestamp),
        ("signature", signature),
    ):
        parts.append(
            f"--{boundary}\r\n"
            f"Content-Disposition: form-data; name=\"{key}\"\r\n\r\n"
            f"{value}\r\n".encode("utf-8")
        )
    parts.append(
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(video_path)}\"\r\n"
        f"Content-Type: video/mp4\r\n\r\n".encode("utf-8")
        + video_data
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )

    url = f"https://api.cloudinary.com/v1_1/{urllib.parse.quote(cloud_name, safe='')}/video/upload"
    req = urllib.request.Request(url, data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            res = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace").replace(api_secret, "[REDACTED]")
        raise RuntimeError(
            f"Cloudinary upload failed (HTTP {exc.code}): {detail}"
        ) from exc

    secure_url = res.get("secure_url")
    if not secure_url:
        raise RuntimeError("Cloudinary upload response did not contain secure_url")
    return secure_url


def publish_instagram_reel(ig_user_id: str, access_token: str, video_url: str, caption: str):
    create_url = f"https://graph.facebook.com/v20.0/{ig_user_id}/media"
    data = urllib.parse.urlencode({
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "access_token": access_token,
    }).encode("utf-8")
    res = json.loads(urllib.request.urlopen(urllib.request.Request(create_url, data=data, method="POST"), timeout=30).read().decode("utf-8"))
    creation_id = res["id"]

    for _ in range(20):
        time.sleep(5)
        st = json.loads(urllib.request.urlopen(
            f"https://graph.facebook.com/v20.0/{creation_id}?fields=status_code&access_token={access_token}",
            timeout=15,
        ).read().decode("utf-8"))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram xử lý video lỗi: {st}")

    pub_url = f"https://graph.facebook.com/v20.0/{ig_user_id}/media_publish"
    pub_data = urllib.parse.urlencode({"creation_id": creation_id, "access_token": access_token}).encode("utf-8")
    try:
        pub_res = json.loads(urllib.request.urlopen(urllib.request.Request(pub_url, data=pub_data, method="POST"), timeout=30).read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Instagram media_publish lỗi {e.code}: {err_body}") from e
    print(f"Đăng Instagram Reels thành công! ID: {pub_res.get('id')}")
    return pub_res.get("id")


def publish_threads_video(threads_user_id: str, access_token: str, video_url: str, text: str):
    create_url = f"https://graph.threads.net/v1.0/{threads_user_id}/threads"
    data = urllib.parse.urlencode({
        "media_type": "VIDEO",
        "video_url": video_url,
        "text": text,
        "access_token": access_token,
    }).encode("utf-8")
    res = json.loads(urllib.request.urlopen(urllib.request.Request(create_url, data=data, method="POST"), timeout=30).read().decode("utf-8"))
    creation_id = res["id"]
    for _ in range(20):
        time.sleep(5)
        st = json.loads(urllib.request.urlopen(
            f"https://graph.threads.net/v1.0/{creation_id}?fields=status&access_token={access_token}",
            timeout=15,
        ).read().decode("utf-8"))
        if st.get("status") == "FINISHED":
            break
        if st.get("status") == "ERROR":
            raise RuntimeError(f"Threads xử lý video lỗi: {st}")

    pub_url = f"https://graph.threads.net/v1.0/{threads_user_id}/threads_publish"
    pub_data = urllib.parse.urlencode({"creation_id": creation_id, "access_token": access_token}).encode("utf-8")
    try:
        pub_res = json.loads(urllib.request.urlopen(urllib.request.Request(pub_url, data=pub_data, method="POST"), timeout=30).read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Threads publish lỗi {e.code}: {err_body}") from e
    print(f"Đăng Threads thành công! ID: {pub_res.get('id')}")
    return pub_res.get("id")


def main():
    parser = argparse.ArgumentParser(description="Đăng video lên Instagram Reels")
    parser.add_argument("--video", required=True, help="Đường dẫn file .mp4")
    parser.add_argument("--caption", required=True, help="Caption Reels")
    args = parser.parse_args()

    with open(IG_CONFIG_FILE, "r", encoding="utf-8") as f:
        ig_cfg = json.load(f)
    video_url = upload_video_to_cloudinary(args.video)
    media_id = publish_instagram_reel(
        ig_cfg["ig_user_id"], ig_cfg["access_token"], video_url, args.caption
    )
    print(f"Instagram media ID: {media_id}")
    lines = [f"📸 <b>ĐÃ ĐĂNG INSTAGRAM & THREADS:</b> {os.path.basename(args.video)}", f"• Instagram ID: <code>{media_id}</code>"]
    if ig_cfg.get("threads_user_id") and ig_cfg.get("threads_access_token"):
        t_id = publish_threads_video(
            ig_cfg["threads_user_id"], ig_cfg["threads_access_token"], video_url, args.caption
        )
        print(f"Threads post ID: {t_id}")
        lines.append(f"• Threads ID: <code>{t_id}</code>")
    try:
        from upload_facebook import send_telegram
        send_telegram("\n".join(lines))
    except Exception:
        pass


if __name__ == "__main__":
    main()
