# Kết quả đánh giá gốc

File gốc do các script trong `backend/eval/` sinh ra, copy nguyên từ `backend/data/` (thư mục đó không đưa lên git).
Giải thích chỉ số và tổng hợp: [../BAO-CAO-DANH-GIA.md](../BAO-CAO-DANH-GIA.md).

| Thư mục / file | Từ bước | Nội dung |
|---|---|---|
| `eval100-buoc08/` | steps/08 | 100 câu: `report.md` (bảng theo nhóm) · `judged.jsonl` (mỗi dòng 1 câu: câu hỏi, 10 phim, điểm giám khảo 0/1/2 kèm lý do) |
| `eval100-buoc09/` | steps/09 | Như trên, phiên bản hiện tại (98% hợp / 78% rất hợp) + `results.jsonl` (đầu ra engine: phim, điểm %, bước suy luận, độ trễ) |
| `boi-canh-buoc09/truoc`, `sau` | steps/09 | 16 câu bối cảnh / kiểu nhân vật, trước và sau khi Jev loại phim sai yêu cầu bắt buộc |
| `giong-X-nhung-buoc10/truoc`, `sau` | bước 10 (đã bỏ) | 30 câu "giống X nhưng…" — thử giảm trọng số phim X, không hơn mức dao động nên không áp dụng |
| `so-sanh-model/embedding-*` | steps/02 | So 3 model embedding: top 10 từng model + số liệu từng câu |
| `so-sanh-model/engine-core-*` | steps/03 | Recall / nDCG của tìm kiếm ④⑤ trên kho 1.537 và 3.789 phim |
| `so-sanh-model/llm-*` | steps/05 | So model LLM cho ① và ⑥⑦ |
| `so-sanh-model/rerank-*` | steps/08 | So cách chấm ⑥: Jev 25, qwen3-rerank 40, Jev 60 |
| `so-sanh-model/parse-eval.txt` | steps/04 | Kết quả bước ① từng câu (bản 49 câu; bản mới 58 câu ở steps/10 §10) |
| `nhieu-luot-buoc10/` | steps/10 | Log hội thoại nhiều lượt thật, trước và sau khi sửa ngữ cảnh |
