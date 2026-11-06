from assessment_support import AssessmentApiTestCase

from app.main import app
from app.shared.dependencies import get_current_user


class TestRoutinesEndpoint(AssessmentApiTestCase):
    def keys(self, response):
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["total"], len(body["routines"]))
        return [routine["key"] for routine in body["routines"]]

    def test_employee_sees_only_own_routines(self):
        self.login("employee-1")

        keys = self.keys(self.client.get("/api/v1/routines/"))

        self.assertEqual(keys, ["answer_assessments", "track_goals", "read_documents", "read_procedures", "my_nine_box", "view_org_chart"])

    def test_hr_roles_see_management_routines(self):
        for role in ("admin", "hr", "RH"):
            with self.subTest(role=role):
                self.login("hr-1", role=role)

                keys = self.keys(self.client.get("/api/v1/routines/"))

                self.assertEqual(len(keys), 16)
                self.assertIn("upload_documents", keys)
                self.assertIn("manage_areas", keys)
                self.assertIn("manage_permissions", keys)
                self.assertIn("create_employees", keys)
                self.assertIn("view_nine_box", keys)

    def test_routines_link_to_pages(self):
        self.login("hr-1", role="hr")

        routines = self.client.get("/api/v1/routines/").json()["routines"]

        for routine in routines:
            self.assertTrue(routine["href"].startswith("/"))
            self.assertTrue(routine["name"])
            self.assertTrue(routine["group"])

    def test_requires_authentication(self):
        app.dependency_overrides.pop(get_current_user, None)

        response = self.client.get("/api/v1/routines/")

        self.assertEqual(response.status_code, 401)
