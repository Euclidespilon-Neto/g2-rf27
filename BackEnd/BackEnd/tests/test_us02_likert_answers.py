from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

from app.modules.assessment.assessment_360.models import (
    EvaluationAnswer,
    EvaluationSubmission,
)
from app.modules.assessment.assessment_360.router import fake_assessments_db
from app.modules.assessment.likert_scale.router import fake_questions_db


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


async def override_get_current_user():
    return {
        "user_id": "evaluator-1",
        "email": "teste@cultureos.com",
    }


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user

client = TestClient(app)


def setup_function():
    fake_assessments_db.clear()
    fake_questions_db.clear()

    EvaluationAnswer.__table__.drop(
        bind=engine,
        checkfirst=True,
    )

    EvaluationAnswer.__table__.create(
        bind=engine,
        checkfirst=True,
    )
    EvaluationSubmission.__table__.create(bind=engine, checkfirst=True)

    fake_assessments_db.append(
        {
            "id": "assessment-1",
            "employee_id": "employee-123",
            "status": "in_progress",
            "pdca": {
                "current_stage": "plan",
                "objectives": [],
                "development_actions": [],
            },
            "feedback_weights": {
                "manager": 0.50,
                "peers": 0.30,
                "self_evaluation": 0.20,
                "subordinate": 0.0,
            },
            "feedbacks": [],
            "score": None,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
    )

    fake_questions_db.append(
        {
            "id": "question-1",
            "options": [
                {"score_value": 1},
                {"score_value": 2},
                {"score_value": 3},
                {"score_value": 4},
                {"score_value": 5},
            ],
        }
    )


def test_responder_pergunta_registra_resposta():
    response = client.put(
        "/api/v1/assessment/360/"
        "assessment-1/questions/question-1/response",
        json={"score_value": 4},
    )

    assert response.status_code == 200
    assert response.json()["score_value"] == 4

    db = TestingSessionLocal()

    try:
        answers = db.query(EvaluationAnswer).all()

        assert len(answers) == 1
        assert answers[0].score_value == 4

    finally:
        db.close()


def test_alterar_resposta_substitui_anterior():
    client.put(
        "/api/v1/assessment/360/"
        "assessment-1/questions/question-1/response",
        json={"score_value": 4},
    )

    response = client.put(
        "/api/v1/assessment/360/"
        "assessment-1/questions/question-1/response",
        json={"score_value": 2},
    )

    assert response.status_code == 200
    assert response.json()["score_value"] == 2

    db = TestingSessionLocal()

    try:
        answers = db.query(EvaluationAnswer).all()

        assert len(answers) == 1
        assert answers[0].score_value == 2

    finally:
        db.close()
