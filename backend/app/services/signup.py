import time

from ..dao import signup as signup_dao
from ..db import database
from .activities import activity_status, get_activity
from .common import BusinessError, iso_time
from .notification import notify_signup


def submit(activity_id, form, user_id):
    with database(write=True) as db:
        activity = get_activity(db, activity_id)
        now = time.time()
        if activity_status(activity, now) != "open":
            raise BusinessError(409, "APPLY_CLOSED", "报名已截止或活动已结束")
        role = signup_dao.find_role(db, activity_id, form.roleId)
        if not role:
            raise BusinessError(422, "INVALID_ROLE", "请选择该活动的岗位")

        # 待审核不占名额。数据库唯一索引同时拦截重复点击和跨岗位重复报名。
        signup_id = signup_dao.insert_signup(db, user_id, activity_id, form, now)
        if signup_id is None:
            raise BusinessError(409, "ACTIVE_EXISTS", "该活动已有待审核或已通过的报名")
        notify_signup(db, user_id, activity["title"], role["type"], "pending", now)
        return {"id": signup_id, "status": "pending", "appliedAt": iso_time(now)}


def my_signups(user_id):
    with database() as db:
        rows = signup_dao.list_by_user(db, user_id)
    now = time.time()
    result = []
    for row in rows:
        result.append({
            "id": row["id"], "activityId": row["activity_id"], "title": row["title"],
            "roleType": row["type"], "status": row["status"], "appliedAt": iso_time(row["applied_at"]),
            "canWithdraw": row["status"] == "pending",
            "isOpen": activity_status(row, now) == "open",
            "canWorkbench": row["status"] == "approved" and now < row["end_at"],
        })
    return result


def withdraw(signup_id, user_id):
    with database(write=True) as db:
        row = signup_dao.find_owner(db, signup_id)
        if not row:
            raise BusinessError(404, "NOT_FOUND", "报名不存在")
        if row["user_id"] != user_id:
            raise BusinessError(403, "NOT_OWNER", "只能撤回本人的报名")
        if signup_dao.withdraw_pending(db, signup_id, time.time()) != 1:
            raise BusinessError(409, "INVALID_STATE", "只能撤回待审核的报名")
        return {"id": signup_id, "status": "withdrawn"}
