import unittest
from datetime import date, datetime, timedelta

from assessment_support import AssessmentApiTestCase

from app.modules.assessment.assessment_360.models import Assessment360
from app.modules.attendance.models import AttendanceOccurrence
from app.modules.goals.models import Goal
from app.modules.performance.service import (
    NINE_BOX_QUADRANTS,
    calculate_absence_penalty,
    calculate_performance_x,
    classify_axis,
)

URL = "/api/v1/performance"


class TestNineBoxRules(unittest.TestCase):
    def test_performance_x_uses_60_40_and_subtracts_penalty(self):
        self.assertEqual(calculate_performance_x(80, 50, 5), 63.0)

    def test_performance_x_is_never_negative(self):
        self.assertEqual(calculate_performance_x(10, 0, 20), 0.0)

    def test_absence_penalty_is_capped_at_20(self):
        self.assertEqual(calculate_absence_penalty(0), 0)
        self.assertEqual(calculate_absence_penalty(3), 15)
        self.assertEqual(calculate_absence_penalty(10), 20)

    def test_axis_limits(self):
        self.assertEqual(classify_axis(49.99), "low")
        self.assertEqual(classify_axis(50), "medium")
        self.assertEqual(classify_axis(74.99), "medium")
        self.assertEqual(classify_axis(75), "high")

    def test_all_nine_quadrants_are_named(self):
        self.assertEqual(len(set(NINE_BOX_QUADRANTS.values())), 9)
        self.assertEqual(NINE_BOX_QUADRANTS[("high", "high")], "Estrela")
        self.assertEqual(NINE_BOX_QUADRANTS[("high", "low")], "Especialista")
        self.assertEqual(NINE_BOX_QUADRANTS[("low", "high")], "Enigma")


