import datetime
import uuid
from typing import Optional

from sqlalchemy import Column, DateTime, Integer, String, Text, Boolean
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def gen_uuid() -> str:
    return str(uuid.uuid4())


class UserORM(Base):
    __tablename__ = "users"
    user_id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    name = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class ResumeProfileORM(Base):
    __tablename__ = "resume_profiles"
    profile_id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, nullable=False, index=True)
    title = Column(String)
    language = Column(String, default="zh-CN")
    target_position = Column(String)
    target_industry = Column(String)
    basic_info = Column(JSON, default={})
    summary = Column(Text)
    education_list = Column(JSON, default=[])
    experience_list = Column(JSON, default=[])
    project_list = Column(JSON, default=[])
    skill_list = Column(JSON, default=[])
    certificate_list = Column(JSON, default=[])
    achievement_list = Column(JSON, default=[])
    extra_sections = Column(JSON, default={})
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class ResumeDocumentORM(Base):
    __tablename__ = "resume_documents"
    doc_id = Column(String, primary_key=True, default=gen_uuid)
    profile_id = Column(String, nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    template_id = Column(String, nullable=False)
    render_data = Column(JSON, default={})
    export_meta = Column(JSON, default={})
    status = Column(String, default="draft")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class TemplateORM(Base):
    __tablename__ = "templates"
    template_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    thumbnail_url = Column(String)
    supported_language = Column(String, nullable=False)
    tags = Column(JSON, default=[])
    version = Column(Integer, default=1)
    status = Column(String, default="online")
    layout_config = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class LLMSessionORM(Base):
    __tablename__ = "llm_sessions"
    session_id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, index=True, nullable=False)
    structured_data = Column(JSON, default={})
    missing_questions = Column(JSON, default=[])
    step_index = Column(Integer, default=1)
    status = Column(String, default="ongoing")
    raw_input_text = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
