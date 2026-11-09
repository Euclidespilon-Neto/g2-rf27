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
