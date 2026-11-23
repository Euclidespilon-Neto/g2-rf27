from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.documents import service, workflow
from app.modules.documents.schemas import (
    DocumentDecision,
    DocumentRejection,
    DocumentResponse,
    DocumentSearchRequest,
    DocumentSearchResponse,
    DocumentText,
)
from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.router import get_embedder
from app.shared.db import get_db
from app.shared.dependencies import get_current_user

router = APIRouter(prefix="/documents", tags=["Documentação"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def read_upload(file: UploadFile) -> bytes:
    if not file.filename or service.extension_of(file.filename) not in service.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Envie um arquivo DOCX, TXT ou MD.",
        )
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "O arquivo deve ter no máximo 10 MB."
        )
    return content


@router.get("/", response_model=list[DocumentResponse])
def list_documents(
    area_id: str | None = None,
    category_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return [
        service.to_response(db, document)
        for document in service.list_documents(db, current_user, area_id, category_id)
    ]


@router.post("/", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    name: str = Form(..., min_length=2, max_length=150),
    area_id: str | None = Form(None),
    category_id: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    embedder: LocalEmbedder = Depends(get_embedder),
    current_user: dict = Depends(get_current_user),
):
    """Qualquer pessoa envia para a própria área; documents.create escolhe a área."""
    name = name.strip()
    if len(name) < 2:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Informe um nome com pelo menos 2 caracteres.",
        )
    area_id = service.upload_area(db, current_user, area_id)
    category_id = category_id or None
    service.ensure_category_exists(db, category_id)
    content = read_upload(file)

    try:
        document = service.create_document(
            db,
            name=name,
            area_id=area_id,
            file_name=file.filename,
            content_type=file.content_type or "application/octet-stream",
            content=content,
            embedder=embedder,
            user=current_user,
            category_id=category_id,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Não foi possível salvar o documento."
        ) from exc
    return service.to_response(db, document)


@router.post("/search", response_model=DocumentSearchResponse)
def search_documents(
    payload: DocumentSearchRequest,
    db: Session = Depends(get_db),
    embedder: LocalEmbedder = Depends(get_embedder),
    current_user: dict = Depends(get_current_user),
):
    return DocumentSearchResponse(
        results=service.search_documents(
            db, current_user, payload.question, payload.limit, embedder,
            payload.area_id, payload.category_id,
        )
    )


@router.get("/approvals", response_model=list[DocumentResponse])
def list_awaiting_my_review(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """O que espera a aprovação de quem está logado."""
    return [service.to_response(db, d) for d in service.awaiting_review(db, current_user)]


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return service.to_response(
        db, service.get_visible_document_or_404(db, current_user, document_id)
    )


@router.get("/{document_id}/text", response_model=DocumentText)
def read_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Conteúdo do arquivo para ler na tela, com a mesma regra do download."""
    return service.readable_text(service.get_visible_document_or_404(db, current_user, document_id))


@router.get("/{document_id}/file")
def download_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    document = service.get_visible_document_or_404(db, current_user, document_id)
    return Response(
        content=document.content,
        media_type=document.content_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(document.file_name)}"
        },
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service.delete_document(db, current_user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{document_id}/approve", response_model=DocumentResponse)
def approve_document(
    document_id: str,
    payload: DocumentDecision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """O gestor aprova e passa para o gerente; o gerente aprova e publica."""
    document = service.get_visible_document_or_404(db, current_user, document_id)
    return service.to_response(
        db, workflow.decide(db, current_user, document, True, payload.comment)
    )


@router.post("/{document_id}/reject", response_model=DocumentResponse)
def reject_document(
    document_id: str,
    payload: DocumentRejection,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Devolve ao autor com o motivo."""
    document = service.get_visible_document_or_404(db, current_user, document_id)
    return service.to_response(
        db, workflow.decide(db, current_user, document, False, payload.comment)
    )


@router.put("/{document_id}/file", response_model=DocumentResponse)
def replace_document_file(
    document_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    embedder: LocalEmbedder = Depends(get_embedder),
    current_user: dict = Depends(get_current_user),
):
    """O autor envia o arquivo corrigido, que volta para a aprovação."""
    content = read_upload(file)
    try:
        document = service.replace_file(
            db, current_user, document_id,
            file_name=file.filename,
            content_type=file.content_type or "application/octet-stream",
            content=content,
            embedder=embedder,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    return service.to_response(db, document)
