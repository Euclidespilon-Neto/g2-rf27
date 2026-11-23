from datetime import datetime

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
                Goal(accepted_at=datetime(2026, 1, 1), id="g-dev", employee_id="dev", title="Entregas", target_value=10, current_value=2),
                Goal(accepted_at=datetime(2026, 1, 1), id="g-fim", employee_id="dev", title="Antiga", target_value=1, current_value=1,
                     status="cancelled"),
                Goal(accepted_at=datetime(2026, 1, 1), id="g-gestora", employee_id="gestora", title="Equipe", target_value=5),
            ])
            db.commit()

    def ask(self, goal_id="g-dev", value=6.5, note="Fechei 4 entregas"):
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
        self.assertEqual((body["previous_value"], body["requested_value"]), (2, 6.5))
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


class TestProgressReview(GoalProgressTestCase):
    def pending_id(self, value=6):
        self.login("dev")
        return self.ask(value=value).json()["id"]

    def decide(self, request_id, action, comment=None):
        body = {} if comment is None else {"comment": comment}
        return self.client.post(f"{GOALS}/progress-requests/{request_id}/{action}", json=body)

    def test_supervisor_approves_and_goal_follows(self):
        request_id = self.pending_id(value=10)

        self.login("gestora")
        response = self.decide(request_id, "approve", "Conferido")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "approved")
        self.assertEqual(response.json()["reviewer_name"], "gestora")
        goal = self.goal()
        self.assertEqual((goal.current_value, goal.status), (10, "completed"))
        self.assertEqual(self.decide(request_id, "approve").status_code, 409)
        self.login("hr-1", "admin")
        self.assertEqual(self.client.get("/api/v1/permissions/audit?entity_type=goal_progress").json()[0]["action"], "goal.progress_approved")

    def test_reject_needs_a_reason_and_keeps_the_value(self):
        request_id = self.pending_id()
        self.login("gestora")

        self.assertEqual(self.decide(request_id, "reject").status_code, 422)
        response = self.decide(request_id, "reject", "Faltou a evidência")

        self.assertEqual(response.json()["status"], "rejected")
        self.assertEqual(response.json()["review_comment"], "Faltou a evidência")
        self.assertEqual(self.goal().current_value, 2)
        self.login("dev")
        self.assertEqual(self.ask(value=5).status_code, 201)

    def test_hr_approves_anyone_but_nobody_approves_own_request(self):
        request_id = self.pending_id()
        self.login("outro")
        self.assertEqual(self.decide(request_id, "approve").status_code, 403)

        self.login("hr-1", "admin")
        self.assertEqual(self.decide(request_id, "approve").status_code, 200)

        self.login("hr-1", "admin")
        with self.session_factory() as db:
            db.add(Goal(accepted_at=datetime(2026, 1, 1), id="g-hr", employee_id="hr-1", title="Minha", target_value=3))
            db.commit()
        own = self.ask("g-hr", value=3).json()["id"]
        self.assertEqual(self.decide(own, "approve").status_code, 403)

    def test_lowering_a_completed_goal_reopens_it(self):
        request_id = self.pending_id(value=10)
        self.login("gestora")
        self.decide(request_id, "approve")

        request_id = self.pending_id(value=4)
        self.login("gestora")
        self.decide(request_id, "approve")

        self.assertEqual((self.goal().current_value, self.goal().status), (4, "active"))


class TestProgressVisibility(GoalProgressTestCase):
    def ids(self, path):
        return sorted(item["id"] if "goal_id" not in item else item["goal_id"]
                      for item in self.client.get(f"{GOALS}{path}").json())

    def test_supervisor_sees_team_goals_and_pending_requests(self):
        self.login("dev")
        self.ask()
        self.assertEqual(self.ids("/"), ["g-dev", "g-fim"])
        self.assertEqual(self.ids("/progress-requests"), [])

        self.login("gestora")
        self.assertEqual(self.ids("/"), ["g-dev", "g-fim", "g-gestora"])
        self.assertEqual(self.ids("/progress-requests"), ["g-dev"])

        self.login("outro")
        self.assertEqual(self.ids("/"), [])
        self.assertEqual(self.ids("/progress-requests"), [])

    def test_history_lists_every_request_for_who_sees_the_goal(self):
        self.login("dev")
        first = self.ask(value=3).json()["id"]
        self.login("gestora")
        self.client.post(f"{GOALS}/progress-requests/{first}/reject", json={"comment": "Sem prova"})
        self.login("dev")
        self.ask(value=4)

        history = self.client.get(f"{GOALS}/g-dev/progress-requests").json()

        self.assertEqual([item["status"] for item in history], ["pending", "rejected"])
        self.assertEqual(history[1]["review_comment"], "Sem prova")
        self.login("outro")
        self.assertEqual(self.client.get(f"{GOALS}/g-dev/progress-requests").status_code, 404)


class TestProgressNotification(GoalProgressTestCase):
    def notifications(self):
        return [item for item in self.client.get("/api/v1/notifications/").json()
                if item["id"].startswith("goal-progress-")]

    def test_reviewer_is_notified_until_the_request_is_reviewed(self):
        self.login("dev")
        request_id = self.ask().json()["id"]
        self.assertEqual(self.notifications(), [])

        self.login("gestora")
        [item] = self.notifications()
        self.assertEqual(item["text"], "Aprovar progresso de dev")
        self.assertEqual(item["detail"], "Entregas: 2 → 6,5")
        self.assertEqual(item["href"], "/goals")

        self.client.post(f"{GOALS}/progress-requests/{request_id}/approve", json={})
        self.assertEqual(self.notifications(), [])
