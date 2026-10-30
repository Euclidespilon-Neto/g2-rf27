
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.assessment.likert_scale.models import Question
from app.modules.people.models import Employee
from app.shared.db import get_db
from app.shared.dependencies import HR_ROLES, get_current_user, get_hr_user

from .models import Assessment360, EvaluationAnswer, EvaluationSubmission
from .schemas import (
    AnonymousPerspectiveResult,
    Assessment360ResultsResponse,
    Evaluation360Create,
    Evaluation360Response,
    Feedback360,
    FeedbackWeights,
    EvaluationAnswerCreate,
    EvaluationAnswerResponse,
    EvaluationSubmissionResponse,
    EvaluationSubmissionStatusResponse,
    PendingAssessmentResponse,
)

from .service import (
    build_feedback_from_answers,
    complete_assessment,
    consolidate_perspectives,
    consolidate_subordinate_feedback,
    find_pending_required_questions,
    get_evaluation_submission,
    MIN_ANONYMOUS_RESPONSES,
    record_submission,
    save_or_update_likert_answer,
    stored_feedbacks,
)


router = APIRouter(
    prefix="/assessment/360",
    tags=["Avaliação 360°"],
)


def is_hr(current_user: dict) -> bool:
    return str(current_user.get("role", "")).lower() in HR_ROLES


def get_assessment_or_404(db: Session, assessment_id: str) -> Assessment360:
    assessment = db.get(Assessment360, assessment_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )
    return assessment


def find_participant(assessment: Assessment360, user_id: str) -> dict | None:
    return next(
        (
            participant
            for participant in assessment.participants
            if participant["evaluator_id"] == user_id
        ),
        None,
    )


def require_participant(assessment: Assessment360, user_id: str) -> dict:
    participant = find_participant(assessment, user_id)
    if participant is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não participa desta avaliação.",
        )
    return participant


def can_view(assessment: Assessment360, current_user: dict) -> bool:
    user_id = current_user["user_id"]
    return (
        is_hr(current_user)
        or assessment.employee_id == user_id
        or find_participant(assessment, user_id) is not None
    )


def submit(
    db: Session,
    assessment: Assessment360,
    evaluator_id: str,
    feedback: Feedback360 | None,
):
    try:
        return record_submission(db, assessment, evaluator_id, feedback)
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avaliação já enviada por este participante.",
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao enviar a avaliação.",
        )


def ensure_can_submit(
    db: Session,
    assessment: Assessment360,
    evaluator_id: str,
):
    if assessment.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avaliação já finalizada.",
        )

    try:
        submitted = get_evaluation_submission(db, assessment.id, evaluator_id)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao consultar o envio da avaliação.",
        )
    if submitted:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avaliação já enviada por este participante.",
        )


@router.post(
    "/",
    response_model=Evaluation360Response,
    status_code=status.HTTP_201_CREATED,
)
async def create_assessment(
    payload: Evaluation360Create,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_hr_user),
):
    """Cria e persiste uma avaliação 360°."""

    expected_ids = {
        payload.employee_id,
        *(item.evaluator_id for item in payload.participants),
    }
    found_ids = {
        employee_id
        for (employee_id,) in db.query(Employee.id).filter(
            Employee.id.in_(expected_ids)
        )
    }
    if found_ids != expected_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Colaborador ou participante não encontrado.",
        )

    assessment = Assessment360(
        employee_id=payload.employee_id,
        status="planning",
        pdca={
            "current_stage": "plan",
            "objectives": payload.objectives,
            "development_actions": [],
        },
        feedback_weights=FeedbackWeights().model_dump(),
        participants=[
            item.model_dump(mode="json") for item in payload.participants
        ],
        feedbacks=[],
    )

    try:
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao salvar a avaliação 360°.",
        )

    return assessment


