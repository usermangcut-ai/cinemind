# CineMind — Báo cáo đánh giá & nhật ký thực nghiệm

Hệ thống tư vấn phim bằng hội thoại tiếng Việt · Cập nhật 09/12/2026

> Tài liệu này gom toàn bộ **quá trình thử nghiệm, số liệu đo được và các quyết định** của dự án vào một chỗ.
> Cấu trúc theo các mẫu tài liệu hay dùng cho hệ thống học máy: *Model Card* (mô tả hệ thống), *Evaluation Card*
> (phương pháp, chỉ số, hạn chế), nhật ký thực nghiệm kiểu Elliot (cấu hình → bảng chỉ số → quyết định) và *Decision Record* (đã thử gì, vì sao chọn).
> Mọi con số đều có file kết quả gốc trong thư mục `docs/eval-results/` và nhật ký chi tiết trong `docs/steps/`.

## 1. Tóm tắt kết quả chính

| Hạng mục | Kết quả | Đo bằng |
|---|---|---|
| Chất lượng gợi ý (100 câu hỏi kiểu người dùng thật) | **98%** phim trả về là phù hợp · **78%** rất phù hợp | Giám khảo LLM chấm từng phim trong top 10 |
| Câu hỏi có phim "rất hợp" trong top 3 | **100%** (100/100 câu) | như trên |
| Phân tích câu hỏi thành điều kiện lọc | **19/19** câu lọc đúng hoàn toàn · **0/39** câu bị bịa điều kiện · intent đúng **21/21** | Bộ 58 câu có đáp án (`parse_eval`) |
| Hội thoại nhiều lượt (nhớ ngữ cảnh ≤ 5 lượt) | **9/9** kịch bản đạt (trước khi sửa: 1/5) | 9 kịch bản, chấm theo tiêu chí |
| Câu hỏi có điều kiện bối cảnh / kiểu nhân vật | **100%** phù hợp · **91%** rất phù hợp | Bộ 16 câu riêng |
| Độ trễ | trung vị **11,1 s** (thẻ phim hiện sau ~6 s nhờ stream) · p90 23,2 s | Đo trong lần chạy 100 câu |
| Chi phí | ~**2,2 cent / câu hỏi** | Chênh lệch `total_usage` của provider |

Điểm yếu đã biết: câu dạng **"giống phim X nhưng …"** (vd "giống John Wick nhưng ít máu me") và **pha trộn nhiều phim**
(48–51% rất hợp, thấp nhất trong các nhóm) — xem mục 7.

## 2. Hệ thống được đánh giá (Model Card)

### 2.1 Mục đích và phạm vi
- **Việc làm được**: nhận yêu cầu tự nhiên bằng tiếng Việt (có dấu, không dấu, gõ sai, tiếng lóng) → gợi ý 10 phim lẻ / phim bộ kèm điểm % và lý do; so sánh 2 phim; giới thiệu 1 phim; trò chuyện ngoài lề ngắn; nhớ ngữ cảnh 5 lượt gần nhất.
- **Ngoài phạm vi**: không cá nhân hoá theo lịch sử xem (chưa có dữ liệu tương tác người dùng); không phát phim; không trả lời kiến thức ngoài phim (chỉ đáp ngắn rồi lái về phim).
- **Người dùng**: người xem phim phổ thông, nói tiếng Việt.

### 2.2 Kiến trúc — 7 bước
| Bước | Việc | Thành phần |
|---|---|---|
| ① Phân tích | Câu hỏi → JSON: ý định, phim được nhắc, điều kiện lọc (kèm trích dẫn), câu đầy đủ theo ngữ cảnh | `gpt-4.1-mini` |
| ② Nhận diện tên | Tên Việt, gõ sai, tên dài → đúng phim trong kho | Code: pg_trgm + khớp theo từ + ưu tiên phim phổ biến |
| ③ Lọc | Điều kiện cứng thành câu SQL có tham số; 4 lớp chống bịa; < 5 phim thì tự nới | Code |
| ④ Tìm ứng viên | Gộp 3 nguồn bằng RRF: vector câu hỏi ×1, vector phim tham chiếu ×2, trùng đội ngũ ×0,5 | pgvector + code |
| ⑤ Chọn | Lấy 40 phim đầu bảng RRF | Code |
| ⑥ Chấm điểm | Chấm từng phim (nội dung, chủ đề, vi phạm, sai yêu cầu bắt buộc) → xếp hạng, gộp phim cùng series | Jev (mô hình chấm điểm của TypeSafe AI) |
| ⑦ Viết | Lời mở đầu + lý do từng phim + chip gợi ý hỏi tiếp | `gpt-4.1-mini` |

