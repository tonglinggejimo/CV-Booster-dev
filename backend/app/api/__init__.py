from app.api.auth import router as auth_router
from app.api.resume import router as resume_router
from app.api.template import router as template_router, document_router
from app.api.llm import router as llm_router

__all__ = [
    "auth_router",
    "resume_router",
    "template_router",
    "document_router",
    "llm_router"
]
