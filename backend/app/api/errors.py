from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    code: str = Field(description="错误代码，供程序判断失败原因")
    message: str = Field(description="可以直接展示给用户的错误提示")


def error_response(description: str):
    return {"model": ErrorResponse, "description": description}
