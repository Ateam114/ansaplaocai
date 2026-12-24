"""Đăng bài (text / ảnh / video) lên Facebook Fanpage qua Graph API."""
import os
import requests


def _get_creds() -> tuple[str, str]:
    page_id = os.getenv("FB_PAGE_ID", "").strip()
    token = os.getenv("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not page_id or not token:
        raise ValueError("Thiếu FB_PAGE_ID hoặc FB_PAGE_ACCESS_TOKEN.")
    return page_id, token


def post_video(video_path: str, caption: str, api_version: str = "v21.0") -> dict:
    page_id, token = _get_creds()
    url = f"https://graph-video.facebook.com/{api_version}/{page_id}/videos"
    with open(video_path, "rb") as vf:
        resp = requests.post(
            url,
            data={"description": caption, "access_token": token},
            files={"source": vf},
            timeout=300,
        )
    resp.raise_for_status()
    return resp.json()


def post_photo(photo_path: str, caption: str, api_version: str = "v21.0") -> dict:
    page_id, token = _get_creds()
    url = f"https://graph.facebook.com/{api_version}/{page_id}/photos"
    with open(photo_path, "rb") as pf:
        resp = requests.post(
            url,
            data={"caption": caption, "access_token": token},
            files={"source": pf},
            timeout=120,
        )
    resp.raise_for_status()
    return resp.json()
