from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..api.deps import get_current_user, get_db
from ..models.schemas import User

router = APIRouter(prefix="/api/user", tags=["user"])


@router.get("/me", response_model=User)
def read_current_user(current_user=Depends(get_current_user)):
    return User(
        user_id=current_user.user_id,
        email=current_user.email,
        name=current_user.name,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )
