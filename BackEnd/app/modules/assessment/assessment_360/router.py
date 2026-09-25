from fastapi import APIRouter, HTTPException, status

from .schemas import (
    AnonymousPerspectiveResult,
    Evaluation360Create,
    Evaluation360Response,
    Feedback360,
    FeedbackWeights,
)

from .service import (
    calculate_360_score,
    consolidate_subordinate_feedback,
)


router = APIRouter(
    prefix="/assessment/360",
    tags=["Avaliação 360°"]
)


# Banco temporário enquanto não temos banco de dados
fake_assessments_db = []


@router.post(
    "/",
    response_model=Evaluation360Response,
    status_code=status.HTTP_201_CREATED
)
async def create_assessment(
    payload: Evaluation360Create
):
    """
    Cria uma nova avaliação 360°.
    """

    from datetime import datetime
    import uuid

    now = datetime.now()

    assessment = {
        "id": str(uuid.uuid4()),
        "employee_id": payload.employee_id,
        "status": "planning",
        "pdca": {
            "current_stage": "plan",
            "objectives": payload.objectives,
            "development_actions": []
        },
        "feedback_weights": FeedbackWeights().model_dump(),
        "feedbacks": [],
        "score": None,
        "created_at": now,
        "updated_at": now
    }

    fake_assessments_db.append(assessment)

    return assessment


@router.get(
    "/{assessment_id}",
    response_model=Evaluation360Response
)
async def get_assessment(
    assessment_id: str
):
    """
    Busca uma avaliação 360° pelo ID.
    """

    assessment = next(
        (
            item
            for item in fake_assessments_db
            if item["id"] == assessment_id
        ),
        None
    )

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada."
        )

    return assessment


@router.post(
    "/{assessment_id}/feedback",
    response_model=Evaluation360Response
)
async def add_feedback(
    assessment_id: str,
    payload: Feedback360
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
        None
    )

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avaliação 360° não encontrada."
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
        )
    )

    assessment["status"] = "in_progress"

    from datetime import datetime

    assessment["updated_at"] = datetime.now()

    return assessment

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
