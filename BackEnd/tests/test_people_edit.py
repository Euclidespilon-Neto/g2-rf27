from assessment_support import AssessmentApiTestCase

from app.modules.people.models import Employee

PEOPLE = "/api/v1/people"


class PeopleEditTestCase(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "ana", "bruno")
        with self.session_factory() as db:
            for index, employee in enumerate(db.query(Employee).order_by(Employee.id).all()):
                employee.cpf = f"{index:011d}"
            db.commit()


class TestCpfProtection(PeopleEditTestCase):
    def test_list_never_returns_cpf(self):
        people = self.client.get(f"{PEOPLE}/").json()

        self.assertEqual(len(people), 3)
        self.assertTrue(all("cpf" not in person for person in people))


class TestAdmissionDate(PeopleEditTestCase):
    def payload(self, **extra):
        return {"full_name": "Davi", "email": "davi@cultureos.com", "cpf": "52998224725",
                "password": "SenhaSegura123", **extra}

    def test_saves_admission_date_and_rejects_future(self):
        created = self.client.post(f"{PEOPLE}/", json=self.payload(admission_date="2026-08-01"))

        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["admission_date"], "2026-08-01")
        future = self.client.post(f"{PEOPLE}/", json=self.payload(email="x@cultureos.com", admission_date="2999-01-01"))
        self.assertEqual(future.status_code, 422)
