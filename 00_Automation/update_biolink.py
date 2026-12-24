import glob
import os
import re
import subprocess
import urllib.parse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_HTML = os.path.join(BASE_DIR, "docs", "index.html")


def parse_quan_info(quan_dir: str, folder_name: str):
    info_path = os.path.join(quan_dir, "thong_tin_quan.txt")
    name = re.sub(r"^Quan_\d+_", "", folder_name).replace("_", " ").strip()
    addr = ""
    phone = ""
    if os.path.exists(info_path):
        with open(info_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if re.match(r"^Tên quán:", line, re.I):
                    name = line.split(":", 1)[1].strip()
                elif re.match(r"^(ĐC|Địa chỉ):", line, re.I):
                    addr = line.split(":", 1)[1].strip()
                elif re.match(r"^SĐT:", line, re.I):
                    raw_p = line.split(":", 1)[1].strip()
                    digits = re.sub(r"\D", "", raw_p)
                    if len(digits) >= 9:
                        phone = digits
    return name, addr, phone


def main():
    cards_html = []
    for qdir in sorted(glob.glob(os.path.join(BASE_DIR, "Quan_*"))):
        if not os.path.isdir(qdir):
            continue
        fname = os.path.basename(qdir)
        name, addr, phone = parse_quan_info(qdir, fname)
        q_maps = urllib.parse.quote_plus(f"{name} Yên Bái Lào Cai")
        call_btn = f'<a class="badge-call" href="tel:{phone}">📞 Gọi</a>' if phone else ""
        maps_btn = f'<a class="badge" href="https://www.google.com/maps/search/{q_maps}" target="_blank">Maps</a>'
        cards_html.append(
            f'    <div class="card">\n'
            f'      <div class="card-info">\n'
            f'        <span class="card-title">{name}</span>\n'
            f'        <span class="card-desc">{addr or "Khu vực Lào Cai mới"}</span>\n'
            f'      </div>\n'
            f'      <div class="actions">{call_btn}{maps_btn}</div>\n'
            f'    </div>'
        )

    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Ăn Sập Lào Cai — Yên Bái Ăn Gì?</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }}
    body {{ background: #0f1115; color: #f5f5f5; display: flex; justify-content: center; padding: 28px 16px; }}
    .container {{ width: 100%; max-width: 440px; }}
    .header {{ text-align: center; margin-bottom: 24px; }}
    .avatar {{ width: 84px; height: 84px; border-radius: 50%; background: linear-gradient(135deg, #ff6b35, #f7b801); display: inline-flex; align-items: center; justify-content: center; font-size: 36px; margin-bottom: 12px; }}
    h1 {{ font-size: 22px; font-weight: 700; margin-bottom: 6px; }}
    .sub {{ font-size: 14px; color: #a1a1aa; }}
    .section-title {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em; color: #f7b801; margin: 22px 0 10px; font-weight: 600; }}
    .card {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; background: #1a1d24; border: 1px solid #2a2f3a; border-radius: 14px; padding: 14px 16px; margin-bottom: 10px; color: #fff; }}
    .card-info {{ display: flex; flex-direction: column; gap: 3px; }}
    .card-title {{ font-size: 15px; font-weight: 600; }}
    .card-desc {{ font-size: 12px; color: #9ca3af; }}
    .badge {{ background: #ff6b35; color: #fff; font-size: 12px; font-weight: 600; padding: 6px 12px; border-radius: 999px; white-space: nowrap; text-decoration: none; }}
    .badge-call {{ background: #22c55e; color: #fff; font-size: 12px; font-weight: 600; padding: 6px 12px; border-radius: 999px; white-space: nowrap; text-decoration: none; }}
    .actions {{ display: flex; gap: 6px; align-items: center; }}
    .social-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    .social-btn {{ background: #1a1d24; border: 1px solid #2a2f3a; border-radius: 12px; padding: 12px; text-align: center; text-decoration: none; color: #fff; font-size: 14px; font-weight: 600; }}
    .footer {{ text-align: center; margin-top: 28px; font-size: 12px; color: #6b7280; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div class="avatar">🍜</div>
      <h1>Ăn Sập Lào Cai — Yên Bái Ăn Gì?</h1>
      <p class="sub">Bản đồ quán ngon & đặc sản khu vực Lào Cai mới</p>
    </div>
    <div class="section-title">📱 Theo dõi kênh</div>
    <div class="social-grid">
      <a class="social-btn" href="https://www.youtube.com" target="_blank">📺 YouTube Shorts</a>
      <a class="social-btn" href="https://www.facebook.com" target="_blank">📘 Facebook Reels</a>
      <a class="social-btn" href="https://www.instagram.com/ansapyenbai" target="_blank">📸 Instagram</a>
      <a class="social-btn" href="https://www.threads.net/@yenbaiangi.official" target="_blank">🧵 Threads</a>
    </div>
    <div class="section-title">📍 Bản đồ quán ngon (Gọi / Mở Maps)</div>
{chr(10).join(cards_html)}
    <div class="footer">© 2026 Ăn Sập Lào Cai — Yên Bái Ăn Gì?</div>
  </div>
</body>
</html>
"""
    os.makedirs(os.path.dirname(DOCS_HTML), exist_ok=True)
    with open(DOCS_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Đã cập nhật Bio Link ({len(cards_html)} quán): {DOCS_HTML}")

    try:
        subprocess.run(["git", "-C", BASE_DIR, "add", "docs/index.html"], check=False)
        subprocess.run(["git", "-C", BASE_DIR, "commit", "-m", "Auto update Bio Link"], check=False)
        subprocess.run(["git", "-C", BASE_DIR, "push", "origin", "main"], check=False, timeout=15)
    except Exception:
        pass


if __name__ == "__main__":
    main()
