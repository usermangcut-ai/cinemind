"""Kịch bản chat nhiều lượt — mô phỏng đúng cách frontend gửi (store.jsx):
lượt sau mang theo chip filter KHÔNG bị nới của câu trả lời gần nhất + ≤ 5 lượt trước (history). --no-history: như bản cũ.
In ra để người đọc chấm tay theo các tiêu chí: giữ ngữ cảnh, hiểu đại từ/"phim đó", sửa điều kiện, đổi chủ đề, chitchat xen giữa.
Chạy:  .venv/Scripts/python -m eval.multiturn [out.md]      (~1–2 cent / lượt; tự dừng khi gần chạm hạn mức provider)
"""
import json, sys, time

import httpx

from app import config
from app.db import pool
from app.engine.pipeline import ask

SCENARIOS = [
    ("S1 tinh chỉnh dần", "giữ phim tham chiếu khi thêm điều kiện",
     ["phim giống Breaking Bad", "có phim Hàn nào kiểu vậy không", "chỉ lấy phim lẻ thôi"]),
    ("S2 thêm / bỏ điều kiện", "bỏ filter cũ, thêm filter mới",
     ["phim hoạt hình cho trẻ em", "thôi bỏ hoạt hình đi, phim người đóng", "chỉ phim từ 2015 trở lại đây"]),
    ("S3 đại từ 'phim đó'", "hiểu 'phim đó' / 'nó' là phim vừa nói",
     ["Inception kể về gì", "phim đó ai đạo diễn", "còn phim nào giống nó không"]),
    ("S4 đổi chủ đề", "không kéo theo điều kiện của chủ đề cũ",
     ["phim kinh dị Hàn Quốc", "thôi đổi sang phim hài Mỹ đi"]),
    ("S5 phủ định giữ qua lượt", "vẫn nhớ 'không kinh dị' khi xin thêm",
     ["phim buồn về tình cha con, không kinh dị", "gợi ý thêm vài phim nữa"]),
    ("S6 chitchat xen giữa", "chitchat không phá cuộc tìm phim",
     ["phim Nhật hay nên xem", "cảm ơn nhé", "à có phim nào của Ghibli không"]),
    ("S7 hỏi tiếp sau so sánh", "hiểu 'phim nào' là 2 phim vừa so sánh",
     ["so sánh Parasite và Joker", "phim nào hợp xem cùng người yêu hơn"]),
    ("S8 chỉ theo thứ tự", "hiểu 'phim thứ 2' trong danh sách vừa gợi ý",
     ["phim về du hành thời gian", "phim thứ 2 kể về gì"]),    ("S9 phim không có trong kho", "so sánh / hỏi phim không có → nói thật, không đi tìm phim",
     ["so sánh Parasite và Mưa Đỏ Sài Gòn 2099", "Mưa Đỏ Sài Gòn 2099 kể về gì"]),
]
STOP_AT = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--stop=")), 10900))  # hạn mức 110 USD (nạp thêm 09/12)  # cent — hạn mức 100 USD, chừa 5 cent


def usage():
    try:
        r = httpx.get(config.LLM_BASE_URL.rstrip("/") + "/dashboard/billing/usage?start_date=2026-01-01&end_date=2030-01-01",
                      headers={"Authorization": f"Bearer {config.LLM_API_KEY}"}, timeout=20)
        return r.json()["total_usage"]
    except Exception:
        return None


def titles(conn, picks):
    ids = [p["id"] for p in picks]
    if not ids:
        return []
    rows = conn.execute("SELECT id, title, year, kind FROM movies WHERE id = ANY(%s)", (ids,)).fetchall()
    by = {r[0]: f"{r[1]} ({r[2]}{', tv' if r[3] == 'tv' else ''})" for r in rows}
    return [by.get(i, str(i)) for i in ids]


def main(out_path=None):
    lines, u0 = [], usage()
    print("usage đầu:", u0)
    only = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    def flush():  # ghi sau MỖI lượt — tiến trình bị kill (thiếu RAM) vẫn giữ được kết quả
        if out_path:
            open(out_path, "w", encoding="utf-8").write("\n".join(lines))
    for name, goal, turns in SCENARIOS:
        if only and name.split()[0] not in only:
            continue
        u = usage()
        if u is not None and u >= STOP_AT:
            lines.append(f"\n**Dừng trước {name}: usage {u} cent chạm ngưỡng.**")
            break
        lines += [f"\n### {name}", f"_Kiểm tra: {goal}_\n"]
        last, hist = None, []
        for i, text in enumerate(turns, 1):
            inp = {"text": text}
            if hist and "--no-history" not in sys.argv:
                inp["history"] = hist[-5:]
            keep = [f for f in (last or {}).get("filters", []) if not f.get("relaxed")]
            if keep:
                inp["filters"] = keep
            t = time.time()
            with pool.connection() as conn:
                try:
                    r = ask(conn, inp)
                except Exception as e:
                    r = {"text": f"LỖI: {e}"}
                ts = titles(conn, r.get("movies") or [])
                if r.get("compare"):
                    ts = titles(conn, [{"id": x} for x in r["compare"]])
            last = r
            hist.append({"user": text, "text": r.get("text") or "", "ids": [m["id"] for m in r.get("movies") or []],
                         "compare": r.get("compare")})
            chips = [f["label"] + (" (nới)" if f.get("relaxed") else "") for f in r.get("filters") or []]
            lines.append(f"**Lượt {i}** — user: \"{text}\"" + (f"  ·  gửi kèm filter: {[f['label'] for f in keep]}" if keep else ""))
            ctx = next((s for s in r.get("steps") or [] if isinstance(s, str) and s.startswith("Hiểu theo ngữ cảnh")), None)
            if ctx:
                lines.append(f"- {ctx}")
            lines.append(f"- {time.time() - t:.1f}s · intent: {(r.get('query') or {}).get('intent', '—')} · filter sau lượt: {chips or '—'}")
            lines.append(f"- AI: {(r.get('text') or '').strip()[:300]}")
            if r.get("verdict"):
                lines.append(f"- kết luận: {r['verdict'][:300]}")
            if r.get("clarify"):
                lines.append(f"- hỏi lại: {r['clarify'].get('question')} {[o if isinstance(o, str) else o.get('label') for o in r['clarify'].get('options', [])][:4]}")
            if ts:
                lines.append(f"- phim: {', '.join(ts[:6])}")
            lines.append("")
            flush()
            print(f"{name} lượt {i} xong", flush=True)
    u1 = usage()
    lines.append(f"\nChi phí: {u0} → {u1} cent" + (f" (= {u1 - u0:.1f} cent)" if u0 and u1 else ""))
    md = "\n".join(lines)
    if out_path:
        open(out_path, "w", encoding="utf-8").write(md)
    print(md)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*[a for a in sys.argv[1:2] if not a.startswith("--")])
