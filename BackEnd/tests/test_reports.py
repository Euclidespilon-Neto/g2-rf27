import csv
import io
from assessment_support import AssessmentApiTestCase
from app.modules.assessment.assessment_360.models import Assessment360
from app.modules.assessment.assessment_360.schemas import CompetencyEvaluation, Feedback360, FeedbackType
from app.modules.goals.models import Goal
from app.modules.people.models import Employee
from app.modules.permissions.models import PermissionGroup, PermissionGroupMember, PermissionGroupPermission


class TestReports(AssessmentApiTestCase):
    def grant(self, user_id, permission):
        with self.session_factory() as db:
            db.add(PermissionGroup(
                name=f"Export {permission}",
                permissions=[PermissionGroupPermission(permission_key=permission)],
                members=[PermissionGroupMember(employee_id=user_id)],
            ))
            db.commit()

    def test_goal_export_requires_permission_and_respects_user_scope(self):
        self.add_employees("ana", "bia")
        with self.session_factory() as db:
            db.add_all([
                Goal(id="ana-goal", employee_id="ana", title="Meta Ana", target_value=10),
                Goal(id="bia-goal", employee_id="bia", title="Meta Bia", target_value=10),
            ])
            db.commit()

        self.login("ana")
        self.assertEqual(self.client.get("/api/v1/reports/goals.csv").status_code, 403)
        self.grant("ana", "goals.export")
        response = self.client.get("/api/v1/reports/goals.csv")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("Meta Ana", response.text)
        self.assertNotIn("Meta Bia", response.text)

    def test_assessment_export_requires_view_and_hides_identifying_feedback(self):
        self.add_employees("ana")
        feedback = Feedback360(
            evaluator_id="secret-evaluator",
            feedback_type=FeedbackType.PEER,
            competencies=[CompetencyEvaluation(competency="Geral", question="Q", score=5)],
        )
        with self.session_factory() as db:
            db.add(Assessment360(
                id="assessment-1",
                employee_id="ana",
                status="completed",
                pdca={},
                feedback_weights={},
                participants=[],
                feedbacks=[feedback.model_dump(mode="json")],
                score=100,
            ))
            db.commit()

        self.grant("ana", "assessments.export")
        self.login("ana")
        self.assertEqual(self.client.get("/api/v1/reports/assessments.csv").status_code, 403)

        self.login("hr-1", "admin")
        response = self.client.get("/api/v1/reports/assessments.csv")
        rows = list(csv.reader(io.StringIO(response.text.lstrip("\ufeff"))))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn("secret-evaluator", response.text)
        self.assertEqual(rows[1][-1], "")
        with self.session_factory() as db:
            db.get(Employee, "ana").cpf = "sensitive-cpf"
            db.commit()
        organization = self.client.get("/api/v1/reports/organization.csv")
        self.assertEqual(organization.status_code, 200)
        self.assertNotIn("sensitive-cpf", organization.text)
