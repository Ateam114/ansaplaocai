import argparse
import base64
import glob
import json
import os
import random
import re
import subprocess
import time
import urllib.request

from upload_youtube import get_authenticated_service, upload_video
from upload_facebook import comment_on_video, upload_video_to_page
from upload_instagram_threads import publish_instagram_reel, upload_video_to_cloudinary
from video_audio import ensure_audible_audio

FB_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "facebook_config.json")
FB_POST_INFO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fb_post_info.json")
GEMINI_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gemini_config.json")
OPENAI_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "openai_config.json")
IG_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ig_threads_config.json")
TELEGRAM_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "telegram_config.json")


def save_fb_post_info(video_id: str, extra_info: str):
    if not video_id or not extra_info:
        return
    data = {}
    if os.path.exists(FB_POST_INFO_FILE):
        with open(FB_POST_INFO_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    data[str(video_id)] = extra_info
    with open(FB_POST_INFO_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def send_telegram(message: str):
    if not os.path.exists(TELEGRAM_CONFIG_FILE):
        return
    try:
        import urllib.parse
        with open(TELEGRAM_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        token = cfg.get("bot_token", "").strip()
        chat_id = str(cfg.get("chat_id", "")).strip()
        if not token or not chat_id:
            return
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        urllib.request.urlopen(req, timeout=15)
    except Exception as e:
        print(f"Lỗi gửi Telegram: {e}")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "uploaded_youtube.json")
MUSIC_DIR = os.path.join(BASE_DIR, "nhac_nen")


def load_uploaded() -> set[str]:
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_uploaded(uploaded: set[str]):
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(uploaded), f, ensure_ascii=False, indent=2)


def generate_ai_seo(quan_dir: str, quan_name: str, extra_info: str) -> tuple[str, str, list[str]] | None:
    if not os.path.exists(GEMINI_CONFIG_FILE):
        return None
    try:
        with open(GEMINI_CONFIG_FILE, "r", encoding="utf-8") as f:
            api_key = json.load(f).get("api_key", "").strip()
        if not api_key:
            return None

        clean = re.sub(r"^Quan_\d+_", "", quan_name).replace("_", " ").strip()
        if extra_info:
            m_name = re.search(r"Tên quán:\s*(.+)", extra_info, re.IGNORECASE)
            if m_name:
                clean = m_name.group(1).strip()
        quay_tho = os.path.join(quan_dir, "02_Quay_Tho")
        imgs = sorted(glob.glob(os.path.join(quay_tho, "*.jpg")) + glob.glob(os.path.join(quay_tho, "*.png")))

        parts = [{
            "text": (
                f"Bạn là chuyên gia review ẩm thực kênh 'Yên Bái Ăn Gì'. "
                f"Hãy viết nội dung đăng Facebook Reels & YouTube Shorts cho quán '{clean}'. "
                f"Thông tin quán: {extra_info or 'Tại Yên Bái'}. "
                "Nếu có ảnh đính kèm, hãy nhìn kỹ các món ăn trong ảnh để mô tả hấp dẫn, đúng món. "
                "Trả về đúng định dạng JSON (không markdown) gồm 3 trường: "
                '{"title": "Tiêu đề ngắn gọn hấp dẫn dưới 90 ký tự", '
                '"desc": "Mô tả 3-4 dòng hấp dẫn kèm địa chỉ, SĐT và hashtag #shorts #YenBaiAnGi #AnSapYenBai", '
                '"tags": ["từ khóa 1", "từ khóa 2", "..."]}'
            )
        }]
        if imgs:
            with open(imgs[0], "rb") as img_f:
                b64 = base64.b64encode(img_f.read()).decode("utf-8")
            mime = "image/png" if imgs[0].lower().endswith(".png") else "image/jpeg"
            parts.append({"inline_data": {"mime_type": mime, "data": b64}})

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = json.dumps({"contents": [{"parts": parts}]}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        text = re.sub(r"^```json\s*|\s*```$", "", text).strip()
        parsed = json.loads(text)
        return parsed["title"], parsed["desc"], parsed.get("tags", ["YenBaiAnGi", "AnSapYenBai"])
    except Exception as e:
        print(f"Không gọi được Gemini AI ({e}), dùng mẫu mặc định.")
        return None


def generate_openai_seo(quan_dir: str, quan_name: str, extra_info: str) -> tuple[str, str, list[str]] | None:
    if not os.path.exists(OPENAI_CONFIG_FILE):
        return None
    try:
        with open(OPENAI_CONFIG_FILE, "r", encoding="utf-8") as f:
            api_key = json.load(f).get("api_key", "").strip()
        if not api_key:
            return None

        clean = re.sub(r"^Quan_\d+_", "", quan_name).replace("_", " ").strip()
        if extra_info:
            m_name = re.search(r"Tên quán:\s*(.+)", extra_info, re.IGNORECASE)
            if m_name:
                clean = m_name.group(1).strip()
        prompt = (
            f"Bạn là chuyên gia review ẩm thực kênh 'Yên Bái Ăn Gì' (khu vực Lào Cai mới: Yên Bái & Lào Cai). "
            f"Hãy viết nội dung đăng Facebook Reels, Instagram, Threads & YouTube Shorts cho quán '{clean}'. "
            f"Thông tin quán: {extra_info or 'Tại Lào Cai / Yên Bái'}. "
            f"Bắt buộc áp dụng công thức đẩy từ khóa lên Google Trends: dùng đồng nhất từ khóa '{clean}' trong tiêu đề + mô tả, "
            f"và chèn 1 câu kích thích người xem tự gõ tìm trên Google (ví dụ: \"Gõ '{clean}' trên Google Maps là ra ngay vị trí chuẩn nhất!\"). "
            "Trả về đúng định dạng JSON (không markdown) gồm 3 trường: "
            '{"title": "Tiêu đề ngắn gọn hấp dẫn dưới 90 ký tự", '
            '"desc": "Mô tả 3-4 dòng hấp dẫn kèm câu dẫn tìm Google Maps, SĐT (nếu có) và hashtag #shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai", '
            '"tags": ["từ khóa 1", "từ khóa 2"]}'
        )
        payload = json.dumps({
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"].strip()
        text = re.sub(r"^```json\s*|\s*```$", "", text).strip()
        parsed = json.loads(text)
        return parsed["title"], parsed["desc"], parsed.get("tags", ["YenBaiAnGi", "AnSapYenBai"])
    except Exception as e:
        print(f"Không gọi được ChatGPT ({e}), chuyển sang Gemini/mẫu.")
        return None


def make_seo_metadata(quan_name: str, extra_info: str = "", quan_dir: str = "") -> tuple[str, str, list[str]]:
    if quan_dir:
        openai_res = generate_openai_seo(quan_dir, quan_name, extra_info)
        if openai_res:
            return openai_res
        ai_res = generate_ai_seo(quan_dir, quan_name, extra_info)
        if ai_res:
            return ai_res
    clean = re.sub(r"^Quan_\d+_", "", quan_name).replace("_", " ").strip()
    if extra_info:
        m_name = re.search(r"Tên quán:\s*(.+)", extra_info, re.IGNORECASE)
        if m_name:
            clean = m_name.group(1).strip()
    title_templates = [
        f"{clean} Yên Bái – Đặc Sản Ngon Nhức Nách! | Yên Bái Ăn Gì",
        f"Lên Yên Bái Phải Thử Ngay {clean}! | Yên Bái Ăn Gì",
        f"Review {clean} – Quán Ngon Khó Cưỡng Tại Yên Bái | Ăn Sập Yên Bái",
        f"Ăn Sập Yên Bái: Ghé Ngay {clean} Ngon Quên Lối Về!",
        f"{clean} – Địa Điểm Ăn Ngon Chuẩn Vị Ở Yên Bái | Yên Bái Ăn Gì",
        f"Hôm Nay Ăn Gì Ở Yên Bái? Thử Ngay {clean} Nhé!",
    ]
    title = random.choice(title_templates)
    info_block = f"\n📍 {extra_info}\n" if extra_info else "\n"
    desc_templates = [
        (
            f"Khám phá {clean} khu vực Lào Cai mới cùng kênh Yên Bái Ăn Gì! 🍜🔥\n"
            f"{info_block}"
            f'🔍 Gõ "{clean}" trên Google Maps hoặc TikTok để xem vị trí chuẩn nhất nhé!\n\n'
            "#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai #AmThucYenBai"
        ),
        (
            f"Ghé Yên Bái - Lào Cai mà chưa thử {clean} thì hơi phí luôn đó cả nhà ơi! 🤤✨\n"
            f"{info_block}"
            f'🔍 Anh em cứ gõ "{clean}" trên Google Maps là ra ngay đường đi chuẩn nhất!\n\n'
            "#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai #QuanNgonYenBai"
        ),
        (
            f"Hôm nay anh em mình ghé {clean} thưởng thức món ngon chuẩn vị địa phương! 🥢🌿\n"
            f"{info_block}"
            f'🔍 Tìm "{clean}" trên Google Maps để lưu lại quán ruột cuối tuần đi ăn nhé!\n\n'
            "#shorts #AnSapLaoCai #YenBaiAnGi #AnSapYenBai #DacSanTayBac"
        ),
    ]
    desc = random.choice(desc_templates)
    tags = [
        clean.lower(),
        f"{clean.lower()} yên bái",
        "yên bái ăn gì",
        "ăn sập yên bái",
        "ẩm thực yên bái",
        "đặc sản yên bái",
        "review đồ ăn yên bái",
        "quán ngon yên bái",
        "shorts đồ ăn",
    ]
    return title, desc, tags


def pick_random_music() -> str | None:
    if not os.path.exists(MUSIC_DIR):
        return None
    upbeat = glob.glob(os.path.join(MUSIC_DIR, "mixkit-*.mp3"))
    if upbeat:
        return random.choice(upbeat)
    mp3s = glob.glob(os.path.join(MUSIC_DIR, "**", "*.mp3"), recursive=True)
    return random.choice(mp3s) if mp3s else None


def read_quan_info(quan_dir: str) -> str:
    info_file = os.path.join(quan_dir, "thong_tin_quan.txt")
    if os.path.exists(info_file):
        with open(info_file, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
            return "\n".join(lines)
    return ""


def build_video_from_raw(quay_tho_dir: str, output_mp4: str, duration_per_img: float = 3.5, extra_text: str = "") -> bool:
    images = sorted(
        glob.glob(os.path.join(quay_tho_dir, "*.jpg"))
        + glob.glob(os.path.join(quay_tho_dir, "*.jpeg"))
        + glob.glob(os.path.join(quay_tho_dir, "*.png"))
    )
    videos = sorted(
        glob.glob(os.path.join(quay_tho_dir, "*.mp4"))
        + glob.glob(os.path.join(quay_tho_dir, "*.mov"))
        + glob.glob(os.path.join(quay_tho_dir, "*.mkv"))
    )

    if not images and not videos:
        return False

    random.shuffle(images)
    random.shuffle(videos)

    os.makedirs(os.path.dirname(output_mp4), exist_ok=True)
    music = pick_random_music()

    cmd = ["ffmpeg", "-y"]
    filter_parts = []
    idx = 0

    for vid in videos:
        cmd.extend(["-i", vid])
        filter_parts.append(
            f"[{idx}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30[v{idx}]"
        )
        idx += 1

    for img in images:
        cmd.extend(["-loop", "1", "-t", str(duration_per_img), "-i", img])
        frames = int(duration_per_img * 30)
        zp = random.choice([
            f"zoompan=z='min(zoom+0.0012,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30",
            f"zoompan=z='if(lte(zoom,1.0),1.12,max(1.001,zoom-0.0012))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30",
        ])
        filter_parts.append(
            f"[{idx}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,{zp},setsar=1[v{idx}]"
        )
        idx += 1

    total_clips = idx
    if music:
        cmd.extend(["-i", music])

    if total_clips == 1:
        last_v = "[v0]"
    else:
        concat_inputs = "".join(f"[v{i}]" for i in range(total_clips))
        filter_parts.append(f"{concat_inputs}concat=n={total_clips}:v=1:a=0[v]")
        last_v = "[v]"

    cmd.extend(["-filter_complex", ";".join(filter_parts), "-map", last_v])

    if music:
        cmd.extend(["-map", f"{total_clips}:a", "-c:a", "aac", "-b:a", "192k", "-shortest"])

    cmd.extend(["-c:v", "libx264", "-crf", "16", "-b:v", "8M", "-maxrate", "12M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", output_mp4])

    print(f"Đang ghép {total_clips} file (nhạc: {os.path.basename(music) if music else 'không'}) -> {output_mp4}")
    subprocess.run(cmd, check=True)

    # Chuyển các file thô đã dùng vào thư mục con Da_Dung/ để không bị ghép lại lần sau
    da_dung_dir = os.path.join(quay_tho_dir, "Da_Dung")
    os.makedirs(da_dung_dir, exist_ok=True)
    for used_file in videos + images:
        dest = os.path.join(da_dung_dir, os.path.basename(used_file))
        if os.path.exists(dest):
            base, ext = os.path.splitext(os.path.basename(used_file))
            dest = os.path.join(da_dung_dir, f"{base}_{int(time.time())}{ext}")
        os.replace(used_file, dest)
    return True


def scan_and_process(youtube, privacy: str = "private"):
    uploaded = load_uploaded()

    # 1. Quet cac thu muc quan co anh/video tho moi trong 02_Quay_Tho
    for quan_dir in sorted(glob.glob(os.path.join(ROOT_DIR, "*"))):
        if not os.path.isdir(quan_dir):
            continue
        quan_name = os.path.basename(quan_dir)
        if quan_name.startswith("00_") or quan_name.startswith("0"):
            continue

        quay_tho_dir = os.path.join(quan_dir, "02_Quay_Tho")
        xuat_dir = os.path.join(quan_dir, "04_Xuat_Video")
        output_mp4 = os.path.abspath(os.path.join(xuat_dir, f"{quan_name}.mp4"))
        if os.path.exists(output_mp4):
            output_mp4 = os.path.abspath(os.path.join(xuat_dir, f"{quan_name}_{int(time.time())}.mp4"))

        if os.path.isdir(quay_tho_dir):
            extra_info = read_quan_info(quan_dir)
            if build_video_from_raw(quay_tho_dir, output_mp4, extra_text=extra_info):
                print(f"Đã tạo video mới: {output_mp4}")

    # 2. Quet tat ca video .mp4 trong 04_Xuat_Video chua dang
    pattern = os.path.join(ROOT_DIR, "*", "04_Xuat_Video", "*.mp4")
    for video_path in sorted(glob.glob(pattern)):
        if os.path.basename(video_path).startswith("Mau_"):
            continue
        abs_path = os.path.abspath(video_path)
        if abs_path in uploaded:
            continue

        quan_dir = os.path.dirname(os.path.dirname(abs_path))
        quan_name = os.path.basename(quan_dir)
        extra_info = read_quan_info(quan_dir)
        title, desc, tags = make_seo_metadata(quan_name, extra_info, quan_dir)

        print(f"\nPhát hiện video mới cần đăng: {video_path}")
        ensure_audible_audio(abs_path)
        try:
            from send_review_telegram import send_video_for_review
            send_video_for_review(abs_path, f"{title}\n\n{desc}")
        except Exception as e:
            print(f"Không gửi được video duyệt qua Telegram: {e}")
        uploaded.add(abs_path)
        save_uploaded(uploaded)

        # 1. Đăng Facebook trước (3 Fanpage)
        fb_links = []
        if os.path.exists(FB_CONFIG_FILE):
            with open(FB_CONFIG_FILE, "r", encoding="utf-8") as f:
                fb_cfg = json.load(f)
            for page in fb_cfg.get("pages", []):
                try:
                    res = upload_video_to_page(page["page_id"], page["access_token"], abs_path, desc)
                    if res.get("id"):
                        fb_links.append(f"📘 {page.get('name', 'Fanpage')}: https://www.facebook.com/reel/{res['id']}")
                        if extra_info:
                            save_fb_post_info(res["id"], extra_info)
                            comment_on_video(page["access_token"], res["id"], f"📍 {extra_info}")
                except Exception as e:
                    print(f"Lỗi đăng Facebook ({page.get('name')}): {e}")

            # 1b. Đăng Instagram Reels (nếu đã cấu hình)
            if os.path.exists(IG_CONFIG_FILE):
                try:
                    with open(IG_CONFIG_FILE, "r", encoding="utf-8") as f:
                        ig_cfg = json.load(f)
                    if ig_cfg.get("ig_user_id") and ig_cfg.get("access_token"):
                        video_url = upload_video_to_cloudinary(abs_path)
                        ig_id = publish_instagram_reel(ig_cfg["ig_user_id"], ig_cfg["access_token"], video_url, desc)
                        if ig_id:
                            fb_links.append(f"📸 Instagram: https://www.instagram.com/reel/")
                except Exception as e:
                    print(f"Lỗi đăng Instagram: {e}")

            print("Đã đăng Facebook/Instagram xong! Chờ 10 phút (600 giây) trước khi đăng YouTube...")
            time.sleep(600)

        # 2. Sau 10 phút đăng YouTube (chế độ Riêng tư để duyệt)
        yt_id = upload_video(youtube, abs_path, title, desc, tags, privacy)
        fb_text = ("\n" + "\n".join(fb_links)) if fb_links else ""
        send_telegram(f"✅ Đã đăng xong: {title}{fb_text}\n📺 YouTube: https://youtube.com/shorts/{yt_id}")
        uploaded.add(abs_path)
        save_uploaded(uploaded)


def main():
    parser = argparse.ArgumentParser(description="Tự động ghép ảnh/video + nhạc lo-fi & đăng YouTube")
    parser.add_argument("--watch", action="store_true", help="Chạy liên tục, tự kiểm tra mỗi 10 giây")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    args = parser.parse_args()

    secret_file = os.path.join(BASE_DIR, "client_secret.json")
    token_file = os.path.join(BASE_DIR, "token.json")
    if not os.path.exists(secret_file):
        raise FileNotFoundError(f"Chưa có {secret_file}")

    youtube = get_authenticated_service(secret_file, token_file)

    if args.watch:
        print("Đang bật chế độ tự động: có ảnh/video mới trong 02_Quay_Tho là tự ghép + tự đăng YouTube (Ctrl+C để dừng)...")
        while True:
            scan_and_process(youtube, args.privacy)
            time.sleep(10)
    else:
        scan_and_process(youtube, args.privacy)


if __name__ == "__main__":
    main()
