from typing import Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import AwareDatetime, BaseModel, Field, ValidationError, field_validator

from ..services import sync as sync_service
from ..services.common import BusinessError
from .errors import ErrorResponse, error_response

router = APIRouter(tags=["外部活动同步"])


class Role(BaseModel):
    id: int = Field(gt=0, le=9007199254740991, strict=True)
    type: Literal["professional", "operations"]
    capacity: int = Field(ge=0, le=9007199254740991, strict=True)


class Activity(BaseModel):
    id: int = Field(gt=0, le=9007199254740991, strict=True)
    title: str = Field(min_length=1, max_length=200)
    version: int = Field(default=1, gt=0, le=9007199254740991, strict=True)
    applyDeadline: AwareDatetime
    startAt: AwareDatetime
    endAt: AwareDatetime
    roles: list[Role] = Field(min_length=1, max_length=2)

    @field_validator("applyDeadline", "startAt", "endAt", mode="before")
    @classmethod
    def check_time(cls, value):
        if not isinstance(value, str) or "T" not in value:
            raise ValueError("时间应为带时区的 ISO 8601 字符串")
        return value


class SyncEvent(BaseModel):
    eventId: str = Field(min_length=1, max_length=128)
    activity: Activity


class SyncResult(BaseModel):
    activityId: int = Field(description="活动编号")
    version: int = Field(description="该活动当前的同步版本号")
    created: bool = Field(description="本次请求是否创建了新活动")
    duplicate: bool = Field(description="该事件是否已处理过，重复事件不会再次写入")


class SyncConflict(ErrorResponse):
    latestVersion: int | None = Field(default=None, description="仅版本冲突时返回的当前活动版本号")


async def signed_event(request: Request, x_timestamp: str = Header(""), x_signature: str = Header("")):
    # 签名必须基于发送方的原始字节，不能把 JSON 解析后重新序列化。
    raw = await request.body()
    sync_service.verify_signature(raw, x_timestamp, x_signature)
    try:
        event = SyncEvent.model_validate_json(raw)
    except ValidationError:
        raise BusinessError(422, "INVALID_EVENT", "请检查事件、版本号、活动时间、岗位类型和名额")
    event.activity.title = event.activity.title.strip()
    if not event.eventId.strip() or not event.activity.title:
        raise BusinessError(422, "INVALID_EVENT", "事件编号和活动名称不能为空")
    return event


example = {
    "eventId": "evt-0001",
    "activity": {
        "id": 5, "title": "Python 入门", "version": 1,
        "applyDeadline": "2027-01-23T23:59:59+08:00",
        "startAt": "2027-02-02T20:00:00+08:00", "endAt": "2027-03-04T23:59:59+08:00",
        "roles": [{"id": 501, "type": "professional", "capacity": 2}],
    },
}


@router.post("/sync/activities", response_model=SyncResult, openapi_extra={
    "requestBody": {"required": True, "content": {"application/json": {"example": example}}}
}, responses={
    401: error_response("签名或时间戳无效"),
    409: {"model": SyncConflict, "description": "岗位变更冲突或活动版本冲突"},
    422: error_response("同步事件格式错误或岗位编号重复"),
})
def sync_activity(event: SyncEvent = Depends(signed_event)):
    """同一个 eventId 仅生效一次。更新时换用新的 eventId，并提高 activity.version。

    版本号为正整数。新事件的版本号小于或等于当前版本时返回 409。
    省略版本号时，首次创建使用 1，更新时由服务端加 1。
    """
    return sync_service.sync_activity(event)