"Đội ngũ" (trùng đạo diễn / diễn viên) tính bằng code từ dữ liệu thật, không để AI đoán.
Các nút trên giao diện (Phim giống, So sánh, Giới thiệu) gọi thẳng chức năng, bỏ qua bước ①.

### 2.3 Dữ liệu (Data Card)
| | Trong cơ sở dữ liệu | Có hồ sơ AI (được gợi ý) | Có vector (nhận diện được tên) |
|---|---|---|---|
| Phim lẻ | 15.151 | 7.494 | 7.494 |
| Phim bộ | 16.559 | 5.037 | 16.559 |
| **Tổng** | **31.710** | **12.531** | **24.053** |

- **Nguồn**: TMDB API (thông tin, đội ngũ, từ khoá, tên tiếng Việt), điểm IMDb. Ảnh poster không lưu trong cơ sở dữ liệu, tải trực tiếp từ `image.tmdb.org`.
- **Hồ sơ phim**: LLM đọc thông tin TMDB và viết 8 mục (tâm trạng, nhịp, chủ đề, tông, kiểu kết, phong cách, hợp với ai, hay được tìm). Lần đầu viết văn xuôi thì LLM chỉ kể lại cốt truyện → chuyển sang ép JSON 8 trường (`steps/01`).
- **Vector**: `gemini-embedding-001`, 3072 chiều, lưu dạng `halfvec` với chỉ mục HNSW.
- **Thiên lệch đã biết**: phim được làm hồ sơ theo thứ tự nhiều lượt vote → nghiêng về phim phổ biến, phim Mỹ; phim Việt ít (TMDB có ít dữ liệu).

## 3. Phương pháp đánh giá (Evaluation Card)

Theo khuyến nghị chung cho hệ thống dùng LLM + tìm kiếm: **đo riêng phần tìm kiếm và phần sinh/xếp hạng** (một câu trả lời tệ có thể do tìm sai hoặc do chấm sai), cộng thêm chi phí, độ trễ, và hội thoại nhiều lượt.

| Tầng | Câu hỏi cần trả lời | Bộ dữ liệu | Chỉ số | Script |
|---|---|---|---|---|
| A. Embedding | Model nào biểu diễn phim tốt nhất? | 40 câu, mỗi câu 4–8 phim đáp án (256 phim) | Recall@100, Recall@10, nDCG@10 | `eval/embed_bakeoff.py` |
| B. Tìm ứng viên ④⑤ | Phim đúng có lọt vào 40 ứng viên không? | 40 câu như trên | Recall@100, tỉ lệ đáp án còn lại sau ⑤, nDCG@10 | `eval/engine_eval.py --core`, `eval/sweep.py` (miễn phí) |
| C. Phân tích ① | LLM có hiểu đúng điều kiện, không bịa? | 58 câu có đáp án, gồm 18 câu bẫy | Khớp chính xác, tỉ lệ bịa, intent đúng | `eval/parse_eval.py` |
| D. Toàn hệ thống | Top 10 có hợp với người hỏi? | 100 câu kiểu người dùng thật, 12 nhóm | % phim hợp, % rất hợp, top 3, nDCG theo điểm giám khảo, độ trễ | `eval/eval100.py run / judge / report` |
| E. Hội thoại | Có nhớ ngữ cảnh, hiểu "nó", "phim thứ 2", sửa điều kiện? | 9 kịch bản, 2–3 lượt | Đạt / không đạt theo tiêu chí từng kịch bản | `eval/multiturn.py` |
| F. Vận hành | Nhanh và rẻ tới đâu? | Lấy từ D | p50 / p90 độ trễ, cent / câu | Đọc `total_usage` của provider |

