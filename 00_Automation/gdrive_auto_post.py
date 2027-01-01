"""Pipeline chuẩn 3 lớp: Google Drive (01_Cho_Dang) -> AI Caption -> Đa nền tảng -> 02_Da_Dang -> Telegram."""
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# Đảm bảo import được package core/ dù chạy từ thư mục gốc hay 00_Automation/
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from core.config_loader import load_env, load_project_config
from core.ai_caption import generate_seo_caption
from core.notifier_telegram import send_telegram
from core import publisher_facebook, publisher_youtube

SCOPES = ["https://www.googleapis.com/auth/drive"]
VIDEO_EXTS = (".mp4", ".mov", ".avi", ".mkv")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
MEDIA_EXTS = VIDEO_EXTS + IMAGE_EXTS


def get_drive_service():
    sa_json = os.getenv("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()
    if not sa_json:
        raise ValueError("Chưa cấu hình GDRIVE_SERVICE_ACCOUNT_JSON.")
    info = json.loads(sa_json)
    creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    return build("drive", "v3", credentials=creds)


def download_file(drive, file_id: str, dest_path: str) -> None:
    request = drive.files().get_media(fileId=file_id)
    with io.FileIO(dest_path, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()


def move_file(drive, file_id: str, current_parents: list[str], target_folder: str) -> None:
    drive.files().update(
        fileId=file_id,
        addParents=target_folder,
        removeParents=",".join(current_parents),
        fields="id, parents",
    ).execute()


def get_or_create_subfolder(drive, parent_id: str, folder_name: str = "Da_Dang") -> str:
    query = (
        f"'{parent_id}' in parents and name = '{folder_name}' "
        f"and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    )
    items = drive.files().list(q=query, fields="files(id, name)", pageSize=1).execute().get("files", [])
    if items:
        return items[0]["id"]
    meta = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_id],
    }
    created = drive.files().create(body=meta, fields="id").execute()
    return created["id"]


SKIP_FOLDERS = {"da_dang", "da_dung", "02_da_dang", "00_automation", "nhac_nen", "01_anh_tho", "02_quay_tho", ".git", "docs", ".github", ".agent", "config"}


def find_media_files_recursive(drive, root_folder_id: str) -> list[dict]:
    found = []
    stack = [root_folder_id]
    visited = set()
    while stack:
        fid = stack.pop()
        if fid in visited:
            continue
        visited.add(fid)
        query = f"'{fid}' in parents and trashed = false"
        items = drive.files().list(
            q=query,
            fields="files(id, name, mimeType, parents)",
            orderBy="createdTime asc",
            pageSize=100,
        ).execute().get("files", [])
        for it in items:
            if it.get("mimeType") == "application/vnd.google-apps.folder":
                if it.get("name", "").strip().lower() not in SKIP_FOLDERS:
                    stack.append(it["id"])
            elif it.get("name", "").lower().endswith(MEDIA_EXTS):
                found.append(it)
    return found


def find_old_videos_in_da_dang(drive, root_folder_id: str) -> list[dict]:
    found = []
    stack = [(root_folder_id, False)]
    visited = set()
    while stack:
        fid, in_done = stack.pop()
        if fid in visited:
            continue
        visited.add(fid)
        query = f"'{fid}' in parents and trashed = false"
        items = drive.files().list(
            q=query,
            fields="files(id, name, mimeType, parents)",
            pageSize=100,
        ).execute().get("files", [])
        for it in items:
            if it.get("mimeType") == "application/vnd.google-apps.folder":
                fname = it.get("name", "").strip().lower()
                if fname in ("da_dang", "02_da_dang"):
                    stack.append((it["id"], True))
                elif fname not in SKIP_FOLDERS:
                    stack.append((it["id"], in_done))
            elif in_done and it.get("name", "").lower().endswith(VIDEO_EXTS):
                found.append(it)
    return found


def main() -> None:
    import random
    load_env()
    cfg = load_project_config()
    project_name = cfg.get("project_name", "DU_AN")
    platforms = cfg.get("platforms", {})
    tg_enabled = platforms.get("telegram_report", {}).get("enabled", True)

    folder_todo = os.getenv("GDRIVE_FOLDER_TODO", "").strip()
    folder_done = os.getenv("GDRIVE_FOLDER_DONE", "").strip()
    if not folder_todo or not folder_done:
        raise SystemExit("Lỗi: Thiếu GDRIVE_FOLDER_TODO hoặc GDRIVE_FOLDER_DONE.")

    drive = get_drive_service()
    files = find_media_files_recursive(drive, folder_todo)
    reused = False

    # Ưu tiên video trước, rồi mới tới ảnh
    media_file = next((f for f in files if f["name"].lower().endswith(VIDEO_EXTS)), None)
    if not media_file:
        media_file = next((f for f in files if f["name"].lower().endswith(IMAGE_EXTS)), None)
    if not media_file:
        old_vids = find_old_videos_in_da_dang(drive, folder_todo)
        if old_vids:
            media_file = random.choice(old_vids)
            reused = True
            print(f"[{project_name}] Không có file mới -> dùng lại video cũ: {media_file['name']}")
        else:
            print(f"[{project_name}] Không có file media mới hoặc video cũ để đăng.")
            return

    file_id = media_file["id"]
    file_name = media_file["name"]
    is_video = file_name.lower().endswith(VIDEO_EXTS)
    results = []

    with tempfile.TemporaryDirectory() as tmpdir:
        local_path = os.path.join(tmpdir, file_name)
        print(f"[{project_name}] Đang tải: {file_name}")
        download_file(drive, file_id, local_path)

        import re as _re
        quan_info = None
        db_path = SCRIPT_DIR / "danh_ba_quan.json"
        if db_path.exists():
            try:
                db = json.loads(db_path.read_text(encoding="utf-8"))
                m_prefix = _re.match(r"^(Quan_\d+)", Path(file_name).stem, flags=_re.I)
                pref = m_prefix.group(1).lower() if m_prefix else None
                if not pref:
                    # Fallback: kiểm tra tên thư mục cha trên Google Drive (tối đa 4 cấp, kể cả trong Da_Dang)
                    cur_parents = media_file.get("parents", [])
                    for _ in range(4):
                        if not cur_parents or pref:
                            break
                        meta = drive.files().get(fileId=cur_parents[0], fields="id, name, parents").execute()
                        m_dir = _re.match(r"^(Quan_\d+)", meta.get("name", ""), flags=_re.I)
                        if m_dir:
                            pref = m_dir.group(1).lower()
                            break
                        cur_parents = meta.get("parents", [])
                if pref:
                    for k, v in db.items():
                        if k.lower().startswith(pref):
                            quan_info = v
                            break
            except Exception:
                pass
        clean_name = _re.sub(r"^Quan_\d+_", "", Path(file_name).stem, flags=_re.I)
        clean_name = _re.sub(r"(_7ngay|_multiplatform.*|_\d{6,}|_nhac_moi|_full_frame.*)$", "", clean_name, flags=_re.I)
        clean_name = clean_name.replace("_", " ").replace("-", " ").strip() or Path(file_name).stem
        caption = generate_seo_caption(clean_name, local_path, is_video, cfg, quan_info=quan_info)

        # 1. Facebook Fanpage (hỗ trợ cả 3 Page qua FB_CONFIG_JSON, hoặc 1 Page qua FB_PAGE_ID/TOKEN)
        fb_cfg = platforms.get("facebook", {})
        if fb_cfg.get("enabled", False):
            api_ver = fb_cfg.get("graph_api_version", "v21.0")
            fb_json_raw = os.getenv("FB_CONFIG_JSON", "").strip()
            fb_pages = []
            if fb_json_raw:
                try:
                    fb_pages = json.loads(fb_json_raw).get("pages", [])
                except Exception as exc:
                    results.append(f"❌ Facebook LỖI đọc FB_CONFIG_JSON: {exc}")
            if fb_pages:
                for p in fb_pages:
                    pid = p.get("page_id", "").strip()
                    ptok = p.get("access_token", "").strip()
                    pname = p.get("name", pid).strip()
                    if not pid or not ptok:
                        continue
                    try:
                        os.environ["FB_PAGE_ID"] = pid
                        os.environ["FB_PAGE_ACCESS_TOKEN"] = ptok
                        res = (
                            publisher_facebook.post_video(local_path, caption, api_ver)
                            if is_video
                            else publisher_facebook.post_photo(local_path, caption, api_ver)
                        )
                        fb_id = res.get("id", "n/a")
                        if fb_id != "n/a":
                            try:
                                import urllib.parse as _up, urllib.request as _ur
                                cmt_parts = []
                                db_path = SCRIPT_DIR / "danh_ba_quan.json"
                                if db_path.exists():
                                    db = json.loads(db_path.read_text(encoding="utf-8"))
                                    m_prefix = _re.match(r"^(Quan_\d+)", Path(file_name).stem, flags=_re.I)
                                    if m_prefix:
                                        pref = m_prefix.group(1).lower()
                                        for k, v in db.items():
                                            if k.lower().startswith(pref):
                                                if v.get("phone"):
                                                    cmt_parts.append(f"📞 SĐT đặt món: {v['phone']}")
                                                if v.get("addr"):
                                                    cmt_parts.append(f"📍 {v['addr']}")
                                                break
                                cmt_parts.append("🔗 Bản đồ & đặt món: https://ateam114.github.io/ansaplaocai/")
                                cmt_parts.append("🔎 Tìm 'Yên Bái Ăn Gì?' trên Facebook để lưu thêm quán ngon nhé! Bạn đã thử quán này chưa? 😊")
                                cmt_msg = "\n".join(cmt_parts)
                                c_data = _up.urlencode({"message": cmt_msg, "access_token": ptok}).encode("utf-8")
                                _ur.urlopen(_ur.Request(f"https://graph.facebook.com/{api_ver}/{fb_id}/comments", data=c_data, method="POST"), timeout=15)
                            except Exception:
                                pass
                        fb_link = f"\n   🔗 https://www.facebook.com/{fb_id}" if fb_id != "n/a" else ""
                        results.append(f"✅ Facebook ({pname}) OK{fb_link}")
                    except Exception as exc:
                        results.append(f"❌ Facebook ({pname}) LỖI: {exc}")
            else:
                try:
                    res = (
                        publisher_facebook.post_video(local_path, caption, api_ver)
                        if is_video
                        else publisher_facebook.post_photo(local_path, caption, api_ver)
                    )
                    fb_id = res.get("id", "n/a")
                    fb_link = f"\n   🔗 https://www.facebook.com/{fb_id}" if fb_id != "n/a" else ""
                    results.append(f"✅ Facebook OK (id: {fb_id}){fb_link}")
                except Exception as exc:
                    results.append(f"❌ Facebook LỖI: {exc}")

        # 2. YouTube Shorts (chỉ áp dụng cho video)
        yt_cfg = platforms.get("youtube", {})
        if yt_cfg.get("enabled", False) and is_video:
            try:
                title = Path(file_name).stem.replace("_", " ").replace("-", " ")
                res = publisher_youtube.post_short(
                    video_path=local_path,
                    title=title,
                    description=caption,
                    tags=cfg.get("seo", {}).get("hashtags", []),
                    category_id=yt_cfg.get("category_id", "22"),
                    privacy_status=yt_cfg.get("privacy_status", "public"),
                )
                yt_id = res.get("id", "n/a")
                yt_link = f"\n   🔗 https://youtube.com/shorts/{yt_id}" if yt_id != "n/a" else ""
                results.append(f"✅ YouTube Shorts OK (id: {yt_id}){yt_link}")
            except Exception as exc:
                results.append(f"❌ YouTube Shorts LỖI: {exc}")

    # Chỉ chuyển sang Da_Dang (luôn tạo Da_Dang bên trong thư mục chứa file, tránh vòng lặp vô hạn)
    if reused:
        move_note = "♻️ Đăng lại video cũ (giữ nguyên trong Da_Dang)."
    elif any(r.startswith("✅") for r in results):
        current_parents = media_file.get("parents", [])
        parent_id = current_parents[0] if current_parents else folder_todo
        target_done = get_or_create_subfolder(drive, parent_id, "Da_Dang")
        move_file(drive, file_id, current_parents, target_done)
        move_note = "📁 Đã chuyển file sang thư mục Da_Dang."
    else:
        move_note = "⚠️ Chưa chuyển file (giữ lại để thử lại)."

    report = f"[{project_name}] {file_name}\n" + "\n".join(results) + f"\n{move_note}"
    print(report)
    send_telegram(report, enabled=tg_enabled)


if __name__ == "__main__":
    main()
