from fastapi import APIRouter, Depends, Query, Body
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.user import User
from app.models.template import Template, TemplateStatus
from app.models.resume import ResumeProfile, ResumeDocument
from app.schemas import (
    TemplateResponse, TemplateListResponse,
    GenerateDocumentRequest, GenerateDocumentResponse,
    success_response, error_response, ErrorCode
)
from app.api.deps import get_current_user, verify_resource_ownership
from app.services.template_service import TemplateService
from app.services.file_service import file_service

router = APIRouter()


@router.get("/list")
async def list_templates(
    language: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    List all available templates.
    Supports filtering by language and tag.
    """
    query = db.query(Template).filter(Template.status == TemplateStatus.ONLINE)

    if language:
        query = query.filter(
            (Template.supported_language == language) |
            (Template.supported_language == "multi")
        )

    templates = query.all()

    # Filter by tag if provided
    if tag:
        templates = [t for t in templates if tag in (t.tags or [])]

    template_list = [t.to_dict() for t in templates]

    return success_response({
        "list": template_list,
        "total": len(template_list)
    })


@router.get("/{template_id}")
async def get_template(
    template_id: str,
    db: Session = Depends(get_db)
):
    """
    Get template details by ID.
    """
    template = db.query(Template).filter(
        Template.template_id == template_id
    ).first()

    if not template:
        return error_response(ErrorCode.NOT_FOUND, "模板不存在")

    return success_response(template.to_dict())


# Document generation endpoints
document_router = APIRouter()


@document_router.post("/generate")
async def generate_document(
    request: GenerateDocumentRequest = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate a resume document using specified template.
    """
    # Get profile
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == request.profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    # Get template
    template = db.query(Template).filter(
        Template.template_id == request.template_id
    ).first()

    if not template:
        return error_response(ErrorCode.NOT_FOUND, "模板不存在")

    # Render document using template service
    template_service = TemplateService()
    render_result = await template_service.render_resume(
        template_id=request.template_id,
        profile_data=profile.to_dict(),
        options=request.options
    )

    if not render_result.get("success"):
        return error_response(
            ErrorCode.SERVER_ERROR,
            render_result.get("error_message", "渲染失败")
        )

    # Create document record
    document = ResumeDocument(
        profile_id=profile.profile_id,
        user_id=current_user.user_id,
        template_id=request.template_id,
        render_data={
            "html": render_result.get("data", {}).get("html", ""),
            "meta": render_result.get("data", {}).get("meta", {})
        },
        export_meta=request.options or {}
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return success_response({
        "doc_id": document.doc_id,
        "preview_html": render_result.get("data", {}).get("html", "")
    })


@document_router.get("/doc/{doc_id}")
async def get_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get document details by ID.
    """
    document = db.query(ResumeDocument).filter(
        ResumeDocument.doc_id == doc_id
    ).first()

    if not document:
        return error_response(ErrorCode.NOT_FOUND, "文档不存在")

    verify_resource_ownership(current_user, document.user_id)

    return success_response({
        "doc_id": document.doc_id,
        "profile_id": document.profile_id,
        "template_id": document.template_id,
        "status": document.status.value,
        "render_data": document.render_data,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "updated_at": document.updated_at.isoformat() if document.updated_at else None
    })


@document_router.get("/doc/{doc_id}/export")
async def export_document(
    doc_id: str,
    format: str = Query("pdf"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Export document to PDF.
    """
    document = db.query(ResumeDocument).filter(
        ResumeDocument.doc_id == doc_id
    ).first()

    if not document:
        return error_response(ErrorCode.NOT_FOUND, "文档不存在")

    verify_resource_ownership(current_user, document.user_id)

    if format != "pdf":
        return error_response(ErrorCode.VALIDATION_ERROR, "仅支持PDF格式")

    # Get HTML from render_data
    html = document.render_data.get("html", "")
    if not html:
        return error_response(ErrorCode.SERVER_ERROR, "文档内容为空")

    # Export to PDF
    template_service = TemplateService()
    export_result = await template_service.export_pdf(
        html=html,
        options=document.export_meta
    )

    if not export_result.get("success"):
        return error_response(
            ErrorCode.SERVER_ERROR,
            export_result.get("error_message", "导出失败")
        )

    # Return PDF URL or base64
    return success_response(export_result.get("data"))


# Request model for cropped avatar upload
class CroppedAvatarRequest(BaseModel):
    image_data: str  # Base64 encoded image data


@document_router.post("/profiles/{profile_id}/avatar/cropped")
async def upload_cropped_avatar(
    profile_id: str,
    request: CroppedAvatarRequest = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a cropped avatar image from base64 data.
    This endpoint is used after the user crops their image in the frontend.
    Stores both the file URL and base64 data in basic_info.
    """
    import logging
    logger = logging.getLogger(__name__)

    logger.info(f"[Avatar Upload] Starting for profile: {profile_id}")

    # Get profile
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        logger.error(f"[Avatar Upload] Profile not found: {profile_id}")
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    logger.info(f"[Avatar Upload] Current basic_info keys: {list((profile.basic_info or {}).keys())}")

    # Upload cropped image using file service
    result = file_service.upload_cropped_avatar(
        user_id=current_user.user_id,
        profile_id=profile_id,
        image_data=request.image_data
    )

    if not result.get("success"):
        logger.error(f"[Avatar Upload] File service error: {result.get('error')}")
        return error_response(ErrorCode.VALIDATION_ERROR, result.get("error", "上传失败"))

    logger.info(f"[Avatar Upload] File saved to: {result.get('avatar_url')}")

    # Update profile with avatar URL and base64 data
    # Create a new dict to ensure SQLAlchemy detects the change
    basic_info = dict(profile.basic_info or {})
    basic_info["avatar_url"] = result["avatar_url"]
    basic_info["avatar_base64"] = result["avatar_base64"]  # Store base64 for direct rendering

    logger.info(f"[Avatar Upload] New basic_info keys: {list(basic_info.keys())}")
    logger.info(f"[Avatar Upload] avatar_base64 length: {len(basic_info.get('avatar_base64', ''))}")

    # Assign the new dict to trigger SQLAlchemy change detection
    profile.basic_info = basic_info
    profile.version += 1

    # Force SQLAlchemy to detect the change in JSON field
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(profile, "basic_info")

    try:
        db.commit()
        logger.info(f"[Avatar Upload] Database commit successful")
    except Exception as e:
        logger.error(f"[Avatar Upload] Database commit failed: {e}")
        db.rollback()
        return error_response(ErrorCode.SERVER_ERROR, f"数据库保存失败: {str(e)}")

    db.refresh(profile)

    # Verify the save worked
    logger.info(f"[Avatar Upload] After refresh, basic_info keys: {list((profile.basic_info or {}).keys())}")
    logger.info(f"[Avatar Upload] avatar_url in DB: {'avatar_url' in (profile.basic_info or {})}")

    return success_response({
        "avatar_url": result["avatar_url"],
        "avatar_base64": result["avatar_base64"],
        "version": profile.version
    })
