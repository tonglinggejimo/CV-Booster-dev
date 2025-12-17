from fastapi import APIRouter, Depends, HTTPException, Query, File, UploadFile
from sqlalchemy.orm import Session
from typing import Optional
from app.core.database import get_db
from app.models.user import User
from app.models.resume import ResumeProfile, ResumeDocument
from app.schemas import (
    ResumeProfileCreate, ResumeProfileUpdate, ResumeProfileResponse,
    ResumeProfileListItem, ResumeProfileListResponse,
    success_response, error_response, ErrorCode
)
from app.api.deps import get_current_user, verify_resource_ownership
from app.services.file_service import file_service

router = APIRouter()


@router.get("/profiles")
async def list_profiles(
    page: int = Query(1, ge=1),
    pageSize: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all resume profiles for the current user.
    """
    # Query profiles
    query = db.query(ResumeProfile).filter(ResumeProfile.user_id == current_user.user_id)
    total = query.count()

    profiles = query.order_by(ResumeProfile.updated_at.desc()).offset(
        (page - 1) * pageSize
    ).limit(pageSize).all()

    # Build response
    profile_list = [
        {
            "profile_id": p.profile_id,
            "title": p.title,
            "language": p.language,
            "target_position": p.target_position,
            "updated_at": p.updated_at.isoformat() if p.updated_at else None
        }
        for p in profiles
    ]

    return success_response({
        "list": profile_list,
        "total": total,
        "page": page,
        "pageSize": pageSize
    })


@router.get("/profiles/{profile_id}")
async def get_profile(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific resume profile by ID.
    """
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    return success_response(profile.to_dict())


@router.post("/profiles")
async def create_profile(
    request: ResumeProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new resume profile.
    """
    profile = ResumeProfile(
        user_id=current_user.user_id,
        title=request.title,
        language=request.language,
        target_position=request.target_position,
        target_industry=request.target_industry,
        basic_info=request.basic_info,
        summary=request.summary,
        education_list=request.education_list,
        experience_list=request.experience_list,
        project_list=request.project_list,
        skill_list=request.skill_list,
        certificate_list=request.certificate_list,
        achievement_list=request.achievement_list,
        extra_sections=request.extra_sections
    )

    db.add(profile)
    db.commit()
    db.refresh(profile)

    return success_response({"profile_id": profile.profile_id})


@router.put("/profiles/{profile_id}")
async def update_profile(
    profile_id: str,
    request: ResumeProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update an existing resume profile.
    Supports partial updates and optimistic locking with version field.
    """
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    # Check version for optimistic locking
    if request.version is not None and request.version != profile.version:
        return error_response(ErrorCode.VERSION_CONFLICT, "版本冲突，请刷新后重试")

    # Update fields if provided
    update_data = request.model_dump(exclude_unset=True, exclude={'version'})
    for field, value in update_data.items():
        if value is not None:
            setattr(profile, field, value)

    # Increment version
    profile.version += 1

    db.commit()
    db.refresh(profile)

    return success_response({
        "profile_id": profile.profile_id,
        "version": profile.version
    })


@router.delete("/profiles/{profile_id}")
async def delete_profile(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a resume profile.
    """
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    db.delete(profile)
    db.commit()

    return success_response({})


@router.get("/profiles/{profile_id}/docs")
async def list_profile_documents(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all documents generated for a resume profile.
    """
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    documents = db.query(ResumeDocument).filter(
        ResumeDocument.profile_id == profile_id
    ).order_by(ResumeDocument.created_at.desc()).all()

    doc_list = [
        {
            "doc_id": doc.doc_id,
            "template_id": doc.template_id,
            "status": doc.status.value,
            "created_at": doc.created_at.isoformat() if doc.created_at else None
        }
        for doc in documents
    ]

    return success_response({
        "list": doc_list,
        "total": len(doc_list)
    })


@router.post("/profiles/{profile_id}/avatar")
async def upload_avatar(
    profile_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload avatar image for a resume profile.
    Accepts JPG/PNG images, max 2MB.
    """
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    # Upload file using file service
    result = await file_service.upload_avatar(
        user_id=current_user.user_id,
        profile_id=profile_id,
        file=file
    )

    if not result.get("success"):
        return error_response(ErrorCode.VALIDATION_ERROR, result.get("error", "上传失败"))

    # Update profile with avatar URL
    basic_info = profile.basic_info or {}
    basic_info["avatar_url"] = result["avatar_url"]
    profile.basic_info = basic_info
    profile.version += 1

    db.commit()
    db.refresh(profile)

    return success_response({
        "avatar_url": result["avatar_url"],
        "version": profile.version
    })


@router.delete("/profiles/{profile_id}/avatar")
async def delete_avatar(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete avatar image for a resume profile.
    """
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    # Get current avatar URL
    basic_info = profile.basic_info or {}
    avatar_url = basic_info.get("avatar_url")

    if avatar_url:
        # Delete file
        file_service.delete_avatar(current_user.user_id, avatar_url)

        # Update profile - clear both url and base64
        basic_info["avatar_url"] = None
        basic_info["avatar_base64"] = None
        profile.basic_info = basic_info
        profile.version += 1

        # Force SQLAlchemy to detect the change in JSON field
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(profile, "basic_info")

        db.commit()
        db.refresh(profile)

    return success_response({
        "version": profile.version
    })
