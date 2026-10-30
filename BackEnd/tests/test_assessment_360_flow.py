import unittest

from assessment_support import AssessmentApiTestCase

from app.main import app
from app.modules.assessment.assessment_360.models import (
    Assessment360,
    EvaluationAnswer,
)
from app.modules.assessment.likert_scale.models import Question
from app.shared.dependencies import get_current_user

BASE_URL = "/api/v1/assessment/360"
PARTICIPANTS = {
    "manager-1": "manager",
    "peer-1": "peer",
    "employee-1": "self",
}


class TestAssessment360Flow(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("employee-1", "manager-1", "peer-1", "outsider-1")
        self.add_question("question-1", "Comunicação", category="Pessoas")
        self.assessment = self.create_assessment("employee-1", PARTICIPANTS)
        self.url = f"{BASE_URL}/{self.assessment['id']}"

    def respond(self, user_id, score_value):
        self.login(user_id)
        answer = self.client.put(
            f"{self.url}/questions/question-1/response",
            json={"score_value": score_value},
        )
        self.assertEqual(answer.status_code, 200, answer.text)
        return self.client.post(f"{self.url}/finalize")

    def test_assessment_is_saved_in_the_database(self):
        with self.session_factory() as db:
            saved = db.get(Assessment360, self.assessment["id"])
            self.assertEqual(saved.employee_id, "employee-1")
            self.assertEqual(saved.status, "planning")
            self.assertEqual(len(saved.participants), 3)

    def test_score_uses_perspective_weights_after_last_submission(self):
        self.assertEqual(self.respond("manager-1", 5).status_code, 200)
        self.assertEqual(self.respond("peer-1", 3).status_code, 200)

        self.login("hr-1", "admin")
        partial = self.client.get(self.url).json()
        self.assertEqual(partial["status"], "in_progress")
        self.assertIsNone(partial["score"])

        self.assertEqual(self.respond("employee-1", 1).status_code, 200)

        self.login("hr-1", "admin")
        final = self.client.get(self.url).json()
        self.assertEqual(final["status"], "completed")
        # 100 * 0,5 (gestor) + 50 * 0,3 (pares) + 0 * 0,2 (autoavaliação)
        self.assertEqual(final["score"], 65.0)

    def test_optional_questions_without_answers_do_not_count_as_zero(self):
        with self.session_factory() as db:
            db.get(Question, "question-1").is_required = False
            db.commit()

        self.assertEqual(self.respond("manager-1", 5).status_code, 200)
        for user_id in ("peer-1", "employee-1"):
            self.login(user_id)
            self.assertEqual(
                self.client.post(f"{self.url}/finalize").status_code,
                200,
            )

        self.login("hr-1", "admin")
        self.assertEqual(self.client.get(self.url).json()["score"], 100.0)

    def test_requests_without_token_are_rejected(self):
        app.dependency_overrides.pop(get_current_user)

        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(
            self.client.post(f"{BASE_URL}/", json={}).status_code,
            401,
        )

    def test_regular_employee_cannot_create_assessment_or_question(self):
        self.login("peer-1")

        assessment = self.client.post(
            f"{BASE_URL}/",
            json={
                "employee_id": "employee-1",
                "participants": [
                    {"evaluator_id": "peer-1", "feedback_type": "peer"},
                ],
            },
        )
        question = self.client.post(
            "/api/v1/surveys/questions",
            json={"title": "Pergunta", "likert_scale_id": "scale-1"},
        )

        self.assertEqual(assessment.status_code, 403)
        self.assertEqual(question.status_code, 403)

    def test_outsider_cannot_answer_view_or_finalize(self):
        self.login("outsider-1")

        answer = self.client.put(
            f"{self.url}/questions/question-1/response",
            json={"score_value": 5},
        )

        self.assertEqual(answer.status_code, 403)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(f"{self.url}/finalize").status_code, 403)
        self.assertEqual(self.client.get(f"{BASE_URL}/").json(), [])

    def test_evaluator_identity_is_not_exposed(self):
        self.respond("manager-1", 5)
        self.respond("peer-1", 3)
        self.respond("employee-1", 1)

        for user_id, role in (("hr-1", "admin"), ("employee-1", "employee")):
            self.login(user_id, role)
            for response in (
                self.client.get(self.url),
                self.client.get(f"{BASE_URL}/"),
            ):
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("manager-1", response.text)
                self.assertNotIn("peer-1", response.text)

    def test_feedback_cannot_impersonate_evaluator_or_perspective(self):
        self.login("peer-1")

        response = self.client.post(
            f"{self.url}/feedback",
            json={
                "evaluator_id": "manager-1",
                "feedback_type": "manager",
                "competencies": [
                    {"competency": "Pessoas", "question": "Q", "score": 5},
                ],
            },
        )

        self.assertEqual(response.status_code, 200, response.text)
        with self.session_factory() as db:
            feedback = db.get(Assessment360, self.assessment["id"]).feedbacks[0]
        self.assertEqual(feedback["evaluator_id"], "peer-1")
        self.assertEqual(feedback["feedback_type"], "peer")
        self.assertEqual(
            self.client.post(f"{self.url}/finalize").status_code,
            409,
        )

    def test_answer_can_be_changed_until_submission(self):
        self.login("peer-1")
        url = f"{self.url}/questions/question-1/response"

        self.assertEqual(
            self.client.put(url, json={"score_value": 4}).status_code,
            200,
        )
        changed = self.client.put(url, json={"score_value": 2})

        self.assertEqual(changed.json()["score_value"], 2)
        with self.session_factory() as db:
            answers = db.query(EvaluationAnswer).all()
        self.assertEqual([answer.score_value for answer in answers], [2])

    def test_invalid_participants_are_rejected(self):
        self_by_other = self.client.post(
            f"{BASE_URL}/",
            json={
                "employee_id": "employee-1",
                "participants": [
                    {"evaluator_id": "peer-1", "feedback_type": "self"},
                ],
            },
        )
        unknown = self.client.post(
            f"{BASE_URL}/",
            json={
                "employee_id": "employee-1",
                "participants": [
                    {"evaluator_id": "ghost", "feedback_type": "peer"},
                ],
            },
        )

        self.assertEqual(self_by_other.status_code, 422)
        self.assertEqual(unknown.status_code, 404)


