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

    quan_line = f"- Tên quán: {quan_info['name']}\n" if (quan_info and quan_info.get("name")) else ""

    prompt = (
        f"Bạn là chuyên gia viết nội dung cho kênh '{cfg.get('project_name', '')}'.\n"
        f"- Ngách: {cfg.get('niche', '')}\n"
        f"- Từ khóa chính: {keywords}\n"
        f"- Giọng văn: {ai_cfg.get('tone', 'Tự nhiên, ngắn gọn, dễ đọc trên điện thoại')}\n"
        f"{quan_line}\n"
        f"Hãy viết PHẦN MỞ ĐẦU ngắn gọn cho {'video' if is_video else 'ảnh đính kèm'} "
        f"dựa trên tên file: '{file_name}'.\n"
        "Yêu cầu BẮT BUỘC:\n"
        "1. Dòng đầu là Hook thu hút (có tên quán nếu biết).\n"
        "2. 3-5 dòng mô tả món ăn chi tiết, sinh động, gợi cảm giác thèm ăn (hương vị, topping, không khí quán, phù hợp đi nhóm/gia đình/ăn sáng-trưa-tối).\n"
        "3. TUYỆT ĐỐI KHÔNG viết Địa chỉ, KHÔNG viết SĐT, KHÔNG viết hashtag, KHÔNG viết CTA.\n"
        "4. KHÔNG dùng định dạng markdown (như **in đậm**).\n"
        "5. Chỉ trả về phần mở đầu đó, không giải thích thêm."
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
        raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        import unicodedata
        raw_text = unicodedata.normalize("NFC", raw_text.replace("**", "")).strip()
        clean_lines = []
        for ln in raw_text.splitlines():
            low = ln.strip().lower()
            if any(k in low for k in ("địa chỉ:", "dia chi:", "sđt:", "sdt:", "hotline:", "đang cập nhật")):
                continue
            if low.startswith("#"):
                continue
            clean_lines.append(ln.rstrip())
        body = "\n".join(clean_lines).strip()
        if body and len(body) >= 40:
            out = [body]
            if quan_info:
                if quan_info.get("addr"):
                    out.append(f"📍 Địa chỉ: {quan_info['addr']}")
                if quan_info.get("phone"):
                    out.append(f"📞 SĐT đặt món: {quan_info['phone']}")
            cta_text = f"📌 {cta.get('label', 'Liên hệ')}: {cta.get('contact', '')}".strip()
            if cta_text:
                out += ["", cta_text]
            if hashtags:
                out += ["", hashtags]
            return "\n".join(out).strip()
    except Exception as exc:
        print(f"[AI Caption] Lỗi Gemini API ({exc}) -> dùng mẫu mặc định.")
    return build_fallback_caption(file_name, cfg, quan_info)
