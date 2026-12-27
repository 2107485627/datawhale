import csv
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier

from app import db
from conftest import login
from scripts.push import headers
from scripts.seed import demo_events, seed

FORM = {"name": "林安", "wechat": "demo", "identity": "student", "school": "示例大学"}
ACTIVITIES = "/api/activities"
MINE = "/api/me/applications"
ADMIN = "/api/admin/applications"
EXPORT = ADMIN + "/export"
NOTIFICATIONS = "/api/notifications"
SYNC = "/sync/activities"


def submit(client, activity=1, role=102):
    return client.post(f"/api/activities/{activity}/applications", json={**FORM, "roleId": role})


def push(client, event):
    body = json.dumps(event, ensure_ascii=False).encode()
    return client.post(SYNC, content=body, headers=headers(body))


def race(first, second):
    # 两个请求都到达后再一起开始，模拟同时提交或审核。
    barrier = Barrier(2)

    def run(request):
        barrier.wait(timeout=5)
        return request()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, [first, second]))
    return sorted(results, key=lambda response: response.status_code)


def test_login_and_permissions(guest, alice, admin):
    assert guest.get(MINE).status_code == 401
    assert guest.post("/api/auth/login", json={"username": "alice", "password": "bad"}).status_code == 401
    assert alice.get(ADMIN).status_code == 403
    assert alice.get("/api/admin/stats").status_code == 403
    assert alice.post(ADMIN + "/1/approve").status_code == 403
    assert submit(admin).status_code == 403
    assert admin.get("/api/activities/2/workbench").status_code == 403
    assert alice.post("/api/auth/logout", headers={"Origin": "https://invalid.example"}).status_code == 403
    assert alice.get("/api/auth/me").json()["username"] == "alice"
    token = alice.cookies["session"]
    assert alice.post("/api/auth/logout").status_code == 204
    assert guest.get(MINE, headers={"Cookie": "session=" + token}).status_code == 401


def test_nickname_on_login_and_refresh(guest):
    response = guest.post("/api/auth/login", json={"username": "alice", "password": "alice123"})
    assert response.status_code == 200
    profile = response.json()
    assert profile["username"] == "alice"
    assert profile["nickname"] == "Alice"
    assert "password_hash" not in profile
    assert guest.get("/api/auth/me").json() == profile
    assert login("admin").get("/api/auth/me").json()["nickname"] == "管理员"


def test_initial_nicknames(guest):
    with db.database(write=True) as conn:
        users = conn.execute("SELECT username, nickname FROM users").fetchall()
        assert dict(users) == {
            "alice": "Alice", "bob": "Bob", "carol": "Carol",
            "dave": "Dave", "erin": "Erin", "admin": "管理员",
        }
        conn.execute("UPDATE users SET nickname = '小雨' WHERE username = 'erin'")

    # 重启和重复初始化都应保留用户已有的昵称。
    db.init_db()
    seed(guest)
    erin = login("erin")
    assert erin.get("/api/auth/me").json()["nickname"] == "小雨"


def test_seed_is_repeatable(guest):
    seed(guest)
    assert [a["id"] for a in guest.get("/api/activities").json()] == [1, 2]
    with db.database() as conn:
        assert conn.execute("SELECT count(*) FROM roles").fetchone()[0] == 6
        assert conn.execute("SELECT count(*) FROM signups").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM sync_events").fetchone()[0] == 4
        assert conn.execute("SELECT password_hash FROM users LIMIT 1").fetchone()[0].startswith("$argon2id$")


def test_activity_list_etag(guest):
    first = guest.get(ACTIVITIES)
    assert first.status_code == 200
    assert first.headers["Cache-Control"] == "private, no-cache"
    etag = first.headers["ETag"]
    assert etag.startswith('"') and etag.endswith('"')

    for value in (etag, "W/" + etag, '"other", ' + etag, "*"):
        cached = guest.get(ACTIVITIES, headers={"If-None-Match": value})
        assert cached.status_code == 304
        assert cached.content == b""
        assert cached.headers["ETag"] == etag
        assert cached.headers["Cache-Control"] == "private, no-cache"

    fresh = guest.get(ACTIVITIES, headers={"If-None-Match": '"other"'})
    assert fresh.status_code == 200
    assert fresh.content == first.content
    assert fresh.headers["ETag"] == etag


