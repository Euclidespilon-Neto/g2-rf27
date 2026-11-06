from assessment_support import AssessmentApiTestCase

from app.modules.procedures.models import Procedure

PROCEDURES = "/api/v1/procedures/"
AREAS = "/api/v1/areas/"


class TestProcedures(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        Procedure.__table__.create(bind=self.engine)
        self.add_employees("hr-1", "carla", "ana")
        self.tech = self.client.post(AREAS, json={"name": "Tecnologia"}).json()
        self.finance = self.client.post(AREAS, json={"name": "Financeiro"}).json()
        self.client.post(f"{AREAS}{self.tech['id']}/members/carla")

    def create(self, title="Abertura de chamado", **fields):
        response = self.client.post(
            PROCEDURES, json={"title": title, "content": "# Passos\n1. Abrir", **fields}
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def titles(self, **params):
        response = self.client.get(PROCEDURES, params=params)
        self.assertEqual(response.status_code, 200, response.text)
        return sorted(p["title"] for p in response.json())

    def test_creates_with_and_without_area(self):
        general = self.create("Código de conduta")
        tech = self.create("Deploy", area_id=self.tech["id"], category="Operações")

        self.assertIsNone(general["area_id"])
        self.assertIsNone(general["area_name"])
        self.assertEqual(general["status"], "published")
        self.assertEqual(general["version"], 1)
        self.assertEqual(general["created_by_id"], "hr-1")
        self.assertEqual(general["updated_by_name"], "hr-1")
        self.assertEqual(tech["area_name"], "Tecnologia")
        self.assertEqual(tech["category"], "Operações")
        self.assertEqual(self.client.get(f"{PROCEDURES}{tech['id']}").json()["content"], "# Passos\n1. Abrir")

    def test_rejects_invalid_payloads(self):
        self.assertEqual(self.client.post(PROCEDURES, json={"title": "  ", "content": "x"}).status_code, 422)
        self.assertEqual(self.client.post(PROCEDURES, json={"title": "Ok", "content": ""}).status_code, 422)
        self.assertEqual(
            self.client.post(PROCEDURES, json={"title": "Ok", "content": "x", "status": "arquivado"}).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(PROCEDURES, json={"title": "Ok", "content": "x", "area_id": "nao-existe"}).status_code,
            404,
        )

    def test_searches_text_and_filters(self):
        self.create("Férias", summary="Como pedir férias")
        self.create("Reembolso", category="Financeiro", area_id=self.finance["id"])
        self.create("Backup", content="Rodar o script de backup noturno", status="draft")

        self.assertEqual(self.titles(q="PEDIR"), ["Férias"])
        self.assertEqual(self.titles(q="reemb"), ["Reembolso"])
        self.assertEqual(self.titles(q="financeiro"), ["Reembolso"])
        self.assertEqual(self.titles(q="noturno"), ["Backup"])
        self.assertEqual(self.titles(area_id=self.finance["id"]), ["Reembolso"])
        self.assertEqual(self.titles(status="draft"), ["Backup"])

    def test_editing_content_bumps_version(self):
        procedure = self.create()
        url = f"{PROCEDURES}{procedure['id']}"

        renamed = self.client.patch(url, json={"title": "Novo título"}).json()
        self.assertEqual((renamed["title"], renamed["version"]), ("Novo título", 1))

        self.login("carla")
        edited = self.client.patch(url, json={"content": "Texto novo", "area_id": self.tech["id"]})
        self.assertEqual(edited.status_code, 200, edited.text)
        self.assertEqual(edited.json()["version"], 2)
        self.assertEqual(edited.json()["updated_by_name"], "carla")

        same = self.client.patch(url, json={"content": "Texto novo", "area_id": None}).json()
        self.assertEqual(same["version"], 2)
        self.assertIsNone(same["area_id"])

    def test_employee_sees_general_own_area_and_own_drafts(self):
        self.create("Geral")
        self.create("Da tecnologia", area_id=self.tech["id"])
        finance = self.create("Do financeiro", area_id=self.finance["id"])
        self.create("Rascunho do RH", status="draft")

        self.login("carla")
        self.create("Meu rascunho", status="draft", area_id=self.finance["id"])

        self.assertEqual(self.titles(), ["Da tecnologia", "Geral", "Meu rascunho"])
        self.assertEqual(self.client.get(f"{PROCEDURES}{finance['id']}").status_code, 404)
        self.assertEqual(self.client.patch(f"{PROCEDURES}{finance['id']}", json={"title": "x y"}).status_code, 404)

        self.login("ana")
        self.assertEqual(self.titles(), ["Geral"])

    def test_creator_or_delete_permission_can_delete(self):
        mine = self.create("Do RH")
        self.login("carla")
        carla = self.create("Da Carla")

        self.assertEqual(self.client.delete(f"{PROCEDURES}{mine['id']}").status_code, 403)
        self.assertEqual(self.client.delete(f"{PROCEDURES}{carla['id']}").status_code, 204)
        self.assertEqual(self.client.get(f"{PROCEDURES}{carla['id']}").status_code, 404)

        self.login("hr-1", "admin")
        self.assertEqual(self.client.delete(f"{PROCEDURES}{mine['id']}").status_code, 204)
        self.assertEqual(self.titles(), [])
