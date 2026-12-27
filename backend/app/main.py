import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .api import activities, admin, auth, notification, signup, sync
from .api.errors import error_response
from .db import init_db
from .services.common import BusinessError


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(
    title="Datawhale 助教招募",
    lifespan=lifespan,
    responses={503: error_response("数据库繁忙，请稍后重试")},
)
app.include_router(auth.router)
app.include_router(activities.router)
app.include_router(signup.router)
app.include_router(notification.router)
app.include_router(admin.router)
app.include_router(sync.router)


@app.middleware("http")
async def check_origin(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return JSONResponse({"code": "BAD_ORIGIN", "message": "请求来源不匹配"}, status_code=403)
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(BusinessError)
async def api_error(request, error):
    data = {"code": error.code, "message": str(error)}
    data.update(error.details)
    return JSONResponse(data, status_code=error.status)


@app.exception_handler(RequestValidationError)
async def form_error(request, error):
    # 只返回错误字段和说明，不回显用户输入、密码或完整表单。
    field = str(error.errors()[0]["loc"][-1])
    messages = {
        "name": "姓名应为 1 至 20 字的单行文字",
        "wechat": "微信号应为 1 至 50 字的单行文字",
        "identity": "请选择学生或在职",
        "school": "学校应为 1 至 50 字的单行文字",
        "roleId": "请选择报名岗位",
    }
    message = messages.get(field, "请检查提交的字段及格式")
    return JSONResponse({"code": "INVALID_INPUT", "message": message}, status_code=422)


@app.exception_handler(sqlite3.OperationalError)
async def database_error(request, error):
    if error.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        return JSONResponse({"code": "BUSY", "message": "系统繁忙，请重试"}, status_code=503)
    raise error
