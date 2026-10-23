import asyncio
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
from app.modules.assessment.likert_scale.router import (
    create_question,
    fake_questions_db,
)
from app.modules.assessment.likert_scale.schemas import QuestionCreate
from app.shared.db import get_db
from app.shared.dependencies import get_current_user


class TestUS03RequiredAnswers(unittest.TestCase):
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
        self.assessment = self.client.post(
            "/api/v1/assessment/360/",
            json={"employee_id": "employee-1"},
        ).json()
        self.base_url = f"/api/v1/assessment/360/{self.assessment['id']}"
        fake_questions_db.extend(
            [
                {
                    "id": "question-1",
                    "title": "Comunicação",
                    "is_active": True,
                    "is_required": True,
                    "options": [{"score_value": value} for value in range(1, 6)],
                },
                {
                    "id": "question-2",
                    "title": "Colaboração",
                    "is_active": True,
                    "is_required": True,
                    "options": [{"score_value": value} for value in range(1, 6)],
                },
            ]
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

    def answer(self, question_id):
        return self.client.put(
            f"{self.base_url}/questions/{question_id}/response",
            json={"score_value": 4},
        )

    def finalize(self):
        return self.client.post(f"{self.base_url}/finalize")

    def test_missing_required_answers_block_submission_and_name_pending_questions(self):
        with self.session_factory() as db:
            db.add_all(
                [
                    EvaluationAnswer(
                        assessment_id=self.assessment["id"],
                        question_id="question-1",
                        evaluator_id="someone-else",
                        score_value=5,
                    ),
                    EvaluationAnswer(
                        assessment_id="another-assessment",
                        question_id="question-2",
                        evaluator_id="evaluator-1",
                        score_value=5,
                    ),
                ]
            )
            db.commit()

        response = self.finalize()

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"],
            {
                "message": "Existem perguntas obrigatórias pendentes.",
                "missing_questions": [
                    {"id": "question-1", "title": "Comunicação"},
                    {"id": "question-2", "title": "Colaboração"},
                ],
            },
        )
        self.assertEqual(
            self.client.get(self.base_url).json()["status"],
            "planning",
        )

    def test_participant_can_finish_after_answering_all_required_questions(self):
        self.assertEqual(self.answer("question-1").status_code, 200)

        incomplete = self.finalize()
        self.assertEqual(incomplete.status_code, 422)
        self.assertEqual(
            incomplete.json()["detail"]["missing_questions"],
            [{"id": "question-2", "title": "Colaboração"}],
        )

        self.assertEqual(self.answer("question-2").status_code, 200)
        complete = self.finalize()
        self.assertEqual(complete.status_code, 200)
        self.assertEqual(complete.json()["status"], "completed")
        self.assertEqual(complete.json()["assessment_id"], self.assessment["id"])
        self.assertEqual(
            self.client.get(self.base_url).json()["status"],
            "planning",
        )
        with self.session_factory() as db:
            self.assertIsNotNone(
                db.get(EvaluationSubmission, (self.assessment["id"], "evaluator-1"))
            )
        self.assertEqual(self.answer("question-1").status_code, 409)
        self.assertEqual(self.finalize().status_code, 409)

        async def other_participant():
            return {"user_id": "evaluator-2"}

        app.dependency_overrides[get_current_user] = other_participant
        self.assertEqual(self.answer("question-1").status_code, 200)
        self.assertEqual(self.finalize().status_code, 422)
        self.assertEqual(self.answer("question-2").status_code, 200)
        self.assertEqual(self.finalize().status_code, 200)
        with self.session_factory() as db:
            self.assertIsNotNone(
                db.get(EvaluationSubmission, (self.assessment["id"], "evaluator-2"))
            )

    def test_optional_and_inactive_questions_do_not_block_submission(self):
        fake_questions_db[1]["is_required"] = False
        fake_questions_db.append(
            {
                "id": "question-3",
                "title": "Inativa",
                "is_active": False,
                "is_required": True,
            }
        )

        self.assertEqual(self.answer("question-1").status_code, 200)
        self.assertEqual(self.finalize().status_code, 200)

    def test_new_question_can_be_explicitly_optional(self):
        question = asyncio.run(
            create_question(
                QuestionCreate(
                    title="Comentário adicional",
                    likert_scale_id="scale-1",
                    is_required=False,
                ),
                current_user={"user_id": "admin"},
            )
        )

        self.assertFalse(question["is_required"])


if __name__ == "__main__":
    unittest.main()
