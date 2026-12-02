from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.modules.audit import AuditLog
from app.core.config import settings
from app.shared.dependencies import get_current_user
from app.shared.db import engine, Base, SessionLocal
from app.modules.goals.models import Goal, GoalAcceptance, GoalProgressRequest



# 1. IMPORTE OS MODELS AQUI (para o SQLAlchemy registrar as tabelas)
from app.modules.areas.models import Area
import app.modules.people.models
import app.modules.attendance.models
import app.modules.assessment.likert_scale.models # Ou o caminho exato onde está seu models.py
from app.modules.people.models import Employee, EmployeeOrganizationHistory
from app.modules.people import organization
from app.modules.auth.models import LoginAttempt, PasswordResetRequest
from app.modules.assessment.assessment_360.models import (
    Assessment360,
    EvaluationAnswer,
    EvaluationSubmission,
)
from app.modules.assessment.likert_scale.models import (
    LikertOption,
    LikertScale,
    Question,
)
import app.modules.goals.models
from app.modules.attendance.models import AttendanceOccurrence
from app.modules.performance.models import PotentialAssessment
from app.modules.permissions.models import (
    PermissionGroup,
    PermissionGroupMember,
    PermissionGroupPermission,
)

# 2. IMPORTE OS ROUTERS
from app.modules.auth.router import router as auth_router
from app.modules.people.router import router as people_router
from app.modules.people.photo import router as profile_photo_router
from app.modules.assessment.assessment_360.router import (
    router as assessment_360_router
)
from app.modules.assessment.likert_scale.router import (
    router as likert_router
)

from app.modules.assistant.router import router as assistant_router
from app.modules.pops.models import PopChunk
from app.modules.pops.migration import update_embedding_dimensions
from app.modules.pops.router import router as pops_router
from app.modules.goals.router import router as goals_router
from app.modules.performance.router import router as performance_router
from app.modules.attendance.router import router as attendance_router
from app.modules.notifications.router import router as notifications_router
from app.modules.routines.router import router as routines_router
from app.modules.permissions.router import router as permissions_router
from app.modules.areas.router import router as areas_router
from app.modules.documents.categories import router as document_categories_router
from app.modules.documents.models import Document, DocumentCategory, DocumentChunk, DocumentReview
from app.modules.documents.router import router as documents_router
from app.modules.reports.router import router as reports_router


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
app.include_router(profile_photo_router, prefix="/api/v1")
app.include_router(assessment_360_router, prefix="/api/v1")
app.include_router(likert_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")
app.include_router(pops_router, prefix="/api/v1")
app.include_router(goals_router, prefix="/api/v1")
app.include_router(performance_router, prefix="/api/v1")
app.include_router(attendance_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(routines_router, prefix="/api/v1")
app.include_router(permissions_router, prefix="/api/v1")
app.include_router(areas_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(document_categories_router, prefix="/api/v1")

@app.on_event("startup")
def initialize_storage():
    AuditLog.__table__.create(bind=engine, checkfirst=True)
    Area.__table__.create(bind=engine, checkfirst=True)
    Employee.__table__.create(bind=engine, checkfirst=True)
    EmployeeOrganizationHistory.__table__.create(bind=engine, checkfirst=True)

    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE employees "
            "ADD COLUMN IF NOT EXISTS monthly_working_hours FLOAT"
        )
        connection.exec_driver_sql(
            "ALTER TABLE employees ADD COLUMN IF NOT EXISTS admission_date DATE"
        )
        connection.exec_driver_sql(
            "ALTER TABLE employees ADD COLUMN IF NOT EXISTS area_id VARCHAR "
            "REFERENCES areas(id) ON DELETE SET NULL"
        )
        connection.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_employees_area_id ON employees (area_id)"
        )
        connection.exec_driver_sql(
            "ALTER TABLE employees ADD COLUMN IF NOT EXISTS manager_id VARCHAR "
            "REFERENCES employees(id) ON DELETE SET NULL"
        )
        connection.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_employees_manager_id ON employees (manager_id)"
        )
        connection.exec_driver_sql(
            "ALTER TABLE employees ADD COLUMN IF NOT EXISTS auth_version INTEGER NOT NULL DEFAULT 0"
        )
        connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")

    LikertScale.__table__.create(bind=engine, checkfirst=True)
    Question.__table__.create(bind=engine, checkfirst=True)
    LikertOption.__table__.create(bind=engine, checkfirst=True)
    Assessment360.__table__.create(bind=engine, checkfirst=True)
    EvaluationAnswer.__table__.create(bind=engine, checkfirst=True)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE evaluation_360_answers "
            "ADD COLUMN IF NOT EXISTS feedback_type VARCHAR(20)"
        )
    EvaluationSubmission.__table__.create(bind=engine, checkfirst=True)
    PopChunk.__table__.create(bind=engine, checkfirst=True)
    DocumentCategory.__table__.create(bind=engine, checkfirst=True)
    Document.__table__.create(bind=engine, checkfirst=True)
    DocumentChunk.__table__.create(bind=engine, checkfirst=True)
    update_embedding_dimensions(engine)
    with engine.begin() as connection:
        # Documentos enviados antes da aprovação continuam publicados.
        connection.exec_driver_sql(
            "ALTER TABLE documents ADD COLUMN IF NOT EXISTS status VARCHAR(20) "
            "NOT NULL DEFAULT 'published'"
        )
        connection.exec_driver_sql(
            "ALTER TABLE documents ADD COLUMN IF NOT EXISTS category_id VARCHAR "
            "REFERENCES document_categories(id) ON DELETE RESTRICT"
        )
    DocumentReview.__table__.create(bind=engine, checkfirst=True)
    Goal.__table__.create(bind=engine, checkfirst=True)
    GoalProgressRequest.__table__.create(bind=engine, checkfirst=True)
    GoalAcceptance.__table__.create(bind=engine, checkfirst=True)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE goals ADD COLUMN IF NOT EXISTS accepted_at TIMESTAMP"
        )
    PotentialAssessment.__table__.create(bind=engine, checkfirst=True)
    AttendanceOccurrence.__table__.create(bind=engine, checkfirst=True)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE attendance_occurrences ADD COLUMN IF NOT EXISTS registered_by_id VARCHAR "
            "REFERENCES employees(id) ON DELETE SET NULL"
        )
    PermissionGroup.__table__.create(bind=engine, checkfirst=True)
    PermissionGroupPermission.__table__.create(bind=engine, checkfirst=True)
    PermissionGroupMember.__table__.create(bind=engine, checkfirst=True)
    PasswordResetRequest.__table__.create(bind=engine, checkfirst=True)
    LoginAttempt.__table__.create(bind=engine, checkfirst=True)
    with SessionLocal() as db:
        organization.initialize_history(db)
    

    

@app.get("/api/v1/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {"message": "Acesso autorizado", "user": current_user}
