import hashlib
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from ..dao import auth as auth_dao
from ..db import database
from .common import BusinessError

passwords = PasswordHasher()
SESSION_SECONDS = 12 * 60 * 60


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(token):
    with database() as db:
        user = auth_dao.find_session_user(db, token_hash(token), time.time())
    if not user:
        raise BusinessError(401, "LOGIN_REQUIRED", "请先登录")
    return dict(user)


def login(username, password, old_token):
    with database() as db:
        user = auth_dao.find_user(db, username)
    if not user:
        raise BusinessError(401, "BAD_LOGIN", "用户名或密码错误，请重新输入")
    try:
        passwords.verify(user["password_hash"], password)
    except VerifyMismatchError:
        raise BusinessError(401, "BAD_LOGIN", "用户名或密码错误，请重新输入")

    token = secrets.token_urlsafe(32)
    now = time.time()
    with database(write=True) as db:
        auth_dao.delete_old_sessions(db, token_hash(old_token), now)
        auth_dao.insert_session(db, token_hash(token), user["id"], now + SESSION_SECONDS)

    profile = {
        "id": user["id"],
        "username": user["username"],
        "nickname": user["nickname"],
        "role": user["role"],
    }
    return profile, token


def logout(token):
    with database(write=True) as db:
        auth_dao.delete_session(db, token_hash(token))
