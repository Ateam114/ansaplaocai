import glob
import os
import random
import subprocess
import sys

BASE = r"D:\02_Video_Nội dung _ Content _ 视频内容\AN_SAP_YEN_BAI"
sys.path.insert(0, os.path.join(BASE, "00_Automation"))
import auto_watch_youtube as aw

QUANS = [
    "Quan_03_Bun_Ca_Cay_Hai_Phong",
    "Quan_10_Banh_Trang_271_Hoang_Hoa_Tham",
    "Quan_04_Long_Lon_Chao_Long_Cua_Thanh_K5",
    "Quan_01_Goi_Ca_Ong_Nat",
    "Quan_09_Banh_Chuoi_Luc_Yen",
]

TRANSITIONS = ["fade", "slideleft", "slideright", "wipeleft", "smoothleft"]
mixkit = glob.glob(os.path.join(BASE, "00_Automation", "nhac_nen", "mixkit-*.mp3"))

for q in QUANS:
    qdir = os.path.join(BASE, q)
    imgs = []
    for sub in ["02_Quay_Tho\\Da_Dung", "02_Quay_Tho", "01_Anh_Tho"]:
        p = os.path.join(qdir, sub)
        for ext in ("*.jpg", "*.jpeg", "*.png"):
            imgs.extend(glob.glob(os.path.join(p, ext)))
    imgs = list(dict.fromkeys(imgs))
    if len(imgs) < 2:
        print("SKIP:", q)
        continue

    random.shuffle(imgs)
    imgs = imgs[:5]
    music = random.choice(mixkit) if mixkit else aw.pick_random_music()
    out = os.path.join(qdir, "04_Xuat_Video", f"{q}_7ngay.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    dur = 3.2
    fade_d = 0.5
    cmd = ["ffmpeg", "-y"]
    fp = []
    for i, img in enumerate(imgs):
        cmd.extend(["-loop", "1", "-t", str(dur), "-i", img])
        fp.append(f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30,format=yuv420p[v{i}]")

    prev = "[v0]"
    for i in range(1, len(imgs)):
        offset = round(i * (dur - fade_d), 2)
        tr = random.choice(TRANSITIONS)
        nxt = f"[xf{i}]" if i < len(imgs) - 1 else "[v]"
        fp.append(f"{prev}[v{i}]xfade=transition={tr}:duration={fade_d}:offset={offset}{nxt}")
        prev = nxt

    if music:
        cmd.extend(["-i", music])
    cmd.extend(["-filter_complex", ";".join(fp), "-map", "[v]"])
    if music:
        cmd.extend(["-map", f"{len(imgs)}:a", "-c:a", "aac", "-b:a", "192k", "-shortest"])
    cmd.extend(["-c:v", "libx264", "-crf", "16", "-b:v", "8M", "-maxrate", "12M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", out])

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("OK_SMOOTH:", out)

print("ALL_SMOOTH_DONE")
