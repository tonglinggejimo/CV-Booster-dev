from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..api.deps import get_current_user, get_db
from ..db import models
from ..models.schemas import TemplateMeta

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("/list", response_model=List[TemplateMeta])
def list_templates(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    templates = db.query(models.TemplateORM).filter(models.TemplateORM.status == "online").all()
    return [TemplateMeta(**t.__dict__) for t in templates]


@router.get("/{template_id}", response_model=TemplateMeta)
def get_template(template_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    tpl = db.query(models.TemplateORM).filter(models.TemplateORM.template_id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return TemplateMeta(**tpl.__dict__)
