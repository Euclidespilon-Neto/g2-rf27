from fastapi import FastAPI, Depends
from app.modules.auth.router import router as auth_router
from app.shared.dependencies import get_current_user
from app.shared.db import engine, Base
from app.modules.people.router import router as people_router
from app.modules.assessment.assessment_360.router import (
    router as assessment_360_router
)

app = FastAPI(title="Culture OS API")

app.include_router(auth_router, prefix="/api/v1")
app.include_router(people_router, prefix="/api/v1")
app.include_router(assessment_360_router, prefix="/api/v1")

@app.get("/api/v1/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {"message": "Acesso autorizado", "user": current_user}