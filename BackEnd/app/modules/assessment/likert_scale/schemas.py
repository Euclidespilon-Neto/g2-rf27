from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal, Optional, List

# --- AUDITORIA ---
class AuditUserResponse(BaseModel):
    id: str
    full_name: str
    email: str

    class Config:
        from_attributes = True

# --- SCHEMAS DE ESCALA LIKERT ---
class LikertScaleCreate(BaseModel):
    name: str = Field(..., example="Escala Concordância 5 Pontos")
    # O cálculo da Avaliação 360° converte a escala de 1 a 5 em percentual.
    min_score: Literal[1] = Field(1, example=1)
    max_score: Literal[5] = Field(5, example=5)
    min_label: str = Field("Discordo Totalmente", example="Discordo Totalmente")
    max_label: str = Field("Concordo Totalmente", example="Concordo Totalmente")

class LikertScaleResponse(LikertScaleCreate):
    id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: AuditUserResponse
    updated_by: Optional[AuditUserResponse] = None

    class Config:
        from_attributes = True

# --- SCHEMAS DE OPÇÃO E QUESTÃO ---
class LikertOptionSchema(BaseModel):
    id: str
    score_value: int
    label: str

    class Config:
        from_attributes = True

class QuestionCreate(BaseModel):
    title: str = Field(..., example="Sinto que meu trabalho é valorizado pelo meu gestor.")
    description: Optional[str] = Field(None, example="Considere seu dia a dia na equipe.")
    category: Optional[str] = Field(None, example="Reconhecimento")
    likert_scale_id: str = Field(..., example="uuid-da-escala")
    is_required: bool = True

class QuestionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    likert_scale_id: Optional[str] = None
    is_active: Optional[bool] = None
    is_required: Optional[bool] = None

class QuestionResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    category: Optional[str]
    likert_scale_id: str
    is_active: bool
    is_required: bool = True
    options: List[LikertOptionSchema] = []
    
    # Auditoria
    created_at: datetime
    updated_at: datetime
    created_by: AuditUserResponse
    updated_by: Optional[AuditUserResponse] = None

    class Config:
        from_attributes = True
