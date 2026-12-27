import csv
import io
import time
from datetime import datetime, timedelta, timezone

from ..dao import admin as admin_dao
from ..db import database
from .activities import activity_status
from .common import BusinessError, iso_time
from .notification import notify_signup

BEIJING = timezone(timedelta(hours=8))


def stats(activity_id):
    now = time.time()
    today = datetime.fromtimestamp(now, BEIJING).replace(hour=0, minute=0, second=0, microsecond=0)
    first = today - timedelta(days=6)
    tomorrow = today + timedelta(days=1)
    with database() as db:
        rows = admin_dao.count_by_activity(db, activity_id)
        daily = admin_dao.count_by_day(db, activity_id, first.timestamp(), tomorrow.timestamp())

    counts = {}
    for item in daily:
        counts[(item["activity_id"], item["day"])] = item["count"]

    days = [(first + timedelta(days=i)).date().isoformat() for i in range(7)]
    result = []
    for row in rows:
        # 即使某天无人报名，也保留该日期并显示 0。
        trend = []
        for day in days:
            count = counts.get((row["id"], day), 0)
            trend.append({"date": day, "count": count})

        result.append({
            "activityId": row["id"], "title": row["title"], "status": activity_status(row, now),
            "active": row["pending"] + row["approved"], "total": row["total"],
            "pending": row["pending"], "approved": row["approved"],
            "rejected": row["rejected"], "withdrawn": row["withdrawn"],
            "dailyTrend": trend,
        })
    return result


def list_signups(activity_id, status, page, page_size):
    with database() as db:
        rows, total = admin_dao.list_signups(db, activity_id, status, page, page_size)
    items = []
    now = time.time()
    for row in rows:
        item = dict(row)
        item["appliedAt"] = iso_time(item.pop("applied_at"))
        item["ended"] = now >= item.pop("end_at")
        items.append(item)
    return {"items": items, "total": total, "page": page, "pageSize": page_size}


def csv_text(value):
    # 避免表格软件把报名信息或活动名称当成公式。
    if value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def export_signups(activity_id, status):
    with database() as db:
        rows = admin_dao.export_signups(db, activity_id, status)

    statuses = {"pending": "待审核", "approved": "已通过", "rejected": "已拒绝", "withdrawn": "已撤回"}
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["姓名", "微信号", "身份", "学校", "活动名称", "报名岗位", "报名状态", "报名时间"])
    for row in rows:
        applied_at = datetime.fromtimestamp(row["applied_at"], BEIJING)
        writer.writerow([
            csv_text(row["name"]),
            csv_text(row["wechat"]),
            "学生" if row["identity"] == "student" else "在职",
            csv_text(row["school"]),
            csv_text(row["title"]),
            "专业助教" if row["type"] == "professional" else "运营助教",
            statuses[row["status"]],
            applied_at.strftime("%Y-%m-%d %H:%M:%S"),
        ])
    return output.getvalue().encode("utf-8-sig")


def review(signup_id, reviewer_id, status):
    # 查询名额和更新审核结果必须在同一个写事务里完成。
    with database(write=True) as db:
        row = admin_dao.find_for_review(db, signup_id)
        now = time.time()
        if not row:
            raise BusinessError(404, "NOT_FOUND", "报名不存在")
        if row["status"] != "pending":
            raise BusinessError(409, "INVALID_STATE", "该报名已处理，请刷新列表")
        if now >= row["end_at"]:
            raise BusinessError(409, "ACTIVITY_ENDED", "活动已结束，不能继续审核")
        if status == "approved" and row["remaining"] <= 0:
            raise BusinessError(409, "ROLE_FULL", "该岗位名额已满，报名仍为待审核")

        changed = admin_dao.review_pending(db, signup_id, reviewer_id, status, now)
        if changed != 1:
            raise BusinessError(409, "INVALID_STATE", "该报名已处理")
        notify_signup(db, row["user_id"], row["title"], row["type"], status, now)
        return {"id": signup_id, "status": status, "reviewedAt": iso_time(now)}
