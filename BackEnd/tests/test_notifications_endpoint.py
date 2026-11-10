from datetime import date, datetime, timedelta

from assessment_support import AssessmentApiTestCase

from app.main import app
from app.modules.assessment.assessment_360.models import EvaluationSubmission
from app.modules.goals.models import Goal
from app.shared.dependencies import get_current_user


class TestNotificationsEndpoint(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("employee-1", "peer-1", "outsider-1")
        self.assessment = self.create_assessment(
            "employee-1", {"peer-1": "peer"}
        )
        today = date.today()
        with self.session_factory() as db:
            db.add_all([
                Goal(accepted_at=datetime(2026, 1, 1), id="soon", employee_id="peer-1", title="Meta próxima",
                     target_value=1, due_date=today + timedelta(days=3)),
                Goal(accepted_at=datetime(2026, 1, 1), id="late", employee_id="peer-1", title="Meta vencida",
                     target_value=1, due_date=today - timedelta(days=1)),
                Goal(accepted_at=datetime(2026, 1, 1), id="later", employee_id="peer-1", title="Meta futura",
                     target_value=1, due_date=today + timedelta(days=30)),
                Goal(accepted_at=datetime(2026, 1, 1), id="other", employee_id="outsider-1", title="Meta alheia",
                     target_value=1, due_date=today + timedelta(days=2)),
                Goal(accepted_at=datetime(2026, 1, 1), id="done", employee_id="peer-1", title="Meta concluída",
                     target_value=1, due_date=today + timedelta(days=2),
                     status="completed"),
            ])
            db.commit()

    def test_returns_only_my_pending_items_and_distinguishes_overdue(self):
        self.login("peer-1")
        response = self.client.get("/api/v1/notifications/")

        self.assertEqual(response.status_code, 200, response.text)
        items = {item["id"]: item for item in response.json()}
        self.assertEqual(set(items), {
            f"assessment-{self.assessment['id']}", "goal-soon", "goal-late"
        })
        self.assertEqual(items["goal-soon"]["href"], "/goals")
        self.assertIn("prazo próximo", items["goal-soon"]["text"])
        self.assertIn("atrasada", items["goal-late"]["text"])
        self.assertIn("Venceu em", items["goal-late"]["detail"])
        self.assertEqual(
            items[f"assessment-{self.assessment['id']}"]["href"],
            "/assessments",
        )

        with self.session_factory() as db:
            db.add(EvaluationSubmission(
                assessment_id=self.assessment["id"], evaluator_id="peer-1"
            ))
            db.commit()
        after_submission = self.client.get("/api/v1/notifications/").json()
        self.assertNotIn(
            f"assessment-{self.assessment['id']}",
            {item["id"] for item in after_submission},
        )

    def test_requires_authentication(self):
        app.dependency_overrides.pop(get_current_user)
        self.assertEqual(
            self.client.get("/api/v1/notifications/").status_code, 401
        )
