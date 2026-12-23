import json
import os
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FB_CONFIG = os.path.join(BASE_DIR, "facebook_config.json")
FB_POST_INFO = os.path.join(BASE_DIR, "fb_post_info.json")
TG_CONFIG = os.path.join(BASE_DIR, "telegram_config.json")
STATE_FILE = os.path.join(BASE_DIR, "fb_inbox_state.json")


def load_post_info() -> dict:
    if os.path.exists(FB_POST_INFO):
        with open(FB_POST_INFO, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def reply_to_comment(token: str, comment_id: str, message: str):
    url = f"https://graph.facebook.com/v20.0/{comment_id}/comments"
    data = urllib.parse.urlencode({"access_token": token, "message": message}).encode("utf-8")
    urllib.request.urlopen(urllib.request.Request(url, data=data, method="POST"), timeout=15)


def reply_to_inbox(token: str, page_id: str, recipient_id: str, message: str):
    url = f"https://graph.facebook.com/v20.0/{page_id}/messages?access_token={token}"
    payload = json.dumps({
        "recipient": {"id": recipient_id},
        "message": {"text": message},
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=15)


def process_telegram_replies(pages_by_id: dict, state: dict):
    import re
    if not os.path.exists(TG_CONFIG):
        return
    with open(TG_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    token = cfg.get("bot_token", "").strip()
    if not token:
        return
    offset = state.get("tg_offset", 0)
    url = f"https://api.telegram.org/bot{token}/getUpdates?offset={offset}&timeout=2"
    try:
        res = json.loads(urllib.request.urlopen(url, timeout=10).read().decode("utf-8"))
        for upd in res.get("result", []):
            state["tg_offset"] = upd["update_id"] + 1
            msg = upd.get("message", {})
            reply_text = msg.get("text", "").strip()
            low = reply_text.lower()
            if low.startswith("/xuhuong") or any(k in low for k in ["xu hướng", "tăng trưởng", "món gì", "đang hot"]):
                import subprocess
                subprocess.Popen(["python", os.path.join(BASE_DIR, "xu_huong_yen_bai.py")])
                continue
            if low.startswith("/baocao") or any(k in low for k in ["báo cáo", "thống kê"]):
                import subprocess
                subprocess.Popen(["python", os.path.join(BASE_DIR, "thong_ke_kenh.py")])
                continue
            orig_text = msg.get("reply_to_message", {}).get("text", "")
            if not reply_text or not orig_text:
                continue
            m_cmt = re.search(r"\[CMT:([^:]+):([^\]]+)\]", orig_text)
            m_inb = re.search(r"\[INBOX:([^:]+):([^\]]+)\]", orig_text)
            if m_cmt:
                pid, cid = m_cmt.group(1), m_cmt.group(2)
                if pid in pages_by_id:
                    reply_to_comment(pages_by_id[pid]["access_token"], cid, reply_text)
                    send_telegram(f"✅ Đã trả lời bình luận trên [{pages_by_id[pid]['name']}]")
            elif m_inb:
                pid, uid = m_inb.group(1), m_inb.group(2)
                if pid in pages_by_id:
                    reply_to_inbox(pages_by_id[pid]["access_token"], pid, uid, reply_text)
                    send_telegram(f"✅ Đã gửi tin nhắn cho khách trên [{pages_by_id[pid]['name']}]")
    except Exception:
        pass


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"seen_ids": []}


def save_state(state: dict):
    state["seen_ids"] = state["seen_ids"][-500:]
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def send_telegram(text: str, button_text: str = "", button_url: str = ""):
    if not os.path.exists(TG_CONFIG):
        return
    with open(TG_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    token = cfg.get("bot_token", "").strip()
    chat_id = str(cfg.get("chat_id", "")).strip()
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    if button_text and button_url:
        payload["reply_markup"] = json.dumps({
            "inline_keyboard": [[{"text": button_text, "url": button_url}]]
        })
    data = urllib.parse.urlencode(payload).encode("utf-8")
    urllib.request.urlopen(urllib.request.Request(url, data=data, method="POST"), timeout=15)


def check_pages():
    if not os.path.exists(FB_CONFIG):
        return
    with open(FB_CONFIG, "r", encoding="utf-8") as f:
        pages = json.load(f).get("pages", [])

    state = load_state()
    seen = set(state.get("seen_ids", []))
    post_info_map = load_post_info()
    pages_by_id = {p["page_id"]: p for p in pages}

    process_telegram_replies(pages_by_id, state)

    for p in pages:
        pid = p["page_id"]
        pname = p["name"]
        token = p["access_token"]

        # 1. Kiểm tra bình luận mới trên các bài đăng gần nhất
        try:
            url = f"https://graph.facebook.com/v20.0/{pid}/feed?fields=id,object_id,comments.limit(5){{id,from,message,created_time}}&limit=5&access_token={token}"
            res = json.loads(urllib.request.urlopen(url, timeout=15).read().decode("utf-8"))
            for post in res.get("data", []):
                obj_id = str(post.get("object_id", ""))
                post_id = str(post.get("id", ""))
                quan_info = post_info_map.get(obj_id) or post_info_map.get(post_id) or ""
                for c in post.get("comments", {}).get("data", []):
                    cid = c["id"]
                    if cid not in seen:
                        seen.add(cid)
                        sender = c.get("from", {}).get("name", "Khách")
                        msg = c.get("message", "")
                        if msg and sender.strip() != pname.strip():
                            if quan_info:
                                try:
                                    reply_to_comment(token, cid, f"Dạ chào bạn! Bạn liên hệ trực tiếp quán nhé:\n📍 {quan_info}")
                                except Exception:
                                    pass
                            quan_line = f"\n🏪 {quan_info.splitlines()[0]}" if quan_info else ""
                            send_telegram(
                                f"💬 BÌNH LUẬN MỚI\n"
                                f"📌 Trang: {pname}{quan_line}\n"
                                f"👤 {sender}: {msg}\n"
                                f"[CMT:{pid}:{cid}]",
                                button_text="🔗 Xem bài viết Facebook",
                                button_url=f"https://www.facebook.com/{post_id}",
                            )
        except Exception:
            pass

        # 2. Kiểm tra tin nhắn (Inbox) mới
        try:
            url = f"https://graph.facebook.com/v20.0/{pid}/conversations?fields=messages.limit(3){{id,from,message}}&limit=5&access_token={token}"
            res = json.loads(urllib.request.urlopen(url, timeout=15).read().decode("utf-8"))
            for conv in res.get("data", []):
                for m in conv.get("messages", {}).get("data", []):
                    mid = m["id"]
                    if mid not in seen:
                        seen.add(mid)
                        sender = m.get("from", {}).get("name", "Khách")
                        msg = m.get("message", "")
                        if msg and sender != pname:
                            sender_id = m.get("from", {}).get("id", "")
                            replied_users = set(state.get("auto_replied_users", []))
                            if sender_id and sender_id not in replied_users:
                                try:
                                    reply_to_inbox(
                                        token,
                                        pid,
                                        sender_id,
                                        "Dạ chào bạn! Bạn đang quan tâm đến quán nào hoặc món nào ở Yên Bái để mình gửi địa chỉ, SĐT và giờ mở cửa chính xác cho bạn nhé? 🍜❤️",
                                    )
                                    replied_users.add(sender_id)
                                    state["auto_replied_users"] = list(replied_users)[-500:]
                                except Exception:
                                    pass
                            send_telegram(
                                f"📩 TIN NHẮN MỚI\n"
                                f"📌 Trang: {pname}\n"
                                f"👤 {sender}: {msg}\n"
                                f"[INBOX:{pid}:{sender_id}]",
                                button_text="💬 Trả lời khách ngay",
                                button_url=f"https://business.facebook.com/latest/inbox/all?asset_id={pid}",
                            )
        except Exception:
            pass

    state["seen_ids"] = list(seen)
    save_state(state)


if __name__ == "__main__":
    check_pages()
