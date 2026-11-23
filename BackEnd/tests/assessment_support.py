import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.modules.audit import AuditLog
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
from app.modules.areas.models import Area
from app.modules.attendance.models import AttendanceOccurrence
from app.modules.documents.models import Document, DocumentCategory, DocumentChunk, DocumentReview
from app.modules.goals.models import Goal, GoalAcceptance, GoalProgressRequest
from app.modules.people.models import Employee, EmployeeOrganizationHistory
from app.modules.performance.models import PotentialAssessment
from app.modules.permissions.models import (
    PermissionGroup,
    PermissionGroupMember,
    PermissionGroupPermission,
)
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

TABLES = (
    AuditLog,
    Area,
    Employee,
    EmployeeOrganizationHistory,
    LikertScale,
    Question,
    LikertOption,
    Assessment360,
    EvaluationAnswer,
    EvaluationSubmission,
    Goal,
    GoalProgressRequest,
    GoalAcceptance,
    AttendanceOccurrence,
    PotentialAssessment,
    PermissionGroup,
    PermissionGroupPermission,
    PermissionGroupMember,
    DocumentCategory,
    Document,
    DocumentChunk,
    DocumentReview,
)


class AssessmentApiTestCase(unittest.TestCase):
    """API com banco SQLite em memória, usuários e pergunta padrão."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        for model in TABLES:
            model.__table__.create(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        def override_get_db():
            with self.session_factory() as db:
                yield db

        self.previous_overrides = dict(app.dependency_overrides)
        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        self.login("hr-1", "admin")

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()

    def login(self, user_id, role="employee"):
        async def override_get_current_user():
            return {"user_id": user_id, "role": role}

        app.dependency_overrides[get_current_user] = override_get_current_user

    def add_employees(self, *employee_ids):
        with self.session_factory() as db:
            db.add_all(
                Employee(
                    id=employee_id,
                    full_name=employee_id,
                    email=f"{employee_id}@cultureos.com",
                    hashed_password="hash",
                    cpf=employee_id,
                )
                for employee_id in employee_ids
            )
            db.commit()

    def add_question(self, question_id, title, **fields):
        with self.session_factory() as db:
            if not db.get(LikertScale, "scale-1"):
                db.add(
                    LikertScale(
                        id="scale-1",
                        name="Concordância",
                        created_by_id="hr-1",
                    )
                )
            db.add(
                Question(
                    id=question_id,
                    title=title,
                    likert_scale_id="scale-1",
                    created_by_id="hr-1",
                    options=[
                        LikertOption(score_value=value, label=str(value))
                        for value in range(1, 6)
                    ],
                    **fields,
                )
            )
            db.commit()

    def create_assessment(self, employee_id, participants):
        response = self.client.post(
            "/api/v1/assessment/360/",
            json={
                "employee_id": employee_id,
                "participants": [
                    {"evaluator_id": evaluator, "feedback_type": feedback_type}
                    for evaluator, feedback_type in participants.items()
                ],
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()