@router.get(
    "/",
    response_model=list[Evaluation360Response],
)
async def list_assessments(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Lista as avaliações que o usuário pode consultar."""

    assessments = (
        db.query(Assessment360)
        .order_by(Assessment360.created_at.desc())
        .all()
    )
    return [item for item in assessments if can_view(item, current_user)]


@router.get(
    "/pending",
    response_model=list[PendingAssessmentResponse],
)
async def list_pending_assessments(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Lista as avaliações que o usuário ainda precisa responder."""

    user_id = current_user["user_id"]
    submitted_ids = {
        assessment_id
        for (assessment_id,) in db.query(
            EvaluationSubmission.assessment_id
        ).filter(EvaluationSubmission.evaluator_id == user_id)
    }
    assessments = (
        db.query(Assessment360)
        .filter(Assessment360.status != "completed")
        .order_by(Assessment360.created_at.desc())
        .all()
    )

    pending = []
    for assessment in assessments:
        participant = find_participant(assessment, user_id)
        if participant is None or assessment.id in submitted_ids:
            continue

        employee = db.get(Employee, assessment.employee_id)
        pending.append(
            {
                "assessment_id": assessment.id,
                "employee_id": assessment.employee_id,
                "employee_name": employee.full_name if employee else "",
                "feedback_type": participant["feedback_type"],
                "status": assessment.status,
            }
        )
    return pending


@router.get(
    "/{assessment_id}",
    response_model=Evaluation360Response,
)
async def get_assessment(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Busca uma avaliação 360° persistida no PostgreSQL."""

    assessment = get_assessment_or_404(db, assessment_id)
    if not can_view(assessment, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para consultar esta avaliação.",
        )
    return assessment


@router.get(
    "/{assessment_id}/results",
    response_model=Assessment360ResultsResponse,
)
async def get_assessment_results(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Retorna a nota por perspectiva sem identificar os avaliadores."""

    assessment = get_assessment_or_404(db, assessment_id)
    is_evaluated = assessment.employee_id == current_user["user_id"]
    if not is_hr(current_user) and not is_evaluated:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para consultar estes resultados.",
        )

    if not is_hr(current_user) and assessment.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Os resultados ficam disponíveis após a conclusão.",
        )

    return {
        "assessment_id": assessment.id,
        "status": assessment.status,
        "score": assessment.score,
        "perspectives": consolidate_perspectives(stored_feedbacks(assessment)),
    }


