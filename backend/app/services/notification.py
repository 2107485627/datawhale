from ..dao import notification as notification_dao
from ..db import database
from .common import iso_time


def notify_signup(db, user_id, activity_title, role_type, status, now):
    # 使用报名或审核的同一笔事务，操作失败时通知也会回滚。
    role = "专业助教" if role_type == "professional" else "运营助教"
    if status == "pending":
        title = "报名成功"
        content = f"你已报名「{activity_title}」的{role}，请等待管理员审核。"
    elif status == "approved":
        title = "报名审核通过"
        content = f"你已成为「{activity_title}」的{role}，可从「我的报名」进入助教平台。"
    else:
        title = "报名审核未通过"
        content = f"你在「{activity_title}」的{role}报名未通过审核。"
    notification_dao.insert_notification(db, user_id, title, content, now)


def list_notifications(user_id):
    with database() as db:
        rows = notification_dao.list_by_user(db, user_id)
    result = []
    for row in rows:
        result.append({
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "isRead": bool(row["is_read"]),
            "createdAt": iso_time(row["created_at"]),
        })
    return result


def mark_all_read(user_id):
    with database(write=True) as db:
        notification_dao.mark_all_read(db, user_id)
