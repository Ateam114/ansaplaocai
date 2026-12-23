import argparse
import glob
import os
import subprocess
import sys

from upload_youtube import get_authenticated_service, upload_video


def build_video_from_folder(quan_dir: str, output_mp4: str, duration_per_img: float = 3.5):
    quay_tho_dir = os.path.join(quan_dir, "02_Quay_Tho")
    images = sorted(
        glob.glob(os.path.join(quay_tho_dir, "*.jpg"))
        + glob.glob(os.path.join(quay_tho_dir, "*.jpeg"))
        + glob.glob(os.path.join(quay_tho_dir, "*.png"))
    )
    if not images:
        raise FileNotFoundError(f"Không tìm thấy ảnh nào trong {quay_tho_dir}")

    audios = sorted(glob.glob(os.path.join(quay_tho_dir, "*.mp3")))
    os.makedirs(os.path.dirname(output_mp4), exist_ok=True)

    cmd = ["ffmpeg", "-y"]
    for img in images:
        cmd.extend(["-loop", "1", "-t", str(duration_per_img), "-i", img])

    if audios:
        cmd.extend(["-i", audios[0]])

    fade_dur = 0.4
    filter_parts = []
    for i in range(len(images)):
        filter_parts.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1,fps=30[v{i}]"
        )

    if len(images) == 1:
        last_v = "[v0]"
    else:
        prev = "v0"
        for i in range(1, len(images)):
            offset = round(i * (duration_per_img - fade_dur), 2)
            out_label = "v" if i == len(images) - 1 else f"x{i}"
            filter_parts.append(
                f"[{prev}][v{i}]xfade=transition=fade:duration={fade_dur}:offset={offset}[{out_label}]"
            )
            prev = out_label
        last_v = "[v]"

    cmd.extend(["-filter_complex", ";".join(filter_parts), "-map", last_v])

    if audios:
        audio_idx = len(images)
        cmd.extend(["-map", f"{audio_idx}:a", "-c:a", "aac", "-shortest"])

    cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", output_mp4])

    print(f"Đang tạo video từ {len(images)} ảnh...")
    subprocess.run(cmd, check=True)
    print(f"Đã xuất video: {output_mp4}")


def main():
    parser = argparse.ArgumentParser(description="Tạo video từ ảnh & tự động đăng YouTube (Private)")
    parser.add_argument("--quan", required=True, help="Tên thư mục quán (vd: Quan_01_Goi_Ca_Ong_Nat)")
    parser.add_argument("--title", required=True, help="Tiêu đề video YouTube")
    parser.add_argument("--desc", default="", help="Mô tả video YouTube")
    parser.add_argument("--tags", default="AnSapYenBai,AmThucYenBai,shorts", help="Tags cách nhau bởi dấu phẩy")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    args = parser.parse_args()

    quan_name = os.path.basename(os.path.normpath(args.quan))
    output_mp4 = os.path.join(args.quan, "04_Xuat_Video", f"{quan_name}.mp4")

    build_video_from_folder(args.quan, output_mp4)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    secret_file = os.path.join(base_dir, "client_secret.json")
    token_file = os.path.join(base_dir, "token.json")

    if not os.path.exists(secret_file):
        print(f"\n[Chú ý] Chưa có {secret_file} nên chưa thể đăng lên YouTube.")
        print("Hãy làm theo 00_Automation/HUONG_DAN_YOUTUBE.md để lấy client_secret.json.")
        sys.exit(1)

    youtube = get_authenticated_service(secret_file, token_file)
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    upload_video(youtube, output_mp4, args.title, args.desc, tags, args.privacy)


if __name__ == "__main__":
    main()
