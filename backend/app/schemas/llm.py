from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class MissingQuestion(BaseModel):
    """A question for missing information"""
    field_path: str
    question: str
    required: bool = True
    hint: Optional[str] = None
    field_type: str = "string"


# LLM Intake schemas
class ResumeIntakeRequest(BaseModel):
    """Initial resume intake request"""
    raw_text: str = Field(..., min_length=10)
    language: str = "zh-CN"
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    profile_id: Optional[str] = None  # If optimizing existing resume


class ResumeIntakeResponse(BaseModel):
    """Resume intake response"""
    session_id: str
    structured_data_draft: Dict[str, Any]
    missing_questions: List[MissingQuestion]


class AnswerItem(BaseModel):
    """User answer to a question"""
    field_path: str
    answer_text: str


class ResumeAnswerRequest(BaseModel):
    """Submit answers to missing questions"""
    session_id: str
    answers: List[AnswerItem]
    auto_llm_review: bool = True


class ResumeAnswerResponse(BaseModel):
    """Answer response"""
    structured_data: Dict[str, Any]
    missing_questions: List[MissingQuestion]
    is_complete: bool


class SessionCommitRequest(BaseModel):
    """Commit session to create resume profile"""
    title: Optional[str] = None


class SessionCommitResponse(BaseModel):
    """Commit response"""
    profile_id: str


# Internal LLM Service schemas
class LLMExtractRequest(BaseModel):
    """Request to LLM extract service"""
    request_id: str
    user_id: str
    language: str
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    raw_text: str
    existing_structured_data: Optional[Dict[str, Any]] = None
    schema_version: str = "v1"
    llm_params: Optional[Dict[str, Any]] = None


class LLMExtractResponse(BaseModel):
    """Response from LLM extract service"""
    success: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class LLMReviewRequest(BaseModel):
    """Request to LLM review service"""
    request_id: str
    user_id: str
    language: str
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    current_structured_data: Dict[str, Any]
    schema_version: str = "v1"
    llm_params: Optional[Dict[str, Any]] = None


class LLMReviewResponse(BaseModel):
    """Response from LLM review service"""
    success: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
