from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..services import notification as notification_service
from .auth import learner
from .errors import error_response

router = APIRouter(prefix="/api/notifications", tags=["站内通知"], responses={
    401: error_response("请先登录"),
    403: error_response("无学习者权限或请求来源不匹配"),
})


class Notification(BaseModel):
    id: int = Field(description="通知编号")
    title: str = Field(description="通知标题")
    content: str = Field(description="通知内容")
    isRead: bool = Field(description="是否已读")
    createdAt: str = Field(description="通知时间（UTC）", examples=["2027-01-10T09:00:00+00:00"])


@router.get("", response_model=list[Notification])
def list_notifications(user=Depends(learner)):
    return notification_service.list_notifications(user["id"])


@router.post("/read", status_code=204, response_description="当前用户的通知已全部标记为已读，无响应正文")
def mark_all_read(user=Depends(learner)):
    notification_service.mark_all_read(user["id"])
