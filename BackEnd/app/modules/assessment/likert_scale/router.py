from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.audit import record_audit, snapshot
from app.modules.assessment.likert_scale.models import (
    LikertOption,
    LikertScale,
    Question,
)
from app.modules.assessment.likert_scale.schemas import (
    LikertScaleCreate,
    LikertScaleResponse,
    QuestionCreate,
    QuestionUpdate,
    QuestionResponse
)
from app.shared.db import get_db
from app.modules.permissions.dependencies import require_permission
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/surveys", tags=["Pesquisas / Escala Likert"])


def audit_values(item):
    values = snapshot(item)
    if isinstance(item, Question):
        values["options"] = [snapshot(option) for option in item.options]
    return values


def save(db: Session, item, detail: str, action: str, before=None):
    db.add(item)
    try:
        db.flush()
        record_audit(
            db, action, "question" if isinstance(item, Question) else "likert_scale",
            item.id, before, audit_values(item),
        )
        db.commit()
        db.refresh(item)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail,
        ) from exc
    return item


def get_scale_or_404(db: Session, scale_id: str) -> LikertScale:
    scale = db.get(LikertScale, scale_id)
    if not scale:
        raise HTTPException(status_code=404, detail="Escala não encontrada.")
    return scale


# --- ROTAS DE ESCALA LIKERT ---

@router.post("/scales", response_model=LikertScaleResponse, status_code=status.HTTP_201_CREATED)
async def create_likert_scale(
    payload: LikertScaleCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("assessment_questions.create")),
):
    scale = LikertScale(
        **payload.model_dump(),
        created_by_id=current_user["user_id"],
    )
    return save(
        db, scale, "Não foi possível salvar a escala.",
        "assessment.scale_created",
    )


@router.get("/scales", response_model=List[LikertScaleResponse])
async def list_likert_scales(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return db.query(LikertScale).order_by(LikertScale.created_at).all()


# --- ROTAS DE QUESTÕES ---

def generate_options(scale: LikertScale) -> list[LikertOption]:
    options = []
    min_s, max_s = scale.min_score, scale.max_score
    for val in range(min_s, max_s + 1):
        if val == min_s:
            label = f"{val} - {scale.min_label}"
        elif val == max_s:
            label = f"{val} - {scale.max_label}"
        else:
            label = f"{val}"
        options.append(LikertOption(score_value=val, label=label))
    return options


@router.post("/questions", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
async def create_question(
    payload: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("assessment_questions.create")),
):
    scale = get_scale_or_404(db, payload.likert_scale_id)
    question = Question(
        **payload.model_dump(),
        options=generate_options(scale),
        created_by_id=current_user["user_id"],
    )
    return save(
        db, question, "Não foi possível salvar a questão.",
        "assessment.question_created",
    )


@router.get("/questions", response_model=List[QuestionResponse])
async def list_questions(
    category: str = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = db.query(Question)
    if category:
        query = query.filter(Question.category == category)
    return query.order_by(Question.created_at).all()


@router.put("/questions/{question_id}", response_model=QuestionResponse)
async def update_question(
    question_id: str,
    payload: QuestionUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_permission("assessment_questions.update")),
):
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")

    before = audit_values(question)
    update_data = payload.model_dump(exclude_unset=True)
    if "likert_scale_id" in update_data:
        get_scale_or_404(db, update_data["likert_scale_id"])

    for key, value in update_data.items():
        setattr(question, key, value)

    question.updated_by_id = current_user["user_id"]
    return save(
        db, question, "Não foi possível salvar a questão.",
        "assessment.question_updated", before,
    )
