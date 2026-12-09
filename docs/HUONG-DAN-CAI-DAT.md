# Hướng dẫn cài CineMind lên máy khác (Windows)

> 🤖 Máy khách có **Claude Code**? Clone repo xong, mở Claude trong thư mục `cinemind` và gõ:
> *"đọc SETUP-CLAUDE.md và làm theo"*. Claude sẽ tự làm các bước dưới đây, chỉ hỏi bạn đường dẫn file dump và file `.env`.

Đọc hết phần 1 trước khi làm. Các lệnh bên dưới gõ trong **PowerShell** (bấm Start, gõ "PowerShell", mở lên).
Mỗi khối lệnh copy dán vào rồi Enter, chạy xong mới sang khối tiếp theo.

---

## 1. Hiểu nhanh: cần mang 3 thứ sang máy khách

| Thứ | Là gì | Mang sang bằng cách nào |
|---|---|---|
| **Code** | Toàn bộ chương trình (web + backend + AI) | `git clone` từ GitHub |
| **Dữ liệu** | File `cinemind.dump` (~376 MB): 31.710 phim/series, 12.531 hồ sơ phim do AI viết, 24.053 vector | USB hoặc Google Drive. **Không đưa lên GitHub** (quá nặng, GitHub giới hạn 100 MB/file) |
| **Key** | File `backend/.env` chứa API key (LLM, Google) | Gửi riêng (Zalo, USB…). **Không bao giờ đưa lên GitHub** |

Có file dữ liệu thì máy khách **không phải chạy lại** phần kéo phim từ TMDB và viết hồ sơ (phần đó mất ~20 USD và vài tiếng).
Chỉ việc "đổ" file vào database là dùng được ngay.

**File `cinemind.dump` là gì?** Là bản sao lưu cả database đóng thành 1 file (giống file `.zip`, nhưng là định dạng riêng của PostgreSQL,
mở bằng Notepad không đọc được). Sang máy khách thì "đổ" nó vào một database rỗng:
```
Máy khách lúc đầu                    Sau khi đổ dump vào (bước 4)
┌───────────────────────┐            ┌───────────────────────────┐
│ Docker: Postgres      │            │ Docker: Postgres          │
│   database RỖNG       │  ────────▶ │   31.710 phim, vector…    │
│ (docker compose up)   │ pg_restore │ (giống hệt máy bàn giao)  │
└───────────────────────┘            └───────────────────────────┘
```
Đổ xong thì dữ liệu nằm hẳn trong Docker của máy khách. File dump không cần nữa (xoá hoặc giữ làm dự phòng).

**Vì sao dùng Docker?** Code chỉ cần *một Postgres có pgvector*. Docker dựng sẵn cái đó bằng 1 lệnh. Cài Postgres thẳng vào Windows
cũng được, nhưng phần pgvector phải tự biên dịch, rất dễ lỗi.

Sơ đồ khi chạy:
```
Trình duyệt (localhost:5173)  →  Backend Python (localhost:8000)  →  Database trong Docker (localhost:5432)
        web giao diện                 engine AI, gọi API LLM/Google           phim + vector
```

---

## 2. Chuẩn bị trên máy mình (trước khi sang máy khách)

1. Code mới nhất đã được **push lên GitHub** (nhánh `main`).
2. Có file `handover/cinemind.dump` (đã xuất sẵn ngày 09/12/2026). Muốn xuất lại bản mới nhất, khi Docker đang chạy:
   ```powershell
   cd <thư mục dự án>
   docker exec cinemind-db pg_dump -U cinemind -d cinemind -Fc -Z 6 -f /tmp/cinemind.dump
   docker cp cinemind-db:/tmp/cinemind.dump handover/cinemind.dump
   ```
3. Copy file `backend/.env` (đang có key thật) ra USB / gửi riêng.
   > ⚠️ Key trong `.env` là key **của mình**: khách dùng thì tiêu tiền tài khoản mình (~2 cent mỗi câu hỏi).
   > Muốn tách tiền thì bảo khách tự tạo key rồi điền vào `.env` (xem phần 6).

---

## 3. Cài phần mềm trên máy khách (làm 1 lần)

