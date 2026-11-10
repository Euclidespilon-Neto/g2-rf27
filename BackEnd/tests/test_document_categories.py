from assessment_support import AssessmentApiTestCase
from test_documents import FakeEmbedder

from app.main import app
from app.modules.pops.router import get_embedder

CATEGORIES = "/api/v1/document-categories/"
DOCS = "/api/v1/documents/"


class TestDocumentCategories(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla")
        app.dependency_overrides[get_embedder] = lambda: FakeEmbedder()
        self.area = self.client.post("/api/v1/areas/", json={"name": "Tecnologia"}).json()

    def create(self, name):
        response = self.client.post(CATEGORIES, json={"name": name})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def upload(self, name, category_id=None):
        data = {"name": name, "area_id": self.area["id"]}
        if category_id is not None:
            data["category_id"] = category_id
        return self.client.post(DOCS, data=data, files={"file": ("d.txt", b"Texto", "text/plain")})

    def test_hr_creates_renames_and_deletes(self):
        ti = self.create("  TI  ")
        self.create("Onboarding")

        self.assertEqual([c["name"] for c in self.client.get(CATEGORIES).json()], ["Onboarding", "TI"])
        renamed = self.client.patch(f"{CATEGORIES}{ti['id']}", json={"name": "Tecnologia"})
        self.assertEqual(renamed.json()["name"], "Tecnologia")
        self.assertEqual(self.client.delete(f"{CATEGORIES}{ti['id']}").status_code, 204)
        self.assertEqual(self.client.delete(f"{CATEGORIES}{ti['id']}").status_code, 404)

    def test_names_are_unique_ignoring_case(self):
        self.create("RH")

        self.assertEqual(self.client.post(CATEGORIES, json={"name": "rh"}).status_code, 409)
        self.assertEqual(self.client.post(CATEGORIES, json={"name": " "}).status_code, 422)

    def test_document_uses_registered_category_and_filters(self):
        culture = self.create("Cultura")
        tagged = self.upload("Rituais", culture["id"])
        self.assertEqual(tagged.status_code, 201, tagged.text)
        self.assertEqual(tagged.json()["category_name"], "Cultura")
        self.assertEqual(self.upload("Sem categoria", "").json()["category_id"], None)
        self.assertEqual(self.upload("Inventada", "nao-existe").status_code, 422)

        filtered = self.client.get(DOCS, params={"category_id": culture["id"]}).json()
        self.assertEqual([d["name"] for d in filtered], ["Rituais"])

        self.client.patch(f"{CATEGORIES}{culture['id']}", json={"name": "Cultura e rituais"})
        self.assertEqual(self.client.get(f"{DOCS}{tagged.json()['id']}").json()["category_name"], "Cultura e rituais")

    def test_category_in_use_cannot_be_deleted(self):
        category = self.create("Operações")
        self.upload("Deploy", category["id"])

        self.assertEqual(self.client.delete(f"{CATEGORIES}{category['id']}").status_code, 409)
        self.assertEqual(self.client.get(CATEGORIES).json()[0]["documents"], 1)

    def test_everyone_lists_but_only_allowed_manage(self):
        category = self.create("Cultura")
        self.login("carla")

        self.assertEqual(self.client.get(CATEGORIES).status_code, 200)
        self.assertEqual(self.client.post(CATEGORIES, json={"name": "Nova"}).status_code, 403)
        self.assertEqual(self.client.patch(f"{CATEGORIES}{category['id']}", json={"name": "X y"}).status_code, 403)
        self.assertEqual(self.client.delete(f"{CATEGORIES}{category['id']}").status_code, 403)
