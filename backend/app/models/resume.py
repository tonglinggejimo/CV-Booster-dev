from sqlalchemy import Column, String, DateTime, JSON, Integer, ForeignKey, Enum as SQLEnum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum
from app.core.database import Base


class ResumeProfile(Base):
    """Resume content model - stores the structured resume data"""
    __tablename__ = "resume_profiles"

    profile_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.user_id"), nullable=False, index=True)
    title = Column(String(200), nullable=True)
    language = Column(String(10), default="zh-CN")
    target_position = Column(String(200), nullable=True)
    target_industry = Column(String(200), nullable=True)

    # Core resume content as JSON
    basic_info = Column(JSON, default=dict)
    summary = Column(Text, nullable=True)
    education_list = Column(JSON, default=list)
    experience_list = Column(JSON, default=list)
    project_list = Column(JSON, default=list)
    skill_list = Column(JSON, default=list)
    certificate_list = Column(JSON, default=list)
    achievement_list = Column(JSON, default=list)
    extra_sections = Column(JSON, default=dict)

    # Metadata
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="resume_profiles")
    documents = relationship("ResumeDocument", back_populates="profile", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ResumeProfile {self.profile_id}>"

    def to_dict(self):
        """Convert to dictionary for rendering"""
        return {
            "profile_id": self.profile_id,
            "user_id": self.user_id,
            "title": self.title,
            "language": self.language,
            "target_position": self.target_position,
            "target_industry": self.target_industry,
            "basic_info": self.basic_info or {},
            "summary": self.summary,
            "education_list": self.education_list or [],
            "experience_list": self.experience_list or [],
            "project_list": self.project_list or [],
            "skill_list": self.skill_list or [],
            "certificate_list": self.certificate_list or [],
            "achievement_list": self.achievement_list or [],
            "extra_sections": self.extra_sections or {},
            "version": self.version,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class DocumentStatus(str, enum.Enum):
    DRAFT = "draft"
    FINAL = "final"
    ARCHIVED = "archived"


class ResumeDocument(Base):
    """Generated resume document - stores rendered versions"""
    __tablename__ = "resume_documents"

    doc_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    profile_id = Column(String(36), ForeignKey("resume_profiles.profile_id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.user_id"), nullable=False, index=True)
    template_id = Column(String(36), nullable=False)

    # Render data
    render_data = Column(JSON, default=dict)  # Contains HTML and other render info
    export_meta = Column(JSON, default=dict)  # Page size, margins, etc.

    # Status
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.DRAFT)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    profile = relationship("ResumeProfile", back_populates="documents")

    def __repr__(self):
        return f"<ResumeDocument {self.doc_id}>"