class TestPerspectiveResults(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees(
            "employee-1", "manager-1", "peer-1", "peer-2", "outsider-1"
        )
        self.add_question("question-1", "Comunicação")

    def open_assessment(self, participants):
        assessment = self.create_assessment("employee-1", participants)
        return f"{BASE_URL}/{assessment['id']}"

    def respond(self, url, user_id, score_value):
        self.login(user_id)
        answer = self.client.put(
            f"{url}/questions/question-1/response",
            json={"score_value": score_value},
        )
        self.assertEqual(answer.status_code, 200, answer.text)
        self.assertEqual(self.client.post(f"{url}/finalize").status_code, 200)
        return answer.json()

    def perspectives(self, url):
        self.login("hr-1", "admin")
        results = self.client.get(f"{url}/results").json()["perspectives"]
        return {item["perspective"]: item for item in results}

    def test_answer_keeps_the_evaluator_perspective(self):
        url = self.open_assessment({"manager-1": "manager"})

        answer = self.respond(url, "manager-1", 4)

        self.assertEqual(answer["feedback_type"], "manager")
        with self.session_factory() as db:
            saved = db.query(EvaluationAnswer).one()
        self.assertEqual(saved.feedback_type, "manager")

    def test_each_perspective_has_a_consolidated_score(self):
        url = self.open_assessment(
            {"manager-1": "manager", "peer-1": "peer", "peer-2": "peer"}
        )
        self.respond(url, "manager-1", 5)
        self.respond(url, "peer-1", 3)
        self.assertIsNone(self.perspectives(url)["peer"]["average_score"])

        self.respond(url, "peer-2", 5)

        results = self.perspectives(url)
        self.assertEqual(results["manager"]["average_score"], 100.0)
        self.assertEqual(results["peer"]["average_score"], 75.0)
        self.assertEqual(results["peer"]["responses_count"], 2)

    def test_single_peer_cannot_be_derived_from_the_other_averages(self):
        url = self.open_assessment({"manager-1": "manager", "peer-1": "peer"})
        self.respond(url, "manager-1", 5)
        self.respond(url, "peer-1", 2)

        results = self.perspectives(url)

        self.assertEqual(results["peer"]["responses_count"], 1)
        self.assertIsNone(results["peer"]["average_score"])
        self.assertIsNone(results["manager"]["average_score"])

    def test_single_subordinate_hides_only_its_own_average(self):
        url = self.open_assessment(
            {"manager-1": "manager", "peer-1": "subordinate"}
        )
        self.respond(url, "manager-1", 5)
        self.respond(url, "peer-1", 2)

        results = self.perspectives(url)

        self.assertIsNone(results["subordinate"]["average_score"])
        self.assertEqual(results["manager"]["average_score"], 100.0)

    def test_evaluated_employee_only_sees_results_after_completion(self):
        url = self.open_assessment({"manager-1": "manager", "peer-1": "peer"})
        self.respond(url, "manager-1", 5)

        self.login("employee-1")
        self.assertEqual(self.client.get(f"{url}/results").status_code, 409)

        self.respond(url, "peer-1", 4)
        self.login("employee-1")
        response = self.client.get(f"{url}/results")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("peer-1", response.text)
        self.assertNotIn("manager-1", response.text)

    def test_participant_cannot_see_someone_elses_results(self):
        url = self.open_assessment({"manager-1": "manager"})

        self.login("manager-1")
        self.assertEqual(self.client.get(f"{url}/results").status_code, 403)

    def test_pending_list_shows_only_my_unsent_assessments(self):
        self.login("outsider-1")
        self.assertEqual(self.client.get(f"{BASE_URL}/pending").json(), [])

        self.login("hr-1", "admin")
        url = self.open_assessment({"peer-1": "peer", "peer-2": "peer"})

        self.login("peer-1")
        pending = self.client.get(f"{BASE_URL}/pending").json()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["employee_name"], "employee-1")
        self.assertEqual(pending[0]["feedback_type"], "peer")

        self.respond(url, "peer-1", 4)
        self.assertEqual(self.client.get(f"{BASE_URL}/pending").json(), [])

    def test_participant_can_resume_own_answers(self):
        url = self.open_assessment({"peer-1": "peer", "peer-2": "peer"})
        self.login("peer-1")
        self.client.put(
            f"{url}/questions/question-1/response",
            json={"score_value": 4},
        )

        mine = self.client.get(f"{url}/responses").json()
        self.login("peer-2")
        other = self.client.get(f"{url}/responses").json()

        self.assertEqual([item["score_value"] for item in mine], [4])
        self.assertEqual(other, [])

    def test_hr_closes_with_received_answers(self):
        url = self.open_assessment({"manager-1": "manager", "peer-1": "peer"})

        self.login("hr-1", "admin")
        empty = self.client.post(f"{url}/close")
        self.assertEqual(empty.status_code, 409)

        self.respond(url, "manager-1", 5)
        self.login("manager-1")
        self.assertEqual(self.client.post(f"{url}/close").status_code, 403)

        self.login("hr-1", "admin")
        closed = self.client.post(f"{url}/close")

        self.assertEqual(closed.status_code, 200, closed.text)
        self.assertEqual(closed.json()["status"], "completed")
        self.assertEqual(closed.json()["score"], 100.0)
        self.assertEqual(self.client.post(f"{url}/close").status_code, 409)

        self.login("peer-1")
        self.assertEqual(self.client.post(f"{url}/finalize").status_code, 409)


