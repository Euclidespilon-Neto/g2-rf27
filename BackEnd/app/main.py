from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.shared.dependencies import get_current_user
from app.shared.db import engine, Base

# 1. IMPORTE OS MODELS AQUI (para o SQLAlchemy registrar as tabelas)
import app.modules.people.models
import app.modules.assessment.likert_scale.models # Ou o caminho exato onde está seu models.py

# 2. IMPORTE OS ROUTERS
from app.modules.auth.router import router as auth_router
from app.modules.people.router import router as people_router
from app.modules.assessment.assessment_360.router import (
    router as assessment_360_router
)
from app.modules.assistant.router import router as assistant_router

app = FastAPI(title="Culture OS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(people_router, prefix="/api/v1")
app.include_router(assessment_360_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")

@app.get("/api/v1/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {"message": "Acesso autorizado", "user": current_user}
