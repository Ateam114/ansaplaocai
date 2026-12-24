---
name: channel-playbook
description: Luật chơi chuẩn cho mọi dự án kênh nội dung đa nền tảng (Facebook Reels, YouTube Shorts, TikTok) — SEO, công thức video 30–45s, chống bóp tương tác và nguyên tắc tự động hóa.
---

# Channel Playbook (Chuẩn Chung Mọi Dự Án)

Khi hỗ trợ bất kỳ dự án nào được nhân bản từ bộ khung này, AI luôn đọc `config/project.config.json` trước để lấy đúng tên kênh, ngách, đối tượng, CTA và hashtag.

## 1. Chuẩn nội dung & SEO
- **Dòng 1 (Hook)**: Ngắn gọn, có **từ khóa chính** từ `project.config.json`, dễ đọc trên màn hình điện thoại.
- **Thân bài**: Tối đa 3–4 gạch đầu dòng súc tích, không viết văn dài.
- **CTA**: Chỉ 1 hành động rõ ràng, khớp chính xác `cta.label` và `cta.contact`.
- **Hashtag**: 3–5 thẻ liên quan, không spam.
- **Không copy-paste y hệt bài cũ**: Luôn thay đổi câu mở đầu (Hook) khi đăng lại cùng 1 chủ đề.

## 2. Chuẩn video ngắn (`9:16`) & chống bóp tương tác
- Khung hình dọc `1080x1920`, thời lượng lý tưởng **30–45 giây**.
- Giữ nguyên tỷ lệ chủ thể, không cắt xén phản cảm, không chèn chữ rối mắt đè kín màn hình.
- Nếu dựng tự động từ nhiều ảnh/clip: xáo trộn thứ tự, dùng chuyển động nhẹ (Ken Burns) và đổi nhạc nền để tránh trùng lặp.

## 3. Nguyên tắc kỹ thuật & bảo mật
- **Không hardcode** tên kênh, số điện thoại, Page ID hay hashtag vào code Python — mọi thứ phải đi qua `config/project.config.json` hoặc biến môi trường.
- **Không bao giờ** yêu cầu commit `.env`, `token.json`, `client_secret.json`, Service Account JSON hay file video nặng vào Git.
- **Chỉ chuyển file** từ `01_Cho_Dang` sang `02_Da_Dang` khi ít nhất 1 nền tảng đăng thành công.
