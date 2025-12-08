from sqlalchemy import Column, String, DateTime, JSON, Enum as SQLEnum, Integer
from datetime import datetime
import uuid
import enum
from app.core.database import Base


class TemplateStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class Template(Base):
    """Resume template metadata"""
    __tablename__ = "templates"

    template_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    thumbnail_url = Column(String(500), nullable=True)
    supported_language = Column(String(20), default="zh-CN")  # zh-CN, en-US, multi
    tags = Column(JSON, default=list)  # ["campus", "tech", "professional"]
    version = Column(Integer, default=1)
    status = Column(SQLEnum(TemplateStatus), default=TemplateStatus.ONLINE)
    layout_config = Column(JSON, default=dict)  # Layout configuration
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Template {self.name}>"

    def to_dict(self):
        return {
            "template_id": self.template_id,
            "name": self.name,
            "description": self.description,
            "thumbnail_url": self.thumbnail_url,
            "supported_language": self.supported_language,
            "tags": self.tags or [],
            "version": self.version,
            "status": self.status.value,
            "layout_config": self.layout_config or {}
        }
