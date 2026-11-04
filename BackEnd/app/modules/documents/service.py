from pathlib import PurePath

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.areas.models import Area
from app.modules.documents.models import Document, DocumentChunk
from app.modules.documents.schemas import DocumentResponse, DocumentSearchResult
from app.modules.people.models import Employee
from app.modules.permissions.service import has_permission
from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.processing import chunk_text, extract_docx_text

ALLOWED_EXTENSIONS = {".docx", ".txt", ".md"}


def extension_of(file_name: str) -> str:
    return PurePath(file_name).suffix.lower()


def extract_text(file_name: str, content: bytes) -> str:
    if extension_of(file_name) == ".docx":
        return extract_docx_text(content)
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("O arquivo de texto precisa estar em UTF-8.") from error


def to_response(document: Document) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        name=document.name,
        area_id=document.area_id,
        area_name=document.area.name,
        file_name=document.file_name,
        content_type=document.content_type,
        size_bytes=document.size_bytes,
        chunk_count=document.chunk_count,
        uploaded_by_id=document.uploaded_by_id,
        created_at=document.created_at,
    )


def visible_area_ids(db: Session, user: dict) -> set[str] | None:
    """None: vê todas as áreas. Sem documents.view, só a própria área."""
    if has_permission(db, user, "documents.view"):
        return None
    employee = db.get(Employee, user["user_id"])
    return {employee.area_id} if employee and employee.area_id else set()


def list_documents(db: Session, user: dict, area_id: str | None = None) -> list[Document]:
    query = db.query(Document)
    allowed = visible_area_ids(db, user)
    if allowed is not None:
        query = query.filter(Document.area_id.in_(allowed))
    if area_id:
        query = query.filter(Document.area_id == area_id)
    return query.order_by(Document.created_at.desc()).all()


def get_visible_document_or_404(db: Session, user: dict, document_id: str) -> Document:
    document = db.get(Document, document_id)
    allowed = visible_area_ids(db, user)
    if document is None or (allowed is not None and document.area_id not in allowed):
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
    uploaded_by_id: str,
) -> Document:
    if db.get(Area, area_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área não encontrada.")

    text = extract_text(file_name, content)
    if not text.strip():
        raise ValueError("O documento não contém texto para indexar.")
    chunks = chunk_text(text)
    vectors = embedder.embed_documents(chunks)
    if len(vectors) != len(chunks):
        raise ValueError("O modelo retornou quantidade incorreta de embeddings.")

    document = Document(
        name=name,
        area_id=area_id,
        file_name=file_name,
        content_type=content_type,
        size_bytes=len(content),
        content=content,
        chunk_count=len(chunks),
        uploaded_by_id=uploaded_by_id,
        chunks=[
            DocumentChunk(chunk_index=index, content=chunk, embedding=vector)
            for index, (chunk, vector) in enumerate(zip(chunks, vectors))
        ],
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, document_id: str) -> None:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Documento não encontrado.")
    db.delete(document)
    db.commit()


def search_documents(
    db: Session,
    user: dict,
    question: str,
    limit: int,
    embedder: LocalEmbedder,
    area_id: str | None = None,
) -> list[DocumentSearchResult]:
    distance = DocumentChunk.embedding.cosine_distance(embedder.embed_query(question))
    query = db.query(DocumentChunk, Document, distance.label("distance")).join(
        Document, Document.id == DocumentChunk.document_id
    )
    allowed = visible_area_ids(db, user)
    if allowed is not None:
        query = query.filter(Document.area_id.in_(allowed))
    if area_id:
        query = query.filter(Document.area_id == area_id)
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
