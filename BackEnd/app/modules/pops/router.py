from functools import lru_cache

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.schemas import (
    PopIndexResponse,
    PopSearchRequest,
    PopSearchResponse,
)
from app.modules.pops.processing import extract_docx_text
from app.modules.pops.service import index_document, search_documents
from app.shared.db import get_db
from app.shared.dependencies import get_admin_user, get_current_user


router = APIRouter(prefix="/pops", tags=["POPs"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@lru_cache(maxsize=1)
def get_embedder() -> LocalEmbedder:
    return LocalEmbedder()


@router.post("/index", response_model=PopIndexResponse)
def index_pop(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user: dict = Depends(get_admin_user),
) -> PopIndexResponse:
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Envie um arquivo DOCX.",
        )

    try:
        content = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="O arquivo deve ter no máximo 10 MB.",
            )
        document_text = extract_docx_text(content)
        count = index_document(
            db, file.filename, document_text, get_embedder()
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível salvar os trechos do POP.",
        ) from exc

    return PopIndexResponse(document_name=file.filename, chunks_indexed=count)


@router.post("/search", response_model=PopSearchResponse)
def search_pops(
    payload: PopSearchRequest,
    db: Session = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> PopSearchResponse:
    try:
        results = search_documents(
            db, payload.question, payload.limit, get_embedder()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível pesquisar os POPs.",
        ) from exc
    return PopSearchResponse(results=results)