def test_activity_etag_after_review(alice, admin):
    first = alice.get(ACTIVITIES)
    check = {"If-None-Match": first.headers["ETag"]}
    number = submit(alice).json()["id"]
    # 待审核不占名额，审核通过才改变列表中的剩余名额。
    assert alice.get(ACTIVITIES, headers=check).status_code == 304
    assert admin.post(f"{ADMIN}/{number}/approve").status_code == 200
    updated = alice.get(ACTIVITIES, headers=check)
    assert updated.status_code == 200
    assert updated.headers["ETag"] != first.headers["ETag"]
    assert updated.json()[0]["roles"][1]["remaining"] == 0


def test_activity_etag_at_deadline(guest, monkeypatch):
    first = guest.get(ACTIVITIES)
    deadline = datetime.fromisoformat(first.json()[0]["applyDeadline"]).timestamp()
    monkeypatch.setattr(time, "time", lambda: deadline)
    updated = guest.get(ACTIVITIES, headers={"If-None-Match": first.headers["ETag"]})
    assert updated.status_code == 200
    assert updated.headers["ETag"] != first.headers["ETag"]
    assert updated.json() == []
    assert guest.get(ACTIVITIES, headers={"If-None-Match": updated.headers["ETag"]}).status_code == 304


def test_activity_etag_after_sync(guest):
    first = guest.get(ACTIVITIES)
    event = demo_events()[0]
    event["eventId"] = "rename-1"
    event["activity"]["version"] = 2
    event["activity"]["title"] = "更新后的活动"
    assert push(guest, event).status_code == 200
    updated = guest.get(ACTIVITIES, headers={"If-None-Match": first.headers["ETag"]})
    assert updated.status_code == 200
    assert updated.headers["ETag"] != first.headers["ETag"]
    assert "更新后的活动" in [item["title"] for item in updated.json()]


def test_only_activity_list_is_cacheable(alice):
    for url in ("/api/auth/me", "/api/activities/1", MINE, NOTIFICATIONS):
        response = alice.get(url, headers={"If-None-Match": "*"})
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "no-store"
        assert "ETag" not in response.headers


def test_form_validation(alice):
    path = "/api/activities/1/applications"
    fields = {"name": "林" * 21, "school": "校" * 51, "wechat": "a" * 51, "identity": "other",
              "roleId": 201, "userId": 4, "status": "approved"}
    for key, value in fields.items():
        form = {**FORM, "roleId": 101, key: value}
        assert alice.post(path, json=form).status_code == 422
    for invalid in ["  ", "a\nb", 99, None]:
        assert alice.post(path, json={**FORM, "roleId": 101, "name": invalid}).status_code == 422
    form = {**FORM, "roleId": 101, "name": "林" * 20, "school": "校" * 50, "wechat": "a" * 50}
    assert alice.post(path, json=form).status_code == 201


def test_withdraw_reapply_and_pagination(alice, bob, admin):
    """R1 同一活动不能重复报名，撤回或被拒绝后可以改报。"""
    first = submit(alice, 1, 101).json()["id"]
    assert submit(alice).json()["code"] == "ACTIVE_EXISTS"
    withdraw = f"/api/applications/{first}/withdraw"
    assert bob.post(withdraw).status_code == 403
    assert alice.post(withdraw).status_code == 200
    second = submit(alice).json()["id"]
    assert submit(alice, 2, 202).status_code == 201
    third = submit(bob).json()["id"]
    assert admin.post(f"{ADMIN}/{second}/approve").status_code == 200
    assert admin.post(f"{ADMIN}/{third}/approve").json()["code"] == "ROLE_FULL"
    assert alice.post(f"/api/applications/{second}/withdraw").status_code == 409
    assert submit(alice, 1, 101).status_code == 409
    assert len(alice.get(MINE).json()) == 3
    assert len(bob.get(MINE).json()) == 1
    page = admin.get(ADMIN + "?activityId=1&pageSize=1&page=2").json()
    assert page["total"] == 3 and page["items"][0]["id"] == second
    assert page["items"][0]["wechat"] == "demo"
    pending = admin.get(ADMIN + "?activityId=1&status=pending").json()
    assert pending["total"] == 1 and pending["items"][0]["id"] == third
    stats = admin.get("/api/admin/stats").json()
    assert len(stats) == 4 and stats[-1]["total"] == 0
    assert [stats[0][key] for key in ("active", "pending", "approved", "withdrawn", "total")] == [2, 1, 1, 1, 3]
    assert admin.post(f"{ADMIN}/{third}/reject").status_code == 200
    assert submit(bob, 1, 101).status_code == 201


def csv_rows(response):
    assert response.status_code == 200
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))


