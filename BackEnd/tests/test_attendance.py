from datetime import date, timedelta

from assessment_support import AssessmentApiTestCase

from app.modules.people.models import Employee

URL = "/api/v1/attendance"
GROUPS = "/api/v1/permissions/groups"


class AttendanceTestCase(AssessmentApiTestCase):
    """Ana > Carla (gestora); bia fora da equipe; hr-1 é o admin."""

    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "ana", "carla", "bia", "rh-2")
        with self.session_factory() as db:
            db.get(Employee, "ana").manager_id = "carla"
            for person in db.query(Employee):
                person.monthly_working_hours = 160
            db.commit()

    def grant(self, user_id, *permissions):
        self.login("hr-1", "admin")
        group = self.client.post(GROUPS, json={"name": f"Grupo {user_id}", "permissions": list(permissions)}).json()
        self.client.post(f"{GROUPS}/{group['id']}/members/{user_id}")
        self.login(user_id)

    def launch(self, employee_id="ana", **fields):
        payload = {
            "employee_id": employee_id,
            "occurrence_date": str(fields.pop("day", date.today())),
            "occurrence_type": "absence",
            "duration_hours": 8,
            **fields,
        }
        return self.client.post(f"{URL}/", json=payload)

    def occurrences(self, employee_id):
        return self.client.get(f"{URL}/employee/{employee_id}")


class TestLaunch(AttendanceTestCase):
    def test_needs_permission_and_records_who_launched(self):
        self.login("carla")
        self.assertEqual(self.launch().status_code, 403)

        self.grant("rh-2", "attendance.create")
        created = self.launch(is_justified=True, notes="Atestado médico.")
        self.assertEqual(created.status_code, 200, created.text)
        body = created.json()
        self.assertEqual((body["employee_name"], body["registered_by_name"]), ("ana", "rh-2"))

    def test_nobody_launches_for_themselves(self):
        self.grant("rh-2", "attendance.create")
        response = self.launch("rh-2")
        self.assertEqual(response.status_code, 403)
        self.assertIn("própria presença", response.json()["detail"])

    def test_rejects_future_date_and_unknown_person(self):
        self.assertEqual(self.launch(day=date.today() + timedelta(days=1)).status_code, 422)
        self.assertEqual(self.launch("ninguem").status_code, 404)


class TestVisibility(AttendanceTestCase):
    def setUp(self):
        super().setUp()
        for person in ("ana", "carla", "bia"):
            self.assertEqual(self.launch(person).status_code, 200)

    def test_each_person_sees_own_and_team(self):
        self.login("ana")
        self.assertEqual(len(self.occurrences("ana").json()), 1)
        self.assertEqual(self.occurrences("carla").status_code, 403)

        self.login("carla")
        self.assertEqual(self.occurrences("ana").status_code, 200)
        self.assertEqual(self.occurrences("carla").status_code, 200)
        self.assertEqual(self.occurrences("bia").status_code, 403)

    def test_view_permission_sees_everyone(self):
        self.grant("rh-2", "attendance.view")
        self.assertEqual(self.occurrences("bia").status_code, 200)

    def test_p1_follows_the_same_rule(self):
        start = date.today().replace(day=1)
        end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        query = f"?start_date={start}&end_date={end}"

        self.login("carla")
        p1 = self.client.get(f"{URL}/p1/ana{query}")
        self.assertEqual(p1.status_code, 200)
        self.assertEqual((p1.json()["absence_hours"], p1.json()["absenteeism_percentage"]), (8, 5.0))
        self.assertEqual(self.client.get(f"{URL}/p1/bia{query}").status_code, 403)