class TestLikertPersistence(AssessmentApiTestCase):
    def test_scale_and_question_are_saved_with_options(self):
        self.add_employees("hr-1")

        scale = self.client.post(
            "/api/v1/surveys/scales",
            json={"name": "Concordância"},
        )
        self.assertEqual(scale.status_code, 201, scale.text)

        question = self.client.post(
            "/api/v1/surveys/questions",
            json={"title": "Comunica-se bem?", "likert_scale_id": scale.json()["id"]},
        )
        self.assertEqual(question.status_code, 201, question.text)
        self.assertEqual(
            [item["score_value"] for item in question.json()["options"]],
            [1, 2, 3, 4, 5],
        )
        self.assertEqual(question.json()["created_by"]["id"], "hr-1")

        listed = self.client.get("/api/v1/surveys/questions").json()
        self.assertEqual([item["id"] for item in listed], [question.json()["id"]])

    def test_question_requires_existing_scale(self):
        response = self.client.post(
            "/api/v1/surveys/questions",
            json={"title": "Pergunta", "likert_scale_id": "ghost"},
        )

        self.assertEqual(response.status_code, 404)

    def test_scale_must_be_one_to_five(self):
        response = self.client.post(
            "/api/v1/surveys/scales",
            json={"name": "eNPS", "min_score": 0, "max_score": 10},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
