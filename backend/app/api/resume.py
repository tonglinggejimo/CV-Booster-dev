import copy
import datetime
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..api.deps import get_current_user, get_db
from ..db import models
from ..models.schemas import (
    AnswerItem,
    GenerateRequest,
    GenerateResponse,
    LLMIntakeResponse,
    ResumeDocument,
    ResumeProfile,
    ResumeProfileCreate,
)
from ..services import llm_stub, template_stub

router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.get("/profiles", response_model=List[ResumeProfile])
def list_profiles(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    profiles = db.query(models.ResumeProfileORM).filter(models.ResumeProfileORM.user_id == current_user.user_id).all()
    return [ResumeProfile(**p.__dict__) for p in profiles]


@router.get("/profiles/{profile_id}", response_model=ResumeProfile)
def get_profile(profile_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(models.ResumeProfileORM).filter(models.ResumeProfileORM.profile_id == profile_id).first()
    if not profile or profile.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return ResumeProfile(**profile.__dict__)


@router.post("/profiles", response_model=ResumeProfile)
def create_profile(payload: ResumeProfileCreate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.datetime.utcnow()
    profile = models.ResumeProfileORM(
        user_id=current_user.user_id,
        title=payload.title,
        language=payload.language,
        target_position=payload.target_position,
        target_industry=payload.target_industry,
        basic_info=payload.basic_info.dict() if payload.basic_info else {},
        summary=payload.summary,
        education_list=[e.dict() for e in payload.education_list],
        experience_list=[e.dict() for e in payload.experience_list],
        project_list=[e.dict() for e in payload.project_list],
        skill_list=[e.dict() for e in payload.skill_list],
        certificate_list=payload.certificate_list,
        achievement_list=payload.achievement_list,
        extra_sections=payload.extra_sections,
        created_at=now,
        updated_at=now,
        version=1,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return ResumeProfile(**profile.__dict__)


@router.put("/profiles/{profile_id}", response_model=ResumeProfile)
def update_profile(profile_id: str, payload: ResumeProfileCreate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(models.ResumeProfileORM).filter(models.ResumeProfileORM.profile_id == profile_id).first()
    if not profile or profile.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    profile.title = payload.title
    profile.language = payload.language
    profile.target_position = payload.target_position
    profile.target_industry = payload.target_industry
    profile.basic_info = payload.basic_info.dict() if payload.basic_info else {}
    profile.summary = payload.summary
    profile.education_list = [e.dict() for e in payload.education_list]
    profile.experience_list = [e.dict() for e in payload.experience_list]
    profile.project_list = [e.dict() for e in payload.project_list]
    profile.skill_list = [e.dict() for e in payload.skill_list]
    profile.certificate_list = payload.certificate_list
    profile.achievement_list = payload.achievement_list
    profile.extra_sections = payload.extra_sections
    profile.version = profile.version + 1
    profile.updated_at = datetime.datetime.utcnow()
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return ResumeProfile(**profile.__dict__)


@router.delete("/profiles/{profile_id}")
def delete_profile(profile_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(models.ResumeProfileORM).filter(models.ResumeProfileORM.profile_id == profile_id).first()
    if not profile or profile.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    db.delete(profile)
    db.commit()
    return {"message": "deleted"}


class IntakeRequest(ResumeProfileCreate):
    raw_text: str


@router.post("/intake", response_model=LLMIntakeResponse)
def intake(payload: IntakeRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    draft, questions = llm_stub.extract_resume(
        raw_text=payload.raw_text,
        language=payload.language,
        target_position=payload.target_position,
    )
    session_id = str(uuid.uuid4())
    now = datetime.datetime.utcnow()
    session = models.LLMSessionORM(
        session_id=session_id,
        user_id=current_user.user_id,
        structured_data=draft.dict(),
        missing_questions=[q.dict() for q in questions],
        step_index=1,
        status="ongoing",
        raw_input_text=payload.raw_text,
        created_at=now,
        updated_at=now,
    )
    db.add(session)
    db.commit()
    return LLMIntakeResponse(session_id=session_id, structured_data_draft=draft, missing_questions=questions)


class AnswerRequest(BaseModel):
    session_id: str
    answers: List[AnswerItem]


@router.post("/answer")
def answer(payload: AnswerRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.query(models.LLMSessionORM).filter(models.LLMSessionORM.session_id == payload.session_id).first()
    if not session or session.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    structured = copy.deepcopy(session.structured_data)
    for item in payload.answers:
        if item.field_path.startswith("experience_list"):
            structured.setdefault("experience_list", [])
            if not structured["experience_list"]:
                structured["experience_list"].append({})
            structured["experience_list"][0][item.field_path.split(".")[-1]] = item.answer_text
        else:
            structured[item.field_path.split(".")[-1]] = item.answer_text
    new_questions = llm_stub.review_resume(ResumeProfileCreate(**structured))
    session.structured_data = structured
    session.missing_questions = [q.dict() for q in new_questions]
    session.step_index = session.step_index + 1
    session.updated_at = datetime.datetime.utcnow()
    db.add(session)
    db.commit()
    return {
        "session_id": payload.session_id,
        "structured_data": structured,
        "missing_questions": new_questions,
        "is_complete": len(new_questions) == 0,
    }


@router.post("/session/{session_id}/commit", response_model=ResumeProfile)
def commit_session(session_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.query(models.LLMSessionORM).filter(models.LLMSessionORM.session_id == session_id).first()
    if not session or session.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    data = session.structured_data
    profile_create = ResumeProfileCreate(**data)
    return create_profile(profile_create, current_user, db)


@router.post("/generate", response_model=GenerateResponse)
def generate_doc(payload: GenerateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(models.ResumeProfileORM).filter(models.ResumeProfileORM.profile_id == payload.profile_id).first()
    if not profile or profile.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    render = template_stub.render_html(payload.template_id, profile.__dict__)
    doc_id = str(uuid.uuid4())
    now = datetime.datetime.utcnow()
    doc = models.ResumeDocumentORM(
        doc_id=doc_id,
        profile_id=payload.profile_id,
        user_id=current_user.user_id,
        template_id=payload.template_id,
        render_data=render,
        export_meta=payload.options or {},
        created_at=now,
        updated_at=now,
        status="draft",
    )
    db.add(doc)
    db.commit()
    return GenerateResponse(doc_id=doc_id, preview_html=render["html"], template_version=render["meta"].get("template_version", 1))


@router.get("/doc/{doc_id}", response_model=ResumeDocument)
def get_doc(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(models.ResumeDocumentORM).filter(models.ResumeDocumentORM.doc_id == doc_id).first()
    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return ResumeDocument(**doc.__dict__)


@router.get("/profiles/{profile_id}/docs", response_model=List[ResumeDocument])
def list_docs(profile_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.query(models.ResumeDocumentORM).filter(models.ResumeDocumentORM.profile_id == profile_id, models.ResumeDocumentORM.user_id == current_user.user_id).all()
    return [ResumeDocument(**d.__dict__) for d in docs]


@router.get("/doc/{doc_id}/export")
def export_doc(doc_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(models.ResumeDocumentORM).filter(models.ResumeDocumentORM.doc_id == doc_id).first()
    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return {
        "pdf_base64": "ZHVtbXktcGRmLWJhc2U2NA==",
        "note": "Replace with real PDF generation; see /internal/template/export_pdf design.",
    }