| Phần mềm | Để làm gì | Tải ở đâu | Lưu ý khi cài |
|---|---|---|---|
| **Git** | Tải code về | https://git-scm.com/download/win | Cứ Next hết |
| **Docker Desktop** | Chạy database | https://www.docker.com/products/docker-desktop | Cài xong **khởi động lại máy**. Nếu nó đòi cài WSL thì đồng ý. Mở Docker Desktop, chờ góc dưới hiện "Engine running" |
| **Python 3.12** | Chạy backend | https://www.python.org/downloads/ (chọn bản **3.12.x**, không lấy bản mới hơn) | ✅ **Tick "Add python.exe to PATH"** ở màn hình đầu tiên |
| **Node.js (bản LTS)** | Chạy giao diện web | https://nodejs.org | Cứ Next hết |

Kiểm tra đã cài đủ (mở PowerShell **mới**):
```powershell
git --version
docker --version
py -3.12 --version
node --version
```
`py -3.12 --version` phải ra **Python 3.12.x**. Mọi thư viện đã được khoá đúng phiên bản đã chạy thử (file `backend/requirements.lock.txt`
và `frontend/package-lock.json`), nên máy nào cài cũng ra y hệt.
Lệnh nào báo lỗi "not recognized" là phần mềm đó chưa cài hoặc chưa khởi động lại PowerShell.

---

## 4. Cài CineMind (làm 1 lần)

### Bước 1: Tải code
```powershell
cd $HOME\Desktop
git clone https://github.com/usermangcut-ai/cinemind.git
cd cinemind
```
Từ đây trở đi, mọi lệnh đều chạy trong thư mục `Desktop\cinemind`.

### Bước 2: Đặt file key
Copy file `.env` (mang từ máy mình sang) vào thư mục `cinemind\backend\`.
Kiểm tra: phải thấy file `cinemind\backend\.env` (cùng chỗ với `docker-compose.yml`).

### Bước 3: Bật database
Docker Desktop phải đang mở.
```powershell
cd backend
docker compose up -d
docker compose ps
```
Chạy lại `docker compose ps` đến khi cột STATUS hiện **healthy** (khoảng 10–30 giây).
Lần đầu Docker phải tải phần mềm database (vài trăm MB) nên sẽ lâu hơn.

### Bước 4: Đổ dữ liệu vào database
Chép file `cinemind.dump` vào máy, ví dụ `D:\cinemind.dump` (sửa đường dẫn cho đúng chỗ để file).
```powershell
docker cp D:\cinemind.dump cinemind-db:/tmp/cinemind.dump
docker exec cinemind-db pg_restore -U cinemind -d cinemind --clean --if-exists --no-owner /tmp/cinemind.dump
docker exec cinemind-db rm /tmp/cinemind.dump
```
Lệnh thứ 2 chạy khoảng **1 phút**, không hiện gì là bình thường. Kiểm tra:
```powershell
docker exec cinemind-db psql -U cinemind -d cinemind -c "select count(*) phim, count(profile) ho_so, count(dense) vector from movies"
```
Đúng là phải ra: `31710 | 12531 | 24053`.

### Bước 5: Cài backend
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock.txt
```
Mất khoảng 1–2 phút (tải thư viện).

### Bước 6: Cài giao diện web
```powershell
cd ..\frontend
npm ci
```
Hiện chữ "vulnerabilities" là bình thường, bỏ qua.

---

## 5. Chạy (mỗi lần dùng)

Cần **2 cửa sổ PowerShell** để mở song song. Docker Desktop phải đang mở (database tự bật theo Docker).

**Cửa sổ 1: backend**
```powershell
cd $HOME\Desktop\cinemind\backend
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```
Thấy dòng `Uvicorn running on http://127.0.0.1:8000` là được. **Để nguyên cửa sổ này, đừng tắt.**

**Cửa sổ 2: giao diện web**
```powershell
cd $HOME\Desktop\cinemind\frontend
npm run dev
```
Thấy `Local: http://localhost:5173/` là được. Để nguyên cửa sổ này.

**Mở trình duyệt:** http://localhost:5173

Tắt: bấm `Ctrl + C` trong từng cửa sổ PowerShell. Database cứ để Docker chạy, hoặc tắt Docker Desktop.

