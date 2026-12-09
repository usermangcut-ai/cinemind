# CineMind — Lịch sử thay đổi & hướng phát triển

> Ghi lại hệ thống đã được xây qua những bước nào, mỗi bước đổi gì và vì sao (mới nhất ở trên).
> Số liệu đầy đủ của từng thử nghiệm: [BAO-CAO-DANH-GIA.md](BAO-CAO-DANH-GIA.md).

## Trạng thái hiện tại (09/12/2026)
| | |
|---|---|
| Kho phim | 31.710 tên nhận diện được · **12.531** phim lẻ + phim bộ được gợi ý |
| Chất lượng (100 câu) | 98% phim phù hợp · 78% rất phù hợp · 100% câu có phim rất hợp trong top 3 |
| Tốc độ / chi phí | Thẻ phim ~6 s, xong ~11 s · ~2,2 cent / câu hỏi |
| Tính năng | Chat tìm phim, so sánh, giới thiệu, nhớ 5 lượt, chip lọc, My List, đăng nhập |
| Giao cho khách | File dữ liệu `cinemind.dump` (376 MB) + [hướng dẫn cài](HUONG-DAN-CAI-DAT.md) + `SETUP-CLAUDE.md` |

---

## Lịch sử

### Bước 11 — Đóng gói giao khách (09/12)
- Xuất cơ sở dữ liệu (`pg_dump`, 376 MB); thử khôi phục vào DB mới tinh: đủ 31.710 / 12.531 / 24.053, API và đăng ký chạy.
- Hướng dẫn cài từng bước cho người và `SETUP-CLAUDE.md` cho Claude Code trên máy khách.
- Khoá phiên bản môi trường: Python 3.12 + `requirements.lock.txt`, `npm ci`, Node ≥ 18 — thử trong môi trường sạch, kết quả giống hệt.
- Báo cáo đánh giá (.md + .docx), gộp tài liệu, dọn lint (ruff / vulture) — engine không đổi.

### Bước 10b — Đăng nhập thật, nhớ ngữ cảnh, đổi đường gọi embedding (09/12)
- **Đăng nhập**: bcrypt + JWT; My List và lịch sử chat lưu trên server (`user_state`). Chat vẫn mở cho khách.
- **Câu ngoài lề** (chitchat): ① trả thêm `reply` — trả lời ngắn rồi lái về phim, không tốn thêm lần gọi.
- **Nhớ ≤ 5 lượt**: giao diện gửi lịch sử, ① viết lại câu đầy đủ (`query`), hiểu "nó", "phim thứ 2", "thêm nữa". Kịch bản nhiều lượt: 1/5 → 9/9 đạt.
- Chặn tên hãng phim khỏi trường người (Ghibli → 0 phim); phim không có trong kho khi so sánh → nói thật.
- Provider gỡ `gemini-embedding-001` → gọi thẳng Google AI Studio; vector giống hệt (cosine 1,0), không phải tạo lại.
- Dọn source: schema khớp DB thật, bỏ cột và code không dùng, bỏ mockup cũ, bỏ chữ khẩu hiệu thừa trên giao diện.

### Bước 10 — Thử sửa "giống X nhưng…" (27/10) — không áp dụng
Giảm trọng số phim X và tách phần "nhưng" ở ①. 30 câu: rất hợp 49% → 55% nhưng top 3 giảm 97% → 93% — nằm trong mức dao động. **Chốt bản AI, dừng tối ưu engine.**

### Bước 9 — Jev loại phim sai yêu cầu bắt buộc (27/10)
Ca thật: "phim nam chính thời Dân Quốc từ 2023" ra một nửa phim cổ trang, lý do còn bịa. Thêm câu hỏi `sai_yeu_cau` cho Jev, cho Jev đọc tóm tắt, bước ⑦ chỉ nêu điều có thật, không ép đủ 10 phim.
100 câu: rất hợp **65% → 78%**. Thêm 1.300 hồ sơ phim bộ châu Á.

