# CineMind — Kiến trúc & tra cứu kỹ thuật

> Tài liệu chuẩn về **hệ thống làm gì, chạy thế nào, dữ liệu ra sao**. Bản trực quan có sơ đồ: [kien-truc.html](kien-truc.html).
> Vì sao chọn từng thành phần (số liệu so sánh): [BAO-CAO-DANH-GIA.md](BAO-CAO-DANH-GIA.md) mục 5. Cài đặt: [HUONG-DAN-CAI-DAT.md](HUONG-DAN-CAI-DAT.md).

## 1. Tổng quan

```
OFFLINE (làm sẵn 1 lần)
  TMDB API ─► Postgres ─► LLM viết "hồ sơ phim" ─► gemini-embedding-001 ─► pgvector

ONLINE (mỗi câu hỏi)
  Câu hỏi ─► ① Phân tích ─┬─ chitchat ─► trả lời ngắn
             (LLM)        ├─ about    ─► giới thiệu 1 phim
                          ├─ compare  ─► so sánh 2–3 phim
                          └─ search / similar
                               ─► ② Tên phim ─► ③ Lọc ─► ④ RRF ─► ⑤ Top 40 ─► ⑥ Jev chấm ─► ⑦ LLM viết ─► 10 phim
```

**Nguyên tắc thiết kế**
1. **Lọc là cổng, không cộng điểm.** Chỉ lọc cứng điều người dùng nói rõ ("từ 2015", "phim Hàn"); ý mơ hồ ("đừng dài quá", "nhẹ nhàng") chỉ ảnh hưởng xếp hạng.
2. **LLM không được bịa phim.** Mọi phim trả về có ID trong cơ sở dữ liệu; LLM chỉ chấm / viết cho ứng viên lấy từ DB.
3. **Không chặn người dùng.** Trả kết quả trước, điều kiện hiện thành chip để gỡ; chỉ hỏi lại khi tên phim mơ hồ, không còn phim nào, hoặc điều kiện mâu thuẫn.
4. **Đo trước khi đổi.** Mọi thay đổi trọng số / prompt / model chạy lại bộ đánh giá.
5. **Việc tính được bằng code thì không để AI đoán**: điểm "Đội ngũ", kiểm tra điều kiện, nhận diện tên.

## 2. Dữ liệu (offline)

### 2.1 Nguồn và quy trình
| Bước | Script (`backend/etl/`) | Kết quả |
|---|---|---|
| Kéo phim lẻ | `fetch_tmdb.py` → `load_db.py` | 15.151 phim (TMDB `vote_count ≥ 200` + phim Việt `≥ 10`), điểm IMDb |
| Kéo phim bộ | `fetch_tmdb_tv.py` → `load_tv.py` | 16.559 phim bộ (gồm ~5 nghìn phim châu Á) |
| Viết hồ sơ | `profile.py` | LLM viết 8 mục cho 12.531 phim (~0,1–0,2 cent / phim) |
| Tạo vector | `embed.py` | 24.053 vector 3072 chiều |
| Top 10 | `trending.py` | Bảng xếp hạng tuần / tháng |

Nhà mạng Việt Nam chặn `api.themoviedb.org` → bật Cloudflare WARP (hoặc DNS 1.1.1.1) khi chạy `fetch_*` và `trending`. Ảnh poster không lưu trong DB, tải thẳng từ `image.tmdb.org`. Mọi script bỏ qua phần đã làm, chạy lại an toàn.

**Hồ sơ phim** — LLM đọc thông tin TMDB, trả JSON 8 trường rồi code ghép thành văn bản:
```
## Parasite / Ký Sinh Trùng (2019)
Tâm trạng: căng thẳng, châm biếm, bất ngờ, sâu sắc
Nhịp phim: vừa phải, xen kẽ cao trào và khoảnh khắc lặng
Chủ đề: bất bình đẳng xã hội, đấu tranh giai cấp, mưu mẹo sinh tồn
Tông · Kiểu kết · Phong cách · Hợp với · Hay được tìm: …
```
**Vector** của mỗi phim = embed đoạn: tên + tên Việt + thể loại + hồ sơ + tóm tắt + từ khoá + đạo diễn (`app/embedder.py::movie_text`).
Phim bộ chưa có hồ sơ vẫn có vector (từ tóm tắt) → nhận diện được tên để làm phim tham chiếu, nhưng **chỉ phim có hồ sơ mới được gợi ý**.

