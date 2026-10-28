from datetime import datetime
import uuid

from .models import Assessment360

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.shared.db import get_db
from app.shared.dependencies import get_current_user
from app.modules.assessment.likert_scale.router import fake_questions_db

from .schemas import (
    AnonymousPerspectiveResult,
    Evaluation360Create,
    Evaluation360Response,
    Feedback360,
    FeedbackWeights,
    EvaluationAnswerCreate,
    EvaluationAnswerResponse,
    EvaluationSubmissionResponse,
    EvaluationSubmissionStatusResponse,
)

from .service import (
    calculate_360_score,
    save_or_update_likert_answer,
    consolidate_subordinate_feedback,
    find_pending_required_questions,
    get_evaluation_submission,
    create_evaluation_submission,
)


router = APIRouter(
    prefix="/assessment/360",
    tags=["Avaliação 360°"],
)


# Banco temporário enquanto não temos banco de dados
fake_assessments_db = []



@router.post(
    "/",
    response_model=Evaluation360Response,
    status_code=status.HTTP_201_CREATED,
)
async def create_assessment(
    payload: Evaluation360Create,
    db: Session = Depends(get_db),
):
    """Cria e persiste uma avaliação 360°."""

    now = datetime.utcnow()
    weights = FeedbackWeights().model_dump()

    assessment = Assessment360(
        id=str(uuid.uuid4()),
        employee_id=payload.employee_id,
        status="planning",
        objectives=payload.objectives,
        pdca={
            "current_stage": "plan",
            "objectives": payload.objectives,
            "development_actions": [],
        },
        feedback_weights=weights,
        feedbacks=[],
        score=None,
        created_at=now,
        updated_at=now,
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

    return {
        "id": assessment.id,
        "employee_id": assessment.employee_id,
        "status": assessment.status,
        "pdca": assessment.pdca,
        "feedback_weights": assessment.feedback_weights,
        "feedbacks": assessment.feedbacks,
        "score": assessment.score,
        "created_at": assessment.created_at,
        "updated_at": assessment.updated_at,
    }




@router.get(
    "/{assessment_id}",
    response_model=Evaluation360Response,
)
async def get_assessment(
    assessment_id: str,
    db: Session = Depends(get_db),
):
    """Busca uma avaliação 360° persistida no PostgreSQL."""

    assessment = (
        db.query(Assessment360)
        .filter(Assessment360.id == assessment_id)
        .first()
    )

    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )

    return {
        "id": assessment.id,
        "employee_id": assessment.employee_id,
        "status": assessment.status,
        "pdca": assessment.pdca,
        "feedback_weights": assessment.feedback_weights,
        "feedbacks": assessment.feedbacks,
        "score": assessment.score,
        "created_at": assessment.created_at,
        "updated_at": assessment.updated_at,
    }



@router.post(
    "/{assessment_id}/feedback",
    response_model=Evaluation360Response,
)
async def add_feedback(
    assessment_id: str,
    payload: Feedback360,
):
    """
    Adiciona um feedback à avaliação 360°.
    """

    assessment = next(
        (
            item
            for item in fake_assessments_db
            if item["id"] == assessment_id
        ),
        None,
    )

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )

    assessment["feedbacks"].append(
        payload.model_dump()
    )

    assessment["score"] = calculate_360_score(
        feedbacks=[
            Feedback360(**feedback)
            for feedback in assessment["feedbacks"]
        ],
        weights=FeedbackWeights(
            **assessment["feedback_weights"]
        ),
    )

    assessment["status"] = "in_progress"
    assessment["updated_at"] = datetime.now()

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

    assessment = next(
        (
            item
            for item in fake_assessments_db
            if item["id"] == assessment_id
        ),
        None,
    )

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )

    if assessment["status"] == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível alterar uma avaliação finalizada.",
        )

    evaluator_id = current_user["user_id"]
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

    question = next(
        (
            item
            for item in fake_questions_db
            if item["id"] == question_id
        ),
        None,
    )

    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Questão não encontrada.",
        )

    valid_scores = {
        option["score_value"]
        for option in question.get("options", [])
    }

    if (
        valid_scores
        and payload.score_value not in valid_scores
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Valor inválido para a escala Likert desta questão.",
        )

    try:
        return save_or_update_likert_answer(
            db=db,
            assessment_id=assessment_id,
            question_id=question_id,
            evaluator_id=evaluator_id,
            score_value=payload.score_value,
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

    assessment = next(
        (item for item in fake_assessments_db if item["id"] == assessment_id),
        None,
    )
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )

    if assessment["status"] == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avaliação já finalizada.",
        )

    evaluator_id = current_user["user_id"]
    try:
        submitted = get_evaluation_submission(db, assessment_id, evaluator_id)
        pending = find_pending_required_questions(
            db=db,
            assessment_id=assessment_id,
            evaluator_id=evaluator_id,
            questions=fake_questions_db,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao validar as respostas da avaliação.",
        )

    if submitted:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Avaliação já enviada por este participante.",
        )

    if pending:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Existem perguntas obrigatórias pendentes.",
                "missing_questions": pending,
            },
        )

    try:
        submission = create_evaluation_submission(db, assessment_id, evaluator_id)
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

    assessment["updated_at"] = datetime.now()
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
    assessment = next(
        (item for item in fake_assessments_db if item["id"] == assessment_id),
        None,
    )
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )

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
):
    """
    Retorna o resultado consolidado e anônimo
    das avaliações realizadas por liderados.
    """

    assessment = next(
        (
            item
            for item in fake_assessments_db
            if item["id"] == assessment_id
        ),
        None,
    )

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada.",
        )

    feedbacks = [
        Feedback360(**feedback)
        for feedback in assessment["feedbacks"]
    ]

    return consolidate_subordinate_feedback(
        feedbacks
    )