def test_export_permissions_and_headers(guest, alice, admin):
    assert guest.get(EXPORT).status_code == 401
    assert alice.get(EXPORT).status_code == 403
    assert admin.get(EXPORT + "?status=unknown").status_code == 422
    response = admin.get(EXPORT + "?activityId=4")
    assert response.headers["Content-Type"].startswith("text/csv")
    assert response.headers["Content-Disposition"] == 'attachment; filename="signups.csv"'
    assert response.headers["Cache-Control"] == "no-store"
    assert response.content.startswith(b"\xef\xbb\xbf")
    assert csv_rows(response) == [
        ["姓名", "微信号", "身份", "学校", "活动名称", "报名岗位", "报名状态", "报名时间"]
    ]


def test_export_filters_and_all_pages(alice, bob, admin):
    first = submit(alice).json()["id"]
    assert alice.post(f"/api/applications/{first}/withdraw").status_code == 200
    second = submit(alice).json()["id"]
    assert admin.post(f"{ADMIN}/{second}/approve").status_code == 200
    third = submit(bob, 1, 101).json()["id"]
    assert admin.post(f"{ADMIN}/{third}/reject").status_code == 200
    assert submit(bob, 1, 101).status_code == 201
    assert submit(alice, 2, 202).status_code == 201

    # 加上 Erin 的初始记录，共 6 条，列表一页只展示 5 条。
    page = admin.get(ADMIN).json()
    assert len(page["items"]) == 5 and page["total"] == 6
    assert len(csv_rows(admin.get(EXPORT))) == 7
    rows = csv_rows(admin.get(EXPORT + "?activityId=1"))[1:]
    assert [row[6] for row in rows] == ["待审核", "已拒绝", "已通过", "已撤回"]
    assert len(csv_rows(admin.get(EXPORT + "?status=approved"))) == 3
    approved = csv_rows(admin.get(EXPORT + "?activityId=1&status=approved"))[1:]
    assert len(approved) == 1
    assert approved[0][:7] == ["林安", "demo", "学生", "示例大学", "Hello-Agents 入门", "运营助教", "已通过"]


def test_export_text_and_beijing_time(alice, admin):
    form = {"roleId": 101, "name": '李,"明"', "wechat": "+123", "identity": "employed", "school": "@学校"}
    number = alice.post("/api/activities/1/applications", json=form).json()["id"]
    with db.database(write=True) as conn:
        conn.execute("UPDATE signups SET applied_at = 0 WHERE id = ?", (number,))
        conn.execute("UPDATE activities SET title = '=1+1' WHERE id = 1")
    rows = csv_rows(admin.get(EXPORT + "?activityId=1"))
    assert rows[1] == [
        '李,"明"', "'+123", "在职", "'@学校", "'=1+1", "专业助教", "待审核", "1970-01-01 08:00:00"
    ]


def test_signup_and_review_notifications(alice, admin):
    assert alice.get(NOTIFICATIONS).json() == []
    number = submit(alice).json()["id"]
    assert submit(alice, 1, 101).status_code == 409
    assert admin.post(f"{ADMIN}/{number}/approve").status_code == 200
    assert admin.post(f"{ADMIN}/{number}/reject").status_code == 409

    items = alice.get(NOTIFICATIONS).json()
    assert [item["title"] for item in items] == ["报名审核通过", "报名成功"]
    for item in items:
        assert "Hello-Agents 入门" in item["content"] and "运营助教" in item["content"]
        assert item["createdAt"] and item["isRead"] is False
    assert alice.post(NOTIFICATIONS + "/read").status_code == 204
    assert all(item["isRead"] for item in login("alice").get(NOTIFICATIONS).json())

    number = submit(alice, 2, 201).json()["id"]
    assert admin.post(f"{ADMIN}/{number}/reject").status_code == 200
    items = alice.get(NOTIFICATIONS).json()
    assert items[0]["title"] == "报名审核未通过"
    assert "llm-universe" in items[0]["content"] and "专业助教" in items[0]["content"]
    assert [item["isRead"] for item in items] == [False, False, True, True]


def test_notification_permissions(guest, alice, bob, admin):
    for client, status in [(guest, 401), (admin, 403)]:
        assert client.get(NOTIFICATIONS).status_code == status
        assert client.post(NOTIFICATIONS + "/read").status_code == status

    assert submit(alice).status_code == 201
    assert bob.get(NOTIFICATIONS).json() == []
    assert submit(bob, 2, 202).status_code == 201
    assert bob.post(NOTIFICATIONS + "/read").status_code == 204
    assert bob.get(NOTIFICATIONS).json()[0]["isRead"] is True
    assert alice.get(NOTIFICATIONS).json()[0]["isRead"] is False


