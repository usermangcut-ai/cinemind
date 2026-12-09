# Bước 10 — Dọn source + đăng nhập thật (09/12/2026)

## 1. Dọn source (không đổi hành vi engine)
| Việc | Chi tiết |
|---|---|
| `db/schema.sql` khớp DB thật | `dense halfvec(3072)`, bỏ `sparse`, thêm `plot`, HNSW `halfvec_cosine_ops`, thêm bảng `users` / `user_state`. Đã thử tạo trên DB nháp: giống DB thật, chỉ khác thứ tự cột |
| Bỏ cột `movies.sparse` | 0 dòng có dữ liệu → `ALTER TABLE movies DROP COLUMN sparse` |
| `rank.py` | bỏ `qwen_rerank` (đã loại ở steps/08); `RERANK` chỉ còn `jev` / `llm` |
| `eval/engine_eval.py` | pool = `ranked[:POOL_N]` giống production (trước còn gọi `diversify` = MMR đã bỏ) |
| `app/db.py` | pool kết nối dùng chung cho `main.py` + `auth.py` |
| `frontend/mockup/` | xoá (prototype cũ 1,1 MB) |
| Chữ thừa trên UI | bỏ các câu khẩu hiệu: blockquote + dòng phụ ở Login, đoạn giải thích trong popup "Đăng nhập để…" (còn ghi sai "để AI nhớ gu"), dòng phụ màn chat trống, câu dưới "Đăng nhập để xem My List", CTA "Không cần tài khoản để chat."; thanh khách rút còn "Chế độ khách · Đăng nhập"; footer "Bản demo giao diện · Dữ liệu phim minh hoạ" (sai) → "Dữ liệu phim từ TMDB" |

