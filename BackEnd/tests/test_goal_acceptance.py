from datetime import date

from assessment_support import AssessmentApiTestCase

from app.modules.goals.models import Goal

GOALS = "/api/v1/goals"


class GoalAcceptanceTestCase(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "dev", "outro")
        with self.session_factory() as db:
            db.get(self.Employee, "dev").manager_id = "hr-1"
            db.add_all([
                Goal(id="g1", employee_id="dev", title="Entregas", target_value=10, current_value=4,
                     unit="entregas", due_date=date(2026, 12, 31)),
                Goal(id="g-cancel", employee_id="dev", title="Antiga", target_value=1, status="cancelled"),
            ])
            db.commit()

    @property
    def Employee(self):
        from app.modules.people.models import Employee
        return Employee

    def accept(self, goal_id="g1"):
        return self.client.post(f"{GOALS}/{goal_id}/accept")


class TestAcceptGoal(GoalAcceptanceTestCase):
    def test_owner_accepts_and_audit_keeps_a_snapshot(self):
        self.login("dev")

        response = self.accept()

        self.assertEqual(response.status_code, 200, response.text)
        self.assertIsNotNone(response.json()["accepted_at"])
        [record] = self.client.get(f"{GOALS}/g1/acceptances").json()
        self.assertEqual((record["employee_id"], record["title"], record["target_value"], record["unit"],
                          record["due_date"]), ("dev", "Entregas", 10, "entregas", "2026-12-31"))
        self.assertEqual(self.accept().status_code, 409)

    def test_only_owner_of_a_live_goal_accepts(self):
        self.login("outro")
        self.assertEqual(self.accept().status_code, 403)
        self.assertEqual(self.client.get(f"{GOALS}/g1/acceptances").status_code, 404)

        self.login("dev")
        self.assertEqual(self.accept("g-cancel").status_code, 409)
        self.assertEqual(self.accept("nao-existe").status_code, 404)
