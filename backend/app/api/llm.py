from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
import uuid
from app.core.database import get_db
from app.core.logging import get_logger
from app.models.user import User
from app.models.resume import ResumeProfile
from app.models.llm_session import LLMInteractionSession, SessionStatus
from app.schemas import (
    ResumeIntakeRequest, ResumeIntakeResponse,
    ResumeAnswerRequest, ResumeAnswerResponse,
    SessionCommitRequest, SessionCommitResponse,
    success_response, error_response, ErrorCode
)
from app.api.deps import get_current_user, verify_resource_ownership
from app.services.llm_service import LLMService

router = APIRouter()
logger = get_logger(__name__)


@router.post("/intake")
async def resume_intake(
    intake_data: ResumeIntakeRequest = Body(..., embed=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submit raw resume text for LLM extraction.
    Creates a new LLM interaction session.
    """
    logger.info(f"[Intake] User {current_user.user_id} starting resume intake")
    logger.debug(f"[Intake] raw_text length: {len(intake_data.raw_text)}, language: {intake_data.language}")

    # If profile_id provided, verify ownership
    if intake_data.profile_id:
        profile = db.query(ResumeProfile).filter(
            ResumeProfile.profile_id == intake_data.profile_id
        ).first()
        if profile:
            verify_resource_ownership(current_user, profile.user_id)
            logger.debug(f"[Intake] Updating existing profile: {intake_data.profile_id}")

    # Create LLM session
    session = LLMInteractionSession(
        user_id=current_user.user_id,
        profile_id=intake_data.profile_id,
        raw_input_text=intake_data.raw_text,
        language=intake_data.language,
        target_position=intake_data.target_position,
        target_industry=intake_data.target_industry
    )

    db.add(session)
    db.commit()
    db.refresh(session)
    logger.info(f"[Intake] Created session: {session.session_id}")

    # Call LLM service to extract resume data
    llm_service = LLMService()
    extract_result = await llm_service.extract_resume(
        request_id=str(uuid.uuid4()),
        user_id=current_user.user_id,
        language=intake_data.language,
        target_position=intake_data.target_position,
        target_industry=intake_data.target_industry,
        raw_text=intake_data.raw_text,
        existing_structured_data=None
    )

    if not extract_result.get("success"):
        logger.error(f"[Intake] LLM extraction failed: {extract_result.get('error_message')}")
        return error_response(
            ErrorCode.LLM_ERROR,
            extract_result.get("error_message", "AI处理失败，请重试")
        )

    # Update session with extracted data
    # LLM 直接返回简历结构化数据，不需要再从 structured_data 键中获取
    data = extract_result.get("data", {})
    logger.debug(f"[Intake] LLM returned data: {data}")
    session.structured_data = data
    session.missing_questions = data.get("missing_questions", [])
    session.step_index = 1

    db.commit()
    logger.info(f"[Intake] Extraction complete, {len(session.missing_questions)} questions generated")

    return success_response({
        "session_id": session.session_id,
        "structured_data_draft": session.structured_data,
        "missing_questions": session.missing_questions
    })


@router.post("/answer")
async def submit_answers(
    answer_data: ResumeAnswerRequest = Body(..., embed=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submit answers to missing questions.
    Updates structured data and may trigger LLM review.
    """
    # Get session
    session = db.query(LLMInteractionSession).filter(
        LLMInteractionSession.session_id == answer_data.session_id
    ).first()

    if not session:
        return error_response(ErrorCode.NOT_FOUND, "会话不存在")

    verify_resource_ownership(current_user, session.user_id)

    if session.status != SessionStatus.ONGOING:
        return error_response(ErrorCode.VALIDATION_ERROR, "会话已结束")

    # Apply answers to structured data
    structured_data = session.structured_data or {}

    for answer in answer_data.answers:
        _set_nested_value(structured_data, answer.field_path, answer.answer_text)

    session.structured_data = structured_data
    session.step_index += 1

    # Optionally call LLM for review
    missing_questions = []
    is_complete = True

    if answer_data.auto_llm_review:
        llm_service = LLMService()
        review_result = await llm_service.review_resume(
            request_id=str(uuid.uuid4()),
            user_id=current_user.user_id,
            language=session.language,
            target_position=session.target_position,
            target_industry=session.target_industry,
            current_structured_data=structured_data
        )

        if review_result.get("success"):
            data = review_result.get("data", {})
            # Update with normalized data if provided
            if data.get("normalized_structured_data"):
                structured_data = data["normalized_structured_data"]
                session.structured_data = structured_data

            missing_questions = data.get("missing_questions", [])
            is_complete = data.get("is_complete", len(missing_questions) == 0)

    session.missing_questions = missing_questions
    db.commit()

    return success_response({
        "structured_data": structured_data,
        "missing_questions": missing_questions,
        "is_complete": is_complete
    })


@router.post("/session/{session_id}/commit")
async def commit_session(
    session_id: str,
    commit_data: SessionCommitRequest = Body(..., embed=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Commit session data to create or update a resume profile.
    """
    # Get session
    session = db.query(LLMInteractionSession).filter(
        LLMInteractionSession.session_id == session_id
    ).first()

    if not session:
        return error_response(ErrorCode.NOT_FOUND, "会话不存在")

    verify_resource_ownership(current_user, session.user_id)

    if session.status == SessionStatus.COMPLETED:
        return error_response(ErrorCode.VALIDATION_ERROR, "会话已提交")

    structured_data = session.structured_data or {}

    # Create or update profile
    if session.profile_id:
        # Update existing profile
        profile = db.query(ResumeProfile).filter(
            ResumeProfile.profile_id == session.profile_id
        ).first()

        if profile:
            _update_profile_from_data(profile, structured_data)
            if commit_data.title:
                profile.title = commit_data.title
            profile.version += 1
    else:
        # Create new profile
        profile = ResumeProfile(
            user_id=current_user.user_id,
            title=commit_data.title or "AI生成的简历",
            language=session.language,
            target_position=session.target_position,
            target_industry=session.target_industry
        )
        _update_profile_from_data(profile, structured_data)
        db.add(profile)

    # Mark session as completed
    session.status = SessionStatus.COMPLETED
    session.profile_id = profile.profile_id if profile else None

    db.commit()

    return success_response({
        "profile_id": profile.profile_id
    })


def _set_nested_value(data: dict, path: str, value: str):
    """
    Set a value in a nested dictionary using dot notation path.
    Supports array notation like 'education_list[0].school_name'.
    """
    parts = path.replace("]", "").replace("[", ".").split(".")

    current = data
    for i, part in enumerate(parts[:-1]):
        if part.isdigit():
            idx = int(part)
            while len(current) <= idx:
                current.append({})
            current = current[idx]
        else:
            if part not in current:
                # Check if next part is a digit (array index)
                next_part = parts[i + 1] if i + 1 < len(parts) else None
                if next_part and next_part.isdigit():
                    current[part] = []
                else:
                    current[part] = {}
            current = current[part]

    # Set the final value
    final_key = parts[-1]
    if final_key.isdigit():
        idx = int(final_key)
        while len(current) <= idx:
            current.append({})
        current[idx] = value
    else:
        current[final_key] = value


def _update_profile_from_data(profile: ResumeProfile, data: dict):
    """
    Update a ResumeProfile from structured data dictionary.
    Handles field name mapping between LLM response and database model.
    """
    # LLM 返回的字段名 -> 数据库字段名 的映射
    field_mappings = {
        "basic_info": "basic_info",
        "summary": "summary",
        "skills": "skill_list",              # LLM uses 'skills', DB uses 'skill_list'
        "skill_list": "skill_list",          # 兼容两种格式
        "work_experience": "experience_list", # LLM uses 'work_experience', DB uses 'experience_list'
        "experience_list": "experience_list", # 兼容两种格式
        "education": "education_list",        # LLM uses 'education', DB uses 'education_list'
        "education_list": "education_list",   # 兼容两种格式
        "project_experience": "project_list", # LLM uses 'project_experience', DB uses 'project_list'
        "project_list": "project_list",       # 兼容两种格式
        "certificate_list": "certificate_list",
        "achievement_list": "achievement_list",
        "extra_sections": "extra_sections",
        "custom_sections": "extra_sections",  # LLM 可能用 custom_sections
    }

    for llm_field, db_field in field_mappings.items():
        if llm_field in data:
            setattr(profile, db_field, data[llm_field])
            logger.debug(f"[Profile] Mapped {llm_field} -> {db_field}")

    # 处理 target 字段（LLM 返回的可能在 target 对象里）
    if "target" in data:
        target = data["target"]
        if target.get("position"):
            profile.target_position = target["position"]
        if target.get("industry"):
            profile.target_industry = target["industry"]

    # 也支持顶层的 target 字段
    if "target_position" in data:
        profile.target_position = data["target_position"]
    if "target_industry" in data:
        profile.target_industry = data["target_industry"]