## 2. Đăng nhập
- Backend `app/auth.py`: `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `GET|PUT /api/me/state` (My List ≤ 500 phim + lịch sử chat ≤ 200 cuộc, lưu JSONB).
  Mật khẩu **bcrypt**, token **JWT HS256 7 ngày** (`Authorization: Bearer`). Khoá ký: `AUTH_SECRET` trong `.env`, trống thì tự tạo `data/.auth_secret`. Bảng tự tạo khi API khởi động.
- Chat vẫn mở cho khách (không cần token) — đúng thiết kế cũ.
- Frontend: `Login.jsx` có 2 chế độ đăng nhập / tạo tài khoản + nút "Dùng tài khoản demo" (`demo@cinemind.vn` / `demo1234`, chưa có thì tự tạo). `store.jsx` đăng nhập xong kéo state từ server (gộp với dữ liệu đang có trên máy), sửa gì cũng tự đẩy lên sau 800 ms; token hết hạn → tự đăng xuất.
- Thêm thư viện: `bcrypt`, `PyJWT`.

## 3. Kiểm chứng
TestClient 14 trường hợp đều đúng (đăng ký, trùng email 409, sai mật khẩu 401, token sai/thiếu 401, lưu/đọc state, xoá user → xoá state). Mật khẩu lưu dạng `$2b$12$…`.

E2E trên trình duyệt (localhost:5173):
| Bước | Kết quả |
|---|---|
| Tạo tài khoản "Khach Test" | về /chat, toast "Xin chào Khach Test!" |
| Bấm phim Top 10 + "My List" | server: `list = [969681]`, 1 cuộc trò chuyện |
| Đăng xuất | localStorage sạch user / list / chat |
| Đăng nhập sai mật khẩu | "Email hoặc mật khẩu không đúng." |
| Đăng nhập đúng | khôi phục `cm_list = [969681]`, chat "Kể mình nghe về Spider-Man: Brand New Day" |

Đã xoá user test (`users` = 0, `user_state` = 0). `npx vite build` OK.

## 4. Vấn đề phát hiện — CHƯA sửa (cần user)
Câu trả lời trong lúc test là **mock** của frontend: backend log
`POST /api/ask 500 … provider từ chối (401): Invalid token`.
- `LLM_API_KEY` → 401 Invalid token (key hết hạn / bị thu hồi).
- `AUX_API_KEY` → 503 không có kênh cho `gemini-embedding-001`.
→ Chat AI thật đang **không chạy**; chưa đo được eval. Cần user cấp key mới.

## 5. Key mới (09/12) + câu không liên quan phim
- Key mới → `LLM_API_KEY`: gpt-4.1-mini 200 ✅, Jev 200 ✅.
- **`gemini-embedding-001` bị provider gỡ hẳn** (không còn trong `/models`, cả 2 key đều 503 `model_not_found`). Provider chỉ còn `text-embedding-3-small/large`, `ada-002`.
  Mọi câu hỏi đều cần embed câu hỏi bằng đúng model đã dùng cho DB → **chat AI vẫn chưa chạy**. Chờ user chọn hướng.
- Chitchat: trước đây trả 1 câu soạn sẵn cố định. Nay bước ① trả thêm trường `reply` (cùng lời gọi, không tốn thêm call); trống thì dùng câu cũ.
  Thêm 6 câu bẫy vào `eval/parse_eval.py` (trap-10…15: kiến thức, viết code, "bạn là ai", "trời đẹp", "chán quá có gì xem", "Titanic ra năm nào").

| parse_eval (55 câu) | Trước | Sau |
|---|---|---|
| Câu có filter khớp chính xác | 16/17 | 17/17 (trap-06 dao động) |
| Câu không filter bị sinh filter thừa | 0/38 | 0/38 |
| Intent đúng | 21/21 | 21/21 |

Câu trả lời thật:
- "thủ đô của Pháp là gì" → "Thủ đô của Pháp là Paris bạn nhé! Mình chuyên tư vấn phim, bạn muốn mình gợi ý phim gì không?"
- "viết giúp mình đoạn code python…" → "Mình chuyên tư vấn phim thôi, không giúp viết code được. Bạn có thể kể gu hoặc tâm trạng…"
- "chán quá có gì xem không" → vẫn `search` (tìm phim) — đúng ý.

## 6. Ngữ cảnh hội thoại
Engine chạy **theo lượt**: chỉ mang sang lượt sau các **chip filter cứng** của câu trả lời gần nhất (`store.jsx`), không gửi lịch sử tin nhắn.
→ "phim giống Breaking Bad" rồi "có bản Hàn không" = chỉ còn filter KR, mất Breaking Bad. Chưa sửa.

## 7. Embedding chuyển sang gọi thẳng Google AI Studio
- Tài khoản trường (`@hus.edu.vn`): Gemini API **không có free tier** (403, đòi bật billing + nạp trước ~10 USD). Gmail cá nhân thì có free tier → dùng key đó.
- `.env`: `GOOGLE_API_KEY`. `app/embedder.py`: model `gemini-*` + có `GOOGLE_API_KEY` → `https://generativelanguage.googleapis.com/v1beta/openai/embeddings`; không có thì vẫn qua provider như cũ.
  Google không trả trường `index` → giữ nguyên thứ tự trả về.
- Kiểm chứng vector giống hệt kho cũ: 3 phim phổ biến nhất, cosine (Google ↔ `movies.dense`) = **1.0 / 1.0 / 1.0** → **không phải embed lại**.
- `engine_eval --core` (kho 12.531, không so trực tiếp được với steps/03 vì kho khi đó 3.789): RRF R@100 0.714 · sau ⑤ 0.561 · RRF nDCG@10 0.277.
- Chạy thật: "phim buồn về tình mẹ con, không kinh dị" → 10 phim + lý do, 9,9 s · "thủ đô của Nhật là gì" → "Thủ đô của Nhật Bản là Tokyo bạn nhé! …", 2,3 s.