def test_concurrent_signup(alice):
    other = login("alice")
    ok, conflict = race(lambda: submit(alice), lambda: submit(other, 1, 101))
    assert ok.status_code == 201 and conflict.status_code == 409
    assert conflict.json()["code"] == "ACTIVE_EXISTS"
    assert len(alice.get(NOTIFICATIONS).json()) == 1
    with db.database() as conn:
        assert conn.execute("SELECT count(*) FROM signups WHERE activity_id = 1").fetchone()[0] == 1


def test_last_seat(alice, bob, admin):
    """R2 两个管理员会话同时审批最后一个名额，只能通过一人。"""
    first = submit(alice).json()["id"]
    second = submit(bob).json()["id"]
    other = login("admin")
    ok, conflict = race(lambda: admin.post(f"{ADMIN}/{first}/approve"),
                        lambda: other.post(f"{ADMIN}/{second}/approve"))
    assert ok.status_code == 200 and conflict.status_code == 409
    assert conflict.json()["code"] == "ROLE_FULL"
    items = alice.get(NOTIFICATIONS).json() + bob.get(NOTIFICATIONS).json()
    assert [item["title"] for item in items].count("报名审核通过") == 1
    assert len(items) == 3
    with db.database() as conn:
        statuses = conn.execute("SELECT status FROM signups WHERE role_id = 102 ORDER BY status")
        assert [row[0] for row in statuses] == ["approved", "pending"]
        assert conn.execute("SELECT remaining FROM role_slots WHERE id = 102").fetchone()[0] == 0


def test_withdraw_vs_approve(alice, admin):
    number = submit(alice).json()["id"]
    ok, conflict = race(lambda: alice.post(f"/api/applications/{number}/withdraw"),
                        lambda: admin.post(f"{ADMIN}/{number}/approve"))
    assert ok.status_code == 200 and conflict.status_code == 409
    assert conflict.json()["code"] == "INVALID_STATE"
    state = alice.get(MINE).json()[0]["status"]
    remaining = alice.get("/api/activities/1").json()["roles"][1]["remaining"]
    assert (state, remaining) in [("approved", 0), ("withdrawn", 1)]


def test_time_boundaries(alice, bob, admin, monkeypatch):
    """R3 到达截止时间就不能报名，已通过者的权限保留至活动结束。"""
    assert submit(alice, 3, 301).status_code == 409
    assert submit(alice, 4, 401).status_code == 409
    now = int(time.time())
    with db.database(write=True) as conn:
        conn.execute("UPDATE activities SET apply_deadline = ?, end_at = ? WHERE id = 1", (now + 1, now + 3))
    monkeypatch.setattr(time, "time", lambda: now)
    number = submit(alice).json()["id"]
    monkeypatch.setattr(time, "time", lambda: now + 1)
    assert submit(bob).status_code == 409
    assert [a["id"] for a in alice.get("/api/activities").json()] == [2]
    assert admin.post(f"{ADMIN}/{number}/approve").status_code == 200
    assert alice.get("/api/activities/1/workbench").status_code == 200
    monkeypatch.setattr(time, "time", lambda: now + 3)
    assert alice.get("/api/activities/1/workbench").status_code == 403
    assert submit(bob).status_code == 409


def test_scope_and_revocation(guest, alice):
    """R4 只能访问已通过的活动，提前结束活动后立即收回权限。"""
    erin = login("erin")
    workbench = "/api/activities/2/workbench"
    assert erin.get(workbench).json()["roleType"] == "professional"
    assert erin.get("/api/activities/1/workbench").status_code == 403
    assert submit(alice, 2, 201).status_code == 201
    assert alice.get(workbench).status_code == 403
    event = demo_events()[1]
    event["eventId"] = "end-early"
    event["activity"]["version"] = 2
    event["activity"]["endAt"] = "2020-01-01T00:00:00Z"
    assert push(guest, event).status_code == 200
    assert erin.get(workbench).status_code == 403
    record = erin.get(MINE).json()[0]
    assert record["status"] == "approved" and not record["canWorkbench"]


