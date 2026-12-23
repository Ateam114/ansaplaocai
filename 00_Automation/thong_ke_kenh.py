import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FB_CONFIG = os.path.join(BASE_DIR, "facebook_config.json")
TG_CONFIG = os.path.join(BASE_DIR, "telegram_config.json")


def send_telegram(text: str):
    if not os.path.exists(TG_CONFIG):
        return
    with open(TG_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    token = cfg.get("bot_token", "").strip()
    chat_id = str(cfg.get("chat_id", "")).strip()
    if not token or not chat_id:
        raise ValueError("Telegram config must include bot_token and chat_id")
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, data=data, method="POST"), timeout=15
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Telegram send failed (HTTP {exc.code})") from None
    if not result.get("ok"):
        raise RuntimeError("Telegram rejected the report message")


def main():
    with open(FB_CONFIG, "r", encoding="utf-8") as f:
        pages = json.load(f).get("pages", [])

    report_lines = ["📊 BÁO CÁO CUỐI NGÀY (22:00) – YÊN BÁI ĂN GÌ"]
    for p in pages:
        pid, tok, name = p["page_id"], p["access_token"], p["name"]
        try:
            info_url = f"https://graph.facebook.com/v20.0/{pid}?fields=name,followers_count,fan_count&access_token={tok}"
            info = json.loads(urllib.request.urlopen(info_url, timeout=15).read().decode("utf-8"))
            vids_url = f"https://graph.facebook.com/v20.0/{pid}/videos?fields=id,title,description,views,likes.summary(true),comments.summary(true)&limit=3&access_token={tok}"
            vids = json.loads(urllib.request.urlopen(vids_url, timeout=15).read().decode("utf-8")).get("data", [])

            line_header = f"\n📌 {name.strip()} ({info.get('followers_count', 0)} FL)"
            print(line_header)
            report_lines.append(line_header)
            for v in vids:
                likes = v.get("likes", {}).get("summary", {}).get("total_count", 0)
                cmts = v.get("comments", {}).get("summary", {}).get("total_count", 0)
                raw_desc = (v.get("description") or v.get("title") or "").strip()
                desc = raw_desc.splitlines()[0][:35] if raw_desc else "Video không tiêu đề"
                row = f"  • {v.get('views', 0)} views | {likes}👍 | {cmts}💬 – {desc}"
                print(row)
                report_lines.append(row)
        except Exception as e:
            error = f"\n⚠️ {name}: không lấy được số liệu ({type(e).__name__})"
            print(error)
            report_lines.append(error)

    try:
        from upload_youtube import get_authenticated_service
        yt = get_authenticated_service(os.path.join(BASE_DIR, "client_secret.json"), os.path.join(BASE_DIR, "token.json"))
        res = yt.channels().list(mine=True, part="snippet,statistics").execute()
        for ch in res.get("items", []):
            st = ch["statistics"]
            yt_line = f"\n📺 YouTube ({ch['snippet']['title']}): {st.get('subscriberCount', 0)} Subs | {st.get('viewCount', 0)} Views | {st.get('videoCount', 0)} Videos"
            print(yt_line)
            report_lines.append(yt_line)
    except Exception as e:
        error = f"\n⚠️ YouTube: không lấy được số liệu ({type(e).__name__})"
        print(error)
        report_lines.append(error)

    ig_cfg_path = os.path.join(BASE_DIR, "ig_threads_config.json")
    if os.path.exists(ig_cfg_path):
        try:
            with open(ig_cfg_path, "r", encoding="utf-8") as f:
                ig_cfg = json.load(f)
            ig_id = ig_cfg.get("ig_user_id", "").strip()
            ig_tok = (ig_cfg.get("ig_access_token") or ig_cfg.get("access_token") or "").strip()
            if ig_id and ig_tok:
                ig_url = f"https://graph.facebook.com/v20.0/{ig_id}?fields=username,followers_count,media_count&access_token={ig_tok}"
                ig_info = json.loads(urllib.request.urlopen(ig_url, timeout=15).read().decode("utf-8"))
                ig_line = f"\n📸 Instagram (@{ig_info.get('username', 'IG')}): {ig_info.get('followers_count', 0)} FL | {ig_info.get('media_count', 0)} bài"
                print(ig_line)
                report_lines.append(ig_line)

            th_id = ig_cfg.get("threads_user_id", "").strip()
            th_tok = ig_cfg.get("threads_access_token", "").strip()
            if th_id and th_tok:
                th_url = f"https://graph.threads.net/v1.0/{th_id}?fields=username&access_token={th_tok}"
                th_info = json.loads(urllib.request.urlopen(th_url, timeout=15).read().decode("utf-8"))
                th_posts_url = f"https://graph.threads.net/v1.0/{th_id}/threads?fields=id&limit=5&access_token={th_tok}"
                th_posts = json.loads(urllib.request.urlopen(th_posts_url, timeout=15).read().decode("utf-8")).get("data", [])
                th_line = f"\n🧵 Threads (@{th_info.get('username', 'Threads')}): {len(th_posts)} bài gần đây"
                print(th_line)
                report_lines.append(th_line)
        except Exception as e:
            error = f"\n⚠️ Instagram/Threads: không lấy được số liệu ({type(e).__name__})"
            print(error)
            report_lines.append(error)

    send_telegram("\n".join(report_lines))


if __name__ == "__main__":
    main()