### 2.2 Cơ sở dữ liệu (PostgreSQL 16 + pgvector 0.8, pg_trgm, unaccent)
File chuẩn: `backend/db/schema.sql` (tự chạy khi tạo container lần đầu).

| Bảng | Nội dung |
|---|---|
| `movies` | Phim lẻ (`kind='movie'`, `id` = TMDB id) và phim bộ (`kind='tv'`, `id` = −TMDB tv id) |
| `trending` | `period` (week / month) · `rank` · `movie_id` — cột Top 10 |
| `users` | email, tên, mật khẩu bcrypt |
| `user_state` | My List (≤ 500 phim) + lịch sử chat (≤ 200 cuộc), JSONB |

Các cột chính của `movies`:
| Cột | Là gì | Ví dụ (Arrival) | Dùng ở |
|---|---|---|---|
| `title`, `title_vi`, `original_title`, `alt_titles` | Tên gốc / Việt / ngôn ngữ gốc / tên khác | Arrival · Cuộc Đổ Bộ Bí Ẩn | ② nhận diện tên |
| `year`, `runtime` | Năm, thời lượng (phút; phim bộ = phút / tập) | 2016 · 116 | ③ lọc |
| `genres`, `countries` | 19 thể loại TMDB, mã quốc gia ISO | {Drama, Science Fiction} · {US} | ③ lọc |
| `certification` | Độ tuổi (Mỹ) | PG-13 | ③ "cho trẻ em" |
| `director`, `writers`, `cast_top`, `crew_key` | Đạo diễn, biên kịch, 5 diễn viên chính, nhạc / quay phim | Denis Villeneuve | ④ nguồn đội ngũ, lọc `person` |
| `keywords`, `overview`, `overview_vi`, `tagline` | Từ khoá, tóm tắt | alien, linguistics | Đầu vào hồ sơ, Jev đọc |
| `collection_id` | Nhóm phim cùng series | Dune → 726871 | ⑥ gộp phần 1/2/3 |
| `imdb_rating`, `imdb_votes`, `vote_count`, `popularity` | Điểm, lượt vote, độ hot | 7.9 | ④ cộng nhẹ, ② ưu tiên phim phổ biến |
| `profile` | Hồ sơ AI viết | (như trên) | Vector, Jev ⑥, LLM ⑦ |
| `dense` | `halfvec(3072)`, chỉ mục HNSW | [0.021, −0.113, …] | ④ tìm theo ý nghĩa |
| `poster_path`, `backdrop_path` | Đường dẫn ảnh | /x2FJs….jpg | Giao diện |

## 3. Xử lý câu hỏi (online) — `backend/app/engine/pipeline.py`

Ví dụ xuyên suốt: *"Tìm phim kiểu Hố đen tử thần, từ 2015 trở lại đây, đừng dài quá, không kinh dị"*

