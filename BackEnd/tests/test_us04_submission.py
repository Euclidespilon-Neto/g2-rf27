import unittest

from assessment_support import AssessmentApiTestCase

from app.modules.assessment.assessment_360.models import EvaluationSubmission


class TestUS04Submission(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("employee-1", "evaluator-1", "evaluator-2")
        assessment = self.create_assessment(
            "employee-1",
            {"evaluator-1": "peer", "evaluator-2": "peer"},
        )
        self.assessment_id = assessment["id"]
        self.base_url = f"/api/v1/assessment/360/{self.assessment_id}"
        self.add_question("question-1", "Comunicação")
        self.login("evaluator-1")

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

        self.login("evaluator-2")
        self.assertEqual(self.status().json()["status"], "pending")
        self.assertEqual(self.submit().status_code, 422)
        self.assertEqual(self.answer().status_code, 200)
        self.assertEqual(self.submit().status_code, 200)
        self.assertEqual(self.status().json()["status"], "completed")


if __name__ == "__main__":
    unittest.main()
