"""Sinh caption chuẩn SEO bằng Gemini API dựa trên cấu hình dự án (không hardcode ngách)."""
import base64
import os
from pathlib import Path
import requests


def build_fallback_caption(file_name: str, cfg: dict, quan_info: dict | None = None) -> str:
    stem = (quan_info or {}).get("name") or Path(file_name).stem.replace("_", " ").replace("-", " ").strip()
    cta = cfg.get("cta", {})
    hashtags = " ".join(cfg.get("seo", {}).get("hashtags", []))
    lines = [
        f"🔥 {stem.upper()}",
    ]
    if quan_info:
        if quan_info.get("addr"):
            lines.append(f"📍 Địa chỉ: {quan_info['addr']}")
        if quan_info.get("phone"):
            lines.append(f"📞 SĐT đặt món: {quan_info['phone']}")
    lines += [
        "",
        f"📌 {cta.get('label', 'Liên hệ ngay')}: {cta.get('contact', '')}".strip(),
    ]
    if hashtags:
        lines += ["", hashtags]
    return "\n".join(lines).strip()


def generate_seo_caption(file_name: str, local_path: str, is_video: bool, cfg: dict, quan_info: dict | None = None) -> str:
    ai_cfg = cfg.get("ai_caption", {})
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not ai_cfg.get("enabled", True) or not api_key:
        return build_fallback_caption(file_name, cfg, quan_info)

    seo = cfg.get("seo", {})
    cta = cfg.get("cta", {})
    keywords = ", ".join(seo.get("main_keywords", []))
    hashtags = " ".join(seo.get("hashtags", []))

    quan_block = ""
    if quan_info:
        q_lines = []
        if quan_info.get("name"):
            q_lines.append(f"- Tên quán: {quan_info['name']}")
        if quan_info.get("addr"):
            q_lines.append(f"- Địa chỉ: {quan_info['addr']}")
        if quan_info.get("phone"):
            q_lines.append(f"- SĐT đặt món: {quan_info['phone']}")
        if q_lines:
            quan_block = "\nThông tin quán (BẮT BUỘC ghi rõ trong bài):\n" + "\n".join(q_lines) + "\n"

    prompt = (
        f"Bạn là chuyên gia viết nội dung chuẩn SEO cho kênh '{cfg.get('project_name', '')}'.\n"
        f"- Ngách: {cfg.get('niche', '')}\n"
        f"- Đối tượng mục tiêu: {cfg.get('target_audience', '')}\n"
        f"- Từ khóa chính: {keywords}\n"
        f"- Giọng văn: {ai_cfg.get('tone', 'Tự nhiên, ngắn gọn, dễ đọc trên điện thoại')}\n"
        f"{quan_block}\n"
        f"Hãy viết 1 caption ngắn gọn cho {'video' if is_video else 'ảnh đính kèm'} "
        f"dựa trên tên file: '{file_name}'.\n"
        "Yêu cầu:\n"
        "1. Dòng đầu là Hook thu hút, có TÊN QUÁN và từ khóa chính.\n"
        "2. Thân bài 2-4 dòng súc tích, gạch đầu dòng rõ ràng (luôn kèm Địa chỉ và SĐT nếu có).\n"
        "3. KHÔNG dùng định dạng markdown (như **in đậm**), viết thuần văn bản sạch sẽ cho Facebook.\n"
        "4. KHÔNG tự bịa 'Đang cập nhật' hoặc địa chỉ chung chung nếu không có thông tin quán.\n"
        f"5. CTA rõ ràng: {cta.get('label', 'Liên hệ')} — {cta.get('contact', '')}.\n"
        f"6. Kết thúc bằng 3-5 hashtag (ưu tiên: {hashtags}).\n"
        "7. Chỉ trả về nội dung bài đăng, không giải thích thêm."
    )

    parts = [{"text": prompt}]
    if not is_video:
        ext = Path(local_path).suffix.lower()
        mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
        b64 = base64.b64encode(Path(local_path).read_bytes()).decode("utf-8")
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})

    model = ai_cfg.get("model", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    try:
        resp = requests.post(url, json={"contents": [{"parts": parts}]}, timeout=45)
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        text = text.replace("**", "").strip()
        if text:
            return text
    except Exception as exc:
        print(f"[AI Caption] Lỗi Gemini API ({exc}) -> dùng mẫu mặc định.")
    return build_fallback_caption(file_name, cfg, quan_info)
