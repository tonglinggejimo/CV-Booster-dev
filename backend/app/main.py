from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
import time
import os

from app.core.config import settings
from app.core.logging import setup_logging, get_logger, request_logger
from app.core.database import init_db
from app.api import auth_router, resume_router, template_router, document_router, llm_router

# Setup logging
setup_logging(
    log_level="DEBUG" if settings.DEBUG else "INFO",
    log_file="logs/app.log" if not settings.DEBUG else None,
    enable_console=True
)
logger = get_logger(__name__)

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered resume generation platform API",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()

    # Log incoming request
    user_id = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        # Extract user info from token if possible (simplified)
        user_id = "authenticated"

    request_logger.log_request(
        method=request.method,
        path=request.url.path,
        user_id=user_id,
        query_params=dict(request.query_params) if request.query_params else None
    )

    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000  # Convert to ms

    # Log response
    request_logger.log_response(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=process_time
    )

    return response


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": 5000,
            "message": "服务器内部错误",
            "data": None
        }
    )


# Validation error handler for better error messages
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    error_messages = []
    for error in errors:
        loc = " -> ".join(str(l) for l in error["loc"])
        msg = error["msg"]
        error_messages.append(f"{loc}: {msg}")

    detail_message = "; ".join(error_messages)
    logger.warning(f"Validation error at {request.url.path}: {detail_message}")

    return JSONResponse(
        status_code=422,
        content={
            "code": 1001,
            "message": f"数据验证失败: {detail_message}",
            "data": {"errors": errors}
        }
    )


# Include API routers
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(resume_router, prefix="/api/resume", tags=["Resume"])
app.include_router(llm_router, prefix="/api/resume", tags=["LLM Guidance"])
app.include_router(template_router, prefix="/api/templates", tags=["Templates"])
app.include_router(document_router, prefix="/api/resume", tags=["Documents"])


# Health check endpoint
@app.get("/api/health", tags=["Health"])
async def health_check():
    return {
        "code": 0,
        "message": "ok",
        "data": {
            "status": "healthy",
            "version": settings.APP_VERSION
        }
    }


# User info endpoint (alias for /api/auth/me)
@app.get("/api/user/me", tags=["User"])
async def get_user_me(request: Request):
    from app.api.deps import get_current_user
    user = await get_current_user(request)
    return {
        "code": 0,
        "message": "ok",
        "data": {
            "user_id": user.user_id,
            "email": user.email,
            "name": user.name,
            "preferences": user.preferences,
            "created_at": user.created_at.isoformat() if user.created_at else None
        }
    }


# Mount static files for PDF downloads
if os.path.exists(settings.PDF_OUTPUT_DIR):
    app.mount("/api/files", StaticFiles(directory=settings.PDF_OUTPUT_DIR), name="files")

# Mount uploads directory for avatar images
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("Starting up application...")
    init_db()
    logger.info("Database initialized")

    # Initialize default templates
    from app.core.database import SessionLocal
    from app.models.template import Template, TemplateStatus

    db = SessionLocal()
    try:
        # Check if templates exist
        existing = db.query(Template).first()
        if not existing:
            # Create default templates
            default_templates = [
                Template(
                    template_id="tpl_minimal",
                    name="极简专业版",
                    description="简洁清晰的专业简历模板，适合社招和技术岗位",
                    thumbnail_url="/uploads/templates/tpl_minimal.png",
                    supported_language="zh-CN",
                    tags=["professional", "tech", "social_hiring"],
                    status=TemplateStatus.ONLINE
                ),
                Template(
                    template_id="tpl_campus",
                    name="校园求职版",
                    description="突出教育背景和项目经历，适合应届毕业生",
                    thumbnail_url="/uploads/templates/tpl_campus.png",
                    supported_language="zh-CN",
                    tags=["campus", "student", "fresh_graduate"],
                    status=TemplateStatus.ONLINE
                ),
                Template(
                    template_id="tpl_english",
                    name="English Professional",
                    description="Professional English resume template for international positions",
                    thumbnail_url="/uploads/templates/tpl_english.png",
                    supported_language="en-US",
                    tags=["english", "international", "professional"],
                    status=TemplateStatus.ONLINE
                ),
                Template(
                    template_id="tpl_modern",
                    name="现代科技版",
                    description="现代设计风格，适合互联网和科技行业",
                    thumbnail_url="/uploads/templates/tpl_modern.png",
                    supported_language="multi",
                    tags=["modern", "tech", "design"],
                    status=TemplateStatus.ONLINE
                ),
                Template(
                    template_id="tpl_creative",
                    name="创意设计版",
                    description="独特的视觉设计，适合设计和创意岗位",
                    thumbnail_url="/uploads/templates/tpl_creative.png",
                    supported_language="multi",
                    tags=["creative", "design", "artistic"],
                    status=TemplateStatus.ONLINE
                )
            ]

            for tpl in default_templates:
                db.add(tpl)
            db.commit()
            logger.info("Default templates created")
    finally:
        db.close()

    logger.info("Application startup complete")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
