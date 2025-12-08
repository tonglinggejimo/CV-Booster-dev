from sqlalchemy import Column, String, DateTime, JSON, Integer, ForeignKey, Enum as SQLEnum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum
from app.core.database import Base


class SessionStatus(str, enum.Enum):
    ONGOING = "ongoing"
    COMPLETED = "completed"
    CANCELED = "canceled"


class LLMInteractionSession(Base):
    """LLM guided intake session - tracks multi-turn conversation"""
    __tablename__ = "llm_sessions"

    session_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.user_id"), nullable=False, index=True)
    profile_id = Column(String(36), ForeignKey("resume_profiles.profile_id"), nullable=True)

    # Input and extracted data
    raw_input_text = Column(Text, nullable=True)
    structured_data = Column(JSON, default=dict)  # Current extracted/structured resume data
    missing_questions = Column(JSON, default=list)  # Questions to ask user

    # Session metadata
    language = Column(String(10), default="zh-CN")
    target_position = Column(String(200), nullable=True)
    target_industry = Column(String(200), nullable=True)
    step_index = Column(Integer, default=0)
    status = Column(SQLEnum(SessionStatus), default=SessionStatus.ONGOING)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="llm_sessions")

    def __repr__(self):
        return f"<LLMInteractionSession {self.session_id}>"

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "profile_id": self.profile_id,
            "raw_input_text": self.raw_input_text,
            "structured_data": self.structured_data or {},
            "missing_questions": self.missing_questions or [],
            "language": self.language,
            "target_position": self.target_position,
            "target_industry": self.target_industry,
            "step_index": self.step_index,
            "status": self.status.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
