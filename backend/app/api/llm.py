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


def _normalize_basic_info(data: dict) -> dict:
    """Normalize basic_info to match expected schema."""
    basic_info = data.get("basic_info", {})

    # Flatten links if nested
    links = basic_info.get("links", {})
    if links:
        if "github" not in basic_info:
            basic_info["github"] = links.get("github", "")
        if "linkedin" not in basic_info:
            basic_info["linkedin"] = links.get("linkedin", "")
        if "portfolio" not in basic_info:
            basic_info["portfolio"] = links.get("portfolio", "")

    return basic_info


def _normalize_education_list(data: dict) -> list:
    """Normalize education list to match expected schema."""
    edu_list = data.get("education", []) or data.get("education_list", [])
    normalized = []

    for edu in edu_list:
        item = {
            "school_name": edu.get("school_name") or edu.get("school", ""),
            "degree": edu.get("degree", ""),
            "major": edu.get("major", ""),
            "gpa": edu.get("gpa", ""),
            "description": edu.get("description") or edu.get("ranking", ""),
        }
        # Handle time field - split into start_date and end_date
        time_str = edu.get("time", "")
        if time_str:
            parts = time_str.split("-")
            item["start_date"] = parts[0].strip() if len(parts) > 0 else ""
            item["end_date"] = parts[1].strip() if len(parts) > 1 else ""
        else:
            item["start_date"] = edu.get("start_date", "")
            item["end_date"] = edu.get("end_date", "")

        normalized.append(item)

    return normalized


def _normalize_experience_list(data: dict) -> list:
    """Normalize work experience list to match expected schema."""
    exp_list = data.get("work_experience", []) or data.get("experience_list", [])
    normalized = []

    for exp in exp_list:
        item = {
            "company_name": exp.get("company_name") or exp.get("company", ""),
            "job_title": exp.get("job_title") or exp.get("position", ""),
            "location": exp.get("location", ""),
            "description": exp.get("description", ""),
        }
        # Handle time field
        time_str = exp.get("time", "")
        if time_str:
            parts = time_str.split("-")
            item["start_date"] = parts[0].strip() if len(parts) > 0 else ""
            item["end_date"] = parts[1].strip() if len(parts) > 1 else ""
        else:
            item["start_date"] = exp.get("start_date", "")
            item["end_date"] = exp.get("end_date", "")

        normalized.append(item)

    return normalized


def _normalize_project_list(data: dict) -> list:
    """Normalize project list to match expected schema."""
    proj_list = data.get("project_experience", []) or data.get("project_list", [])
    normalized = []

    for proj in proj_list:
        item = {
            "project_name": proj.get("project_name") or proj.get("name", ""),
            "role": proj.get("role", ""),
            "description": proj.get("description", ""),
        }
        # Handle time field
        time_str = proj.get("time", "")
        if time_str:
            parts = time_str.split("-")
            item["start_date"] = parts[0].strip() if len(parts) > 0 else ""
            item["end_date"] = parts[1].strip() if len(parts) > 1 else ""
        else:
            item["start_date"] = proj.get("start_date", "")
            item["end_date"] = proj.get("end_date", "")

        normalized.append(item)

    return normalized


def _normalize_skill_list(data: dict) -> list:
    """Normalize skill list to match expected schema."""
    skill_list = data.get("skills", []) or data.get("skill_list", [])
    normalized = []

    for skill in skill_list:
        item = {
            "name": skill.get("name", ""),
            "level": skill.get("level", ""),
            "years": skill.get("years", ""),
        }
        normalized.append(item)

    return normalized


def _extract_achievements_from_custom_sections(data: dict) -> list:
    """Extract achievements from custom_sections/extra_sections or direct achievements field."""
    # First check for direct achievements field
    achievements = data.get("achievements", [])
    if achievements:
        normalized = []
        for item in achievements:
            if isinstance(item, str):
                normalized.append({
                    "name": item,
                    "date": "",
                    "description": ""
                })
            elif isinstance(item, dict):
                normalized.append({
                    "name": item.get("name", ""),
                    "date": item.get("date", "") or item.get("time", ""),
                    "description": item.get("description", "")
                })
        return normalized

    # Fall back to extracting from custom_sections
    custom_sections = data.get("custom_sections", []) or data.get("extra_sections", [])

    if isinstance(custom_sections, list):
        for section in custom_sections:
            title = section.get("title", "").lower()
            content = section.get("content", [])

            # Look for activities/achievements sections
            if title in ["activities", "achievements", "awards", "honors", "获奖经历", "荣誉奖项"]:
                if isinstance(content, list):
                    result = []
                    for item in content:
                        if isinstance(item, str):
                            result.append({
                                "name": item,
                                "date": "",
                                "description": ""
                            })
                        elif isinstance(item, dict):
                            result.append({
                                "name": item.get("name", ""),
                                "date": item.get("time", "") or item.get("date", ""),
                                "description": item.get("description", "")
                            })
                    return result

    return []