@router.get(
    "/{assessment_id}/responses",
    response_model=list[EvaluationAnswerResponse],
)
async def list_my_responses(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Lista as respostas do próprio participante, para retomar o preenchimento."""

    assessment = get_assessment_or_404(db, assessment_id)
    require_participant(assessment, current_user["user_id"])
    return (
        db.query(EvaluationAnswer)
        .filter(
            EvaluationAnswer.assessment_id == assessment_id,
            EvaluationAnswer.evaluator_id == current_user["user_id"],
        )
        .all()
    )


@router.post(
    "/{assessment_id}/close",
    response_model=Evaluation360Response,
)
async def close_assessment(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_hr_user),
):
    """Encerra a avaliação com as respostas recebidas até o momento."""

    assessment = get_assessment_or_404(db, assessment_id)
    try:
        db.refresh(assessment, with_for_update=True)
        if assessment.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Avaliação já finalizada.",
            )
        if not assessment.feedbacks:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Nenhum participante enviou respostas.",
            )

        complete_assessment(assessment)
        db.commit()
        db.refresh(assessment)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao encerrar a avaliação.",
        )

    return assessment


@router.post(
    "/{assessment_id}/feedback",
    response_model=Evaluation360Response,
)
async def add_feedback(
    assessment_id: str,
    payload: Feedback360,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Envia o feedback do participante à avaliação 360°.

    O avaliador e a perspectiva vêm do cadastro da avaliação,
    não do corpo da requisição.
    """

    assessment = get_assessment_or_404(db, assessment_id)
    evaluator_id = current_user["user_id"]
    participant = require_participant(assessment, evaluator_id)
    ensure_can_submit(db, assessment, evaluator_id)

    feedback = payload.model_copy(
        update={
            "evaluator_id": evaluator_id,
            "feedback_type": participant["feedback_type"],
        }
    )
    submit(db, assessment, evaluator_id, feedback)
    return assessment


@router.put(
    "/{assessment_id}/questions/{question_id}/response",
    response_model=EvaluationAnswerResponse,
)
async def answer_likert_question(
    assessment_id: str,
    question_id: str,
    payload: EvaluationAnswerCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Registra ou altera a resposta Likert de uma pergunta
    da Avaliação 360°.
    """

    assessment = get_assessment_or_404(db, assessment_id)
    evaluator_id = current_user["user_id"]
    participant = require_participant(assessment, evaluator_id)

    if assessment.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível alterar uma avaliação finalizada.",
        )

    try:
        submitted = get_evaluation_submission(db, assessment_id, evaluator_id)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao consultar o envio da avaliação.",
        )
    if submitted:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível alterar uma avaliação enviada.",
        )

    question = db.get(Question, question_id)
    if not question or not question.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Questão não encontrada.",
        )

    valid_scores = {option.score_value for option in question.options}
    if valid_scores and payload.score_value not in valid_scores:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Valor inválido para a escala Likert desta questão.",
        )

    if assessment.status == "planning":
        assessment.status = "in_progress"

    try:
        return save_or_update_likert_answer(
            db=db,
            assessment_id=assessment_id,
            question_id=question_id,
            evaluator_id=evaluator_id,
            score_value=payload.score_value,
            feedback_type=participant["feedback_type"],
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao registrar a resposta da avaliação.",
        )


@router.post(
    "/{assessment_id}/finalize",
    response_model=EvaluationSubmissionResponse,
)
async def finalize_assessment(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Envia as respostas do participante após validar perguntas obrigatórias."""

    assessment = get_assessment_or_404(db, assessment_id)
    evaluator_id = current_user["user_id"]
    participant = require_participant(assessment, evaluator_id)
    ensure_can_submit(db, assessment, evaluator_id)

    try:
        pending = find_pending_required_questions(
            db=db,
            assessment_id=assessment_id,
            evaluator_id=evaluator_id,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao validar as respostas da avaliação.",
        )

    if pending:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Existem perguntas obrigatórias pendentes.",
                "missing_questions": pending,
            },
        )

    feedback = build_feedback_from_answers(db, assessment_id, participant)
    submission = submit(db, assessment, evaluator_id, feedback)

    return {
        "assessment_id": assessment_id,
        "status": "completed",
        "submitted_at": submission.submitted_at,
        "message": "Avaliação enviada com sucesso.",
    }


@router.get(
    "/{assessment_id}/submission",
    response_model=EvaluationSubmissionStatusResponse,
)
async def get_submission_status(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Consulta se o participante atual já enviou suas respostas."""

    get_assessment_or_404(db, assessment_id)

    try:
        submission = get_evaluation_submission(
            db, assessment_id, current_user["user_id"]
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao consultar o envio da avaliação.",
        )

    return {
        "assessment_id": assessment_id,
        "status": "completed" if submission else "pending",
        "submitted_at": submission.submitted_at if submission else None,
    }


@router.get(
    "/{assessment_id}/results/subordinates",
    response_model=AnonymousPerspectiveResult,
)
async def get_subordinate_results(
    assessment_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_hr_user),
):
    """
    Retorna o resultado consolidado e anônimo
    das avaliações realizadas por liderados.
    """

    assessment = get_assessment_or_404(db, assessment_id)
    result = consolidate_subordinate_feedback(stored_feedbacks(assessment))
    if result.responses_count < MIN_ANONYMOUS_RESPONSES:
        result.average_score = None
    return result
