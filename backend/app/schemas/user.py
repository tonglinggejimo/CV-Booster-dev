from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any
from datetime import datetime


class UserRegisterRequest(BaseModel):
    """User registration request"""
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)
    name: Optional[str] = Field(None, max_length=100)


class UserLoginRequest(BaseModel):
    """User login request"""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """User info response"""
    user_id: str
    email: str
    name: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserLoginResponse(BaseModel):
    """Login response with token"""
    user_id: str
    email: str
    name: Optional[str] = None
    access_token: str
    expires_in: int


class TokenPayload(BaseModel):
    """JWT token payload"""
    sub: str  # user_id
    exp: Optional[int] = None