def _extract_certificates_from_custom_sections(data: dict) -> list:
    """Extract certificates from custom_sections/extra_sections or direct certificates field."""
    # First check for direct certificates field
    certificates = data.get("certificates", [])
    if certificates:
        normalized = []
        for item in certificates:
            if isinstance(item, str):
                normalized.append({
                    "name": item,
                    "date": ""
                })
            elif isinstance(item, dict):
                normalized.append({
                    "name": item.get("name", ""),
                    "date": item.get("date", "") or item.get("time", "")
                })
        return normalized

    # Fall back to extracting from custom_sections
    custom_sections = data.get("custom_sections", []) or data.get("extra_sections", [])

    if isinstance(custom_sections, list):
        for section in custom_sections:
            title = section.get("title", "").lower()
            content = section.get("content", [])

            # Look for certificates sections
            if title in ["certificates", "certifications", "证书", "资格证书"]:
                if isinstance(content, list):
                    result = []
                    for item in content:
                        if isinstance(item, str):
                            result.append({
                                "name": item,
                                "date": ""
                            })
                        elif isinstance(item, dict):
                            result.append({
                                "name": item.get("name", ""),
                                "date": item.get("time", "") or item.get("date", "")
                            })
                    return result

    return []


def _update_profile_from_data(profile: ResumeProfile, data: dict):
    """
    Update a ResumeProfile from structured data dictionary.
    Handles field name mapping and data normalization between LLM response and database model.
    """
    # Normalize and set basic_info
    profile.basic_info = _normalize_basic_info(data)
    logger.debug(f"[Profile] Normalized basic_info")

    # Set summary
    if "summary" in data:
        profile.summary = data["summary"]

    # Normalize and set education_list
    profile.education_list = _normalize_education_list(data)
    logger.debug(f"[Profile] Normalized education_list: {len(profile.education_list)} items")

    # Normalize and set experience_list
    profile.experience_list = _normalize_experience_list(data)
    logger.debug(f"[Profile] Normalized experience_list: {len(profile.experience_list)} items")

    # Normalize and set project_list
    profile.project_list = _normalize_project_list(data)
    logger.debug(f"[Profile] Normalized project_list: {len(profile.project_list)} items")

    # Normalize and set skill_list
    profile.skill_list = _normalize_skill_list(data)
    logger.debug(f"[Profile] Normalized skill_list: {len(profile.skill_list)} items")

    # Extract achievements from custom_sections
    achievements = _extract_achievements_from_custom_sections(data)
    if achievements:
        profile.achievement_list = achievements
        logger.debug(f"[Profile] Extracted achievement_list: {len(profile.achievement_list)} items")

    # Extract certificates from custom_sections
    certificates = _extract_certificates_from_custom_sections(data)
    if certificates:
        profile.certificate_list = certificates
        logger.debug(f"[Profile] Extracted certificate_list: {len(profile.certificate_list)} items")

    # Keep extra_sections for other custom content
    custom_sections = data.get("custom_sections", []) or data.get("extra_sections", [])
    if isinstance(custom_sections, list):
        # Filter out already extracted sections
        filtered_sections = [
            s for s in custom_sections
            if s.get("title", "").lower() not in [
                "activities", "achievements", "awards", "honors", "获奖经历", "荣誉奖项",
                "certificates", "certifications", "证书", "资格证书"
            ]
        ]
        profile.extra_sections = filtered_sections

    # Handle target fields
    if "target" in data:
        target = data["target"]
        if target.get("position"):
            profile.target_position = target["position"]
        if target.get("industry"):
            profile.target_industry = target["industry"]

    if "target_position" in data:
        profile.target_position = data["target_position"]
    if "target_industry" in data:
        profile.target_industry = data["target_industry"]
