import hashlib
from typing import Literal

from fastapi import APIRouter, Depends, Header, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..services import activities as activity_service
from .auth import current_user
from .errors import error_response

router = APIRouter(prefix="/api/activities", tags=["招募活动"])


class RoleInfo(BaseModel):
    id: int = Field(description="岗位编号")
    type: Literal["professional", "operations"] = Field(description="专业助教或运营助教")
    capacity: int = Field(description="岗位总名额")
    remaining: int = Field(description="剩余名额，只有已通过的报名占用名额")


class ActivityInfo(BaseModel):
    id: int = Field(description="活动编号")
    title: str = Field(description="活动名称")
    version: int = Field(description="活动当前的同步版本号")
    applyDeadline: str = Field(description="报名截止时间（UTC）", examples=["2027-01-23T15:59:59+00:00"])
    startAt: str = Field(description="开始时间（UTC）", examples=["2027-02-02T12:00:00+00:00"])
    endAt: str = Field(description="结束时间（UTC）", examples=["2027-03-04T15:59:59+00:00"])
    status: Literal["open", "closed", "ended"] = Field(description="报名中、已截止或已结束")
    roles: list[RoleInfo] = Field(description="该活动的助教岗位和名额")


class WorkbenchInfo(BaseModel):
    activityId: int = Field(description="活动编号")
    title: str = Field(description="活动名称")
    roleType: Literal["professional", "operations"] = Field(description="当前用户已通过审核的助教岗位")


cache_headers = {
    "ETag": {"description": "下次请求时可填入 If-None-Match", "schema": {"type": "string"}},
    "Cache-Control": {"description": "允许浏览器保存，每次使用前需验证", "schema": {"type": "string"}},
}


@router.get("", response_model=list[ActivityInfo], responses={
    200: {"description": "正在报名的活动列表", "headers": cache_headers},
    304: {"description": "活动列表未变化，沿用浏览器缓存，无响应正文", "headers": cache_headers},
    422: error_response("请求参数格式错误"),
})
def list_activities(if_none_match: str = Header("", alias="If-None-Match")):
    # 直接返回 JSONResponse 时，先按响应模型校验，再用实际返回的字节计算 ETag。
    activities = activity_service.list_activities()
    response = JSONResponse([ActivityInfo(**item).model_dump() for item in activities])
    etag = '"' + hashlib.sha256(response.body).hexdigest() + '"'
    headers = {"ETag": etag, "Cache-Control": "private, no-cache"}

    # 浏览器可以同时发送多个标签。GET 请求允许弱匹配。
    for tag in if_none_match.split(","):
        if tag.strip() in (etag, "W/" + etag, "*"):
            return Response(status_code=304, headers=headers)

    response.headers.update(headers)
    return response


@router.get("/{activity_id}", response_model=ActivityInfo, responses={
    404: error_response("活动不存在"),
    422: error_response("活动编号格式错误"),
})
def detail(activity_id: int):
    return activity_service.detail(activity_id)


@router.get("/{activity_id}/workbench", response_model=WorkbenchInfo, responses={
    401: error_response("请先登录"),
    403: error_response("未获得该活动的助教权限或活动已结束"),
    422: error_response("活动编号格式错误"),
})
def workbench(activity_id: int, user=Depends(current_user)):
    return activity_service.workbench(activity_id, user["id"])
