from assessment_support import AssessmentApiTestCase

from app.modules.goals.models import Goal
from app.modules.people.models import Employee

GOALS = "/api/v1/goals"


class GoalProgressTestCase(AssessmentApiTestCase):
    """Gestora > dev; a RH fica fora da hierarquia."""

    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "gestora", "dev", "outro")
        with self.session_factory() as db:
            db.get(Employee, "dev").manager_id = "gestora"
            db.add_all([
                Goal(id="g-dev", employee_id="dev", title="Entregas", target_value=10, current_value=2),
                Goal(id="g-fim", employee_id="dev", title="Antiga", target_value=1, current_value=1,
                     status="completed"),
                Goal(id="g-gestora", employee_id="gestora", title="Equipe", target_value=5),
            ])
            db.commit()

    def ask(self, goal_id="g-dev", value=6, note="Fechei 4 entregas"):
        return self.client.post(
            f"{GOALS}/{goal_id}/progress-requests", json={"requested_value": value, "note": note}
        )

    def goal(self, goal_id="g-dev"):
        with self.session_factory() as db:
            return db.get(Goal, goal_id)


class TestProgressRequest(GoalProgressTestCase):
    def test_owner_asks_and_value_waits_for_approval(self):
        self.login("dev")

        response = self.ask()

        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body["status"], "pending")
        self.assertEqual((body["previous_value"], body["requested_value"]), (2, 6))
        self.assertEqual(body["employee_name"], "dev")
        self.assertEqual(self.goal().current_value, 2)
        mine = {g["id"]: g for g in self.client.get(f"{GOALS}/").json()}
        self.assertEqual(mine["g-dev"]["latest_request"]["status"], "pending")
        self.assertIsNone(mine["g-fim"]["latest_request"])

    def test_one_pending_request_per_goal(self):
        self.login("dev")
        self.ask()

        self.assertEqual(self.ask(value=7).status_code, 409)

    def test_only_owner_of_an_active_goal_can_ask(self):
        self.login("gestora")
        self.assertEqual(self.ask().status_code, 403)

        self.login("dev")
        self.assertEqual(self.ask("g-fim").status_code, 409)
        self.assertEqual(self.ask("nao-existe").status_code, 404)
        self.assertEqual(self.ask(value=-1).status_code, 422)
