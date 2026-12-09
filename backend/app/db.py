"""Pool kết nối PostgreSQL dùng chung cho API (main.py) và đăng nhập (auth.py)."""
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from app import config


def _configure(conn):
    register_vector(conn)
    conn.autocommit = True


pool = ConnectionPool(config.DATABASE_URL, min_size=1, max_size=8, configure=_configure, open=True)
