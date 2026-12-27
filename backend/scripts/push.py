"""把文件中的一个活动事件按原始字节签名后推送到本地服务。"""
import hmac
import os
import sys
import time
from pathlib import Path

import httpx2

SERVER = "http://127.0.0.1:8000"


def headers(body, timestamp=None):
    secret = os.getenv("SYNC_SECRET", "dev-secret-2026").encode()
    ts = str(int(time.time()) if timestamp is None else timestamp)
    signature = hmac.digest(secret, ts.encode() + b"." + body, "sha256").hex()
    return {"Content-Type": "application/json", "X-Timestamp": ts, "X-Signature": signature}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法：python -m scripts.push 活动事件.json")
    body = Path(sys.argv[1]).read_bytes()
    response = httpx2.post(SERVER + "/sync/activities", content=body, headers=headers(body), trust_env=False)
    print(response.status_code, response.text)
    if response.status_code >= 400:
        sys.exit(1)
