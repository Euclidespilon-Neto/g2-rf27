import unittest

from assessment_support import AssessmentApiTestCase

from app.modules.assessment.assessment_360.models import (
    EvaluationAnswer,
    EvaluationSubmission,
)
from app.modules.assessment.likert_scale.models import Question


class TestUS03RequiredAnswers(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("employee-1", "evaluator-1", "evaluator-2")
        self.assessment = self.create_assessment(
            "employee-1",
            {"evaluator-1": "peer", "evaluator-2": "peer"},
        )
        self.base_url = f"/api/v1/assessment/360/{self.assessment['id']}"
        self.add_question("question-1", "Comunicação")
        self.add_question("question-2", "Colaboração")
        self.login("evaluator-1")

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
            "in_progress",
        )
        with self.session_factory() as db:
            self.assertIsNotNone(
                db.get(EvaluationSubmission, (self.assessment["id"], "evaluator-1"))
            )
        self.assertEqual(self.answer("question-1").status_code, 409)
        self.assertEqual(self.finalize().status_code, 409)

        self.login("evaluator-2")
        self.assertEqual(self.answer("question-1").status_code, 200)
        self.assertEqual(self.finalize().status_code, 422)
        self.assertEqual(self.answer("question-2").status_code, 200)
        self.assertEqual(self.finalize().status_code, 200)
        with self.session_factory() as db:
            self.assertIsNotNone(
                db.get(EvaluationSubmission, (self.assessment["id"], "evaluator-2"))
            )

    def test_optional_and_inactive_questions_do_not_block_submission(self):
        with self.session_factory() as db:
            db.get(Question, "question-2").is_required = False
            db.commit()
        self.add_question("question-3", "Inativa", is_active=False)

        self.assertEqual(self.answer("question-1").status_code, 200)
        self.assertEqual(self.finalize().status_code, 200)

    def test_new_question_can_be_explicitly_optional(self):
        self.add_employees("hr-1")
        self.login("hr-1", "admin")
        self.add_question("question-3", "Base")

        response = self.client.post(
            "/api/v1/surveys/questions",
            json={
                "title": "Comentário adicional",
                "likert_scale_id": "scale-1",
                "is_required": False,
            },
        )

        self.assertEqual(response.status_code, 201, response.text)
        self.assertFalse(response.json()["is_required"])


if __name__ == "__main__":
    unittest.main()
