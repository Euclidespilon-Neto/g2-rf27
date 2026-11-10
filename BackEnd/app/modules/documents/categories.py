"""Cadastro de categorias da documentação, feito pelo RH."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.modules.permissions.dependencies import require_permission
from app.modules.documents.models import Document, DocumentCategory
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/document-categories", tags=["Documentação"])


class CategoryInput(BaseModel):
    name: str = Field(max_length=80)

    @field_validator("name")
    @classmethod
    def clean(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Informe um nome com pelo menos 2 caracteres.")
        return value


class CategoryResponse(BaseModel):
    id: str
    name: str
    documents: int


def to_response(db: Session, category: DocumentCategory) -> CategoryResponse:
    count = db.query(Document).filter(Document.category_id == category.id).count()
    return CategoryResponse(id=category.id, name=category.name, documents=count)


def get_or_404(db: Session, category_id: str) -> DocumentCategory:
    category = db.get(DocumentCategory, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Categoria não encontrada.")
    return category


def ensure_unique(db: Session, name: str, category_id: str | None = None) -> None:
    query = db.query(DocumentCategory).filter(DocumentCategory.name.ilike(name))
    if category_id:
        query = query.filter(DocumentCategory.id != category_id)
    if query.first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma categoria com este nome.")


@router.get("/", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db), _user: dict = Depends(get_current_user)):
    categories = db.query(DocumentCategory).order_by(DocumentCategory.name).all()
    return [to_response(db, category) for category in categories]


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryInput,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("document_categories.create")),
):
    ensure_unique(db, payload.name)
    category = DocumentCategory(name=payload.name)
    db.add(category)
    db.commit()
    db.refresh(category)
    return to_response(db, category)


@router.patch("/{category_id}", response_model=CategoryResponse)
def rename_category(
    category_id: str,
    payload: CategoryInput,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("document_categories.update")),
):
    """Renomear muda o nome em todos os documentos da categoria."""
    category = get_or_404(db, category_id)
    ensure_unique(db, payload.name, category_id)
    category.name = payload.name
    db.commit()
    db.refresh(category)
    return to_response(db, category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: str,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_permission("document_categories.delete")),
):
    category = get_or_404(db, category_id)
    if db.query(Document).filter(Document.category_id == category_id).first():
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Esta categoria tem documentos. Exclua ou reenvie os documentos antes de excluir a categoria.",
        )
    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
