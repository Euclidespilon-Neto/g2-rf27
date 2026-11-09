from assessment_support import AssessmentApiTestCase

from app.modules.procedures.models import Procedure

PROCEDURES = "/api/v1/procedures/"
AREAS = "/api/v1/areas/"


class ProceduresTestCase(AssessmentApiTestCase):
    """RH (hr-1) fora da hierarquia; Carla e Ana na Tecnologia; Bia sem área."""

    def setUp(self):
        super().setUp()
        Procedure.__table__.create(bind=self.engine)
        self.add_employees("hr-1", "carla", "ana", "bia")
        self.tech = self.client.post(AREAS, json={"name": "Tecnologia"}).json()
        self.finance = self.client.post(AREAS, json={"name": "Financeiro"}).json()
        for person in ("carla", "ana"):
            self.client.post(f"{AREAS}{self.tech['id']}/members/{person}")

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
        finance = self.create("Reembolso", area_id=self.finance["id"], category="Financeiro")

        self.assertEqual(general["status"], "draft")
        self.assertIsNone(general["area_id"])
        self.assertEqual(general["created_by_name"], "hr-1")
        self.assertEqual(finance["area_name"], "Financeiro")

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
        self.create("Reembolso", category="Financeiro", area_id=self.finance["id"])
        backup = self.create("Backup", content="Rodar o script de backup noturno")
        self.publish(backup["id"])

        self.assertEqual(self.titles(q="PEDIR"), ["Férias"])
        self.assertEqual(self.titles(q="financeiro"), ["Reembolso"])
        self.assertEqual(self.titles(q="noturno"), ["Backup"])
        self.assertEqual(self.titles(area_id=self.finance["id"]), ["Reembolso"])
        self.assertEqual(self.titles(status="published"), ["Backup"])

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
