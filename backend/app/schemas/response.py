from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel

T = TypeVar("T")


class ResponseBase(BaseModel, Generic[T]):
    """Unified API response structure"""
    code: int = 0
    message: str = "ok"
    data: Optional[T] = None


class ErrorResponse(BaseModel):
    """Error response structure"""
    code: int
    message: str
    data: Optional[Any] = None


# Common error codes
class ErrorCode:
    SUCCESS = 0
    VALIDATION_ERROR = 1001
    UNAUTHORIZED = 1002
    FORBIDDEN = 1003
    VERSION_CONFLICT = 1004
    NOT_FOUND = 2001
    LLM_ERROR = 3001
    SERVER_ERROR = 5000


def success_response(data: Any = None, message: str = "ok") -> dict:
    """Create a success response"""
    return {"code": 0, "message": message, "data": data}


def error_response(code: int, message: str, data: Any = None) -> dict:
    """Create an error response"""
    return {"code": code, "message": message, "data": data}
