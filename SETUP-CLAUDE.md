# SETUP-CLAUDE.md — hướng dẫn cho Claude Code cài và chạy CineMind trên máy mới

> Người dùng sẽ nói kiểu: "đọc SETUP-CLAUDE.md và làm theo". File này viết cho **AI agent**.
> Bản cho người đọc: `docs/HUONG-DAN-CAI-DAT.md` (cùng các bước, giải thích kỹ hơn).

## 0. Mục tiêu và nguyên tắc

**Mục tiêu:** chạy được web chat tư vấn phim tại `http://localhost:5173`, backend `http://localhost:8000`, database Postgres + pgvector trong Docker,
dữ liệu lấy từ file dump có sẵn (KHÔNG nạp lại từ đầu).

**Nguyên tắc:**
- Trả lời người dùng bằng **tiếng Việt**, ngắn gọn. Người dùng có thể không rành kỹ thuật: mỗi khi cần họ làm gì, nói rõ từng bước.
- **Không tốn tiền ngoài ý muốn.** KHÔNG chạy bất kỳ script nào trong `backend/etl/` (kéo TMDB, `profile.py` viết hồ sơ bằng LLM, `embed`) và
  KHÔNG chạy `eval/engine_eval.py --full`, `eval/eval100.py`, `eval/multiturn.py`, `eval/parse_eval.py` (đều gọi LLM trả phí).
  Kiểm tra cuối chỉ gọi **1 câu hỏi** (~2 cent).
- **Không phá dữ liệu:** KHÔNG `docker compose down -v`, KHÔNG `docker volume rm/prune`, KHÔNG `DROP` bảng. Database nằm trong volume Docker `backend_pgdata`.
- **Key là bí mật:** không in giá trị key ra màn hình, không commit `backend/.env`, không đưa key lên đâu.
- **Không sửa code engine** (`backend/app/engine/*`) để "cho chạy được". Lỗi thì báo người dùng kèm log.
- Không tự cài phần mềm (Docker, Python, Node, Git) khi chưa hỏi người dùng. Thiếu thì đưa link cho họ tự cài (mục 2).

