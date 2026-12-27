import hmac
import os
import time

from ..dao import activities as activity_dao
from ..dao import sync as sync_dao
from ..db import database
from .common import BusinessError

SECRET = os.getenv("SYNC_SECRET", "dev-secret-2026").encode()


def verify_signature(raw, timestamp, signature):
    if not timestamp.isascii() or not timestamp.isdigit() or len(timestamp) > 12:
        raise BusinessError(401, "BAD_TIMESTAMP", "缺少或无效的时间戳")
    if abs(int(time.time()) - int(timestamp)) > 300:
        raise BusinessError(401, "BAD_TIMESTAMP", "请求时间超出 5 分钟")
    message = timestamp.encode() + b"." + raw
    expected = hmac.digest(SECRET, message, "sha256").hex()
    if not signature.isascii() or not hmac.compare_digest(expected, signature.lower()):
        raise BusinessError(401, "BAD_SIGNATURE", "签名验证失败")


def save_roles(db, activity):
    seen_ids = set()
    for role in activity.roles:
        if role.id in seen_ids:
            raise BusinessError(422, "INVALID_ROLE", "同一活动的岗位编号不能重复")
        seen_ids.add(role.id)
        old = sync_dao.find_role(db, activity.id, role.id)
        if old:
            if old["type"] != role.type:
                raise BusinessError(409, "ROLE_CHANGED", "不能更改现有岗位的类型")
            if role.capacity < old["capacity"] - old["remaining"]:
                raise BusinessError(409, "CAPACITY_TOO_SMALL", "名额不能少于已通过人数")
            sync_dao.update_capacity(db, activity.id, role)
        else:
            if sync_dao.find_role_by_type(db, activity.id, role.type):
                raise BusinessError(409, "DUPLICATE_ROLE", "该活动已经有这个类型的岗位")
            sync_dao.insert_role(db, activity.id, role)


def sync_activity(event):
    activity = event.activity
    with database(write=True) as db:
        # 先去重。即使活动已有更新版本，同一事件重试也应返回成功。
        previous = sync_dao.find_event(db, event.eventId)
        if previous:
            return {"activityId": previous["activity_id"], "version": previous["version"],
                    "created": False, "duplicate": True}

        old = activity_dao.find_activity(db, activity.id)
        version = activity.version
        if old:
            if "version" not in activity.model_fields_set:
                # 兼容原题中没有版本号的请求。
                version = old["version"] + 1
            elif version <= old["version"]:
                raise BusinessError(409, "VERSION_CONFLICT", "请使用比当前版本更高的活动版本号",
                                    {"latestVersion": old["version"]})

        sync_dao.save_activity(db, activity, version)
        save_roles(db, activity)
        sync_dao.insert_event(db, event.eventId, activity.id, time.time())
        return {"activityId": activity.id, "version": version, "created": old is None, "duplicate": False}
