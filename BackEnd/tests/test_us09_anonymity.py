import unittest

from app.modules.assessment.assessment_360.schemas import (
    AnonymousPerspectiveResult,
    CompetencyEvaluation,
    Feedback360,
    FeedbackType,
)
from app.modules.assessment.assessment_360.service import (
    consolidate_subordinate_feedback,
)


class TestUS09SubordinateAnonymity(unittest.TestCase):

    def test_result_does_not_expose_evaluator_id(self):
        feedback = Feedback360(
            evaluator_id="employee-001",
            feedback_type=FeedbackType.SUBORDINATE,
            competencies=[
                CompetencyEvaluation(
                    competency="Comunicação",
                    question="Comunica-se bem?",
                    score=5,
                )
            ],
        )

        result = consolidate_subordinate_feedback([feedback])

        result_data = result.model_dump()

        self.assertNotIn("evaluator_id", result_data)
        self.assertEqual(
            result.perspective,
            FeedbackType.SUBORDINATE,
        )

    def test_returns_consolidated_average(self):
        feedbacks = [
            Feedback360(
                evaluator_id="employee-001",
                feedback_type=FeedbackType.SUBORDINATE,
                competencies=[
                    CompetencyEvaluation(
                        competency="Comunicação",
                        question="Comunica-se bem?",
                        score=5,
                    ),
                    CompetencyEvaluation(
                        competency="Liderança",
                        question="Demonstra liderança?",
                        score=3,
                    ),
                ],
            ),
            Feedback360(
                evaluator_id="employee-002",
                feedback_type=FeedbackType.SUBORDINATE,
                competencies=[
                    CompetencyEvaluation(
                        competency="Comunicação",
                        question="Comunica-se bem?",
                        score=1,
                    ),
                    CompetencyEvaluation(
                        competency="Liderança",
                        question="Demonstra liderança?",
                        score=5,
                    ),
                ],
            ),
        ]

        result = consolidate_subordinate_feedback(feedbacks)

        self.assertEqual(result.responses_count, 2)
        self.assertEqual(result.average_score, 62.5)

    def test_ignores_feedback_from_other_perspectives(self):
        feedbacks = [
            Feedback360(
                evaluator_id="subordinate-001",
                feedback_type=FeedbackType.SUBORDINATE,
                competencies=[
                    CompetencyEvaluation(
                        competency="Comunicação",
                        question="Comunica-se bem?",
                        score=5,
                    )
                ],
            ),
            Feedback360(
                evaluator_id="peer-001",
                feedback_type=FeedbackType.PEER,
                competencies=[
                    CompetencyEvaluation(
                        competency="Comunicação",
                        question="Comunica-se bem?",
                        score=1,
                    )
                ],
            ),
        ]

        result = consolidate_subordinate_feedback(feedbacks)

        self.assertEqual(result.responses_count, 1)
        self.assertEqual(result.average_score, 100.0)

    def test_returns_zero_when_no_subordinate_feedback_exists(self):
        result = consolidate_subordinate_feedback([])

        self.assertIsInstance(
            result,
            AnonymousPerspectiveResult,
        )
        self.assertEqual(result.responses_count, 0)
        self.assertEqual(result.average_score, 0.0)


if __name__ == "__main__":
    unittest.main()