### Kiểm tra chạy thật (không phải dữ liệu giả)
1. Mở http://localhost:8000/api/health: phải thấy `"movies": 31710, "profiles": 12531`.
2. Vào chat, hỏi: `phim buồn về tình mẹ con, không kinh dị`. Khung "Đang suy luận" phải hiện các bước kiểu
   "Lọc: Không kinh dị (còn …phim)", "Chấm lại & viết giải thích (Jev)", và mất khoảng 10 giây.
   > Nếu trả lời **ngay lập tức** và lặp lại kiểu mẫu thì web đang dùng **dữ liệu giả**, tức là không kết nối được backend (xem phần 7).
3. Thử tạo tài khoản ở nút Đăng nhập, lưu 1 phim vào My List, đăng xuất rồi đăng nhập lại: phim vẫn còn.

---

## 6. File `.env`: key nào để làm gì

| Dòng | Để làm gì | Bắt buộc |
|---|---|---|
| `LLM_API_KEY` | Key shopaikey: AI hiểu câu hỏi, viết lý do, so sánh phim | ✅ |
| `AUX_API_KEY` | Key shopaikey thứ 2 cho bước chấm điểm Jev (trống thì dùng `LLM_API_KEY`) | không |
| `GOOGLE_API_KEY` | Key Google AI Studio: biến câu hỏi thành vector để tìm phim. Tạo ở https://aistudio.google.com/apikey bằng **Gmail cá nhân** (mail trường không có gói miễn phí) | ✅ |
| `DATABASE_URL` | Địa chỉ database, **giữ nguyên** | ✅ |
| `TMDB_READ_TOKEN` | Chỉ cần nếu muốn kéo thêm phim mới. Chạy bình thường **không cần** | không |
| `AUTH_SECRET` | Khoá đăng nhập. Để trống thì tự tạo | không |

Thiếu `LLM_API_KEY` hoặc `GOOGLE_API_KEY` thì chat không chạy (web sẽ hiện dữ liệu giả).
Chi phí: ~2 cent / câu hỏi tính vào key shopaikey; phần Google miễn phí.

---

## 7. Lỗi thường gặp

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| `docker: ... cannot find the file specified` / `error during connect` | Docker Desktop chưa mở | Mở Docker Desktop, chờ "Engine running" rồi chạy lại |
| `docker compose up` báo **port 5432 is already allocated** | Máy khách đã cài sẵn PostgreSQL riêng | Mở `backend\docker-compose.yml`, sửa `"5432:5432"` thành `"5433:5432"`; trong `.env` sửa `localhost:5432` thành `localhost:5433`; chạy lại bước 3–4 |
| Gõ `python` mà mở **Microsoft Store** | Chưa tick "Add to PATH" khi cài | Cài lại Python, tick ô đó. Hoặc dùng `py` thay cho `python` |
| `pg_restore` báo vài dòng **warning/error ... already exists** | Bình thường khi chạy lại lần 2 | Kiểm tra số phim ở bước 4, ra `31710` là ổn |
| Số phim ra **0** | Chưa đổ dữ liệu hoặc gõ sai đường dẫn file dump | Làm lại bước 4, kiểm tra đường dẫn `D:\cinemind.dump` |
| Web trả lời tức thì, kết quả lặp lại | Backend chưa chạy hoặc lỗi | Xem cửa sổ backend (cửa sổ 1) có báo lỗi đỏ không; mở http://localhost:8000/api/health |
| Cửa sổ backend báo `401 Invalid token` | Key shopaikey sai / hết hạn | Sửa `LLM_API_KEY` trong `.env`, tắt backend (`Ctrl+C`) rồi chạy lại |
| Báo `403 ... free tier is not available` | Key Google tạo bằng mail trường | Tạo lại key bằng Gmail cá nhân |
| Báo lỗi hết tiền / `quota` | Tài khoản shopaikey hết tiền | Nạp thêm trên shopaikey |
| `npm` không nhận | Chưa cài Node.js / chưa mở PowerShell mới | Cài Node.js rồi mở PowerShell mới |
| Ảnh poster không hiện | Mạng chặn `image.tmdb.org` (hiếm) | Bật Cloudflare WARP (1.1.1.1) |

---

## 8. Tóm tắt siêu ngắn (khi đã cài xong)

```powershell
# Mở Docker Desktop trước, rồi:
cd $HOME\Desktop\cinemind\backend;  .venv\Scripts\python -m uvicorn app.main:app --port 8000   # cửa sổ 1
cd $HOME\Desktop\cinemind\frontend; npm run dev                                                # cửa sổ 2
# Trình duyệt: http://localhost:5173
```