### Bước 8 — Bộ 100 câu kiểu người dùng thật (27/10)
Bỏ MMR (giữ phim đúng tốt hơn), Jev chấm 40 phim, loại qwen3-rerank (đắt gấp 4–5). Bộ 100 câu theo nghiên cứu Reddit, chấm bằng giám khảo LLM: 95% hợp / 65% rất hợp.
Sửa: tên người có gạch nối, "Lord of the Rings" ra bản 1978, câu "tối nay xem gì", lỗi 429 làm mất kết quả.

### Bước 7 — Jev, phim bộ, chống bịa, giao diện thật (27/10)
Jev chấm điểm qua provider; thêm 12.805 phim bộ; điểm "Đội ngũ" chuyển sang tính bằng code; thêm 2 lớp chống bịa (từ khoá thể loại, loại phim); trả lời dần (stream); drawer, bảng so sánh, Landing dùng dữ liệu thật.

### Bước 6 — API + nối giao diện (26/10)
FastAPI (`/api/ask`, `/movies`, `/trending`, `/health`); chip "Đang lọc" có ✕, khối hỏi lại, điều kiện giữ qua các lượt. API tắt thì giao diện tự dùng dữ liệu mẫu.

### Bước 5 — Chấm điểm ⑥ (26/10)
So 5 model trên 6 câu thật; công thức điểm %; mọi ID LLM trả về được lọc theo danh sách ứng viên.

### Bước 4 — LLM phân tích ① và viết ⑦ (26/10)
JSON có trích dẫn + 4 lớp chống bịa bằng code. Câu bị bịa điều kiện: 8/39 → 0/32.

### Bước 3 — Tìm ứng viên ③④⑤ (26/10)
Lọc SQL + nới lọc, nhận diện tên tiếng Việt / gõ sai, RRF nhiều nguồn. Dò trọng số: vector phim tham chiếu ×2 quan trọng nhất, tắt từ khoá trên kho lớn.

### Bước 2 — Chọn embedding (26/10)
gemini-embedding-001 thắng text-embedding-3-large và bge-m3 ở mọi chỉ số (Recall@100 0,904 / 0,836 / 0,665).

### Bước 1 — Dữ liệu (26/10)
Kéo 15.151 phim từ TMDB (~12 phút, cần WARP). Hồ sơ phim: văn xuôi thất bại (LLM kể lại cốt truyện) → ép JSON 8 trường.

### Bước 0 — Môi trường (26/10)
Python 3.12, Docker, provider LLM; bỏ các bộ dữ liệu Kaggle / HuggingFace vì dừng cập nhật từ 09/2023, chuyển sang TMDB API.

---

## Hướng phát triển

| Ưu tiên | Việc | Ghi chú |
|---|---|---|
| Cao | Ghi nguồn TMDB đúng điều khoản (logo + "This product uses the TMDB API but is not endorsed or certified by TMDB") | Bắt buộc khi công khai |
| Cao | Giới hạn lượt gọi + cache câu trả lời | Bắt buộc trước khi mở demo công khai (~2 cent / câu) |
| Trung bình | Cá nhân hoá: dùng My List làm phim tham chiếu mặc định | Đã lưu theo tài khoản, chưa dùng để gợi ý |
| Trung bình | Khảo sát người dùng thật, đối chiếu giám khảo LLM với người chấm | Tăng độ tin cậy số liệu |
| Trung bình | Đóng gói Docker cả bộ (DB + API + giao diện) | Hiện chỉ DB chạy Docker |
| Thấp | "Giống X nhưng…", pha trộn nhiều phim (~50% rất hợp) | Đã thử 1 cách ở bước 10, chưa cải thiện |
| Thấp | Viết hồ sơ cho phần còn lại (~7.700 phim lẻ, ~11.500 phim bộ) | ~0,1–0,2 cent / phim |
| Thấp | Job tự cập nhật phim mới + Top 10 hằng ngày | Script đã chạy lại được |
| Thấp | Provider chính chủ thay provider trung gian | Giảm ~2 s / câu và lỗi 429 / 503 |