### ① Phân tích — `parse.py`, gpt-4.1-mini
LLM đọc câu hỏi (+ ≤ 5 lượt trước + điều kiện đang giữ) và trả JSON:
```json
{
  "intent": "similar",
  "movie_refs": ["Hố đen tử thần"],
  "add_filters": [
    {"field": "year_min", "value": 2015, "evidence": "từ 2015 trở lại đây"},
    {"field": "exclude_genres", "value": ["Horror"], "evidence": "không kinh dị"}
  ],
  "remove_filters": [],
  "soft": {"text": "không khí giống phim tham chiếu", "prefer_runtime": "short"},
  "query": "phim giống Interstellar, từ 2015, không kinh dị",
  "more": false,
  "reply": ""
}
```
| Trường | Nghĩa |
|---|---|
| `intent` | `search` (theo mô tả) · `similar` (giống phim X) · `compare` · `about` (hỏi về 1 phim) · `chitchat` |
| `movie_refs` | Tên phim người dùng nhắc, chép nguyên chữ — bước ② mới tra ID |
| `add_filters` / `remove_filters` | Điều kiện cứng thêm / gỡ. Mỗi điều kiện kèm `evidence` = trích nguyên văn câu người dùng |
| `soft` | Mong muốn mềm, chỉ ảnh hưởng xếp hạng |
| `query` | Câu đầy đủ đã gộp ngữ cảnh — dùng để tìm, chấm và viết khi có lịch sử |
| `more` | "Thêm vài phim nữa" → bỏ phim đã gợi ý ở các lượt trước |
| `reply` | Câu trả lời khi `intent = chitchat` |

**Định tuyến bằng code** theo `intent`: chitchat trả `reply` · about / compare gọi hàm riêng · search / similar chạy tiếp ② → ⑦.
Nút trên giao diện (Phim giống, So sánh, Giới thiệu, gỡ chip) gửi thẳng `type` + ID nên **bỏ qua ①**.
Phim được hỏi không có trong kho → nói thật ("Mình chưa có …"), nếu còn 1 phim thì đưa nút Giới thiệu / Phim giống cho phim đó.

**Điều kiện cho phép** (`filters.FIELDS`): `year_min`, `year_max`, `runtime_min`, `runtime_max`, `genres`, `exclude_genres`, `countries`, `exclude_countries`, `certification_max`, `person`, `kind` (phim lẻ / phim bộ).
Có con số / tên cụ thể → điều kiện cứng ("dưới 2 tiếng" → `runtime_max 120`). Mơ hồ → `soft` ("đừng dài quá" → `prefer_runtime short`).

### ② Nhận diện tên — `titles.py`
pg_trgm trên tên gốc / tên Việt / tên khác (bỏ dấu), khớp theo từ khi tên gõ nằm trong tên dài, ưu tiên phim nhiều vote, hiểu năm đi kèm ("Dune 1984").
```
Hố đen tử thần → Interstellar (2014)     intersteller → Interstellar     Bóng ma Anh Quốc → Peaky Blinders
Trò chơi con mực → Squid Game            Lật mặt → mơ hồ: Face/Off | Paycheck → hỏi lại
```
Đại từ ("nó", "phim đó", "vậy") bị chặn, không bao giờ coi là tên phim.

### ③ Lọc — `filters.py`
Điều kiện → câu WHERE có tham số (không ghép chuỗi). Luôn kèm `profile IS NOT NULL`. `genres` = có ít nhất 1 thể loại.
**Chống bịa** (code, chạy sau LLM): trường phải nằm trong danh sách · giá trị đúng danh mục / giới hạn (năm 1900–nay, 30–300 phút) · `evidence` phải có thật trong câu người dùng · thể loại và loại phim phải được gọi đúng tên ("tâm lý" ≠ Chính kịch, "zombie" ≠ Kinh dị) · tên hãng phim (Ghibli, Pixar…) không được vào `person`.
**Nới lọc**: còn < 5 phim → bỏ dần theo thứ tự `genres → runtime → year → certification → countries → kind → person` và báo người dùng; điều kiện "không …" không bao giờ tự nới. Còn 0 phim → hỏi lại.

### ④ Tìm ứng viên — `retrieve.py`
Mỗi nguồn lấy top 200 trong tập đã lọc, gộp bằng **RRF có trọng số**: `điểm = Σ w / (60 + hạng)`.
| Nguồn | Câu hỏi đặt cho DB | Khi nào | Trọng số |
|---|---|---|---|
| Vector câu hỏi | Phim nào có ý nghĩa gần câu hỏi nhất? | Luôn | 1,0 |
| Vector phim tham chiếu | Phim nào giống Interstellar nhất? | Có phim tham chiếu | 2,0 |
| Đội ngũ | Phim nào chung đạo diễn / diễn viên / nhạc sĩ? | Có phim tham chiếu | 0,5 |
| Từ khoá (full-text) | — | Tắt (làm giảm điểm trên kho lớn) | 0 |
Cộng rất nhẹ theo điểm IMDb và `prefer_runtime`. Lấy top 100. Phim tham chiếu bị loại khỏi kết quả.

