import datetime

from sqlalchemy.orm import Session

from .models import TemplateORM


def seed_templates(db: Session):
    if db.query(TemplateORM).count() > 0:
        return
    now = datetime.datetime.utcnow()
    templates = [
        TemplateORM(
            template_id="tpl_minimal",
            name="极简专业版",
            description="A4 打印友好的通用模板",
            supported_language="zh-CN",
            tags=["campus", "tech"],
            version=1,
            status="online",
            layout_config={"primary_color": "#222", "show_avatar": False},
            created_at=now,
            updated_at=now,
        ),
        TemplateORM(
            template_id="tpl_en_pro",
            name="English Professional",
            description="Clean English resume layout",
            supported_language="en-US",
            tags=["english", "tech"],
            version=1,
            status="online",
            layout_config={"primary_color": "#0f4c81", "show_avatar": False},
            created_at=now,
            updated_at=now,
        ),
    ]
    db.add_all(templates)
    db.commit()