class TestNineBoxApi(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("employee-1", "other-1", "hr-1")

    def add_goal(self, target_value, current_value, status="active"):
        with self.session_factory() as db:
            db.add(
                Goal(
                    accepted_at=datetime(2026, 1, 1),
                    employee_id="employee-1",
                    title="Meta",
                    target_value=target_value,
                    current_value=current_value,
                    status=status,
                )
            )
            db.commit()

    def add_assessment(self, score):
        with self.session_factory() as db:
            db.add(
                Assessment360(
                    employee_id="employee-1",
                    status="completed",
                    pdca={},
                    feedback_weights={},
                    participants=[],
                    score=score,
                )
            )
            db.commit()

    def add_absences(self, count, is_justified=False):
        with self.session_factory() as db:
            db.add_all(
                AttendanceOccurrence(
                    employee_id="employee-1",
                    occurrence_date=date.today(),
                    occurrence_type="absence",
                    duration_hours=8,
                    is_justified=is_justified,
                )
                for _ in range(count)
            )
            db.commit()

    def add_potential(self, value):
        response = self.client.post(
            f"{URL}/potential/employee-1",
            json={
                "learning_agility": value,
                "leadership": value,
                "ambition": value,
            },
        )
        self.assertEqual(response.status_code, 201, response.text)

    def nine_box(self):
        return self.client.get(f"{URL}/nine-box/employee-1").json()

    def test_star_with_absence_penalty(self):
        self.add_goal(100, 100)
        self.add_assessment(90)
        self.add_absences(1)
        self.add_absences(2, is_justified=True)
        self.add_potential(5)

        result = self.nine_box()

        # 100 * 0,6 + 90 * 0,4 - 5 = 91; faltas justificadas não descontam.
        self.assertEqual(result["absence_penalty"], 5)
        self.assertEqual(result["performance_x"], 91.0)
        self.assertEqual(result["potential_y"], 100.0)
        self.assertEqual(result["quadrant"], "Estrela")
        self.assertEqual(result["missing"], [])

    def test_absence_penalty_can_lower_the_quadrant(self):
        self.add_goal(100, 80)
        self.add_assessment(80)
        self.add_absences(1)
        self.add_potential(5)

        result = self.nine_box()

        self.assertEqual(result["performance_x"], 75.0)
        self.assertEqual(result["quadrant"], "Estrela")

        self.add_absences(1)
        self.assertEqual(self.nine_box()["quadrant"], "Forte Potencial")

    def test_overdelivery_is_capped_per_goal(self):
        self.add_goal(100, 150)
        self.add_goal(100, 50)

        response = self.client.get(f"{URL}/p2/employee-1").json()

        self.assertEqual(response["percentage"], 75.0)
        self.assertEqual(response["delivered"], 200)

    def test_missing_data_keeps_quadrant_empty(self):
        self.add_goal(100, 100)

        result = self.nine_box()

        self.assertIsNone(result["quadrant"])
        self.assertIsNone(result["performance_x"])
        self.assertEqual(result["missing"], ["avaliacao_360", "potencial"])

    def test_employee_cannot_see_someone_elses_nine_box(self):
        self.login("other-1")

        self.assertEqual(
            self.client.get(f"{URL}/nine-box/employee-1").status_code,
            403,
        )
        self.assertEqual(
            [item["employee_id"] for item in self.client.get(f"{URL}/nine-box").json()],
            ["other-1"],
        )

    def test_only_leadership_rates_potential_and_never_their_own(self):
        payload = {"learning_agility": 5, "leadership": 5, "ambition": 5}

        self.login("other-1")
        self.assertEqual(
            self.client.post(f"{URL}/potential/employee-1", json=payload).status_code,
            403,
        )

        self.login("hr-1", "admin")
        self.assertEqual(
            self.client.post(f"{URL}/potential/hr-1", json=payload).status_code,
            403,
        )

    def test_hr_list_includes_active_employees(self):
        result = self.client.get(f"{URL}/nine-box").json()

        self.assertEqual(
            [item["employee_id"] for item in result],
            ["employee-1", "hr-1", "other-1"],
        )


if __name__ == "__main__":
    unittest.main()


class TestIncongruence(TestNineBoxApi):
    def make_star(self, admission_days_ago):
        with self.session_factory() as db:
            from app.modules.people.models import Employee
            employee = db.get(Employee, "employee-1")
            employee.admission_date = (
                date.today() - timedelta(days=admission_days_ago) if admission_days_ago is not None else None
            )
            db.commit()
        self.add_goal(100, 100)
        self.add_assessment(90)
        self.add_potential(5)

    def test_star_with_less_than_six_months_is_incongruent(self):
        self.make_star(90)

        result = self.nine_box()

        self.assertEqual(result["quadrant"], "Estrela")
        self.assertEqual(result["tenure_months"], 3)
        self.assertTrue(result["incongruent"])

    def test_no_alert_after_six_months_or_without_admission(self):
        self.make_star(200)
        self.assertFalse(self.nine_box()["incongruent"])

        with self.session_factory() as db:
            from app.modules.people.models import Employee
            db.get(Employee, "employee-1").admission_date = None
            db.commit()
        result = self.nine_box()
        self.assertFalse(result["incongruent"])
        self.assertIsNone(result["tenure_months"])

    def test_recent_hire_outside_star_is_not_incongruent(self):
        with self.session_factory() as db:
            from app.modules.people.models import Employee
            db.get(Employee, "employee-1").admission_date = date.today() - timedelta(days=30)
            db.commit()
        self.add_goal(100, 20)
        self.add_assessment(30)
        self.add_potential(5)

        self.assertEqual(self.nine_box()["quadrant"], "Enigma")
        self.assertFalse(self.nine_box()["incongruent"])


class TestIncongruenceAlert(TestNineBoxApi):
    def alerts(self):
        return [item for item in self.client.get("/api/v1/notifications/").json()
                if item["id"].startswith("incongruence-")]

    def test_hr_is_alerted_and_employees_are_not(self):
        with self.session_factory() as db:
            from app.modules.people.models import Employee
            db.get(Employee, "employee-1").admission_date = date.today() - timedelta(days=60)
            db.commit()
        self.add_goal(100, 100)
        self.add_assessment(90)
        self.add_potential(5)

        [alert] = self.alerts()
        self.assertEqual(alert["text"], "Incongruência: employee-1 é Estrela com 2 meses de casa")
        self.assertEqual(alert["href"], "/nine-box")

        self.login("other-1")
        self.assertEqual(self.alerts(), [])