### ⑤ Chọn ứng viên
Lấy thẳng 40 phim đầu bảng RRF (`POOL_N`). Bước đa dạng hoá MMR đã bỏ vì làm mất phim đúng.

### ⑥ Chấm điểm — `rank.py`, Jev
Jev (mô hình chấm điểm của TypeSafe AI, gọi qua provider tại `{LLM_BASE_URL}/systemone`) chấm song song 40 phim, mỗi phim đọc câu hỏi + phim tham chiếu + hồ sơ + 400 ký tự tóm tắt:
| Câu hỏi cho Jev | Kiểu | Dùng |
|---|---|---|
| `noi_dung` — cốt truyện khớp yêu cầu tới đâu | Điểm 4 mức | "Nội dung" |
| `chu_de` — chủ đề, không khí khớp tới đâu | Điểm 4 mức | "Chủ đề" |
| `vi_pham` — có điều người dùng nói không muốn? | Xác suất | ≥ 0,6 thì trừ điểm |
| `sai_yeu_cau` — sai điều kiện bắt buộc (thời đại, bối cảnh, kiểu nhân vật…)? | Xác suất | ≥ 0,6 thì loại hẳn |

"Đội ngũ" tính bằng code (`crew_score`): trùng đạo diễn 0,6 · biên kịch 0,25 · diễn viên 0,15 / người · nhạc, quay phim 0,1 · cùng series 0,3.
```
Có phim tham chiếu:   điểm % = 100 × (0,5·Nội dung + 0,4·Chủ đề + 0,1·Đội ngũ) × (1 − vi phạm)
Không có:             điểm % = 100 × (0,55·Nội dung + 0,45·Chủ đề) × (1 − vi phạm)
```
Sau khi loại phim sai yêu cầu, còn < 3 phim thì giữ 3 phim gần nhất và nói thật là kho ít phim đúng. Gộp phim cùng series (Godfather 1/2/3 → 1) rồi lấy top 10. Jev lỗi → dự phòng bằng 1 lần gọi LLM vừa chấm vừa viết (`RERANK=llm`).

### ⑦ Viết câu trả lời — `rank.py`, gpt-4.1-mini
Viết lời mở đầu + 1 câu lý do cho từng phim + chip gợi ý hỏi tiếp ("Phim giống Arrival", "Chỉ phim dưới 2 tiếng"). Chỉ được nêu điều có thật trong thông tin phim; mọi ID trả về phải nằm trong top 10. Lỗi → giữ thứ tự Jev, lý do lấy từ hồ sơ.

### Hội thoại nhiều lượt
Giao diện gửi kèm ≤ 5 lượt trước (câu người dùng, câu trả lời, ID phim đã hiện). Bước ① đọc lịch sử có đánh số phim và viết `query` đầy đủ:
```
Lượt 1: "phim giống Breaking Bad"      Lượt 2: "có phim Hàn kiểu vậy không"
                                       → query: "phim Hàn Quốc giống Breaking Bad"
```
Hiểu được: "nó / phim đó" · "phim thứ 2" · hỏi tiếp sau so sánh · "thêm vài phim nữa" (không lặp phim cũ) · gỡ / đổi điều kiện · chitchat xen giữa.
Điều kiện cứng được giữ qua các lượt bằng chip (frontend gửi lại, ① chỉ trả phần thêm / gỡ).

