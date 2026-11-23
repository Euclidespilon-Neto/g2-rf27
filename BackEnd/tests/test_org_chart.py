from datetime import date, datetime, time, timedelta

from assessment_support import AssessmentApiTestCase

from app.modules.areas.models import Area
from app.modules.people.models import Employee, EmployeeOrganizationHistory
from app.modules.people.organization import initialize_history

PEOPLE = "/api/v1/people"


class TestOrgChart(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("ceo", "gestora", "dev", "estagiario", "saiu")
        with self.session_factory() as db:
            db.add(Area(id="tec", name="Tecnologia"))
            for index, employee in enumerate(db.query(Employee).all()):
                employee.cpf = f"{index:011d}"
            db.get(Employee, "saiu").is_active = False
            db.commit()
            initialize_history(db)

    def organize(self, employee_id, **changes):
        return self.client.patch(f"{PEOPLE}/{employee_id}/organization", json=changes)

    def chart(self):
        response = self.client.get(f"{PEOPLE}/org-chart")
        self.assertEqual(response.status_code, 200, response.text)
        return {node["id"]: node for node in response.json()}

    def test_sets_supervisor_and_area(self):
        self.assertEqual(self.organize("gestora", manager_id="ceo", area_id="tec").status_code, 200)
        self.organize("dev", manager_id="gestora")

        chart = self.chart()

        self.assertEqual(chart["gestora"]["manager_id"], "ceo")
        self.assertEqual(chart["gestora"]["area_name"], "Tecnologia")
        self.assertEqual(chart["dev"]["manager_id"], "gestora")
        self.assertIsNone(chart["ceo"]["manager_id"])
        self.assertNotIn("saiu", chart)
        self.assertNotIn("cpf", chart["dev"])

    def test_partial_update_keeps_the_other_field(self):
        self.organize("dev", manager_id="gestora", area_id="tec")

        self.organize("dev", manager_id=None)

        node = self.chart()["dev"]
        self.assertIsNone(node["manager_id"])
        self.assertEqual(node["area_id"], "tec")

    def test_rejects_self_cycles_and_unknown_people(self):
        self.organize("gestora", manager_id="ceo")
        self.organize("dev", manager_id="gestora")

        self.assertEqual(self.organize("dev", manager_id="dev").status_code, 422)
        cycle = self.organize("ceo", manager_id="dev")
        self.assertEqual(cycle.status_code, 422)
        self.assertIn("abaixo", cycle.json()["detail"])
        self.assertEqual(self.organize("dev", manager_id="ninguem").status_code, 422)
        self.assertEqual(self.organize("dev", manager_id="saiu").status_code, 422)
        self.assertEqual(self.organize("dev", area_id="nao-existe").status_code, 422)
        self.assertEqual(self.organize("ninguem", manager_id="ceo").status_code, 404)
        self.assertIsNone(self.chart()["ceo"]["manager_id"])

    def test_everyone_sees_but_only_allowed_change(self):
        self.login("estagiario")

        self.assertEqual(self.client.get(f"{PEOPLE}/org-chart").status_code, 200)
        self.assertEqual(self.organize("estagiario", manager_id="ceo").status_code, 403)

    def test_new_employee_gets_supervisor(self):
        payload = {
            "full_name": "Nova", "email": "nova@cultureos.com", "cpf": "98765432100",
            "password": "SenhaSegura123", "manager_id": "gestora",
        }

        response = self.client.post(f"{PEOPLE}/", json=payload)

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["manager_id"], "gestora")
        payload.update(email="x@cultureos.com", cpf="98765432101", manager_id="saiu")
        self.assertEqual(self.client.post(f"{PEOPLE}/", json=payload).status_code, 422)

    def test_historical_chart_restores_area_manager_and_active_status(self):
        baseline = date.today() - timedelta(days=2)
        with self.session_factory() as db:
            for snapshot in db.query(EmployeeOrganizationHistory).all():
                snapshot.effective_at = datetime.combine(baseline, time.min)
            db.commit()

        self.organize("dev", manager_id="gestora", area_id="tec")
        self.assertEqual(self.client.post(f"{PEOPLE}/saiu/activate").status_code, 200)
        historical = self.client.get(f"{PEOPLE}/org-chart", params={"as_of": baseline})
        self.assertEqual(historical.status_code, 200, historical.text)
        current = self.chart()
        old = {person["id"]: person for person in historical.json()}

        self.assertIsNone(old["dev"]["manager_id"])
        self.assertIsNone(old["dev"]["area_id"])
        self.assertNotIn("saiu", old)
        self.assertEqual(current["dev"]["manager_id"], "gestora")
        self.assertIn("saiu", current)
        before_history = self.client.get(
            f"{PEOPLE}/org-chart", params={"as_of": baseline - timedelta(days=1)}
        )
        self.assertEqual(before_history.status_code, 422)