### 3.1 Định nghĩa chỉ số
| Chỉ số | Nghĩa | Ví dụ dễ hiểu |
|---|---|---|
| **Recall@K** | Trong các phim "nên có", bao nhiêu % lọt vào K phim đầu | Đáp án 5 phim, top 100 chứa 4 → 0,8 |
| **nDCG@10** | Top 10 vừa có phim đúng **vừa xếp phim đúng lên đầu** (0–1) | Phim đúng ở hạng 1 được điểm cao hơn ở hạng 9 |
| **% hợp / rất hợp** | Trong các phim trả về, bao nhiêu % được giám khảo chấm ≥ 1 / = 2 | 10 phim, 8 phim điểm 2 → rất hợp 80% |
| **Top 3 có phim rất hợp** | Câu hỏi có ít nhất 1 phim điểm 2 trong 3 phim đầu | Người dùng thấy ngay phim tốt không cần cuộn |
| **Khớp chính xác** | Bộ điều kiện LLM trả ra trùng hoàn toàn đáp án | "phim Hàn dưới 2 tiếng từ 2018" → {KR, ≤120', ≥2018} |
| **Tỉ lệ bịa** | Câu không có điều kiện nhưng LLM tự thêm | "phim zombie" mà LLM thêm thể loại Chính kịch |
| **p50 / p90** | 50% / 90% câu hỏi trả lời nhanh hơn mức này | p50 11 s |

### 3.2 Bộ 100 câu hỏi
Viết theo nghiên cứu về cách người thật xin gợi ý phim: r/ifyoulikeblank (CSCW 2024 — kiểu "thích X thì xem gì" phổ biến nhất, hay kèm ràng buộc, hay hỏi tiếp), yêu cầu kể chuyện trên Reddit (HT 2020), Reddit-Movie (CIKM 2023 — yêu cầu thật cụ thể hơn dữ liệu đóng vai).
12 nhóm: giống phim X (19), tâm trạng (14), ràng buộc rõ (12), cốt truyện / chủ đề (10), series (8), cách gõ Việt (8), hoàn cảnh xem (7), loại trừ (6), pha trộn nhiều phim (5), theo người (4), hỏi tiếp (4), mơ hồ (3).

### 3.3 Giám khảo LLM (LLM-as-judge)
100 câu tự nhiên không có một "đáp án đúng" khách quan (và kho có cả phim bộ). Vì vậy mỗi phim trong top 10 được chấm bởi một LLM **khác họ với model của engine** (`claude-haiku-4-5`; engine dùng GPT và Jev) để giảm thiên vị tự chấm mình:
**2** rất hợp · **1** tạm hợp · **0** không hợp hoặc vi phạm điều kiện. Giám khảo đọc câu hỏi + thông tin phim.
Chi phí giám khảo ~0,4 cent / câu.

## 4. Kết quả

### 4.1 Tầng A — chọn model embedding (kho 1.537 phim, 40 câu)
| Model | Recall@100 | Recall@10 | nDCG@10 | Giống phim X (vector phim gốc) | Tên tiếng Việt | ms / câu |
|---|---|---|---|---|---|---|
| **gemini-embedding-001** | **0,904** | **0,491** | **0,479** | **0,988** | **0,667** | 91 |
| text-embedding-3-large | 0,836 | 0,390 | 0,400 | 0,903 | 0,583 | 86 |
| bge-m3 (chạy máy, CPU) | 0,665 | 0,300 | 0,313 | 0,781 | 0,417 | 122 |

Gemini thắng mọi cột. Ví dụ "phim giống Ký sinh trùng": gemini hiểu là phim *Parasite* (ra Shoplifters, Burning…), hai model kia hiểu nghĩa đen "virus" (ra Contagion, 28 Days Later).
bge-m3 còn mất 42 phút để embed 1.537 phim trên CPU. → **Chọn gemini-embedding-001.**

### 4.2 Tầng B — trọng số RRF và số ứng viên
Dò trọng số các nguồn (query, keyword, ref, crew), không tốn tiền LLM:

| Trọng số | R@100 (kho 1.537) | nDCG@10 (1.537) | R@100 (kho 3.789) | nDCG@10 (3.789) |
|---|---|---|---|---|
| (1, 0, 0, 0) — chỉ vector câu hỏi | 0,904 | 0,479 | 0,816 | 0,346 |
| (1, 0,3, 2, 0,5) | **0,961** | **0,542** | 0,870 | 0,386 |
| **(1, 0, 2, 0,5)** — tắt keyword ← chọn | — | — | **0,885** | **0,409** |

Vector **phim tham chiếu** quan trọng nhất (×2). Trên kho lớn, nguồn keyword (full-text) kéo điểm xuống → tắt.

Bỏ bước đa dạng hoá MMR (kho 11 nghìn phim):
| Cách chọn 40 phim đưa vào ⑥ | Tỉ lệ đáp án còn lại |
|---|---|
| RRF top 100 (tham khảo) | 0,744 |
| MMR 40 (cũ) | 0,580 |
| **RRF top 40, bỏ MMR** ← chọn | **0,595** |

MMR cố tình loại phim "na ná nhau", trong khi phim người dùng muốn thường na ná nhau.

**Cùng một bộ đo, kho càng lớn điểm càng giảm** — đây là điều bình thường, không phải engine kém đi:
| Kho được gợi ý | RRF R@100 | Còn lại sau ⑤ | RRF nDCG@10 |
|---|---|---|---|
| 1.537 phim (bước 3) | 0,961 | 0,851 | 0,569 |
| 3.789 phim (bước 3) | 0,902 | 0,728 | 0,457 |
| 12.531 phim + phim bộ (hiện tại) | 0,714 | 0,561 | 0,277 |

Lý do: kho lớn gấp 8 lần nên nhiều phim hợp lý nhưng không nằm trong đáp án; bộ đáp án 40 câu chỉ có phim lẻ, nay phim bộ cùng cạnh tranh. Vì vậy chất lượng cuối được đo bằng giám khảo (tầng D), còn tầng B chỉ dùng để **so sánh cấu hình trên cùng một kho**.

### 4.3 Tầng C — bước ① phân tích câu hỏi
| Lần đo | Câu có điều kiện khớp chính xác | Câu không điều kiện bị bịa | Intent đúng |
|---|---|---|---|
| Prompt ban đầu (49 câu) | 8/10 | 8/39 | — |
| Sau sửa prompt + 4 lớp chống bịa | 17/17 | 0/32 | 15/15 |
| Thêm câu ngoài lề, trả lời chitchat (55 câu) | 17/17 | 0/38 | 21/21 |
| **Hiện tại** — thêm bẫy Ghibli / Pixar / Nolan (58 câu) | **19/19** | **0/39** | **21/21** |

So model cho ①: `gpt-4.1` 16/17 · `gpt-4.1-mini` 17/17 → giữ bản mini (rẻ hơn, không kém). `gpt-5.4-mini` bỏ sót điều kiện 1/3 lần ở câu "từ 2015 trở lại đây, không kinh dị".

4 lớp chống bịa (chạy bằng code, sau LLM): tên trường phải nằm trong danh sách cho phép · giá trị phải đúng danh mục (19 thể loại, mã quốc gia, năm 1900–nay, 30–300 phút) · **trích dẫn phải có thật trong câu người dùng** · thể loại / loại phim phải được gọi đúng tên ("tâm lý" không thành Chính kịch, "zombie" không thành Kinh dị). Thêm: tên hãng phim (Ghibli, Pixar…) không được gán vào trường "người".

### 4.4 Tầng D — toàn hệ thống, 100 câu
| Nhóm | Số câu | Hợp (bước 8 → 9) | Rất hợp (bước 8 → 9) |
|---|---|---|---|
| Giống phim X | 19 | 93% → 98% | 48% → 51% |
| Tâm trạng / cảm xúc | 14 | 99% → 100% | 77% → **95%** |
| Mô tả cốt truyện / chủ đề | 10 | 99% → 100% | 77% → **89%** |
| Ràng buộc rõ (năm, nước, thể loại) | 12 | 92% → 98% | 70% → **94%** |
| Hoàn cảnh xem | 7 | 97% → 100% | 73% → **96%** |
| Pha trộn nhiều phim | 5 | 84% → 96% | 36% → 48% |
| Loại trừ ("không máu me") | 6 | 97% → 97% | 78% → 90% |
| Mơ hồ ("tối nay xem gì") | 3 | 100% → 100% | 95% → 70% |
| Series | 8 | 92% → 98% | 52% → 69% |
| Theo đạo diễn / diễn viên | 4 | 98% → 100% | 92% → 92% |
| Cách gõ Việt | 8 | 95% → 96% | 52% → 70% |
| Hỏi tiếp lượt 2 | 4 | 95% → 100% | 70% → 80% |
| **Tổng** | **100** | **95% → 98%** | **65% → 78%** |

Bước 9 thêm cho Jev câu hỏi "phim có vi phạm điều kiện bắt buộc người dùng nêu không" (thời đại, bối cảnh, kiểu nhân vật…) và cho Jev đọc tóm tắt phim.
Lưu ý: giữa hai lần đo kho có thêm 1.300 hồ sơ phim bộ châu Á, nên mức tăng không hoàn toàn do bước 9. Nhóm "mơ hồ" chỉ 3 câu nên dao động lớn.
Độ trễ: p50 10,7 → 11,1 s · p90 18,1 → 23,2 s. Số phim trả trung bình 9,9; không câu nào < 5 phim.

Bộ 16 câu bối cảnh / kiểu nhân vật (đo riêng cho bước 9):
| Nhóm | Số câu | Hợp trước → sau | Rất hợp trước → sau |
|---|---|---|---|
| Bối cảnh / thời đại | 7 | 91% → 100% | 91% → 97% |
| Kiểu nhân vật | 6 | 98% → 100% | 80% → 82% |
| Đối chứng (câu rộng, không được loại oan) | 3 | 100% → 100% | 90% → 97% |
| **Tổng** | 16 | **96% → 100%** | **87% → 91%** |

Ca thật: "phim nam chính thời Dân Quốc Trung Quốc từ 2023" — trước 5/10 phim đúng, sau **10/10** (Jev loại 21/40 ứng viên cổ trang phong kiến).

### 4.5 Tầng E — hội thoại nhiều lượt
Cách test theo hướng phổ biến cho chatbot gợi ý (CoRE, PEPPER): kịch bản cố định, mỗi kịch bản nhắm một kỹ năng hội thoại, chấm theo tiêu chí — vì Recall@K của một lượt không đo được những việc này.

| Kịch bản | Kỹ năng | Trước | Sau |
|---|---|---|---|
| S1 "giống Breaking Bad" → "có phim Hàn kiểu vậy không" → "chỉ phim lẻ" | Giữ phim tham chiếu qua lượt | ❌ | ✅ |
| S2 "hoạt hình trẻ em" → "bỏ hoạt hình, phim người đóng" → "từ 2015" | Gỡ điều kiện | ❌ | ✅ |
| S3 "Inception kể về gì" → "phim đó ai đạo diễn" → "giống nó" | Đại từ "đó", "nó" | ❌ | ✅ |
| S4 "kinh dị Hàn" → "đổi sang hài Mỹ" | Thay điều kiện | ✅ | ✅ |
| S5 "buồn về tình cha con, không kinh dị" → "thêm vài phim nữa" | Xem thêm, không lặp phim cũ | ⚠️ | ✅ |
| S6 "phim Nhật hay" → "cảm ơn nhé" → "có phim Ghibli không" | Chitchat xen giữa, hãng phim | — | ✅ |
| S7 "so sánh Parasite và Joker" → "phim nào hợp xem cùng người yêu hơn" | Hỏi tiếp sau so sánh | — | ✅ |
| S8 "phim du hành thời gian" → "phim thứ 2 kể về gì" | "Phim thứ N" | — | ✅ |
| S9 "so sánh Parasite và <phim không có>" | Phim không có trong kho → nói thật | ❌ | ✅ |

Cách sửa: giao diện gửi kèm ≤ 5 lượt trước; bước ① viết lại thành câu đầy đủ ("phim Hàn Quốc giống Breaking Bad") để tìm kiếm, chấm và viết đều dùng câu này; chặn đại từ khỏi nhận diện tên phim.

### 4.6 Chọn model chấm điểm ⑥ (10 câu, cùng kho)
| Cách chấm | nDCG@10 | Top 10 có phim đúng | p50 | Giá / câu |
|---|---|---|---|---|
| Jev chấm 25 phim | 0,319 | 8/10 | 8,6 s | 1,2 cent |
| qwen3-rerank 40 phim | 0,337 | 8/10 | 12,4 s | 5,5 cent |
| Jev chấm 60 phim | 0,298 | 9/10 | 11,2 s | 1,9 cent |

Chênh lệch nhỏ hơn mức dao động giữa các lần chạy (±0,03) → không ai thắng rõ; loại qwen vì đắt gấp 4–5. Chốt Jev chấm 40 phim.

## 5. Nhật ký quyết định (Decision Record)

| # | Đã thử | Kết quả đo | Quyết định | Chi tiết |
|---|---|---|---|---|
| 1 | bge-m3 / text-embedding-3-large / gemini-embedding-001 | gemini thắng mọi chỉ số (R@100 0,904 / 0,836 / 0,665) | Dùng gemini | steps/02 |
| 2 | Hồ sơ phim dạng văn xuôi | LLM kể lại cốt truyện thay vì mô tả cảm giác | Ép JSON 8 trường | steps/01 |
| 3 | Nguồn keyword (full-text) trong RRF | Trên kho 3.789 làm giảm nDCG (0,386 → 0,409 khi tắt) | Tắt | steps/03 |
| 4 | MMR đa dạng hoá ở ⑤ | Giữ được ít phim đúng hơn (0,580 vs 0,595) | Bỏ | steps/08 |
| 5 | Một LLM vừa chấm vừa viết | Chậm, điểm "đội ngũ" bị chấm bừa | Tách: Jev chấm, LLM viết, đội ngũ tính bằng code | steps/05, 07 |
| 6 | deepseek-v4-flash cho ① | Chậm ×2–3, đắt ×15, chỉ chính xác hơn rất ít | Không dùng | steps/07 |
| 7 | gpt-5.4-mini / gpt-4.1 cho ① | Bỏ sót điều kiện / không hơn bản mini | Giữ gpt-4.1-mini | steps/05, 09 |
| 8 | qwen3-rerank cho ⑥ | Đắt ×4–5 Jev, không tốt hơn | Không dùng | steps/08 |
| 9 | Jev chấm 25 / 40 / 60 phim | Chênh < mức dao động | Chốt 40 | steps/08 |
| 10 | Để LLM tự chọn tỉ lệ "giống X ↔ đúng chủ đề" | Cùng câu lúc 0,35 lúc 0,8 → kết quả nhảy | Bỏ, dùng tỉ lệ cố định | steps/07 |
| 11 | Jev hỏi thêm "vi phạm điều kiện bắt buộc" | Rất hợp 65% → 78% (100 câu) | Áp dụng | steps/09 |
| 12 | Sửa riêng "giống X nhưng…" (giảm trọng số X) | 30 câu: rất hợp 49% → 55% nhưng top 3 97% → 93% — trong mức dao động | Không áp dụng | `eval-results/giong-X-nhung-buoc10` |
| 13 | Cốt truyện Wikipedia thay tóm tắt TMDB khi embed | Test 40 phim: +1–2% | Chưa đáng chi phí | `etl/fetch_plots.py` |
| 14 | Engine chạy theo từng lượt | Hỏng 3/5 kịch bản hội thoại | Gửi ≤ 5 lượt + viết lại câu | steps/10 |
| 15 | Provider gỡ `gemini-embedding-001` | Gọi thẳng Google AI Studio, vector giống hệt (cosine 1,0) | Không phải embed lại | steps/10 |

## 6. Lỗi phát hiện khi đánh giá và cách sửa

| Lỗi | Phát hiện ở | Sửa |
|---|---|---|
| "phim zombie" → LLM thêm thể loại Chính kịch | Tầng C | Thể loại chỉ thành điều kiện khi gọi đúng tên; chủ đề đưa vào phần mềm |
| "trinh thám phá án" → SQL bắt phim có **đủ** 3 thể loại | Tầng C | Đổi thành "có ít nhất 1" |
| "phim của Bong Joon-ho" → 0 phim (TMDB ghi "Bong Joon Ho") | Tầng D | So tên người bỏ dấu, bỏ gạch nối |
| "Lord of the Rings" → bản hoạt hình 1978 | Tầng D | Xếp theo độ khớp tên + log(lượt vote) |
| 18/100 câu provider báo 429 ở bước viết → mất cả kết quả chấm | Tầng D | Bước viết lỗi vẫn giữ thứ tự Jev, lý do lấy từ hồ sơ |
| Phim cổ trang lọt vào câu "thời Dân Quốc", bước viết còn bịa lý do | Dùng thật | Jev hỏi "sai yêu cầu bắt buộc", bước viết chỉ nêu điều có thật |
| "Studio Ghibli" bị gán vào trường người → 0 phim | Tầng E | Chặn bằng code danh sách hãng phim + nới trường người sau cùng |
| "nó", "phim đó" bị coi là tên phim → hỏi lại "Dr. No?" | Tầng E | Chặn đại từ khỏi nhận diện tên |
| Lời mở đầu "trong danh sách bạn cung cấp" | Tầng E | Sửa prompt bước ⑦ |

## 7. Hạn chế và độ tin cậy của số liệu

- **Giám khảo LLM dễ tính và đôi khi sai** (vd chấm "từ 2018" như "chỉ năm 2018"). Chưa đối chiếu với người chấm → các tỉ lệ ở tầng D nên đọc là **so sánh tương đối giữa các phiên bản**, không phải độ chính xác tuyệt đối.
- **Đáp án tầng A/B do người làm dự án chọn** (4–8 phim / câu) → chủ quan; nhiều phim ngoài đáp án vẫn hợp lý.
- **Kho thay đổi giữa các lần đo** (1.537 → 3.789 → 12.531 phim) nên chỉ so được các cấu hình đo trên cùng một kho.
- **LLM không cho kết quả giống hệt mỗi lần chạy**: chênh lệch dưới ±0,03 nDCG hoặc vài điểm % được coi là dao động, không dùng làm căn cứ.
- **Chưa có người dùng thật**: chưa khảo sát mức hài lòng, chưa A/B test.
- **Không cá nhân hoá**: chưa dùng My List hay lịch sử để gợi ý.
- **Điểm yếu**: "giống X nhưng <khác X>" và pha trộn nhiều phim (rất hợp ~50%); độ trễ p90 23 s phụ thuộc provider.
- **Bản quyền dữ liệu**: dữ liệu từ TMDB API cần ghi nguồn đúng điều khoản (logo + câu "This product uses the TMDB API but is not endorsed or certified by TMDB") khi công khai.

## 8. Tái lập kết quả

| Muốn kiểm tra | Lệnh (trong `backend/`) | Tốn tiền? |
|---|---|---|
| Tầng B — tìm ứng viên | `.venv/Scripts/python -m eval.engine_eval --core` | Không (cần DB) |
| Dò trọng số RRF | `.venv/Scripts/python -m eval.sweep` | Không |
| Tầng C — phân tích câu hỏi | `.venv/Scripts/python -m eval.parse_eval` | ~1 cent |
| Tầng D — 100 câu | `python -m eval.eval100 run <thư_mục>` → `judge` → `report` | ~2,6 USD |
| Tầng E — hội thoại | `python -m eval.multiturn out.md --only=S1,S2,S3` | ~5 cent / kịch bản |

Kết quả gốc đã lưu sẵn (không cần chạy lại):
| Thư mục `docs/eval-results/` | Nội dung |
|---|---|
| `eval100-buoc08/`, `eval100-buoc09/` | Báo cáo + điểm giám khảo từng phim của 100 câu (`judged.jsonl`: câu hỏi, 10 phim, điểm, lý do chấm) |
| `boi-canh-buoc09/truoc`, `/sau` | Bộ 16 câu bối cảnh trước / sau bước 9 |
| `giong-X-nhung-buoc10/truoc`, `/sau` | Thử nghiệm "giống X nhưng…" (không áp dụng) |
| `so-sanh-model/` | So embedding (top 10 từng model, số liệu từng câu), engine lõi, so LLM, so rerank, parse_eval |
| `nhieu-luot-buoc10/` | Log hội thoại thật trước / sau khi sửa ngữ cảnh |

Môi trường: Python 3.12 + `requirements.lock.txt`, Node ≥ 18 + `npm ci`, PostgreSQL 16 + pgvector 0.8 (Docker). Chi tiết: `docs/HUONG-DAN-CAI-DAT.md`.

## 9. Câu hỏi hội đồng có thể hỏi

**Vì sao không đo Precision / Recall cho 100 câu mà dùng LLM chấm?**
Câu hỏi tự nhiên như "phim làm mình khóc hết nước mắt" có hàng trăm đáp án đúng, không lập được danh sách đáp án đầy đủ. Recall chỉ dùng được ở tầng A/B (40 câu có đáp án) để so cấu hình. Chất lượng cuối dùng LLM-as-judge — cách làm phổ biến hiện nay, và giám khảo là model khác họ với engine để giảm thiên vị.

**Giám khảo LLM có đáng tin không?**
Có hạn chế (mục 7). Biện pháp: model khác họ, thang 3 mức rõ ràng, giữ lại lý do chấm từng phim trong `judged.jsonl` để kiểm tra tay. Con số dùng để so trước / sau, không công bố là độ chính xác tuyệt đối. Hướng tiếp theo: lấy mẫu 100 phim cho người chấm để đo độ đồng thuận.

**Vì sao Recall@100 từ 0,96 xuống 0,71?**
Không phải engine kém đi: kho từ 1.537 lên 12.531 phim và có thêm phim bộ, trong khi đáp án cũ chỉ có phim lẻ. Bảng ở mục 4.2.

**RRF là gì, vì sao không chỉ dùng vector câu hỏi?**
RRF gộp nhiều bảng xếp hạng chỉ dựa vào thứ hạng (phim nhiều nguồn cùng xếp cao thì lên đầu). Đo thật: chỉ vector câu hỏi R@100 0,816, thêm vector phim tham chiếu + đội ngũ lên 0,885 (kho 3.789).

**Làm sao biết LLM không bịa phim hay bịa điều kiện?**
LLM không được tạo phim: nó chỉ chấm / viết cho 40 ứng viên lấy từ cơ sở dữ liệu, id lạ bị loại. Điều kiện lọc qua 4 lớp kiểm tra bằng code, trong đó trích dẫn phải có thật trong câu người dùng. Đo: 0/39 câu bị bịa điều kiện.

**Đây có phải AI agent không?**
Không hẳn. Đây là **workflow có định tuyến**: LLM phân loại ý định, code quyết định gọi chức năng nào (gợi ý / so sánh / giới thiệu / trò chuyện), các bước cố định. Cách này dễ kiểm soát, rẻ và ổn định hơn để LLM tự lên kế hoạch.

**Vì sao không tự huấn luyện model?**
Không có dữ liệu tương tác người dùng (lượt xem, đánh giá) để huấn luyện lọc cộng tác. Hệ thống giải bài toán "khởi đầu lạnh" bằng hiểu nội dung: hồ sơ phim + embedding + LLM, không cần lịch sử người dùng.

**Chi phí và tốc độ?**
~2,2 cent / câu hỏi, trung vị 11 s; thẻ phim hiện sau ~6 s nhờ trả kết quả dần (stream). Bước tốn thời gian nhất là chấm 40 phim (chạy song song).

**Có cá nhân hoá không?**
Chưa. My List và lịch sử chat đã lưu theo tài khoản, có thể dùng làm "phim tham chiếu" mặc định — hướng phát triển tiếp theo.

## 10. Tài liệu tham khảo

- Anelli, V. W. et al. (2021). Elliot: A comprehensive and rigorous framework for reproducible recommender systems evaluation. *SIGIR 2021*. arXiv:2103.02590
- Anthropic (2024). *Building effective agents*. anthropic.com/research/building-effective-agents
- CoRE (arXiv:2501.09493) và PEPPER (arXiv:2411.16160) — đánh giá chatbot gợi ý nhiều lượt.
- Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *SIGIR 2009*.
- Databricks. *Assess performance: Metrics that matter* (AI cookbook). learn.microsoft.com/azure/databricks/ai-cookbook/evaluate-assess-performance
- *Evaluating narrative-driven movie recommendations on Reddit* (HT 2020). research.modul.ac.at/en/publications/evaluating-narrative-driven-movie-recommendations-on-reddit
- Evaluation Cards: An interpretive layer for AI evaluation reporting (2026). arXiv:2606.09809
- He, Z. et al. (2023). Large language models as zero-shot conversational recommenders (Reddit-Movie). *CIKM 2023*. arXiv:2308.10053
- Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM TOIS*, 20(4).
- Mitchell, M. et al. (2019). Model cards for model reporting. *ACM FAT 2019 (FAccT)*. arXiv:1810.03993
- *r/ifyoulikeblank* — nghiên cứu yêu cầu gợi ý trên Reddit (CSCW 2024). faculty.washington.edu/tmitra/public/papers/2024_cscw_ifyoulikeblank.pdf
