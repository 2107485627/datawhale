from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field

from ..services import admin as admin_service
from .auth import admin
from .errors import error_response

router = APIRouter(prefix="/api/admin", tags=["管理员审核"], dependencies=[Depends(admin)], responses={
    401: error_response("请先登录"),
    403: error_response("无管理员权限或请求来源不匹配"),
    422: error_response("请检查编号、报名状态或分页参数"),
})
Status = Literal["pending", "approved", "rejected", "withdrawn"]


class DailyPoint(BaseModel):
    date: str = Field(description="北京时间的日期，格式为 YYYY-MM-DD", examples=["2027-01-10"])
    count: int = Field(ge=0, description="当天成功提交的报名次数，包含后来撤回或被拒绝的记录")


class ActivityStats(BaseModel):
    activityId: int = Field(description="活动编号")
    title: str = Field(description="活动名称")
    status: Literal["open", "closed", "ended"] = Field(description="活动状态，报名中、已截止或已结束")
    active: int = Field(description="有效报名数，等于待审核数加已通过数")
    total: int = Field(description="所有报名记录数，包含已拒绝和已撤回")
    pending: int = Field(description="待审核数")
    approved: int = Field(description="已通过数")
    rejected: int = Field(description="已拒绝数")
    withdrawn: int = Field(description="已撤回数")
    dailyTrend: list[DailyPoint] = Field(
        min_length=7, max_length=7, description="含今天在内的近 7 天，日期从早到晚，无报名时为 0"
    )


class AdminSignup(BaseModel):
    id: int = Field(description="报名记录编号")
    name: str = Field(description="报名人姓名")
    wechat: str = Field(description="微信号")
    identity: Literal["student", "employed"] = Field(description="学生或在职")
    school: str = Field(description="学校名称")
    status: Status = Field(description="报名状态，待审核、已通过、已拒绝或已撤回")
    username: str = Field(description="报名人的登录账号")
    activityId: int = Field(description="活动编号")
    title: str = Field(description="活动名称")
    roleType: Literal["professional", "operations"] = Field(description="报名岗位，专业助教或运营助教")
    remaining: int = Field(description="该岗位剩余名额")
    appliedAt: str = Field(description="报名时间（UTC）", examples=["2027-01-10T08:30:00+00:00"])
    ended: bool = Field(description="活动是否已结束，结束后不能继续审核")


class SignupPage(BaseModel):
    items: list[AdminSignup] = Field(description="当前页的报名记录")
    total: int = Field(description="符合筛选条件的记录总数，包含所有页")
    page: int = Field(description="当前页码，从 1 开始")
    pageSize: int = Field(description="每页最多显示的记录数")


class ReviewResult(BaseModel):
    id: int = Field(description="报名记录编号")
    status: Literal["approved", "rejected"] = Field(description="审核结果，已通过或已拒绝")
    reviewedAt: str = Field(description="审核时间（UTC）", examples=["2027-01-10T09:00:00+00:00"])


def review_example(status: str):
    # 两个接口共用响应模型，分别展示通过和拒绝的返回值。
    example = {"id": 2, "status": status, "reviewedAt": "2027-01-10T09:00:00+00:00"}
    return {"content": {"application/json": {"example": example}}}


@router.get("/stats", response_model=list[ActivityStats])
def stats(activityId: int | None = None):
    return admin_service.stats(activityId)


@router.get("/applications", response_model=SignupPage)
def list_signups(activityId: int | None = None, status: Status | None = None,
                 page: int = Query(1, ge=1, le=1000000), pageSize: int = Query(5, ge=1, le=100)):
    return admin_service.list_signups(activityId, status, page, pageSize)


@router.get("/applications/export", response_class=Response, responses={
    200: {
        "description": "下载 signups.csv，包含所有符合条件的记录，报名时间按北京时间展示",
        "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
    },
})
def export_signups(activityId: int | None = None, status: Status | None = None):
    """导出符合活动和状态筛选条件的全部报名记录。"""
    return Response(
        content=admin_service.export_signups(activityId, status),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="signups.csv"'},
    )


@router.post("/applications/{signup_id}/approve", response_model=ReviewResult, responses={
    200: review_example("approved"),
    404: error_response("报名记录不存在"),
    409: error_response("报名已处理、活动已结束或岗位名额已满"),
})
def approve(signup_id: int, user=Depends(admin)):
    return admin_service.review(signup_id, user["id"], "approved")


@router.post("/applications/{signup_id}/reject", response_model=ReviewResult, responses={
    200: review_example("rejected"),
    404: error_response("报名记录不存在"),
    409: error_response("报名已处理或活动已结束"),
})
def reject(signup_id: int, user=Depends(admin)):
    return admin_service.review(signup_id, user["id"], "rejected")