## 8. Test chat nhiều lượt (`eval/multiturn.py`)
Cách làm theo hướng phổ biến cho chatbot gợi ý (CoRE arXiv 2501.09493, PEPPER arXiv 2411.16160): kịch bản cố định nhiều lượt,
mỗi kịch bản nhắm 1 kỹ năng hội thoại (giữ ngữ cảnh, đại từ, sửa điều kiện, đổi chủ đề, chitchat xen giữa), chấm theo rubric — vì Recall@K 1 lượt không đo được những thứ này.
Script mô phỏng đúng frontend (mang chip filter không bị nới sang lượt sau). Chạy 5/8 kịch bản (13 lượt, 16,9 cent) thì tự dừng vì provider báo usage 9995/10000 cent.

| Kịch bản | Kết quả | Lỗi |
|---|---|---|
| S1 "giống Breaking Bad" → "có phim Hàn nào kiểu vậy không" → "chỉ lấy phim lẻ thôi" | ❌ | Lượt 2 mất Breaking Bad, lời AI nhắc "The Roundup: No Way Out" (nhận nhầm tên phim); lượt 3 ra My Sassy Girl, Jexi, The Nut Job — mất hết chủ đề |
| S2 "hoạt hình cho trẻ em" → "bỏ hoạt hình đi, phim người đóng" → "từ 2015" | ❌ | Lượt 2 **không gỡ** filter Hoạt hình; AI nói "phim hoạt hình bạn đã xem" |
| S3 "Inception kể về gì" → "phim đó ai đạo diễn" → "còn phim nào giống nó không" | ❌ | Lượt 2 ra danh sách ngẫu nhiên; lượt 3 coi "nó" là tên phim → hỏi lại Fury / Dr. No |
| S4 "kinh dị Hàn" → "đổi sang hài Mỹ" | ✅ | Thay đúng cả 2 filter |
| S5 "buồn về tình cha con, không kinh dị" → "gợi ý thêm vài phim nữa" | ⚠️ | Giữ "Không kinh dị" nhưng mất chủ đề tình cha con → phim lạc đề |

Lượt đầu của mọi kịch bản đều tốt. Nguyên nhân chung: engine chạy theo lượt (§6). Hướng sửa: gửi 2–3 lượt gần nhất (câu user + tên phim đã gợi ý) vào ① để viết lại thành câu độc lập; chặn đại từ ("nó", "đó", "vậy") khỏi nhận diện tên phim.

## 9. Sửa ngữ cảnh nhiều lượt (≤ 5 lượt) — CHƯA đo lại (hết tiền provider)
- Frontend `store.jsx`: gửi `history` = ≤ 5 lượt trước `[{user, text, ids, compare}]` (sửa câu cũ thì chỉ lấy phần trước câu đó). API `AskIn.history`.
- `pipeline._history()`: dựng đoạn lịch sử cho ①, phim đánh số đúng thứ tự đã hiện.
- ① (`parse.py`): thêm `query` (câu đầy đủ, gộp ý cũ + mới) và `more`; luật giải nghĩa "nó / phim đó / phim thứ N / kiểu vậy / thêm nữa", hỏi tiếp sau so sánh → compare, hỏi thông tin 1 phim → about; `remove_filters` phải là tên field.
- Có lịch sử: embed + Jev + ⑦ dùng `query` thay câu gốc (bước suy luận hiện "Hiểu theo ngữ cảnh: …"); `more` → bỏ phim đã gợi ý ở các lượt trước.
- Chặn đại từ ("nó", "phim đó", "vậy"…) khỏi nhận diện tên phim. `compare()` / `about()` nhận câu hỏi tiếp để trả lời đúng ý.
- `filters.merge`: gỡ được cả khi ① ghi tên thể loại thay vì field; thêm "không X" thì bỏ X khỏi "chỉ X".
- Kiểm tra offline: `_history` đúng định dạng; merge gỡ Hoạt hình với `genres` / `Animation` / `hoạt hình` / exclude; đại từ bị chặn. `vite build` OK.
- Chưa chạy `eval/multiturn.py` + `parse_eval`: provider báo usage 9995,9 / 10000 cent (cộng dồn, trần 100 USD). Cần nạp thêm rồi chạy:
  `.venv/Scripts/python -m eval.multiturn out.md` (so với `--no-history`) và `python -m eval.parse_eval`.