def test_sync_and_replay(guest, alice):
    event = demo_events()[0]
    event["eventId"] = "new-5"
    event["activity"]["id"] = 5
    body = json.dumps(event).encode()
    assert guest.post(SYNC, content=body).status_code == 401
    assert guest.post(SYNC, content=body + b" ", headers=headers(body)).status_code == 401
    assert guest.post(SYNC, content=body, headers=headers(body, int(time.time()) - 301)).status_code == 401
    assert guest.get("/api/activities/5").status_code == 404
    responses = race(lambda: push(guest, event), lambda: push(alice, event))
    assert all(r.status_code == 200 for r in responses)
    assert sorted(r.json()["duplicate"] for r in responses) == [False, True]
    first = submit(alice, 5, 101).json()["id"]
    event["eventId"] = "update-5"
    event["activity"]["version"] = 2
    event["activity"]["title"] = "更新后的活动"
    event["activity"]["roles"][0]["capacity"] = 3
    assert push(guest, event).status_code == 200
    assert guest.get("/api/activities/5").json()["roles"][0]["capacity"] == 3
    record = alice.get(MINE).json()[0]
    assert record["id"] == first and record["title"] == "更新后的活动"


def test_sync_out_of_order(guest):
    """版本 3 先到，迟到的版本 2 和同版本的新事件都不能覆盖它。"""
    event = demo_events()[0]
    event["eventId"] = "first-v3"
    event["activity"]["version"] = 3
    event["activity"]["title"] = "最新版"
    assert push(guest, event).json()["version"] == 3
    saved = guest.get("/api/activities/1").json()
    assert saved["version"] == 3 and saved["title"] == "最新版"

    event["eventId"] = "late-update"
    event["activity"]["title"] = "迟到的活动"
    event["activity"]["roles"][0]["capacity"] = 9
    for version in (2, 3):
        event["activity"]["version"] = version
        result = push(guest, event)
        assert result.status_code == 409
        assert result.json()["code"] == "VERSION_CONFLICT"
        assert result.json()["latestVersion"] == 3
        assert guest.get("/api/activities/1").json() == saved

    # 已处理的版本 1 重试时仍是成功，冲突过的事件修正后可以再次推送。
    retry = push(guest, demo_events()[0])
    assert retry.status_code == 200
    assert retry.json()["duplicate"] and retry.json()["version"] == 3
    event["activity"]["version"] = 4
    assert push(guest, event).json()["version"] == 4


def test_sync_without_version(guest):
    event = demo_events()[0]
    event["eventId"] = "original-create"
    event["activity"]["id"] = 5
    del event["activity"]["version"]
    assert push(guest, event).json()["version"] == 1
    event["eventId"] = "original-update"
    event["activity"]["title"] = "更新后"
    assert push(guest, event).json()["version"] == 2
    assert push(guest, event).json()["version"] == 2
    assert guest.get("/api/activities/5").json()["title"] == "更新后"


def test_invalid_sync_version(guest):
    event = demo_events()[0]
    event["eventId"] = "invalid-version"
    for value in (0, -1, True, 1.5, "2", None):
        event["activity"]["version"] = value
        assert push(guest, event).status_code == 422
    assert guest.get("/api/activities/1").json()["version"] == 1


def test_concurrent_same_version(guest, alice):
    first = demo_events()[0]
    second = demo_events()[0]
    first["eventId"] = "update-a"
    second["eventId"] = "update-b"
    first["activity"]["version"] = 2
    second["activity"]["version"] = 2
    ok, conflict = race(lambda: push(guest, first), lambda: push(alice, second))
    assert ok.status_code == 200 and ok.json()["version"] == 2
    assert conflict.status_code == 409 and conflict.json()["latestVersion"] == 2


def test_sync_rolls_back(guest):
    event = demo_events()[1]
    event["eventId"] = "shrink"
    event["activity"]["version"] = 2
    event["activity"]["title"] = "错误的缩容"
    event["activity"]["roles"][0]["capacity"] = 0
    assert push(guest, event).status_code == 409
    saved = guest.get("/api/activities/2").json()
    assert saved["title"] == "llm-universe" and saved["version"] == 1
    event["activity"]["roles"][0]["capacity"] = 2
    assert push(guest, event).json()["duplicate"] is False


def test_session_expiry_and_openapi(alice):
    with db.database(write=True) as conn:
        conn.execute("UPDATE sessions SET expires_at = 0")
    assert alice.get("/api/auth/me").status_code == 401
    assert submit(alice).status_code == 401
    docs = alice.get("/openapi.json").json()["paths"]
    assert "requestBody" in docs[SYNC]["post"]
    assert len(docs[SYNC]["post"]["parameters"]) == 2


