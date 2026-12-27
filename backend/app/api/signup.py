from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from ..services import signup as signup_service
from .auth import learner
from .errors import error_response

router = APIRouter(prefix="/api", tags=["学习者报名"], responses={
    401: error_response("请先登录"),
    403: error_response("无学习者权限或请求来源不匹配"),
})


class SignupForm(BaseModel, extra="forbid"):
    roleId: int = Field(strict=True, gt=0, le=9007199254740991)
    name: str = Field(min_length=1, max_length=20)
    wechat: str = Field(min_length=1, max_length=50)
    identity: Literal["student", "employed"]
    school: str = Field(min_length=1, max_length=50)

    @field_validator("name", "wechat", "school", mode="before")
    @classmethod
    def clean_text(cls, value):
        if not isinstance(value, str) or "\n" in value or "\r" in value:
            raise ValueError("请填写单行文字")
        return value.strip()


class SignupResult(BaseModel):
    id: int = Field(description="新建的报名记录编号")
    status: Literal["pending"] = Field(description="提交成功后等待管理员审核")
    appliedAt: str = Field(description="报名时间（UTC）", examples=["2027-01-10T08:30:00+00:00"])


class MySignup(BaseModel):
    id: int = Field(description="报名记录编号")
    activityId: int = Field(description="活动编号")
    title: str = Field(description="活动名称")
    roleType: Literal["professional", "operations"] = Field(description="报名岗位，专业助教或运营助教")
    status: Literal["pending", "approved", "rejected", "withdrawn"] = Field(
        description="待审核、已通过、已拒绝或已撤回"
    )
    appliedAt: str = Field(description="报名时间（UTC）", examples=["2027-01-10T08:30:00+00:00"])
    canWithdraw: bool = Field(description="本人是否可以撤回这条报名")
    isOpen: bool = Field(description="活动是否仍在接受报名")
    canWorkbench: bool = Field(description="是否已通过审核且活动尚未结束，可进入助教平台")


class WithdrawResult(BaseModel):
    id: int = Field(description="撤回的报名记录编号")
    status: Literal["withdrawn"] = Field(description="报名已撤回")


@router.post(
    "/activities/{activity_id}/applications",
    status_code=201,
    response_model=SignupResult,
    responses={
        404: error_response("活动不存在"),
        409: error_response("报名已截止、活动已结束或已有有效报名"),
        422: error_response("报名表单格式错误或岗位不属于该活动"),
    },
)
def submit(activity_id: int, form: SignupForm, user=Depends(learner)):
    return signup_service.submit(activity_id, form, user["id"])


@router.get("/me/applications", response_model=list[MySignup])
def my_signups(user=Depends(learner)):
    return signup_service.my_signups(user["id"])


@router.post("/applications/{signup_id}/withdraw", response_model=WithdrawResult, responses={
    403: error_response("仅学习者本人可撤回，请检查账号与请求来源"),
    404: error_response("报名记录不存在"),
    409: error_response("只能撤回待审核的报名"),
    422: error_response("报名编号格式错误"),
})
def withdraw(signup_id: int, user=Depends(learner)):
    return signup_service.withdraw(signup_id, user["id"])