## 1. Hỏi người dùng 2 thứ trước khi bắt đầu
1. **Đường dẫn file `cinemind.dump`** (~376 MB, người bàn giao gửi qua USB/Drive). Không có file này thì dừng và báo: cài từ đầu tốn ~20 USD + vài tiếng.
2. **File `backend/.env`** (người bàn giao gửi riêng), hoặc các key để tự điền. Cần tối thiểu:
   - `LLM_API_KEY`: key provider OpenAI-compatible (`LLM_BASE_URL=https://api.shopaikey.com/v1`)
   - `GOOGLE_API_KEY`: key Google AI Studio (https://aistudio.google.com/apikey, **Gmail cá nhân**, mail trường/công ty thường không có free tier → lỗi 403)
   Nếu người dùng chỉ đưa key: `cp backend/.env.example backend/.env` rồi điền 2 dòng đó, giữ nguyên các dòng khác.

## 2. Kiểm tra phần mềm
```
git --version      # bất kỳ
docker --version   # Docker Desktop, phải ĐANG CHẠY: `docker info` không lỗi
python --version   # PHẢI là 3.12.x (đã test 3.12.6). Windows có nhiều bản: dùng `py -3.12 --version`; không có 3.12 → nhờ người dùng cài 3.12
node --version     # ≥ 18 (đã test 24.15). `npm --version` cũng phải chạy
```
Thiếu thì đưa link: Docker Desktop https://www.docker.com/products/docker-desktop · Python https://www.python.org/downloads/ (tick "Add to PATH")
· Node LTS https://nodejs.org · Git https://git-scm.com. Docker Desktop chưa chạy → nhờ người dùng mở và chờ "Engine running".

### Môi trường đã test (khoá phiên bản, cài đúng y hệt)
| Thành phần | Phiên bản | Khoá ở đâu |
|---|---|---|
| Python | 3.12.6 | `backend/.python-version` |
| Thư viện Python | fastapi 0.162.0, uvicorn 0.54.0, psycopg 3.3.6, numpy 2.5.4, pgvector 0.5.1, bcrypt 5.1.0… (30 gói) | `backend/requirements.lock.txt` (đủ cả cây phụ thuộc) |
| Node / thư viện web | Node ≥ 18 · react 18.3.1, vite 6.0.7 | `frontend/package-lock.json` → cài bằng `npm ci` |
| Database | PostgreSQL 16 + pgvector 0.8.x | image `pgvector/pgvector:pg16` trong `backend/docker-compose.yml` |
Không nâng cấp / đổi phiên bản thư viện. Không dùng `pip install -r requirements.txt` hay `npm install` (có thể kéo bản mới hơn).

## 3. Các bước (từ thư mục gốc repo)
Làm **tuần tự**. Mỗi bước có điều kiện "đạt": chưa đạt thì **dừng**, xem mục 5, không sang bước sau.

### 3.1 Database
```bash
cd backend
docker compose up -d
docker compose ps          # lặp tới khi STATUS = healthy (10–30 s; lần đầu tải image ~630 MB)
```
`docker-compose.yml` tự chạy `db/schema.sql` khi volume còn trống (tạo extension `vector`, `pg_trgm`, `unaccent`, hàm `f_unaccent`, bảng rỗng).

### 3.2 Đổ dữ liệu
```bash
# Git Bash trên Windows: BẮT BUỘC tắt chuyển đổi đường dẫn, nếu không "/tmp/..." bị đổi thành C:/Users/.../Temp và lỗi
export MSYS_NO_PATHCONV=1
docker cp "<đường dẫn>/cinemind.dump" cinemind-db:/tmp/cinemind.dump
docker exec cinemind-db pg_restore -U cinemind -d cinemind --clean --if-exists --no-owner /tmp/cinemind.dump   # ~1 phút
docker exec cinemind-db rm /tmp/cinemind.dump
docker exec cinemind-db psql -U cinemind -d cinemind -c "select count(*), count(profile), count(dense) from movies"
```
**Phải ra `31710 | 12531 | 24053`.** (`--clean --if-exists` xoá bảng rỗng do schema.sql tạo rồi nạp lại → chạy lại nhiều lần vẫn an toàn.)
Vài dòng "already exists"/warning là bình thường nếu số đếm đúng.

### 3.3 Backend
```bash
cd backend
py -3.12 -m venv .venv            # Linux/macOS: python3.12 -m venv .venv
.venv/Scripts/python --version     # đạt: Python 3.12.x
.venv/Scripts/python -m pip install -r requirements.lock.txt     # Linux/macOS: .venv/bin/python
.venv/Scripts/python -c "import fastapi, psycopg, pgvector, numpy, bcrypt, jwt; print('ok')"   # đạt: ok
```
Thư viện nhẹ, không cần GPU, không tải model. `torch` / `FlagEmbedding` (comment trong requirements.txt): **không cài**.

### 3.4 Frontend
```bash
cd frontend
npm ci                              # cài đúng theo package-lock.json
```
Đạt: không có dòng `npm error`. (Warning / "vulnerabilities" là bình thường, **không** chạy `npm audit fix`.)
Không cần file `.env` cho frontend (mặc định gọi `http://localhost:8000`; đổi bằng `VITE_API_URL`).

### 3.5 Chạy (2 tiến trình nền, để chạy tiếp)
```bash
cd backend  && .venv/Scripts/python -m uvicorn app.main:app --port 8000
cd frontend && npm run dev                      # → http://localhost:5173
```
Lưu ý môi trường Claude Code: máy ít RAM có thể bị kill tiến trình nền. Nếu backend/frontend tự tắt thì chạy lại, hoặc nhờ người dùng tự mở
2 cửa sổ PowerShell và chạy 2 lệnh trên (xem mục 5 của `docs/HUONG-DAN-CAI-DAT.md`).

## 4. Kiểm tra chạy thật
Dùng **Python httpx**, không dùng `curl` (curl trên Git Bash gửi tiếng Việt sai mã hoá → 400). Windows: đặt `PYTHONIOENCODING=utf-8` khi in tiếng Việt.
```bash
cd backend
PYTHONIOENCODING=utf-8 .venv/Scripts/python -c "
import httpx
print(httpx.get('http://localhost:8000/api/health').json())
r = httpx.post('http://localhost:8000/api/ask', json={'text': 'phim buồn về tình mẹ con, không kinh dị'}, timeout=120).json()
print(r.get('text')); print(len(r.get('movies') or []), 'phim'); print(r.get('steps'))"
```
Đạt khi:
- health: `movies 31710`, `profiles 12531`, `embedded 24053`, `embed_model gemini-embedding-001`
- ask: có câu trả lời tiếng Việt, ~10 phim, `steps` có "Lọc: Không kinh dị…" và "Chấm lại & viết giải thích (Jev)", mất ~5–15 s

Rồi nhờ người dùng mở `http://localhost:5173`, hỏi thử 1 câu. **Nếu web trả lời ngay lập tức và kết quả lặp lại kiểu mẫu = đang dùng dữ liệu giả (mock)**,
tức frontend không gọi được backend → kiểm tra backend còn chạy không, xem log.

## 5. Lỗi hay gặp → cách xử lý
| Lỗi | Nguyên nhân / cách xử lý |
|---|---|
| `port is already allocated` (5432) | Máy có Postgres riêng. Sửa `backend/docker-compose.yml` `"5432:5432"` → `"5433:5432"` và `DATABASE_URL` trong `.env` sang `localhost:5433`, chạy lại 3.1–3.2 |
| `pg_dump/pg_restore ... C:/Users/.../Temp/...: No such file` | Quên `export MSYS_NO_PATHCONV=1` trên Git Bash (hoặc chạy lệnh trong PowerShell) |
| Backend log `401 Invalid token` | `LLM_API_KEY` sai/hết hạn → nhờ người dùng đưa key mới |
| `403 ... free tier is not available` | `GOOGLE_API_KEY` tạo bằng mail trường/công ty → tạo lại bằng Gmail cá nhân |
| `503 No available channel` / treo 30–90 s | Provider shopaikey quá tải tạm thời; code đã tự thử lại. Chờ rồi thử lại, không đổi model |
| Hết quota / hết tiền | Người dùng nạp thêm trên shopaikey. Xem mức dùng (đơn vị cent): `GET {LLM_BASE_URL}/dashboard/billing/subscription` và `/dashboard/billing/usage` với header `Authorization: Bearer <LLM_API_KEY>` |
| `UnicodeEncodeError ... cp1252` | Đặt `PYTHONIOENCODING=utf-8` |
| `npm ci` báo `EPERM ... unlink` | Có tiến trình vite/esbuild cũ đang giữ file (thường do lần chạy trước chưa tắt hẳn) → tắt cửa sổ `npm run dev` cũ / tiến trình node của thư mục này, chạy lại `npm ci` |
| `pip install` lỗi build / `No matching distribution` | Sai bản Python (không phải 3.12) → tạo lại `.venv` bằng `py -3.12` |
| Số phim = 0 sau restore | Sai đường dẫn file dump hoặc restore chưa chạy xong → làm lại 3.2 |
| Ảnh poster không hiện | Mạng chặn `image.tmdb.org` (hiếm) → bật Cloudflare WARP / DNS 1.1.1.1 |

## 6. Báo cáo cho người dùng khi xong
Ngắn gọn, tiếng Việt: các bước đã làm · kết quả `/api/health` · câu hỏi thử và số phim trả về · link `http://localhost:5173` ·
cách bật lại lần sau:
```
Mở Docker Desktop → cửa sổ 1: cd backend; .venv\Scripts\python -m uvicorn app.main:app --port 8000
                  → cửa sổ 2: cd frontend; npm run dev  → mở http://localhost:5173
```
Nhắc: mỗi câu hỏi tốn ~2 cent trên tài khoản shopaikey của chủ key.

## 7. Tham khảo khi cần hiểu sâu hơn (không bắt buộc đọc để cài)
`README.md` (tổng quan, API) · `docs/KIEN-TRUC.md` (kiến trúc 7 bước, dữ liệu, cấu hình; mục 2 là cách nạp dữ liệu từ đầu — chỉ làm khi người dùng yêu cầu rõ và chấp nhận chi phí) ·
`docs/kien-truc.html` (sơ đồ) · `docs/CHANGELOG.md` (lịch sử, trạng thái) · `docs/BAO-CAO-DANH-GIA.md` (số liệu đánh giá).
