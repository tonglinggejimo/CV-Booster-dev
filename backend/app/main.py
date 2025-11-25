from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import auth, resume, templates, user
from .core.config import settings
from .db.bootstrap import seed_templates
from .db.models import Base
from .db.session import engine, get_session


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables
    Base.metadata.create_all(bind=engine)
    # Seed templates
    with get_session() as session:
        seed_templates(session)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(user.router)
app.include_router(resume.router)
app.include_router(templates.router)


@app.get("/health")
def health():
    return {"status": "ok"}
