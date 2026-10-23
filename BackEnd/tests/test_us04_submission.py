import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.modules.assessment.assessment_360.models import (
    EvaluationAnswer,
    EvaluationSubmission,
)
from app.modules.assessment.assessment_360.router import fake_assessments_db
from app.modules.assessment.likert_scale.router import fake_questions_db
from app.shared.db import get_db
from app.shared.dependencies import get_current_user


class TestUS04Submission(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        EvaluationAnswer.__table__.create(bind=self.engine)
        EvaluationSubmission.__table__.create(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        def override_get_db():
            with self.session_factory() as db:
                yield db

        async def override_get_current_user():
            return {"user_id": "evaluator-1"}

        self.previous_db_override = app.dependency_overrides.get(get_db)
        self.previous_user_override = app.dependency_overrides.get(get_current_user)
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        self.client = TestClient(app)

        fake_assessments_db.clear()
        fake_questions_db.clear()
        assessment = self.client.post(
            "/api/v1/assessment/360/",
            json={"employee_id": "employee-1"},
        ).json()
        self.assessment_id = assessment["id"]
        self.base_url = f"/api/v1/assessment/360/{self.assessment_id}"
        fake_questions_db.append(
            {
                "id": "question-1",
                "title": "Comunicação",
                "is_active": True,
                "is_required": True,
                "options": [{"score_value": value} for value in range(1, 6)],
            }
        )

    def tearDown(self):
        self.client.close()
        for dependency, previous in (
            (get_db, self.previous_db_override),
            (get_current_user, self.previous_user_override),
        ):
            if previous is None:
                app.dependency_overrides.pop(dependency, None)
            else:
                app.dependency_overrides[dependency] = previous
        fake_assessments_db.clear()
        fake_questions_db.clear()
        self.engine.dispose()

    def submit(self):
        return self.client.post(f"{self.base_url}/finalize")

    def status(self):
        return self.client.get(f"{self.base_url}/submission")

    def answer(self):
        return self.client.put(
            f"{self.base_url}/questions/question-1/response",
            json={"score_value": 4},
        )

    def test_incomplete_assessment_is_not_registered(self):
        self.assertEqual(self.status().json()["status"], "pending")

        response = self.submit()

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["missing_questions"],
            [{"id": "question-1", "title": "Comunicação"}],
        )
        self.assertEqual(self.status().json()["status"], "pending")
        with self.session_factory() as db:
            self.assertIsNone(
                db.get(EvaluationSubmission, (self.assessment_id, "evaluator-1"))
            )

    def test_complete_assessment_is_recorded_and_confirmed(self):
        self.assertEqual(self.answer().status_code, 200)

        response = self.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["assessment_id"], self.assessment_id)
        self.assertEqual(response.json()["status"], "completed")
        self.assertEqual(response.json()["message"], "Avaliação enviada com sucesso.")
        self.assertIsNotNone(response.json()["submitted_at"])
        with self.session_factory() as db:
            submission = db.get(
                EvaluationSubmission, (self.assessment_id, "evaluator-1")
            )
            self.assertIsNotNone(submission)
            self.assertIsNotNone(submission.submitted_at)

        status = self.status()
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["status"], "completed")
        self.assertEqual(status.json()["submitted_at"], response.json()["submitted_at"])
        self.assertEqual(self.submit().status_code, 409)
        self.assertEqual(self.answer().status_code, 409)

    def test_submission_status_is_individual(self):
        self.assertEqual(self.answer().status_code, 200)
        self.assertEqual(self.submit().status_code, 200)

        async def other_participant():
            return {"user_id": "evaluator-2"}

        app.dependency_overrides[get_current_user] = other_participant
        self.assertEqual(self.status().json()["status"], "pending")
        self.assertEqual(self.submit().status_code, 422)
        self.assertEqual(self.answer().status_code, 200)
        self.assertEqual(self.submit().status_code, 200)
        self.assertEqual(self.status().json()["status"], "completed")


if __name__ == "__main__":
    unittest.main()
