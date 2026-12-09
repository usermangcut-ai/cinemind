"""Đăng nhập cơ bản: email + mật khẩu (bcrypt) → token JWT; lưu My List + lịch sử chat theo tài khoản.

Chat vẫn mở cho khách (không cần đăng nhập). Chỉ các API /api/me/* mới cần token.
Frontend gửi token qua header:  Authorization: Bearer <token>
"""
import re
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, Depends, Header, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app import config
from app.db import pool

TOKEN_DAYS = 7
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
router = APIRouter(prefix="/api")


def _secret():
    """Khoá ký token: lấy từ .env (AUTH_SECRET); chưa có thì tạo 1 lần và lưu vào data/.auth_secret."""
    if config.AUTH_SECRET:
        return config.AUTH_SECRET
    path = config.ROOT / "data" / ".auth_secret"
    if path.exists():
        return path.read_text().strip()
    path.parent.mkdir(exist_ok=True)
    key = secrets.token_urlsafe(48)
    path.write_text(key)
    return key


SECRET = _secret()


def ensure_tables():
    """Tạo bảng tài khoản nếu chưa có (DB nạp từ dump cũ vẫn chạy được). Trùng với db/schema.sql."""
    with pool.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
              id serial PRIMARY KEY, email text NOT NULL UNIQUE, name text NOT NULL,
              password_hash text NOT NULL, created_at timestamptz DEFAULT now());
            CREATE TABLE IF NOT EXISTS user_state (
              user_id int PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
              list int[] NOT NULL DEFAULT '{}', convs jsonb NOT NULL DEFAULT '[]',
              updated_at timestamptz DEFAULT now());""")


# ---------- mật khẩu + token ----------
def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def check_password(pw: str, hashed: str) -> bool:
    return bcrypt.checkpw(pw.encode(), hashed.encode())


def make_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET, algorithm="HS256")


def current_user(authorization: str | None = Header(default=None)) -> dict:
    """Dependency cho API cần đăng nhập: đọc token → trả {id, name, email}; sai/hết hạn → 401."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bạn cần đăng nhập")
    try:
        uid = int(jwt.decode(authorization[7:], SECRET, algorithms=["HS256"])["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn, hãy đăng nhập lại")
    with pool.connection() as conn:
        row = conn.execute("SELECT id, name, email FROM users WHERE id = %s", (uid,)).fetchone()
    if not row:
        raise HTTPException(401, "Tài khoản không còn tồn tại")
    return {"id": row[0], "name": row[1], "email": row[2]}


# ---------- API ----------
class RegisterIn(BaseModel):
    name: str
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


class StateIn(BaseModel):
    list: list[int]
    convs: list[dict]


def _check_input(email: str, password: str):
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "Email chưa đúng định dạng, ví dụ ban@email.com.")
    if not 6 <= len(password.encode()) <= 72:  # bcrypt chỉ dùng 72 byte đầu
        raise HTTPException(400, "Mật khẩu cần từ 6 đến 72 ký tự.")


def _session(user_id, name, email):
    return {"token": make_token(user_id), "user": {"id": user_id, "name": name, "email": email}}


@router.post("/auth/register")
def register(body: RegisterIn):
    email, name = body.email.strip().lower(), body.name.strip()
    _check_input(email, body.password)
    if not 1 <= len(name) <= 60:
        raise HTTPException(400, "Tên cần từ 1 đến 60 ký tự.")
    with pool.connection() as conn:
        if conn.execute("SELECT 1 FROM users WHERE email = %s", (email,)).fetchone():
            raise HTTPException(409, "Email này đã có tài khoản, hãy đăng nhập.")
        uid = conn.execute("INSERT INTO users (email, name, password_hash) VALUES (%s, %s, %s) RETURNING id",
                           (email, name, hash_password(body.password))).fetchone()[0]
        conn.execute("INSERT INTO user_state (user_id) VALUES (%s)", (uid,))
    return _session(uid, name, email)


@router.post("/auth/login")
def login(body: LoginIn):
    email = body.email.strip().lower()
    with pool.connection() as conn:
        row = conn.execute("SELECT id, name, password_hash FROM users WHERE email = %s", (email,)).fetchone()
    if not row or not check_password(body.password, row[2]):
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")  # không nói rõ cái nào sai
    return _session(row[0], row[1], email)


@router.get("/auth/me")
def me(user: dict = Depends(current_user)):
    return user


@router.get("/me/state")
def get_state(user: dict = Depends(current_user)):
    with pool.connection() as conn:
        row = conn.execute("SELECT list, convs FROM user_state WHERE user_id = %s", (user["id"],)).fetchone()
    return {"list": row[0] if row else [], "convs": row[1] if row else []}


@router.put("/me/state")
def put_state(body: StateIn, user: dict = Depends(current_user)):
    convs = body.convs[:200]  # giới hạn để 1 tài khoản không đẩy dữ liệu quá lớn
    with pool.connection() as conn:
        conn.execute("""INSERT INTO user_state (user_id, list, convs, updated_at) VALUES (%s, %s, %s, now())
                        ON CONFLICT (user_id) DO UPDATE SET list = EXCLUDED.list, convs = EXCLUDED.convs, updated_at = now()""",
                     (user["id"], body.list[:500], Jsonb(convs)))
    return {"ok": True}
