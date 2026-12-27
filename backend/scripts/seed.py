"""初始化本地演示数据。先启动 FastAPI，再运行 python -m scripts.seed。"""
import json
import time
from datetime import datetime, timedelta, timezone

import httpx2

from app.db import database
from app.services.auth import passwords
from scripts.push import SERVER, headers


def demo_events():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    # 编号、标题、截止日、开始日、结束日、专业名额、运营名额
    rows = [
        (1, "Hello-Agents 入门", 30, 40, 70, 2, 1),
        (2, "llm-universe", 30, 40, 70, 1, 1),
        (3, "happy-llm", -1, 10, 40, 1, 0),
        (4, "Agentic RL", -40, -30, -7, 1, 0),
    ]
    events = []
    for number, title, deadline, start, end, professional, operations in rows:
        roles = [{"id": number * 100 + 1, "type": "professional", "capacity": professional}]
        if operations:
            roles.append({"id": number * 100 + 2, "type": "operations", "capacity": operations})
        events.append({
            "eventId": f"seed-{number}",
            "activity": {
                "id": number, "title": title, "version": 1, "roles": roles,
                "applyDeadline": (now + timedelta(days=deadline)).isoformat(),
                "startAt": (now + timedelta(days=start)).isoformat(),
                "endAt": (now + timedelta(days=end)).isoformat(),
            },
        })
    return events


def seed(client):
    for event in demo_events():
        body = json.dumps(event, ensure_ascii=False).encode()
        result = client.post("/sync/activities", content=body, headers=headers(body))
        result.raise_for_status()

    users = [
        ("alice", "Alice", "learner"),
        ("bob", "Bob", "learner"),
        ("carol", "Carol", "learner"),
        ("dave", "Dave", "learner"),
        ("erin", "Erin", "learner"),
        ("admin", "管理员", "admin"),
    ]
    with database(write=True) as db:
        # 本机演示账号的初始密码为用户名加 123，保留已有账号的密码。
        for username, nickname, role in users:
            exists = db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if not exists:
                db.execute("INSERT INTO users (username, nickname, password_hash, role) VALUES (?, ?, ?, ?)",
                           (username, nickname, passwords.hash(username + "123"), role))

        erin = db.execute("SELECT id FROM users WHERE username = 'erin'").fetchone()["id"]
        exists = db.execute("SELECT id FROM signups WHERE user_id = ? AND activity_id = 2", (erin,)).fetchone()
        if not exists:
            slot = db.execute("SELECT remaining FROM role_slots WHERE activity_id = 2 AND id = 201").fetchone()
            if not slot or slot["remaining"] < 1:
                raise ValueError("活动 2 已无专业助教名额，不能再添加演示记录")
            now = time.time()
            db.execute("""
                INSERT INTO signups (user_id, activity_id, role_id, name, wechat, identity, school,
                                     status, applied_at, reviewer_id, reviewed_at)
                VALUES (?, 2, 201, '林小雨', 'erin_demo', 'student', '示例大学',
                        'approved', ?, (SELECT id FROM users WHERE username = 'admin'), ?)
            """, (erin, now, now))


if __name__ == "__main__":
    with httpx2.Client(base_url=SERVER, trust_env=False) as client:
        seed(client)
    print("演示数据已就绪，已有账号和报名记录保持不变。")