def test_new_role_and_updated_deadline(guest, alice):
    event = demo_events()[2]
    event["eventId"] = "reopen-3"
    activity = event["activity"]
    activity["version"] = 2
    activity["applyDeadline"] = activity["startAt"]
    activity["roles"] = [{"id": 302, "type": "operations", "capacity": 1}]
    assert push(guest, event).status_code == 200
    assert [r["id"] for r in guest.get("/api/activities/3").json()["roles"]] == [301, 302]
    assert submit(alice, 3, 302).status_code == 201
    event["eventId"] = "close-3"
    activity["version"] = 3
    activity["applyDeadline"] = "2020-01-01T00:00:00Z"
    assert push(guest, event).status_code == 200
    assert alice.get(MINE).json()[0]["isOpen"] is False
    assert submit(alice, 3, 301).status_code == 409


def test_docker_demo_startup(tmp_path, monkeypatch):
    from scripts import init_demo

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "demo.sqlite3")
    init_demo.init_demo()
    assert (tmp_path / "demo.ready").is_file()
    alice = login("alice")
    assert submit(alice).status_code == 201

    def unexpected_seed(client):
        raise AssertionError("已有初始化标记时不应重复导入")

    monkeypatch.setattr(init_demo, "seed", unexpected_seed)
    init_demo.init_demo()
    assert alice.get(MINE).json()[0]["status"] == "pending"


def test_daily_trend_counts_submissions(alice, bob, admin, monkeypatch):
    # 三次成功提交。重复请求失败不计数，撤回、通过和拒绝不改写提交历史。
    now = datetime.fromisoformat("2024-01-03T09:00:00+08:00").timestamp()
    monkeypatch.setattr(time, "time", lambda: now)
    first = submit(alice, 1, 101).json()["id"]
    assert submit(alice).status_code == 409
    assert alice.post(f"/api/applications/{first}/withdraw").status_code == 200
    second = submit(alice).json()["id"]
    third = submit(bob).json()["id"]
    url = "/api/admin/stats?activityId=1"
    before = admin.get(url).json()[0]
    assert before["dailyTrend"][-1] == {"date": "2024-01-03", "count": 3}
    assert before["active"] == 2

    assert admin.post(f"{ADMIN}/{second}/approve").status_code == 200
    assert admin.post(f"{ADMIN}/{third}/reject").status_code == 200
    after = admin.get(url).json()[0]
    assert after["dailyTrend"] == before["dailyTrend"]
    assert after["total"] == 3 and after["active"] == 1


def test_daily_trend_beijing_midnight(admin, monkeypatch):
    today = datetime.fromisoformat("2024-01-03T00:00:00+08:00").timestamp()
    monkeypatch.setattr(time, "time", lambda: today)
    first = today - 6 * 86400
    tomorrow = today + 86400
    # 七天窗口包含首日零点，不包含明日零点，精确检查午夜前的小数秒。
    with db.database(write=True) as conn:
        for stamp in [first - 1, first, today - 0.0001, today, tomorrow]:
            conn.execute("""
                INSERT INTO signups (user_id, activity_id, role_id, name, wechat, identity, school, status, applied_at)
                VALUES (1, 1, 101, '林安', 'demo', 'student', '示例大学', 'withdrawn', ?)
            """, (stamp,))

    stats = admin.get("/api/admin/stats?activityId=1").json()[0]
    assert stats["total"] == 5
    assert stats["dailyTrend"] == [
        {"date": "2023-12-28", "count": 1},
        {"date": "2023-12-29", "count": 0},
        {"date": "2023-12-30", "count": 0},
        {"date": "2023-12-31", "count": 0},
        {"date": "2024-01-01", "count": 0},
        {"date": "2024-01-02", "count": 1},
        {"date": "2024-01-03", "count": 1},
    ]


def test_daily_trend_by_activity(guest, alice, admin, monkeypatch):
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now)
    url = "/api/admin/stats"
    assert guest.get(url).status_code == 401
    assert alice.get(url).status_code == 403
    assert submit(alice, 2, 202).status_code == 201
    stats = admin.get(url).json()
    # 活动 2 有 Erin 的初始报名和 Alice 的新报名，其他活动七天均为零。
    totals = {}
    for item in stats:
        assert len(item["dailyTrend"]) == 7
        totals[item["activityId"]] = sum(day["count"] for day in item["dailyTrend"])
    assert totals == {1: 0, 2: 2, 3: 0, 4: 0}
    assert admin.get(url + "?activityId=2").json() == [stats[1]]
    assert admin.get(url + "?activityId=999").json() == []
