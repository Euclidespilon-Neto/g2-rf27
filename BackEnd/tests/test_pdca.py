from assessment_support import AssessmentApiTestCase

from app.modules.people.models import Employee

URL = "/api/v1/assessment/360"


class PdcaTestCase(AssessmentApiTestCase):
    """Gestora > dev; o RH fica fora da hierarquia."""

    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "gestora", "dev", "outro")
        with self.session_factory() as db:
            db.get(Employee, "dev").manager_id = "gestora"
            db.commit()
        self.assessment = self.create_assessment("dev", {"gestora": "manager", "dev": "self"})

    def plan(self, **changes):
        body = {
            "current_stage": "do",
            "objectives": ["  Melhorar a comunicação com o time  "],
            "development_actions": [
                {"competency": "Comunicação", "action": "Conduzir a daily por um mês", "deadline": "2026-12-15"},
                {"competency": "Entrega", "action": "Quebrar tarefas em partes menores"},
            ],
            **changes,
        }
        return self.client.put(f"{URL}/{self.assessment['id']}/pdca", json=body)


class TestManagerPlan(PdcaTestCase):
    def test_supervisor_saves_the_plan(self):
        self.login("gestora")

        response = self.plan()

        self.assertEqual(response.status_code, 200, response.text)
        pdca = response.json()["pdca"]
        self.assertEqual(pdca["current_stage"], "do")
        self.assertEqual(pdca["objectives"], ["Melhorar a comunicação com o time"])
        self.assertEqual(pdca["development_actions"][0]["deadline"], "2026-12-15")
        self.assertFalse(pdca["development_actions"][1]["completed"])

    def test_hr_saves_and_others_cannot(self):
        self.assertEqual(self.plan().status_code, 200)

        self.login("outro")
        self.assertEqual(self.plan().status_code, 403)

    def test_rejects_blank_or_too_long_content(self):
        self.login("gestora")

        blank = {"competency": " ", "action": "Algo"}
        self.assertEqual(self.plan(development_actions=[blank]).status_code, 422)
        self.assertEqual(self.plan(objectives=["x" * 201]).status_code, 422)
        self.assertEqual(self.plan(objectives=["ok"] * 11).status_code, 422)
        self.assertEqual(self.plan(current_stage="talvez").status_code, 422)
