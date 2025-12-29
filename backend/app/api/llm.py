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
    intake_data: ResumeIntakeRequest = Body(..., embed=True),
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
    # LLM 现在返回 { structured_data: {...}, missing_questions: [...] }
    data = extract_result.get("data", {})
    logger.debug(f"[Intake] LLM returned data keys: {data.keys()}")

    structured_data = data.get("structured_data", data)  # 兼容两种格式
    missing_questions = data.get("missing_questions", [])

    session.structured_data = structured_data
    session.missing_questions = missing_questions
    session.step_index = 1

    db.commit()
    logger.info(f"[Intake] Extraction complete, {len(missing_questions)} questions generated")

    return success_response({
        "session_id": session.session_id,
        "structured_data_draft": structured_data,
        "missing_questions": missing_questions
    })


@router.post("/answer")
async def submit_answers(
    answer_data: ResumeAnswerRequest = Body(..., embed=True),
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
    commit_data: SessionCommitRequest = Body(..., embed=True),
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


@router.post("/optimize/{profile_id}")
async def optimize_resume(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Use AI to optimize the resume content descriptions.
    """
    # Get profile
    profile = db.query(ResumeProfile).filter(
        ResumeProfile.profile_id == profile_id
    ).first()

    if not profile:
        return error_response(ErrorCode.NOT_FOUND, "简历不存在")

    verify_resource_ownership(current_user, profile.user_id)

    # Prepare current data for optimization
    current_data = {
        "summary": profile.summary or "",
        "experience_list": profile.experience_list or [],
        "project_list": profile.project_list or [],
        "skill_list": profile.skill_list or [],
        "education_list": profile.education_list or [],
        "achievement_list": profile.achievement_list or [],
    }

    # Call LLM service to optimize
    llm_service = LLMService()
    optimize_result = await llm_service.optimize_resume_content(
        request_id=str(uuid.uuid4()),
        user_id=current_user.user_id,
        language=profile.language or "zh-CN",
        target_position=profile.target_position,
        current_data=current_data
    )

    if not optimize_result.get("success"):
        logger.error(f"[Optimize] LLM optimization failed: {optimize_result.get('error_message')}")
        return error_response(
            ErrorCode.LLM_ERROR,
            optimize_result.get("error_message", "AI优化失败，请重试")
        )

    optimized_data = optimize_result.get("data", {})
    logger.info(f"[Optimize] Optimization complete for profile {profile_id}")

    # Update profile with optimized content
    if optimized_data.get("summary"):
        profile.summary = optimized_data["summary"]
    if optimized_data.get("experience_list"):
        profile.experience_list = optimized_data["experience_list"]
    if optimized_data.get("project_list"):
        profile.project_list = optimized_data["project_list"]
    if optimized_data.get("skill_list"):
        profile.skill_list = optimized_data["skill_list"]

    profile.version += 1
    db.commit()
    db.refresh(profile)

    return success_response({
        "profile_id": profile.profile_id,
        "optimized_data": optimized_data,
        "version": profile.version
    })


def _set_nested_value(data: dict, path: str, value: str):
    """
    Set a value in a nested dictionary using dot notation path.
    Supports array notation like 'education_list[0].school_name'.
    Also handles paths without index like 'education.school' by defaulting to first element.
    """
    # Normalize field names: map LLM field names to DB field names
    path_mapping = {
        "education.": "education_list[0].",
        "work_experience.": "experience_list[0].",
        "project_experience.": "project_list[0].",
        "skills.": "skill_list[0].",
    }
    for old_prefix, new_prefix in path_mapping.items():
        if path.startswith(old_prefix):
            path = new_prefix + path[len(old_prefix):]
            break

    # Also map individual field names within arrays
    field_mapping = {
        "school": "school_name",
        "company": "company_name",
        "position": "job_title",
        "name": "project_name",  # for projects
    }

    parts = path.replace("]", "").replace("[", ".").split(".")

    current = data
    for i, part in enumerate(parts[:-1]):
        if part.isdigit():
            idx = int(part)
            # Ensure current is a list
            if isinstance(current, list):
                while len(current) <= idx:
                    current.append({})
                current = current[idx]
            else:
                # current is not a list but we have an index - skip
                continue
        else:
            if isinstance(current, list):
                # We're at a list but no index provided - use first element
                if len(current) == 0:
                    current.append({})
                current = current[0]
                # Now continue with the part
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

    # Map field name if needed
    final_key = field_mapping.get(final_key, final_key)

    if isinstance(current, list):
        # We're at a list - use first element
        if len(current) == 0:
            current.append({})
        current = current[0]

    if final_key.isdigit():
        idx = int(final_key)
        if isinstance(current, list):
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
    # Get data from both possible field names and merge
    edu_from_education = data.get("education", []) or []
    edu_from_education_list = data.get("education_list", []) or []

    # Merge: prefer education_list if it has more complete data
    if edu_from_education_list and (not edu_from_education or
        any(item.get("school_name") for item in edu_from_education_list)):
        edu_list = edu_from_education_list
    else:
        edu_list = edu_from_education

    # If education_list has data that education doesn't, merge them
    if edu_from_education_list and edu_from_education:
        # Check if education_list has fields that education lacks
        for i, edu_item in enumerate(edu_from_education_list):
            if i < len(edu_list):
                # Merge fields from education_list into edu_list
                for key, value in edu_item.items():
                    if value and not edu_list[i].get(key):
                        edu_list[i][key] = value
            else:
                edu_list.append(edu_item)

    normalized = []

    for edu in edu_list:
        if isinstance(edu, str):
             item = {
                "school_name": edu,
                "degree": "",
                "major": "",
                "gpa": "",
                "description": "",
                "start_date": "",
                "end_date": ""
             }
             normalized.append(item)
             continue

        if not isinstance(edu, dict):
            continue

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
    # Get data from both possible field names and merge
    exp_from_work = data.get("work_experience", []) or []
    exp_from_list = data.get("experience_list", []) or []

    # Merge: prefer experience_list if it has more complete data
    if exp_from_list and (not exp_from_work or
        any(item.get("company_name") for item in exp_from_list)):
        exp_list = exp_from_list
    else:
        exp_list = exp_from_work

    # Merge fields if both exist
    if exp_from_list and exp_from_work:
        for i, exp_item in enumerate(exp_from_list):
            if i < len(exp_list):
                for key, value in exp_item.items():
                    if value and not exp_list[i].get(key):
                        exp_list[i][key] = value
            else:
                exp_list.append(exp_item)

    normalized = []

    for exp in exp_list:
        if isinstance(exp, str):
             item = {
                "company_name": "",
                "job_title": "",
                "location": "",
                "description": exp,
                "start_date": "",
                "end_date": ""
             }
             normalized.append(item)
             continue
             
        if not isinstance(exp, dict):
            continue
            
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
    # Get data from both possible field names and merge
    proj_from_experience = data.get("project_experience", []) or []
    proj_from_list = data.get("project_list", []) or []

    # Merge: prefer project_list if it has more complete data
    if proj_from_list and (not proj_from_experience or
        any(item.get("project_name") for item in proj_from_list)):
        proj_list = proj_from_list
    else:
        proj_list = proj_from_experience

    # Merge fields if both exist
    if proj_from_list and proj_from_experience:
        for i, proj_item in enumerate(proj_from_list):
            if i < len(proj_list):
                for key, value in proj_item.items():
                    if value and not proj_list[i].get(key):
                        proj_list[i][key] = value
            else:
                proj_list.append(proj_item)

    normalized = []

    for proj in proj_list:
        if isinstance(proj, str):
             item = {
                "project_name": "",
                "role": "",
                "description": proj,
                "start_date": "",
                "end_date": ""
             }
             normalized.append(item)
             continue

        if not isinstance(proj, dict):
            continue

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
    # Get data from both possible field names and merge
    skill_from_skills = data.get("skills", []) or []
    skill_from_list = data.get("skill_list", []) or []

    # Merge: prefer skill_list if it has more complete data
    if skill_from_list and (not skill_from_skills or
        any(item.get("level") for item in skill_from_list)):
        skill_list = skill_from_list
    else:
        skill_list = skill_from_skills

    # Merge fields if both exist
    if skill_from_list and skill_from_skills:
        for i, skill_item in enumerate(skill_from_list):
            if i < len(skill_list):
                for key, value in skill_item.items():
                    if value and not skill_list[i].get(key):
                        skill_list[i][key] = value
            else:
                skill_list.append(skill_item)

    normalized = []

    for skill in skill_list:
        if isinstance(skill, str):
             item = {
                "name": skill,
                "level": "",
                "years": ""
             }
             normalized.append(item)
             continue
             
        if not isinstance(skill, dict):
            continue
            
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
