"""在 Docker 的独立数据卷中初始化本地演示数据。"""
from fastapi.testclient import TestClient

from app import db
from app.main import app
from scripts.seed import seed


def init_demo():
    ready = db.DB_PATH.with_suffix(".ready")
    if db.DB_PATH.exists() and ready.exists():
        print("已有演示数据库，跳过初始化。")
        return

    # 在进程内调用 FastAPI，导入成功后再写标记，失败可以重试。
    with TestClient(app) as client:
        seed(client)
    ready.touch()
    print("演示数据初始化完成。")


if __name__ == "__main__":
    init_demo()
