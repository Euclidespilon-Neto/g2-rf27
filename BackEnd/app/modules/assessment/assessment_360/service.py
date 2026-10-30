from datetime import datetime
from typing import List

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.assessment.likert_scale.models import Question
from app.modules.people.models import Employee

from .models import Assessment360, EvaluationAnswer, EvaluationSubmission
from .schemas import (
    AnonymousPerspectiveResult,
    CompetencyEvaluation,
    Feedback360,
    FeedbackType,
    FeedbackWeights,
)


# Com menos respostas que isto, a média identificaria quem avaliou.
MIN_ANONYMOUS_RESPONSES = 2
ANONYMOUS_PERSPECTIVES = {FeedbackType.PEER, FeedbackType.SUBORDINATE}


def pending_assessments_for_user(db: Session, user_id: str) -> list[dict]:
    submitted_ids = {
        assessment_id
        for (assessment_id,) in db.query(EvaluationSubmission.assessment_id)
        .filter(EvaluationSubmission.evaluator_id == user_id)
    }
    assessments = (
        db.query(Assessment360)
        .filter(Assessment360.status != "completed")
        .order_by(Assessment360.created_at.desc())
        .all()
    )

    pending = []
    for assessment in assessments:
        participant = next(
            (item for item in assessment.participants if item["evaluator_id"] == user_id),
            None,
        )
        if participant is None or assessment.id in submitted_ids:
            continue
        employee = db.get(Employee, assessment.employee_id)
        pending.append({
            "assessment_id": assessment.id,
            "employee_id": assessment.employee_id,
            "employee_name": employee.full_name if employee else "",
            "feedback_type": participant["feedback_type"],
            "status": assessment.status,
        })
    return pending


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
    feedback_type: str,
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
            answer.feedback_type = feedback_type

        else:
            # Cenário 1 da US02:
            # registra uma nova resposta.
            answer = EvaluationAnswer(
                assessment_id=assessment_id,
                question_id=question_id,
                evaluator_id=evaluator_id,
                score_value=score_value,
                feedback_type=feedback_type,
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
) -> list[dict]:
    """Lista perguntas obrigatórias ativas sem resposta deste participante."""

    required = (
        db.query(Question)
        .filter(
            Question.is_active.is_(True),
            Question.is_required.is_(True),
        )
        .order_by(Question.created_at, Question.id)
        .all()
    )
    if not required:
        return []

    answered_ids = {
        question_id
        for (question_id,) in db.query(EvaluationAnswer.question_id).filter(
            EvaluationAnswer.assessment_id == assessment_id,
            EvaluationAnswer.evaluator_id == evaluator_id,
            EvaluationAnswer.question_id.in_(
                question.id for question in required
            ),
        ).all()
    }

    return [
        {"id": question.id, "title": question.title}
        for question in required
        if question.id not in answered_ids
    ]


def get_evaluation_submission(
    db: Session,
    assessment_id: str,
    evaluator_id: str,
) -> EvaluationSubmission | None:
    return db.get(EvaluationSubmission, (assessment_id, evaluator_id))


def build_feedback_from_answers(
    db: Session,
    assessment_id: str,
    participant: dict,
) -> Feedback360 | None:
    """Monta o feedback do participante a partir das respostas Likert."""

    rows = (
        db.query(EvaluationAnswer, Question)
        .join(Question, Question.id == EvaluationAnswer.question_id)
        .filter(
            EvaluationAnswer.assessment_id == assessment_id,
            EvaluationAnswer.evaluator_id == participant["evaluator_id"],
        )
        .all()
    )
    if not rows:
        return None

    return Feedback360(
        evaluator_id=participant["evaluator_id"],
        feedback_type=rows[0][0].feedback_type or participant["feedback_type"],
        competencies=[
            CompetencyEvaluation(
                competency=question.category or "Geral",
                question=question.title,
                score=answer.score_value,
            )
            for answer, question in rows
        ],
    )


def stored_feedbacks(assessment: Assessment360) -> list[Feedback360]:
    return [Feedback360(**feedback) for feedback in assessment.feedbacks]


def complete_assessment(assessment: Assessment360) -> None:
    """Conclui a avaliação com a nota das respostas recebidas."""

    feedbacks = stored_feedbacks(assessment)
    assessment.status = "completed"
    assessment.score = (
        calculate_360_score(
            feedbacks,
            FeedbackWeights(**assessment.feedback_weights),
        )
        if feedbacks
        else None
    )


def record_submission(
    db: Session,
    assessment: Assessment360,
    evaluator_id: str,
    feedback: Feedback360 | None,
) -> EvaluationSubmission:
    """
    Registra o envio do participante e, quando todos tiverem enviado,
    conclui a avaliação com a nota final.
    """

    submission = EvaluationSubmission(
        assessment_id=assessment.id,
        evaluator_id=evaluator_id,
    )
    try:
        # Bloqueia a linha para dois envios simultâneos não perderem feedback.
        db.refresh(assessment, with_for_update=True)
        db.add(submission)
        db.flush()

        if feedback:
            assessment.feedbacks = [
                *assessment.feedbacks,
                feedback.model_dump(mode="json"),
            ]

        submitted = (
            db.query(EvaluationSubmission)
            .filter(EvaluationSubmission.assessment_id == assessment.id)
            .count()
        )
        if submitted >= len(assessment.participants):
            complete_assessment(assessment)

        assessment.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(submission)
        return submission
    except SQLAlchemyError:
        db.rollback()
        raise


def consolidate_perspectives(
    feedbacks: List[Feedback360],
) -> list[AnonymousPerspectiveResult]:
    """Consolida a nota por perspectiva sem identificar os avaliadores."""

    scores_by_perspective = {
        perspective: [
            calculate_feedback_score(feedback)
            for feedback in feedbacks
            if feedback.feedback_type == perspective
        ]
        for perspective in FeedbackType
    }

    # Pares têm peso na nota geral: com ela e as demais médias visíveis,
    # a média de um único par poderia ser calculada de volta.
    peer_count = len(scores_by_perspective[FeedbackType.PEER])
    hide_all = 0 < peer_count < MIN_ANONYMOUS_RESPONSES

    results = []
    for perspective, scores in scores_by_perspective.items():
        if not scores:
            continue

        is_hidden = hide_all or (
            perspective in ANONYMOUS_PERSPECTIVES
            and len(scores) < MIN_ANONYMOUS_RESPONSES
        )
        results.append(
            AnonymousPerspectiveResult(
                perspective=perspective,
                responses_count=len(scores),
                average_score=(
                    None
                    if is_hidden
                    else round(sum(scores) / len(scores), 2)
                ),
            )
        )
    return results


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
