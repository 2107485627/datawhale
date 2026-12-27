from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from ..services import auth as auth_service
from ..services.common import BusinessError
from .errors import error_response

router = APIRouter(prefix="/api/auth", tags=["登录"])


class LoginForm(BaseModel, extra="forbid"):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserProfile(BaseModel):
    id: int = Field(description="用户编号")
    username: str = Field(description="登录账号")
    nickname: str = Field(description="用户昵称")
    role: Literal["learner", "admin"] = Field(description="账号角色，学习者或管理员")


def current_user(request: Request):
    return auth_service.current_user(request.cookies.get("session", ""))


def learner(user=Depends(current_user)):
    if user["role"] != "learner":
        raise BusinessError(403, "LEARNER_ONLY", "仅学习者可操作")
    return user


def admin(user=Depends(current_user)):
    if user["role"] != "admin":
        raise BusinessError(403, "ADMIN_ONLY", "仅管理员可操作")
    return user


@router.post("/login", response_model=UserProfile, responses={
    401: error_response("用户名或密码错误"),
    403: error_response("请求来源不匹配"),
    422: error_response("登录表单格式错误"),
})
def login(form: LoginForm, request: Request, response: Response):
    old_token = request.cookies.get("session", "")
    user, token = auth_service.login(form.username, form.password, old_token)
    response.set_cookie("session", token, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https", max_age=auth_service.SESSION_SECONDS)
    return user


@router.get("/me", response_model=UserProfile, responses={401: error_response("请先登录")})
def me(user=Depends(current_user)):
    return user


@router.post("/logout", status_code=204, response_description="退出成功，无响应正文", responses={
    401: error_response("请先登录"),
    403: error_response("请求来源不匹配"),
})
def logout(request: Request, response: Response, user=Depends(current_user)):
    auth_service.logout(request.cookies["session"])
    response.delete_cookie("session")