## 10. Đo lại sau khi sửa ngữ cảnh (nạp thêm 10 USD, hạn mức 110)
`parse_eval` (58 câu, thêm trap-16…18: Ghibli / Pixar / Nolan): **19/19** câu có filter khớp · **0/39** filter thừa · intent **21/21**.
`eval/multiturn.py` (9 kịch bản, chạy theo đợt `--only=`, ghi file sau mỗi lượt — lần đầu chạy cả bộ bị kill vì thiếu RAM, mất ~10 cent).
Log thô: `steps/10-multiturn-raw.md` (trước) · `steps/10-multiturn-raw-after.md` (sau).

| Kịch bản | Trước | Sau | Ghi chú (sau) |
|---|---|---|---|
| S1 "giống Breaking Bad" → "có phim Hàn kiểu vậy" → "chỉ phim lẻ" | ❌ | ✅ | "Hiểu theo ngữ cảnh: phim Hàn Quốc giống Breaking Bad" → Extracurricular, Narco-Saints, My Name; lượt 3 → New World, The Yellow Sea |
| S2 "hoạt hình trẻ em" → "bỏ hoạt hình, phim người đóng" → "từ 2015" | ❌ | ✅ | gỡ được Hoạt hình → Secondhand Lions…; lượt 3 → Wonder, Descendants (chip "Độ tuổi ≤ G" cũng bị gỡ, ý trẻ em giữ ở soft) |
| S3 "Inception kể về gì" → "phim đó ai đạo diễn" → "giống nó" | ❌ | ✅ | "do đạo diễn Christopher Nolan…"; lượt 3 → Tenet, Paprika, Memento, The Prestige |
| S4 "kinh dị Hàn" → "đổi sang hài Mỹ" | ✅ | ✅ | |
| S5 "buồn về tình cha con, không kinh dị" → "thêm vài phim nữa" | ⚠️ | ✅ | giữ chủ đề + không trùng phim cũ → The Road, The Son, The Father, Bicycle Thieves |
| S6 "phim Nhật hay" → "cảm ơn nhé" → "có phim Ghibli không" | — | ✅ | lần đầu ❌ (① gắn "Studio Ghibli" vào person → 0 phim). Sửa: luật prompt + chặn bằng code (`STUDIOS` trong `validate`) + person được nới cuối cùng → Totoro, Spirited Away, Kiki, Howl |
| S7 "so sánh Parasite và Joker" → "phim nào hợp xem cùng người yêu hơn" | — | ✅ | kết luận trả lời đúng câu hỏi |
| S8 "phim về du hành thời gian" → "phim thứ 2 kể về gì" | — | ✅ | đúng phim số 2 (Timecrimes / Timeless theo từng lần) |
| S9 "so sánh Parasite và <phim không có>" → "<phim không có> kể về gì" | ❌ (đọc code) | ✅ | "Mình chưa có … chỉ có Parasite" + nút Giới thiệu / Phim giống; lượt 2 nói thật, 1,5 s |

Sửa thêm: câu mở đầu ⑦ (`EXPLAIN_SYSTEM` — prompt của đường Jev; lần đầu sửa nhầm prompt đường dự phòng) không còn "trong danh sách bạn đưa/cung cấp", không nhắc "hệ thống":
"Bạn thích phim Hàn lãng mạn nhẹ nhàng thì đây là những lựa chọn rất phù hợp…".
Chi phí cả phần đo: usage 9995,9 → 10049.1 cent.
