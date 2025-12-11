from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.security import decode_access_token
from app.core.database import get_db
from app.models.user import User


security = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """
    Dependency to get the current authenticated user.
    Extracts the user from the JWT token in the Authorization header.
    """
    # Get token from header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={"code": 1002, "message": "未登录或Token失效", "data": None}
        )

    token = auth_header.split(" ")[1]

    # Decode token
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail={"code": 1002, "message": "Token无效或已过期", "data": None}
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=401,
            detail={"code": 1002, "message": "Token无效", "data": None}
        )

    # Get user from database
    db: Session = next(get_db())
    try:
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=401,
                detail={"code": 1002, "message": "用户不存在", "data": None}
            )
        return user
    finally:
        db.close()


def verify_resource_ownership(user: User, resource_user_id: str):
    """
    Verify that the current user owns the resource.
    Raises HTTPException if not authorized.
    """
    if user.user_id != resource_user_id:
        raise HTTPException(
            status_code=403,
            detail={"code": 1003, "message": "权限不足", "data": None}
        )
