from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None


class User(BaseModel):
    user_id: str
    email: EmailStr
    name: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BasicInfo(BaseModel):
    full_name: Optional[str] = None
    gender: Optional[str] = None
    birth_date: Optional[str] = None
    location: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    website: Optional[str] = None
    avatar_url: Optional[str] = None
    current_company: Optional[str] = None
    current_title: Optional[str] = None
    years_of_experience: Optional[int] = None


class ExperienceItem(BaseModel):
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    is_current: Optional[bool] = None
    description: Optional[str] = None
    highlights: List[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    school_name: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    gpa: Optional[str] = None
    description: Optional[str] = None


class ProjectItem(BaseModel):
    project_name: Optional[str] = None
    role: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    tech_stack: List[str] = Field(default_factory=list)


class SkillItem(BaseModel):
    name: str
    level: Optional[str] = None
    years: Optional[int] = None
    keywords: List[str] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    profile_id: str
    user_id: str
    title: Optional[str] = None
    language: str = "zh-CN"
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    basic_info: BasicInfo = Field(default_factory=BasicInfo)
    summary: Optional[str] = None
    education_list: List[EducationItem] = Field(default_factory=list)
    experience_list: List[ExperienceItem] = Field(default_factory=list)
    project_list: List[ProjectItem] = Field(default_factory=list)
    skill_list: List[SkillItem] = Field(default_factory=list)
    certificate_list: List[Dict[str, Any]] = Field(default_factory=list)
    achievement_list: List[Dict[str, Any]] = Field(default_factory=list)
    extra_sections: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    version: int = 1


class ResumeProfileCreate(BaseModel):
    title: Optional[str] = None
    language: str = "zh-CN"
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    basic_info: Optional[BasicInfo] = Field(default_factory=BasicInfo)
    summary: Optional[str] = None
    education_list: List[EducationItem] = Field(default_factory=list)
    experience_list: List[ExperienceItem] = Field(default_factory=list)
    project_list: List[ProjectItem] = Field(default_factory=list)
    skill_list: List[SkillItem] = Field(default_factory=list)
    certificate_list: List[Dict[str, Any]] = Field(default_factory=list)
    achievement_list: List[Dict[str, Any]] = Field(default_factory=list)
    extra_sections: Dict[str, Any] = Field(default_factory=dict)


class MissingQuestion(BaseModel):
    field_path: str
    question: str
    required: bool = True
    hint: Optional[str] = None


class LLMIntakeResponse(BaseModel):
    session_id: str
    structured_data_draft: ResumeProfileCreate
    missing_questions: List[MissingQuestion] = Field(default_factory=list)


class AnswerItem(BaseModel):
    field_path: str
    answer_text: str


class ResumeDocument(BaseModel):
    doc_id: str
    profile_id: str
    user_id: str
    template_id: str
    render_data: Dict[str, Any]
    export_meta: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    status: str = "draft"


class TemplateMeta(BaseModel):
    template_id: str
    name: str
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    supported_language: str
    tags: List[str] = Field(default_factory=list)
    version: int = 1
    status: str = "online"
    layout_config: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class GenerateRequest(BaseModel):
    profile_id: str
    template_id: str
    options: Dict[str, Any] = Field(default_factory=dict)


class GenerateResponse(BaseModel):
    doc_id: str
    preview_html: str
    template_version: int
