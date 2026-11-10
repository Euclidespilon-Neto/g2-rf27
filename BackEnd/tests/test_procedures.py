from assessment_support import AssessmentApiTestCase

from app.modules.people.models import Employee
from app.modules.procedures.models import Procedure

PROCEDURES = "/api/v1/procedures/"
AREAS = "/api/v1/areas/"


class ProceduresTestCase(AssessmentApiTestCase):
    """RH (hr-1) fora da hierarquia; Carla e Ana na Tecnologia; Bia sem área."""

    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla", "ana", "bia")
        self.tech = self.client.post(AREAS, json={"name": "Tecnologia"}).json()
        self.finance = self.client.post(AREAS, json={"name": "Financeiro"}).json()
        for person in ("carla", "ana"):
            self.client.post(f"{AREAS}{self.tech['id']}/members/{person}")
        self.money = self.client.post("/api/v1/procedure-categories/", json={"name": "Financeiro"}).json()

    def create(self, title="Abertura de chamado", **fields):
        response = self.client.post(
            PROCEDURES, json={"title": title, "content": "# Passos\n1. Abrir", **fields}
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def publish(self, procedure_id):
        with self.session_factory() as db:
            db.get(Procedure, procedure_id).status = "published"
            db.commit()

    def titles(self, **params):
        response = self.client.get(PROCEDURES, params=params)
        self.assertEqual(response.status_code, 200, response.text)
        return sorted(p["title"] for p in response.json())


class TestProcedureRules(ProceduresTestCase):
    def test_new_procedure_is_a_draft_and_hr_chooses_any_area(self):
        general = self.create("Código de conduta", status="published")
        finance = self.create("Reembolso", area_id=self.finance["id"], category_id=self.money["id"])

        self.assertEqual(general["status"], "draft")
        self.assertIsNone(general["area_id"])
        self.assertEqual(general["created_by_name"], "hr-1")
        self.assertEqual(finance["area_name"], "Financeiro")
        self.assertEqual((finance["category"], finance["category_id"]), ("Financeiro", self.money["id"]))

    def test_employee_only_writes_for_own_area(self):
        self.login("carla")

        mine = self.create("Deploy")
        self.assertEqual(mine["area_name"], "Tecnologia")
        self.assertEqual(self.create("Outro", area_id=self.tech["id"])["area_id"], self.tech["id"])
        other = self.client.post(PROCEDURES, json={"title": "X", "content": "x", "area_id": self.finance["id"]})
        self.assertEqual(other.status_code, 403)

        self.login("bia")
        no_area = self.client.post(PROCEDURES, json={"title": "X", "content": "x"})
        self.assertEqual(no_area.status_code, 409)

    def test_category_must_be_registered(self):
        response = self.client.post(PROCEDURES, json={"title": "X", "content": "x", "category_id": "inventada"})
        self.assertEqual(response.status_code, 422)

    def test_old_text_categories_become_registered(self):
        from app.modules.procedures.models import ProcedureCategory
        from app.modules.procedures.service import backfill_categories

        with self.session_factory() as db:
            db.add_all([
                Procedure(id="old-1", title="A", content="x", category="financeiro"),
                Procedure(id="old-2", title="B", content="x", category="  Cultura  "),
            ])
            db.commit()
            self.assertEqual(backfill_categories(db), 2)
            self.assertEqual(backfill_categories(db), 0)
            names = sorted(c.name for c in db.query(ProcedureCategory).all())
            self.assertEqual(names, ["Cultura", "Financeiro"])
            self.assertEqual(db.get(Procedure, "old-1").category_id, self.money["id"])

    def test_rejects_invalid_payloads(self):
        self.assertEqual(self.client.post(PROCEDURES, json={"title": "  ", "content": "x"}).status_code, 422)
        self.assertEqual(self.client.post(PROCEDURES, json={"title": "Ok", "content": ""}).status_code, 422)
        self.assertEqual(
            self.client.post(PROCEDURES, json={"title": "Ok", "content": "x", "area_id": "nao-existe"}).status_code,
            404,
        )

    def test_only_author_or_hr_edits_and_editing_returns_to_draft(self):
        self.login("carla")
        procedure = self.create()
        url = f"{PROCEDURES}{procedure['id']}"
        self.publish(procedure["id"])

        edited = self.client.patch(url, json={"content": "Texto novo"}).json()
        self.assertEqual((edited["version"], edited["status"]), (2, "draft"))
        self.assertEqual(self.client.patch(url, json={"area_id": self.finance["id"]}).status_code, 403)

        self.publish(procedure["id"])
        self.login("ana")
        self.assertEqual(self.client.patch(url, json={"title": "Da Ana"}).status_code, 403)

        self.login("hr-1", "admin")
        moved = self.client.patch(url, json={"area_id": None}).json()
        self.assertIsNone(moved["area_id"])

    def test_searches_text_and_filters(self):
        self.create("Férias", summary="Como pedir férias")
        self.create("Reembolso", category_id=self.money["id"], area_id=self.finance["id"])
        backup = self.create("Backup", content="Rodar o script de backup noturno")
        self.publish(backup["id"])

        self.assertEqual(self.titles(q="PEDIR"), ["Férias"])
        self.assertEqual(self.titles(q="financeiro"), ["Reembolso"])
        self.assertEqual(self.titles(q="noturno"), ["Backup"])
        self.assertEqual(self.titles(area_id=self.finance["id"]), ["Reembolso"])
        self.assertEqual(self.titles(status="published"), ["Backup"])
        self.assertEqual(self.titles(category_id=self.money["id"]), ["Reembolso"])

    def test_employee_sees_published_of_own_area_and_own_drafts(self):
        for title, area in (("Geral", None), ("Da tecnologia", self.tech["id"]), ("Do financeiro", self.finance["id"])):
            self.publish(self.create(title, area_id=area)["id"])
        self.create("Rascunho do RH")

        self.login("carla")
        self.create("Meu rascunho")
        self.assertEqual(self.titles(), ["Da tecnologia", "Geral", "Meu rascunho"])

        self.login("ana")
        self.assertEqual(self.titles(), ["Da tecnologia", "Geral"])

    def test_creator_or_delete_permission_can_delete(self):
        mine = self.create("Do RH")
        self.login("carla")
        carla = self.create("Da Carla")

        self.assertEqual(self.client.delete(f"{PROCEDURES}{mine['id']}").status_code, 404)
        self.assertEqual(self.client.delete(f"{PROCEDURES}{carla['id']}").status_code, 204)

        self.login("hr-1", "admin")
        self.assertEqual(self.client.delete(f"{PROCEDURES}{mine['id']}").status_code, 204)
        self.assertEqual(self.titles(), [])


class TestApprovalFlow(ProceduresTestCase):
    """Ana > Carla (gestora) > Diretor (gerente)."""

    def setUp(self):
        super().setUp()
        self.add_employees("diretor")
        with self.session_factory() as db:
            db.get(Employee, "ana").manager_id = "carla"
            db.get(Employee, "carla").manager_id = "diretor"
            db.commit()
        self.login("ana")
        self.procedure = self.create("Deploy seguro")
        self.url = f"{PROCEDURES}{self.procedure['id']}"

    def act(self, action, comment=None):
        body = {} if comment is None else {"comment": comment}
        return self.client.post(f"{self.url}/{action}", json=body)

    def test_supervisor_then_manager_publish(self):
        submitted = self.act("submit").json()
        self.assertEqual((submitted["status"], submitted["current_reviewer_name"]), ("pending_supervisor", "carla"))
        self.assertEqual(self.act("approve").status_code, 403)

        self.login("diretor")
        self.assertEqual(self.act("approve").status_code, 403)

        self.login("carla")
        step = self.act("approve", "Ok para mim").json()
        self.assertEqual((step["status"], step["current_reviewer_name"]), ("pending_manager", "diretor"))

        self.login("diretor")
        published = self.act("approve").json()
        self.assertEqual(published["status"], "published")
        self.assertEqual([r["action"] for r in published["reviews"]], ["submitted", "approved", "approved"])
        self.assertEqual(published["reviews"][1]["comment"], "Ok para mim")

        self.login("ana")
        self.assertEqual(self.act("approve").status_code, 409)

    def test_reject_needs_reason_and_author_resubmits(self):
        self.act("submit")
        self.login("carla")

        self.assertEqual(self.act("reject").status_code, 422)
        rejected = self.act("reject", "Faltou o passo de rollback").json()
        self.assertEqual((rejected["status"], rejected["rejection_reason"]), ("rejected", "Faltou o passo de rollback"))

        self.login("ana")
        self.assertEqual(self.act("submit").json()["status"], "pending_supervisor")

    def test_missing_links_are_skipped(self):
        with self.session_factory() as db:
            db.get(Employee, "carla").manager_id = None
            db.commit()
        self.act("submit")
        self.login("carla")
        self.assertEqual(self.act("approve").json()["status"], "published")

        self.login("diretor")
        with self.session_factory() as db:
            db.get(Employee, "diretor").area_id = self.tech["id"]
            db.commit()
        top = self.create("Do diretor")
        self.assertEqual(self.client.post(f"{PROCEDURES}{top['id']}/submit").json()["status"], "published")

    def test_hr_reviews_any_step_but_nobody_reviews_own(self):
        self.act("submit")

        self.login("hr-1", "admin")
        self.assertEqual(self.act("approve").json()["status"], "pending_manager")

        hr_procedure = self.create("Do RH")
        hr_url = f"{PROCEDURES}{hr_procedure['id']}"
        self.assertEqual(self.client.post(f"{hr_url}/submit").json()["status"], "published")

    def test_editing_while_pending_returns_to_draft(self):
        self.act("submit")

        edited = self.client.patch(self.url, json={"title": "Deploy seguro v2"}).json()

        self.assertEqual(edited["status"], "draft")
        self.assertIsNone(edited["current_reviewer_name"])


class TestApprovalQueue(TestApprovalFlow):
    def queue(self):
        return [p["title"] for p in self.client.get(f"{PROCEDURES}approvals").json()]

    def bell(self):
        return [n["text"] for n in self.client.get("/api/v1/notifications/").json()
                if n["id"].startswith("procedure-")]

    def test_queue_and_bell_follow_the_current_step(self):
        self.act("submit")

        self.login("carla")
        self.assertEqual(self.queue(), ["Deploy seguro"])
        self.assertEqual(self.bell(), ["Aprovar procedimento: Deploy seguro"])
        self.login("diretor")
        self.assertEqual(self.queue(), [])

        self.login("carla")
        self.act("approve")
        self.assertEqual(self.queue(), [])
        self.login("diretor")
        self.assertEqual(self.queue(), ["Deploy seguro"])
        self.login("ana")
        self.assertEqual(self.queue(), [])
