import argparse
import os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from video_audio import ensure_audible_audio

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def get_authenticated_service(client_secret_file: str, token_file: str):
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_file, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def upload_video(
    youtube,
    file_path: str,
    title: str,
    description: str,
    tags: list[str],
    privacy_status: str = "private",
):
    ensure_audible_audio(file_path)
    text_check = f"{title} {description}".lower()
    if any(k in text_check for k in ("sa pa", "sapa", "bắc hà", "bac ha", "lào cai cũ", "tp lào cai", "tp. lào cai")) and "yên bái" not in text_check:
        loc_desc, lat, lng = "Lào Cai, Việt Nam", 22.4856, 103.9707
    else:
        loc_desc, lat, lng = "Yên Bái, Việt Nam", 21.7168, 104.8986

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "22",  # People & Blogs (hoặc 19: Travel & Events)
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
        "recordingDetails": {
            "locationDescription": loc_desc,
            "location": {"latitude": lat, "longitude": lng},
        },
    }

    media = MediaFileUpload(file_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status,recordingDetails", body=body, media_body=media)

    print(f"Đang tải lên: {file_path} ...")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Tiến độ: {int(status.progress() * 100)}%")

    video_id = response.get("id")
    print(f"Tải lên thành công! Link: https://youtube.com/shorts/{video_id}")
    return video_id


def main():
    parser = argparse.ArgumentParser(description="Tự động đăng video lên YouTube")
    parser.add_argument("--video", required=True, help="Đường dẫn file .mp4")
    parser.add_argument("--title", required=True, help="Tiêu đề video")
    parser.add_argument("--desc", default="", help="Mô tả video")
    parser.add_argument("--tags", default="AnSapYenBai,AmThucYenBai,shorts", help="Các tag cách nhau bởi dấu phẩy")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"], help="Chế độ hiển thị")
    parser.add_argument("--secret", default=os.path.join(os.path.dirname(__file__), "client_secret.json"))
    parser.add_argument("--token", default=os.path.join(os.path.dirname(__file__), "token.json"))

    args = parser.parse_args()
    if not os.path.exists(args.secret):
        raise FileNotFoundError(f"Chưa thấy file {args.secret}. Hãy xem hướng dẫn trong HUONG_DAN_YOUTUBE.md")

    youtube = get_authenticated_service(args.secret, args.token)
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    upload_video(youtube, args.video, args.title, args.desc, tags, args.privacy)


if __name__ == "__main__":
    main()