### Độ tương đồng 2 phim (không dùng LLM) — `similar.py`
Cho drawer "Phim tương tự", bảng so sánh, trang Landing: Nội dung = cosine vector quy về 0–1 · Chủ đề = trùng thể loại + từ khoá · Đội ngũ = `crew_score`; điểm = 0,7 / 0,2 / 0,1.

## 4. API — `backend/app/main.py`, `auth.py`

| Endpoint | Dùng cho |
|---|---|
| `POST /api/ask` | Trả lời 1 lần |
| `POST /api/ask/stream` | Trả dần (NDJSON): `steps` → `preview` (10 phim + điểm, chưa lý do) → `final` |
| `GET /api/similar?id=&n=` | Phim tương tự |
| `GET /api/pair?a=&b=` | Điểm giống nhau của 2 phim |
| `GET /api/movies?ids=` | Thông tin phim (My List, lịch sử) |
| `GET /api/trending` · `GET /api/health` | Top 10 · tình trạng kho |
| `POST /api/auth/register` · `POST /api/auth/login` · `GET /api/auth/me` | Đăng ký / đăng nhập (bcrypt, JWT 7 ngày) |
| `GET` / `PUT /api/me/state` | Đọc / lưu My List + lịch sử chat (cần token) |
Chat không cần đăng nhập.

**Đầu vào `/api/ask`**
```js
{ text, filters?, history? }                       // history = ≤ 5 lượt [{user, text, ids, compare}]
| { type: 'similar', ids: [id] } | { type: 'compare', ids } | { type: 'about', id }
| { type: 'refilter', query, filters }             // gỡ chip → chạy lại từ ③, không gọi ①
```
**Đầu ra**
| Trường | Là gì | Hiện ở |
|---|---|---|
| `steps` | Các bước đã làm | Khối "Đang suy luận" |
| `text` | Câu trả lời (hỗ trợ **in đậm**) | Bong bóng chat |
| `movies[]` | `{id, reason, sim: {score 0–100, parts: {Nội dung, Chủ đề, Đội ngũ}}}` | Thẻ phim |
| `compare`, `verdict` | ID phim so sánh + kết luận | Bảng so sánh |
| `chips` | Câu gợi ý hỏi tiếp | Chip "Hỏi tiếp" |
| `filters[]` | `{field, value, label, evidence, relaxed}` | Chip "Đang lọc" có ✕ |
| `clarify` | `{question, options, inputs}` — hỏi lại | Câu hỏi + nút chọn |
| `query` | `{text, soft, ref_ids}` để gửi lại khi gỡ chip | — |
| `catalog` | Thông tin hiển thị của mọi phim nhắc tới | Poster, tên, drawer |

## 5. Frontend — `frontend/` (React 18 + Vite)

| Trang | Nội dung | Cần đăng nhập |
|---|---|---|
| `/` | Landing | Không |
| `/chat` | 3 cột: lịch sử · chat · Top 10 tuần / tháng | Không (lưu phim, xem chi tiết thì cần) |
| `/list` | My List: chọn 1 phim → tìm tương tự, 2–3 phim → so sánh | Có |
| `/login` | Đăng nhập / tạo tài khoản / tài khoản demo | — |

```
src/lib/ai.js      gọi API (ask, askStream, similar, pair, movies, trending); API tắt → dùng mock
src/store.jsx      state chung: user, My List, các cuộc chat, gửi history; đồng bộ server sau 800 ms
src/components/    thẻ phim, chip, bảng so sánh, drawer chi tiết, thanh trên
src/pages/         Landing · Chat · MyList · Login
```
Địa chỉ API: `VITE_API_URL` (mặc định `http://localhost:8000`).

## 6. Cấu hình — `backend/.env`

