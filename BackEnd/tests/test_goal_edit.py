from datetime import datetime

from assessment_support import AssessmentApiTestCase

from app.modules.goals.models import Goal, GoalProgressRequest

GOALS = "/api/v1/goals"


class GoalEditTestCase(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "dev")
        with self.session_factory() as db:
            db.add(Goal(accepted_at=datetime(2026, 1, 1), id="g1", employee_id="dev", title="Entregas", target_value=10, current_value=8,
                        unit="entregas"))
            db.commit()

    def goal(self):
        with self.session_factory() as db:
            return db.get(Goal, "g1")


class TestGoalEdit(GoalEditTestCase):
    def edit(self, **changes):
        return self.client.patch(f"{GOALS}/g1", json=changes)

    def test_edits_fields_without_touching_the_current_value(self):
        response = self.edit(title="  Entregas do trimestre ", description="Roadmap", unit="itens",
                             due_date="2026-12-31", current_value=99)

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual((body["title"], body["unit"], body["due_date"]), ("Entregas do trimestre", "itens", "2026-12-31"))
        self.assertEqual(body["current_value"], 8)

    def test_target_change_completes_or_reopens_the_goal(self):
        self.assertEqual(self.edit(target_value=8).json()["status"], "completed")
        self.assertEqual(self.edit(target_value=12).json()["status"], "active")

    def test_cancel_and_reactivate(self):
        self.assertEqual(self.edit(status="cancelled").json()["status"], "cancelled")
        self.assertEqual(self.edit(target_value=5).json()["status"], "cancelled")
        self.assertEqual(self.edit(status="active").json()["status"], "completed")

    def test_rejects_invalid_values(self):
        self.edit(start_date="2026-11-01")

        self.assertEqual(self.edit(target_value=0).status_code, 422)
        self.assertEqual(self.edit(title="ab").status_code, 422)
        self.assertEqual(self.edit(title=None).status_code, 422)
        self.assertEqual(self.edit(due_date="2026-10-01").status_code, 422)
        self.assertEqual(self.edit(status="completed").status_code, 422)
        self.assertEqual(self.client.patch(f"{GOALS}/nao-existe", json={"title": "Outra"}).status_code, 404)
        self.assertEqual(self.goal().title, "Entregas")

    def test_requires_permission(self):
        self.login("dev")

        self.assertEqual(self.edit(title="Minha meta").status_code, 403)


class TestGoalDelete(GoalEditTestCase):
    def test_deletes_goal_with_its_progress_history(self):
        self.login("dev")
        self.client.post(f"{GOALS}/g1/progress-requests", json={"requested_value": 9})

        self.login("dev")
        self.assertEqual(self.client.delete(f"{GOALS}/g1").status_code, 403)

        self.login("hr-1", "admin")
        self.assertEqual(self.client.delete(f"{GOALS}/g1").status_code, 204)
        self.assertEqual(self.client.delete(f"{GOALS}/g1").status_code, 404)
        self.assertIsNone(self.goal())
        with self.session_factory() as db:
            self.assertEqual(db.query(GoalProgressRequest).count(), 0)
