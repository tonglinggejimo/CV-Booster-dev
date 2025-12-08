from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# Basic info schema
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


class Education(BaseModel):
    school_name: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    gpa: Optional[str] = None
    description: Optional[str] = None


class Experience(BaseModel):
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    is_current: Optional[bool] = False
    description: Optional[str] = None
    highlights: Optional[List[str]] = []


class Project(BaseModel):
    project_name: Optional[str] = None
    role: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None
    responsibilities: Optional[List[str]] = []
    achievements: Optional[List[str]] = []
    tech_stack: Optional[List[str]] = []


class Skill(BaseModel):
    name: Optional[str] = None
    level: Optional[str] = None  # beginner, intermediate, advanced, expert
    years: Optional[int] = None
    keywords: Optional[List[str]] = []


class Certificate(BaseModel):
    name: Optional[str] = None
    issuer: Optional[str] = None
    issue_date: Optional[str] = None
    description: Optional[str] = None


class Achievement(BaseModel):
    title: Optional[str] = None
    date: Optional[str] = None
    description: Optional[str] = None


# Resume Profile schemas
class ResumeProfileCreate(BaseModel):
    """Create resume profile request"""
    title: Optional[str] = None
    language: str = "zh-CN"
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    basic_info: Optional[Dict[str, Any]] = {}
    summary: Optional[str] = None
    education_list: Optional[List[Dict[str, Any]]] = []
    experience_list: Optional[List[Dict[str, Any]]] = []
    project_list: Optional[List[Dict[str, Any]]] = []
    skill_list: Optional[List[Dict[str, Any]]] = []
    certificate_list: Optional[List[Dict[str, Any]]] = []
    achievement_list: Optional[List[Dict[str, Any]]] = []
    extra_sections: Optional[Dict[str, Any]] = {}


class ResumeProfileUpdate(BaseModel):
    """Update resume profile request"""
    title: Optional[str] = None
    language: Optional[str] = None
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    basic_info: Optional[Dict[str, Any]] = None
    summary: Optional[str] = None
    education_list: Optional[List[Dict[str, Any]]] = None
    experience_list: Optional[List[Dict[str, Any]]] = None
    project_list: Optional[List[Dict[str, Any]]] = None
    skill_list: Optional[List[Dict[str, Any]]] = None
    certificate_list: Optional[List[Dict[str, Any]]] = None
    achievement_list: Optional[List[Dict[str, Any]]] = None
    extra_sections: Optional[Dict[str, Any]] = None
    version: Optional[int] = None  # For optimistic locking


class ResumeProfileResponse(BaseModel):
    """Resume profile response"""
    profile_id: str
    user_id: str
    title: Optional[str] = None
    language: str
    target_position: Optional[str] = None
    target_industry: Optional[str] = None
    basic_info: Dict[str, Any] = {}
    summary: Optional[str] = None
    education_list: List[Dict[str, Any]] = []
    experience_list: List[Dict[str, Any]] = []
    project_list: List[Dict[str, Any]] = []
    skill_list: List[Dict[str, Any]] = []
    certificate_list: List[Dict[str, Any]] = []
    achievement_list: List[Dict[str, Any]] = []
    extra_sections: Dict[str, Any] = {}
    version: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ResumeProfileListItem(BaseModel):
    """Resume profile list item (summary)"""
    profile_id: str
    title: Optional[str] = None
    language: str
    target_position: Optional[str] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ResumeProfileListResponse(BaseModel):
    """Resume profile list response"""
    list: List[ResumeProfileListItem]
    total: int
    page: int
    pageSize: int
