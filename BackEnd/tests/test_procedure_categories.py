from assessment_support import AssessmentApiTestCase

from app.modules.procedures.models import Procedure

CATEGORIES = "/api/v1/procedure-categories/"


class TestProcedureCategories(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla")

    def create(self, name):
        response = self.client.post(CATEGORIES, json={"name": name})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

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

    def test_category_in_use_cannot_be_deleted(self):
        category = self.create("Operações")
        with self.session_factory() as db:
            db.add(Procedure(title="Deploy", content="x", category_id=category["id"], created_by_id="hr-1"))
            db.commit()

        self.assertEqual(self.client.delete(f"{CATEGORIES}{category['id']}").status_code, 409)
        self.assertEqual(self.client.get(CATEGORIES).json()[0]["procedures"], 1)

    def test_everyone_lists_but_only_allowed_manage(self):
        category = self.create("Cultura")
        self.login("carla")

        self.assertEqual(self.client.get(CATEGORIES).status_code, 200)
        self.assertEqual(self.client.post(CATEGORIES, json={"name": "Nova"}).status_code, 403)
        self.assertEqual(self.client.patch(f"{CATEGORIES}{category['id']}", json={"name": "X y"}).status_code, 403)
        self.assertEqual(self.client.delete(f"{CATEGORIES}{category['id']}").status_code, 403)
