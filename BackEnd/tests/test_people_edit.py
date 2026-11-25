from assessment_support import AssessmentApiTestCase

from app.modules.people.models import Employee
from app.modules.permissions.models import PermissionGroup, PermissionGroupMember, PermissionGroupPermission

PEOPLE = "/api/v1/people"


class PeopleEditTestCase(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "ana", "bruno")
        with self.session_factory() as db:
            for index, employee in enumerate(db.query(Employee).order_by(Employee.id).all()):
                employee.cpf = f"{index:011d}"
            db.commit()

    def grant(self, user_id, *permissions):
        with self.session_factory() as db:
            db.add(PermissionGroup(
                name=f"Teste {permissions}",
                permissions=[
                    PermissionGroupPermission(permission_key=permission)
                    for permission in permissions
                ],
                members=[PermissionGroupMember(employee_id=user_id)],
            ))
            db.commit()


class TestCpfProtection(PeopleEditTestCase):
    def test_list_never_returns_cpf(self):
        people = self.client.get(f"{PEOPLE}/").json()

        self.assertEqual(len(people), 3)
        self.assertTrue(all("cpf" not in person for person in people))

    def test_list_respects_permission_scope(self):
        self.login("ana")

        people = self.client.get(f"{PEOPLE}/").json()

        self.assertEqual([person["id"] for person in people], ["ana"])

        self.grant("ana", "employees.view")
        people = self.client.get(f"{PEOPLE}/").json()

        self.assertEqual({person["id"] for person in people}, {"hr-1", "ana", "bruno"})


class TestAdmissionDate(PeopleEditTestCase):
    def payload(self, **extra):
        return {"full_name": "Davi", "email": "davi@cultureos.com", "cpf": "52998224725",
                "password": "SenhaSegura123", **extra}

    def test_create_requires_permission(self):
        self.login("ana")

        response = self.client.post(f"{PEOPLE}/", json=self.payload())

        self.assertEqual(response.status_code, 403)

    def test_saves_admission_date_and_rejects_future(self):
        created = self.client.post(f"{PEOPLE}/", json=self.payload(admission_date="2026-08-01"))

        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["admission_date"], "2026-08-01")
        future = self.client.post(f"{PEOPLE}/", json=self.payload(email="x@cultureos.com", admission_date="2999-01-01"))
        self.assertEqual(future.status_code, 422)


class TestEditEmployee(PeopleEditTestCase):
    def test_detail_hides_cpf_without_update_permission(self):
        self.assertEqual(self.client.get(f"{PEOPLE}/ana").json()["cpf"], "00000000000")

        self.login("ana")
        self.assertEqual(self.client.get(f"{PEOPLE}/ana").json()["cpf"], "00000000000")
        self.assertEqual(self.client.get(f"{PEOPLE}/bruno").status_code, 403)
        self.assertEqual(self.client.get(f"{PEOPLE}/nao-existe").status_code, 404)

    def test_edits_fields_and_keeps_email_and_cpf_unique(self):
        response = self.client.patch(f"{PEOPLE}/ana", json={
            "full_name": " Ana Souza ", "position": "Analista Sênior", "admission_date": "2026-06-01",
            "monthly_working_hours": 160, "role": "admin", "password": "outra-senha",
        })

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual((body["full_name"], body["position"], body["admission_date"]),
                         ("Ana Souza", "Analista Sênior", "2026-06-01"))
        self.assertEqual(body["role"], "employee")
        self.assertEqual(self.client.patch(f"{PEOPLE}/ana", json={"email": "bruno@cultureos.com"}).status_code, 409)
        self.assertEqual(self.client.patch(f"{PEOPLE}/ana", json={"cpf": "00000000002"}).status_code, 409)
        self.assertEqual(self.client.patch(f"{PEOPLE}/ana", json={"full_name": None}).status_code, 422)
        self.assertEqual(self.client.patch(f"{PEOPLE}/ana", json={"admission_date": "2999-01-01"}).status_code, 422)

    def test_edit_requires_permission(self):
        self.login("ana")

        self.assertEqual(self.client.patch(f"{PEOPLE}/ana", json={"position": "CEO"}).status_code, 403)


class TestDeactivateEmployee(PeopleEditTestCase):
    def test_deactivates_and_reactivates(self):
        response = self.client.post(f"{PEOPLE}/ana/deactivate")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["is_active"])
        chart = [node["id"] for node in self.client.get(f"{PEOPLE}/org-chart").json()]
        self.assertNotIn("ana", chart)
        nine_box = [item["employee_id"] for item in self.client.get("/api/v1/performance/nine-box").json()]
        self.assertNotIn("ana", nine_box)

        self.assertTrue(self.client.post(f"{PEOPLE}/ana/activate").json()["is_active"])

    def test_cannot_deactivate_self_and_needs_permission(self):
        self.assertEqual(self.client.post(f"{PEOPLE}/hr-1/deactivate").status_code, 409)

        self.login("ana")
        self.assertEqual(self.client.post(f"{PEOPLE}/bruno/deactivate").status_code, 403)
