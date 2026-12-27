import shutil

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app
from scripts.seed import seed


@pytest.fixture(scope="session")
def template(tmp_path_factory):
    # 只初始化一次。每个用例复制一份独立的文件数据库，绝不写入演示库。
    path = tmp_path_factory.mktemp("template") / "base.db"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(db, "DB_PATH", path)
        with TestClient(app) as client:
            seed(client)
    return path


@pytest.fixture(autouse=True)
def test_database(monkeypatch, tmp_path, template):
    path = tmp_path / "test.db"
    shutil.copyfile(template, path)
    monkeypatch.setattr(db, "DB_PATH", path)


@pytest.fixture
def guest():
    return TestClient(app)


def login(username):
    client = TestClient(app)
    response = client.post("/api/auth/login", json={"username": username, "password": username + "123"})
    assert response.status_code == 200
    return client


@pytest.fixture
def alice():
    return login("alice")


@pytest.fixture
def bob():
    return login("bob")


@pytest.fixture
def admin():
    return login("admin")
