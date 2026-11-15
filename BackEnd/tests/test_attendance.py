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

    def grant(self, user_id, *permissions, role="employee"):
        self.login("hr-1", "admin")
        group = self.client.post(GROUPS, json={"name": f"Grupo {user_id}", "permissions": list(permissions)}).json()
        self.client.post(f"{GROUPS}/{group['id']}/members/{user_id}")
        self.login(user_id, role)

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

        self.grant("rh-2", "attendance.create", role="hr")
        created = self.launch(is_justified=True, notes="Atestado médico.")
        self.assertEqual(created.status_code, 200, created.text)
        body = created.json()
        self.assertEqual((body["employee_name"], body["registered_by_name"]), ("ana", "rh-2"))

    def test_nobody_launches_for_themselves(self):
        self.grant("rh-2", "attendance.create", role="hr")
        response = self.launch("rh-2")
        self.assertEqual(response.status_code, 403)
        self.assertIn("própria presença", response.json()["detail"])

    def test_group_permissions_do_not_allow_non_hr_to_change_attendance(self):
        existing = self.launch("ana").json()
        self.grant("carla", "attendance.create", "attendance.update", "attendance.delete")
        self.assertEqual(self.launch("ana").status_code, 403)
        change = {
            "occurrence_date": str(date.today()),
            "occurrence_type": "lateness",
            "duration_hours": 1,
        }
        self.assertEqual(self.client.put(f"{URL}/{existing['id']}", json=change).status_code, 403)
        self.assertEqual(self.client.delete(f"{URL}/{existing['id']}").status_code, 403)
        self.assertEqual(self.occurrences("ana").status_code, 200)
        self.assertEqual(self.occurrences("carla").status_code, 200)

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


class TestChangeAndSummary(AttendanceTestCase):
    def setUp(self):
        super().setUp()
        self.ana = self.launch().json()
        self.launch("ana", occurrence_type="lateness", duration_hours=1)
        self.launch("bia", is_justified=True)
        self.launch("rh-2")
        self.url = f"{URL}/{self.ana['id']}"
        self.change = {"occurrence_date": str(date.today()), "occurrence_type": "absence",
                       "duration_hours": 4, "is_justified": True, "notes": "Atestado de meio período."}

    def summary(self, month=None):
        return self.client.get(f"{URL}/summary?month={month or f'{date.today():%Y-%m}'}")

    def test_update_and_delete_need_permission(self):
        self.login("carla")
        self.assertEqual(self.client.put(self.url, json=self.change).status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 403)

        self.grant("rh-2", "attendance.update", "attendance.delete", "attendance.view", role="hr")
        updated = self.client.put(self.url, json=self.change)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual((updated.json()["duration_hours"], updated.json()["is_justified"]), (4, True))
        self.assertEqual(self.client.put(f"{URL}/nada", json=self.change).status_code, 404)

        own = self.client.get(f"{URL}/employee/rh-2").json()[0]
        self.assertEqual(self.client.delete(f"{URL}/{own['id']}").status_code, 403)

        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual([o["occurrence_type"] for o in self.occurrences("ana").json()], ["lateness"])

    def test_summary_per_person_for_the_month(self):
        rows = {row["employee_id"]: row for row in self.summary().json()}
        self.assertEqual(set(rows), {"hr-1", "ana", "carla", "bia", "rh-2"})
        ana = rows["ana"]
        self.assertEqual(
            (ana["absence_hours"], ana["unjustified_absence_hours"], ana["lateness_hours"],
             ana["absenteeism_percentage"], ana["occurrences_count"]),
            (8, 8, 1, 5.0, 2),
        )
        self.assertEqual(rows["bia"]["justified_absence_hours"], 8)
        self.assertEqual(rows["carla"]["absenteeism_percentage"], 0)

        last_year = date.today().replace(year=date.today().year - 1)
        self.assertEqual(self.summary(f"{last_year:%Y-%m}").json()[0]["occurrences_count"], 0)
        self.assertEqual(self.summary("2026-13").status_code, 422)

    def test_summary_shows_only_own_and_team_without_view(self):
        self.login("carla")
        self.assertEqual({row["employee_id"] for row in self.summary().json()}, {"ana", "carla"})
        self.login("bia")
        self.assertEqual([row["employee_id"] for row in self.summary().json()], ["bia"])

    def test_summary_without_working_hours_has_no_percentage(self):
        with self.session_factory() as db:
            db.get(Employee, "ana").monthly_working_hours = None
            db.commit()
        ana = next(row for row in self.summary().json() if row["employee_id"] == "ana")
        self.assertEqual((ana["planned_hours"], ana["absenteeism_percentage"]), (None, None))
