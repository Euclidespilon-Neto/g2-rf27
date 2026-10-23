from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime
import uuid

from app.modules.assessment.likert_scale.schemas import (
    LikertScaleCreate,
    LikertScaleResponse,
    QuestionCreate,
    QuestionUpdate,
    QuestionResponse
)
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/surveys", tags=["Pesquisas / Escala Likert"])

# Simulação em Memória
fake_likert_scales_db = []
fake_questions_db = []

# --- ROTAS DE ESCALA LIKERT ---

@router.post("/scales", response_model=LikertScaleResponse, status_code=status.HTTP_201_CREATED)
async def create_likert_scale(
    payload: LikertScaleCreate,
    current_user: dict = Depends(get_current_user)
):
    new_scale = {
        "id": str(uuid.uuid4()),
        "name": payload.name,
        "min_score": payload.min_score,
        "max_score": payload.max_score,
        "min_label": payload.min_label,
        "max_label": payload.max_label,
        "is_active": True,
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
        "created_by": {
            "id": current_user.get("id", "user-uuid"),
            "full_name": current_user.get("full_name", "Admin Culture OS"),
            "email": current_user.get("sub", "admin@empresa.com")
        },
        "updated_by": None
    }
    fake_likert_scales_db.append(new_scale)
    return new_scale

@router.get("/scales", response_model=List[LikertScaleResponse])
async def list_likert_scales(current_user: dict = Depends(get_current_user)):
    return fake_likert_scales_db

# --- ROTAS DE QUESTÕES ---

def generate_options(scale: dict):
    options = []
    min_s, max_s = scale["min_score"], scale["max_score"]
    for val in range(min_s, max_s + 1):
        if val == min_s:
            label = f"{val} - {scale['min_label']}"
        elif val == max_s:
            label = f"{val} - {scale['max_label']}"
        else:
            label = f"{val}"
        options.append({"id": str(uuid.uuid4()), "score_value": val, "label": label})
    return options

@router.post("/questions", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
async def create_question(
    payload: QuestionCreate,
    current_user: dict = Depends(get_current_user)
):
    scale = next((s for s in fake_likert_scales_db if s["id"] == payload.likert_scale_id), None)
    if not scale:
        scale = {"min_score": 1, "max_score": 5, "min_label": "Discordo Totalmente", "max_label": "Concordo Totalmente"}

    options = generate_options(scale)

    new_question = {
        "id": str(uuid.uuid4()),
        "title": payload.title,
        "description": payload.description,
        "category": payload.category,
        "likert_scale_id": payload.likert_scale_id,
        "is_active": True,
        "is_required": payload.is_required,
        "options": options,
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
        "created_by": {
            "id": current_user.get("id", "user-uuid"),
            "full_name": current_user.get("full_name", "Admin Culture OS"),
            "email": current_user.get("sub", "admin@empresa.com")
        },
        "updated_by": None
    }
    fake_questions_db.append(new_question)
    return new_question

@router.get("/questions", response_model=List[QuestionResponse])
async def list_questions(category: str = None, current_user: dict = Depends(get_current_user)):
    if category:
        return [q for q in fake_questions_db if q.get("category") == category]
    return fake_questions_db

@router.put("/questions/{question_id}", response_model=QuestionResponse)
async def update_question(
    question_id: str,
    payload: QuestionUpdate,
    current_user: dict = Depends(get_current_user)
):
    question = next((q for q in fake_questions_db if q["id"] == question_id), None)
    if not question:
        raise HTTPException(status_code=404, detail="Questão não encontrada.")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        question[key] = value

    question["updated_at"] = datetime.now()
    question["updated_by"] = {
        "id": current_user.get("id", "user-uuid"),
        "full_name": current_user.get("full_name", "Admin Culture OS"),
        "email": current_user.get("sub", "admin@empresa.com")
    }
    return question
