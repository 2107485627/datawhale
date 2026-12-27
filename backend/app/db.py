import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT / "datawhale.sqlite3"))


@contextmanager
def database(write=False):
    """每次操作使用独立连接，成功时提交，异常时回滚。"""
    db = sqlite3.connect(DB_PATH, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            # 写入前先拿到写锁，再检查状态和名额，避免两人同时拿到最后一席。
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
    finally:
        db.close()


def init_db():
    schema = (ROOT / "app/schema.sql").read_text(encoding="utf-8")
    with database() as db:
        db.executescript(schema)
