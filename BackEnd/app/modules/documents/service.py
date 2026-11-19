from pathlib import PurePath

from fastapi import HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.modules.areas.models import Area
from app.modules.documents import workflow
from app.modules.documents.models import Document, DocumentCategory, DocumentChunk
from app.modules.documents.schemas import (
    DocumentResponse,
    DocumentReviewItem,
    DocumentSearchResult,
    DocumentText,
)
from app.modules.people.models import Employee
from app.modules.people.organization import team_ids
from app.modules.permissions.service import has_permission
from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.processing import chunk_text, extract_docx_text

ALLOWED_EXTENSIONS = {".docx", ".txt", ".md"}
PUBLISHED = workflow.PUBLISHED


def extension_of(file_name: str) -> str:
    return PurePath(file_name).suffix.lower()


def extract_text(file_name: str, content: bytes) -> str:
    if extension_of(file_name) == ".docx":
        return extract_docx_text(content)
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("O arquivo de texto precisa estar em UTF-8.") from error


def readable_text(document: Document) -> DocumentText:
    """Texto do arquivo para ler na tela; o MD vai como Markdown."""
    try:
        content = extract_text(document.file_name, document.content)
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    markdown = extension_of(document.file_name) == ".md"
    return DocumentText(
        id=document.id, name=document.name, file_name=document.file_name,
        format="markdown" if markdown else "text", content=content,
    )


def to_response(db: Session, document: Document) -> DocumentResponse:
    pending = document.status in workflow.PENDING
    reviewer_id = workflow.expected_reviewer(db, document) if pending else None
    reviewer = db.get(Employee, reviewer_id) if reviewer_id else None
    rejections = [r for r in document.reviews if r.action == "rejected"]
    return DocumentResponse(
        id=document.id,
        name=document.name,
        area_id=document.area_id,
        area_name=document.area.name,
        category_id=document.category_id,
        category_name=document.category.name if document.category else None,
        file_name=document.file_name,
        content_type=document.content_type,
        size_bytes=document.size_bytes,
        chunk_count=document.chunk_count,
        uploaded_by_id=document.uploaded_by_id,
        uploaded_by_name=document.uploaded_by.full_name if document.uploaded_by else None,
        status=document.status,
        created_at=document.created_at,
        current_reviewer_name=reviewer.full_name if reviewer else "RH" if pending else None,
        rejection_reason=(
            rejections[-1].comment if document.status == workflow.REJECTED and rejections else None
        ),
        reviews=[
            DocumentReviewItem(
                action=r.action, stage=r.stage, comment=r.comment, created_at=r.created_at,
                reviewer_name=r.reviewer.full_name if r.reviewer else None,
            )
            for r in document.reviews
        ],
    )


def visible_area_ids(db: Session, user: dict) -> set[str] | None:
    """None: vê todas as áreas. Sem documents.view, só a própria área."""
    if has_permission(db, user, "documents.view"):
        return None
    employee = db.get(Employee, user["user_id"])
    return {employee.area_id} if employee and employee.area_id else set()


def visible_filter(db: Session, user: dict):
    """Publicados da área (ou de todas, com documents.view), os próprios e os
    que aguardam aprovação da equipe (de todos, para quem aprova qualquer etapa)."""
    published = Document.status == PUBLISHED
    allowed = visible_area_ids(db, user)
    if allowed is not None:
        published = and_(published, Document.area_id.in_(allowed))
    pending = Document.status.in_(workflow.PENDING)
    if not workflow.is_approver(db, user):
        pending = and_(pending, Document.uploaded_by_id.in_(team_ids(db, user["user_id"])))
    return or_(published, Document.uploaded_by_id == user["user_id"], pending)


def upload_area(db: Session, user: dict, requested: str | None) -> str:
    """Colaborador só envia para a própria área; documents.create escolhe qualquer uma."""
    if requested and db.get(Area, requested) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área não encontrada.")
    if has_permission(db, user, "documents.create"):
        if not requested:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Escolha a área do documento.")
        return requested
    employee = db.get(Employee, user["user_id"])
    if employee is None or not employee.area_id:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Você precisa estar numa área para enviar documentos. Fale com o RH.",
        )
    if requested and requested != employee.area_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Você só pode enviar documentos da sua área.")
    return employee.area_id


