from datetime import datetime, timezone


class BusinessError(Exception):
    """业务层说明错误原因，由 FastAPI 统一转换为原有的错误响应。"""

    def __init__(self, status, code, message, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.details = details or {}


def iso_time(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
