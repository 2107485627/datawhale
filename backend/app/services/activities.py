import time

from ..dao import activities as activity_dao
from ..db import database
from .common import BusinessError, iso_time


def activity_status(activity, now):
    if now >= activity["end_at"]:
        return "ended"
    if now >= activity["apply_deadline"]:
        return "closed"
    return "open"


def get_activity(db, activity_id):
    activity = activity_dao.find_activity(db, activity_id)
    if not activity:
        raise BusinessError(404, "NOT_FOUND", "活动不存在")
    return activity


def activity_info(db, activity, now):
    roles = activity_dao.list_roles(db, activity["id"])
    return {
        "id": activity["id"],
        "title": activity["title"],
        "version": activity["version"],
        "applyDeadline": iso_time(activity["apply_deadline"]),
        "startAt": iso_time(activity["start_at"]),
        "endAt": iso_time(activity["end_at"]),
        "status": activity_status(activity, now),
        "roles": [dict(role) for role in roles],
    }


def list_activities():
    with database() as db:
        now = time.time()
        rows = activity_dao.list_open(db, now)
        return [activity_info(db, row, now) for row in rows]


def detail(activity_id):
    with database() as db:
        return activity_info(db, get_activity(db, activity_id), time.time())


def workbench(activity_id, user_id):
    # 每次请求按当前活动的通过记录和最新结束时间检查权限。
    with database() as db:
        row = activity_dao.find_workbench(db, user_id, activity_id, time.time())
        if not row:
            raise BusinessError(403, "NO_ACCESS", "你没有该活动的助教权限，或活动已结束")
        return dict(row)