def ensure_category_exists(db: Session, category_id: str | None) -> None:
    if category_id and db.get(DocumentCategory, category_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Escolha uma categoria cadastrada.")


def list_documents(
    db: Session, user: dict, area_id: str | None = None, category_id: str | None = None
) -> list[Document]:
    query = db.query(Document).filter(visible_filter(db, user))
    if area_id:
        query = query.filter(Document.area_id == area_id)
    if category_id:
        query = query.filter(Document.category_id == category_id)
    return query.order_by(Document.created_at.desc()).all()


def get_visible_document_or_404(db: Session, user: dict, document_id: str) -> Document:
    document = (
        db.query(Document)
        .filter(Document.id == document_id, visible_filter(db, user))
        .first()
    )
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Documento não encontrado.")
    return document


def create_document(
    db: Session,
    *,
    name: str,
    area_id: str,
    file_name: str,
    content_type: str,
    content: bytes,
    embedder: LocalEmbedder,
    user: dict,
    category_id: str | None = None,
) -> Document:
    document = Document(
        name=name, area_id=area_id, category_id=category_id, uploaded_by_id=user["user_id"]
    )
    index_file(document, file_name, content_type, content, embedder)
    workflow.submit(db, user, document)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def index_file(
    document: Document, file_name: str, content_type: str, content: bytes, embedder: LocalEmbedder
) -> None:
    """Guarda o arquivo e gera os trechos com embeddings."""
    text = extract_text(file_name, content)
    if not text.strip():
        raise ValueError("O documento não contém texto para indexar.")
    chunks = chunk_text(text)
    vectors = embedder.embed_documents(chunks)
    if len(vectors) != len(chunks):
        raise ValueError("O modelo retornou quantidade incorreta de embeddings.")
    document.file_name = file_name
    document.content_type = content_type
    document.size_bytes = len(content)
    document.content = content
    document.chunk_count = len(chunks)
    document.chunks = [
        DocumentChunk(chunk_index=index, content=chunk, embedding=vector)
        for index, (chunk, vector) in enumerate(zip(chunks, vectors))
    ]


def replace_file(
    db: Session, user: dict, document_id: str, *,
    file_name: str, content_type: str, content: bytes, embedder: LocalEmbedder,
) -> Document:
    """O autor envia o arquivo corrigido; os embeddings são refeitos e a aprovação recomeça."""
    document = get_visible_document_or_404(db, user, document_id)
    if document.uploaded_by_id != user["user_id"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Só quem enviou pode mandar o arquivo corrigido.")
    if document.status == PUBLISHED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Documento publicado não pode ser trocado.")
    # Apaga os trechos antigos antes de gravar os novos (índice único por posição).
    document.chunks = []
    db.flush()
    index_file(document, file_name, content_type, content, embedder)
    workflow.submit(db, user, document)
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, user: dict, document_id: str) -> None:
    """O autor exclui o próprio antes de publicar; documents.delete exclui qualquer um."""
    document = get_visible_document_or_404(db, user, document_id)
    own_unpublished = document.uploaded_by_id == user["user_id"] and document.status != PUBLISHED
    if not own_unpublished and not has_permission(db, user, "documents.delete"):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Só quem enviou, antes da publicação, ou quem tem permissão de exclusão pode excluir.",
        )
    db.delete(document)
    db.commit()


def search_documents(
    db: Session,
    user: dict,
    question: str,
    limit: int,
    embedder: LocalEmbedder,
    area_id: str | None = None,
    category_id: str | None = None,
) -> list[DocumentSearchResult]:
    distance = DocumentChunk.embedding.cosine_distance(embedder.embed_query(question))
    query = db.query(DocumentChunk, Document, distance.label("distance")).join(
        Document, Document.id == DocumentChunk.document_id
    ).filter(Document.status == PUBLISHED)
    allowed = visible_area_ids(db, user)
    if allowed is not None:
        query = query.filter(Document.area_id.in_(allowed))
    if area_id:
        query = query.filter(Document.area_id == area_id)
    if category_id:
        query = query.filter(Document.category_id == category_id)
    return [
        DocumentSearchResult(
            document_id=document.id,
            document_name=document.name,
            area_name=document.area.name,
            content=chunk.content,
            similarity=max(0.0, min(1.0, 1.0 - float(distance_value))),
        )
        for chunk, document, distance_value in query.order_by(distance).limit(limit).all()
    ]


def awaiting_review(db: Session, user: dict) -> list[Document]:
    """Documentos que esperam a aprovação desta pessoa."""
    pending = (
        db.query(Document)
        .filter(Document.status.in_(workflow.PENDING))
        .order_by(Document.created_at)
        .all()
    )
    return [d for d in pending if workflow.can_review(db, user, d)]
