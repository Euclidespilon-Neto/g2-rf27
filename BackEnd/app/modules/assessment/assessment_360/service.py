from typing import List

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .models import EvaluationAnswer, EvaluationSubmission
from .schemas import (
    AnonymousPerspectiveResult,
    Feedback360,
    FeedbackType,
    FeedbackWeights,
)


def calculate_feedback_score(feedback: Feedback360) -> float:
    """
    Calcula a média das competências avaliadas.

    A escala utilizada é de 1 a 5.
    O resultado também é convertido para percentual.
    """

    if not feedback.competencies:
        return 0.0

    total = sum(
        competency.score
        for competency in feedback.competencies
    )

    average = total / len(feedback.competencies)

    # Converte 1-5 para 0-100
    percentage = ((average - 1) / 4) * 100

    return round(percentage, 2)


def calculate_360_score(
    feedbacks: List[Feedback360],
    weights: FeedbackWeights,
) -> float:
    """
    Calcula o resultado geral da avaliação 360°,
    considerando os pesos das perspectivas que possuem feedback.
    """

    if not feedbacks:
        return 0.0

    scores = {
        FeedbackType.SELF: [],
        FeedbackType.MANAGER: [],
        FeedbackType.PEER: [],
        FeedbackType.SUBORDINATE: [],
    }

    for feedback in feedbacks:
        score = calculate_feedback_score(feedback)
        scores[feedback.feedback_type].append(score)

    weighted_scores = []
    total_weight = 0.0

    perspective_weights = {
        FeedbackType.MANAGER: weights.manager,
        FeedbackType.PEER: weights.peers,
        FeedbackType.SELF: weights.self_evaluation,
        FeedbackType.SUBORDINATE: weights.subordinate,
    }

    for feedback_type, feedback_scores in scores.items():
        if not feedback_scores:
            continue

        average = sum(feedback_scores) / len(feedback_scores)
        weight = perspective_weights[feedback_type]

        if weight <= 0:
            continue

        weighted_scores.append(average * weight)
        total_weight += weight

    if total_weight == 0:
        return 0.0

    weighted_score = sum(weighted_scores) / total_weight

    return round(weighted_score, 2)

def save_or_update_likert_answer(
    db: Session,
    assessment_id: str,
    question_id: str,
    evaluator_id: str,
    score_value: int,
) -> EvaluationAnswer:
    """
    Registra uma nova resposta Likert ou atualiza
    a resposta anterior do mesmo avaliador.
    """

    try:
        answer = (
            db.query(EvaluationAnswer)
            .filter(
                EvaluationAnswer.assessment_id == assessment_id,
                EvaluationAnswer.question_id == question_id,
                EvaluationAnswer.evaluator_id == evaluator_id,
            )
            .first()
        )

        if answer:
            # Cenário 2 da US02:
            # substitui a resposta anterior.
            answer.score_value = score_value

        else:
            # Cenário 1 da US02:
            # registra uma nova resposta.
            answer = EvaluationAnswer(
                assessment_id=assessment_id,
                question_id=question_id,
                evaluator_id=evaluator_id,
                score_value=score_value,
            )

            db.add(answer)

        db.commit()
        db.refresh(answer)

        return answer

    except SQLAlchemyError:
        db.rollback()
        raise


def find_pending_required_questions(
    db: Session,
    assessment_id: str,
    evaluator_id: str,
    questions: list[dict],
) -> list[dict]:
    """Lista perguntas obrigatórias ativas sem resposta deste participante."""

    required = [
        question
        for question in questions
        if question.get("is_active", True)
        and question.get("is_required") is not False
    ]
    if not required:
        return []

    answered_ids = {
        question_id
        for (question_id,) in db.query(EvaluationAnswer.question_id).filter(
            EvaluationAnswer.assessment_id == assessment_id,
            EvaluationAnswer.evaluator_id == evaluator_id,
            EvaluationAnswer.question_id.in_(
                question["id"] for question in required
            ),
        ).all()
    }

    return [
        {"id": question["id"], "title": question.get("title") or question["id"]}
        for question in required
        if question["id"] not in answered_ids
    ]


def get_evaluation_submission(
    db: Session,
    assessment_id: str,
    evaluator_id: str,
) -> EvaluationSubmission | None:
    return db.get(EvaluationSubmission, (assessment_id, evaluator_id))


def create_evaluation_submission(
    db: Session,
    assessment_id: str,
    evaluator_id: str,
) -> EvaluationSubmission:
    submission = EvaluationSubmission(
        assessment_id=assessment_id,
        evaluator_id=evaluator_id,
    )
    try:
        db.add(submission)
        db.commit()
        db.refresh(submission)
        return submission
    except SQLAlchemyError:
        db.rollback()
        raise


def consolidate_subordinate_feedback(
    feedbacks: List[Feedback360],
) -> AnonymousPerspectiveResult:
    subordinate_feedbacks = [
        feedback
        for feedback in feedbacks
        if feedback.feedback_type == FeedbackType.SUBORDINATE
    ]

    if not subordinate_feedbacks:
        return AnonymousPerspectiveResult(
            perspective=FeedbackType.SUBORDINATE,
            responses_count=0,
            average_score=0.0,
        )

    scores = [
        calculate_feedback_score(feedback)
        for feedback in subordinate_feedbacks
    ]

    average_score = round(
        sum(scores) / len(scores),
        2,
    )

    return AnonymousPerspectiveResult(
        perspective=FeedbackType.SUBORDINATE,
        responses_count=len(subordinate_feedbacks),
        average_score=average_score,
    )