| Biến | Giá trị | Ghi chú |
|---|---|---|
| `LLM_BASE_URL`, `LLM_API_KEY` | Provider tương thích OpenAI | Bắt buộc |
| `AUX_API_KEY` | Key riêng cho Jev | Trống = dùng `LLM_API_KEY` |
| `GOOGLE_API_KEY` | Key Google AI Studio | Embedding câu hỏi (bắt buộc để chat chạy) |
| `LLM_MODEL_PARSE` / `ONLINE` / `OFFLINE` | gpt-4.1-mini | ① / ⑦ + so sánh + giới thiệu / hồ sơ phim |
| `EMBED_MODEL` | gemini-embedding-001 | Phải trùng model đã tạo vector trong DB |
| `RERANK`, `JEV_TOP`, `POOL_N`, `JEV_CONCURRENCY` | jev, 40, 40, 20 | ⑥ |
| `MIN_KEEP`, `MIN_SCORE` | 3, 0 | Giữ tối thiểu sau khi loại · điểm sàn (0 = tắt) |
| `DATABASE_URL` | `postgresql://cinemind:cinemind@localhost:5432/cinemind` | Docker tự tạo |
| `AUTH_SECRET` | Chuỗi ngẫu nhiên | Trống = tự tạo, lưu `data/.auth_secret` |
| `TMDB_READ_TOKEN` | Token TMDB | Chỉ khi nạp dữ liệu từ đầu |

Provider hay báo 429 / 503 → `app/llm.py` timeout 25 s và xoay model dự phòng (gpt-4.1-mini ↔ gpt-5.4-mini); embedding thử lại 7 lần; Jev thử lại 3 lần.

## 7. Thư mục mã nguồn

```
backend/
  app/main.py, auth.py, db.py, config.py, llm.py, embedder.py
  app/engine/  pipeline (ghép các bước, định tuyến, lịch sử) · parse ① · titles ② · filters ③
               retrieve ④ · rank ⑥⑦ + compare + about · similar
  etl/         fetch_tmdb, load_db, fetch_tmdb_tv, load_tv, profile, embed, trending, fetch_plots (thử nghiệm)
  eval/        bộ câu hỏi (questions*.json) + script đo: embed_bakeoff, sweep, engine_eval, parse_eval,
               eval100, multiturn, bench_llm, model_bakeoff
  db/schema.sql · docker-compose.yml · requirements.txt / requirements.lock.txt
frontend/      React (xem mục 5)
tools/build_docx.py   xuất tài liệu Markdown → Word
```

## 8. Thuật ngữ

| Thuật ngữ | Hiểu nôm na |
|---|---|
| **Offline / Online** | Việc làm sẵn trước (kéo phim, viết hồ sơ, tính vector) / việc làm khi người dùng hỏi |
| **Embedding / vector** | Biến đoạn chữ thành dãy số; hai đoạn cùng ý → hai vector gần nhau |
| **pgvector / HNSW** | Phần mở rộng Postgres lưu và tìm vector nhanh |
| **pg_trgm** | Tìm chữ gần giống, chịu được gõ sai ("intersteller" → Interstellar) |
| **Retrieval / Rerank** | Vớt vài trăm ứng viên từ hàng nghìn phim / chấm kỹ số ít ứng viên để xếp thứ tự cuối |
| **RRF** | Gộp nhiều bảng xếp hạng chỉ dựa vào thứ hạng: phim nhiều nguồn cùng xếp cao thì lên đầu |
| **MMR** | Chọn danh sách vừa hợp vừa khác nhau (đã thử, bỏ) |
| **Jev** | Mô hình chỉ chấm điểm / trả lời có–không kèm xác suất, không viết chữ |
| **Hồ sơ phim** | Đoạn mô tả cảm giác phim do LLM viết (tâm trạng, nhịp, chủ đề…) |
| **Phim tham chiếu** | Phim người dùng nhắc để so ("giống X"), khác phim được gợi ý |
| **Hallucination (bịa)** | AI tự nghĩ ra điều không có, vd thêm "từ 2015" khi người dùng không nói |
| **Chip** | Nhãn bấm được trên giao diện: `( Từ 2015 ✕ )` |
| **Stream** | Trả kết quả dần: các bước → thẻ phim → lý do |
| **Workflow định tuyến** | LLM phân loại ý định, code quyết định gọi chức năng nào — khác agent tự lên kế hoạch |
