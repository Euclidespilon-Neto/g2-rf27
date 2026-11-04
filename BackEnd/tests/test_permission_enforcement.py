from assessment_support import AssessmentApiTestCase

from app.modules.goals.models import Goal
from app.modules.people.models import Employee

GROUPS = "/api/v1/permissions/groups"


class TestPermissionEnforcement(AssessmentApiTestCase):
    """Rotas que passaram a depender das permissões em vez do papel."""

    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla", "ana")
        with self.session_factory() as db:
            # A lista de pessoas valida o CPF na resposta.
            for index, employee in enumerate(db.query(Employee).all()):
                employee.cpf = f"{index:011d}"
            db.add_all([
                Goal(id="g-carla", employee_id="carla", title="Meta da Carla", target_value=1),
                Goal(id="g-ana", employee_id="ana", title="Meta da Ana", target_value=1),
            ])
            db.commit()

    def grant(self, user_id, *permissions):
        self.login("hr-1", "admin")
        group = self.client.post(
            GROUPS, json={"name": f"Grupo {user_id} {' '.join(permissions)}"[:80], "permissions": list(permissions)}
        ).json()
        self.client.post(f"{GROUPS}/{group['id']}/members/{user_id}")
        self.login(user_id)

    def goal_payload(self):
        return {"employee_id": "ana", "title": "Nova meta", "target_value": 10}

    def test_goals_require_create_and_list_only_own_without_view(self):
        self.login("carla")

        self.assertEqual(self.client.post("/api/v1/goals/", json=self.goal_payload()).status_code, 403)
        self.assertEqual(
            [goal["id"] for goal in self.client.get("/api/v1/goals/").json()], ["g-carla"]
        )
        self.assertEqual(self.client.get("/api/v1/performance/p2/ana").status_code, 403)

        self.grant("carla", "goals.create", "goals.view")
        self.assertEqual(self.client.post("/api/v1/goals/", json=self.goal_payload()).status_code, 201)
        self.assertEqual(len(self.client.get("/api/v1/goals/").json()), 3)
        self.assertEqual(self.client.get("/api/v1/performance/p2/ana").status_code, 200)

    def test_people_require_create_and_list_only_self_without_view(self):
        payload = {
            "full_name": "Nova Pessoa", "email": "nova@cultureos.com",
            "password": "Senha-forte-123", "cpf": "52998224725",
        }
        self.login("carla")

        self.assertEqual(self.client.post("/api/v1/people/", json=payload).status_code, 403)
        self.assertEqual([p["id"] for p in self.client.get("/api/v1/people/").json()], ["carla"])

        self.grant("carla", "goals.create")
        self.assertEqual(len(self.client.get("/api/v1/people/").json()), 3)

    def nine_box_ids(self):
        response = self.client.get("/api/v1/performance/nine-box")
        self.assertEqual(response.status_code, 200, response.text)
        return sorted(item["employee_id"] for item in response.json())

    def test_nine_box_shows_self_and_team_and_all_only_with_permission(self):
        with self.session_factory() as db:
            db.get(Employee, "ana").manager_id = "carla"
            db.commit()

        self.login("ana")
        self.assertEqual(self.nine_box_ids(), ["ana"])
        self.assertEqual(self.client.get("/api/v1/performance/nine-box/carla").status_code, 403)

        self.login("carla")
        self.assertEqual(self.nine_box_ids(), ["ana", "carla"])
        self.assertEqual(self.client.get("/api/v1/performance/nine-box/ana").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/performance/nine-box/hr-1").status_code, 403)

        self.grant("carla", "nine_box.view")
        self.login("carla")
        self.assertEqual(self.nine_box_ids(), ["ana", "carla", "hr-1"])

    def test_potential_only_for_own_team_without_company_view(self):
        potential = {"learning_agility": 4, "leadership": 4, "ambition": 4}
        with self.session_factory() as db:
            db.get(Employee, "ana").manager_id = "carla"
            db.commit()

        self.login("carla")
        self.assertEqual(
            self.client.post("/api/v1/performance/potential/ana", json=potential).status_code, 403
        )

        self.grant("carla", "potential.create")
        self.login("carla")
        self.assertEqual(
            self.client.post("/api/v1/performance/potential/ana", json=potential).status_code, 201
        )
        outside = self.client.post("/api/v1/performance/potential/hr-1", json=potential)
        self.assertEqual(outside.status_code, 403)
        self.assertIn("sua equipe", outside.json()["detail"])

        self.grant("carla", "potential.create", "nine_box.view")
        self.login("carla")
        self.assertEqual(
            self.client.post("/api/v1/performance/potential/hr-1", json=potential).status_code, 201
        )

    def test_assessment_actions_follow_permissions(self):
        body = {"employee_id": "ana", "participants": [{"evaluator_id": "hr-1", "feedback_type": "manager"}]}
        assessment = self.create_assessment("ana", {"hr-1": "manager"})
        self.login("carla")

        self.assertEqual(self.client.post("/api/v1/assessment/360/", json=body).status_code, 403)
        self.assertEqual(
            self.client.post(f"/api/v1/assessment/360/{assessment['id']}/close").status_code, 403
        )
        self.assertEqual(
            self.client.post("/api/v1/surveys/scales", json={"name": "Escala"}).status_code, 403
        )
        self.assertEqual(self.client.get("/api/v1/assessment/360/").json(), [])

        self.grant("carla", "assessments.create", "assessments.view", "assessment_questions.create")
        self.assertEqual(self.client.post("/api/v1/assessment/360/", json=body).status_code, 201)
        self.assertEqual(len(self.client.get("/api/v1/assessment/360/").json()), 2)
        scale = self.client.post("/api/v1/surveys/scales", json={"name": "Escala"})
        self.assertEqual(scale.status_code, 201, scale.text)
        question = self.client.post(
            "/api/v1/surveys/questions",
            json={"title": "Nova?", "likert_scale_id": scale.json()["id"]},
        )
        self.assertEqual(question.status_code, 201, question.text)
        self.assertEqual(
            self.client.post(f"/api/v1/assessment/360/{assessment['id']}/close").status_code, 403
        )
