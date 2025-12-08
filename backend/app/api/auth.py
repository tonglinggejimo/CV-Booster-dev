from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import timedelta
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.config import settings
from app.models.user import User
from app.schemas import (
    UserRegisterRequest, UserLoginRequest, UserResponse,
    UserLoginResponse, success_response, error_response, ErrorCode
)
from app.api.deps import get_current_user

router = APIRouter()


@router.post("/register")
async def register(request: UserRegisterRequest, db: Session = Depends(get_db)):
    """
    Register a new user account.
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        return error_response(ErrorCode.VALIDATION_ERROR, "该邮箱已被注册")

    # Create new user
    user = User(
        email=request.email,
        password_hash=get_password_hash(request.password),
        name=request.name
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return success_response({
        "user_id": user.user_id,
        "email": user.email,
        "name": user.name
    })


@router.post("/login")
async def login(request: UserLoginRequest, db: Session = Depends(get_db)):
    """
    Login and get access token.
    """
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        return error_response(ErrorCode.VALIDATION_ERROR, "邮箱或密码错误")

    # Verify password
    if not verify_password(request.password, user.password_hash):
        return error_response(ErrorCode.VALIDATION_ERROR, "邮箱或密码错误")

    # Create access token
    access_token = create_access_token(
        data={"sub": user.user_id},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    return success_response({
        "user_id": user.user_id,
        "email": user.email,
        "name": user.name,
        "access_token": access_token,
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    })


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """
    Get current logged-in user information.
    """
    return success_response({
        "user_id": current_user.user_id,
        "email": current_user.email,
        "name": current_user.name,
        "preferences": current_user.preferences,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None
    })
