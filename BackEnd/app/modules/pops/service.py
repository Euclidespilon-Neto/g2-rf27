from sqlalchemy.orm import Session

from app.modules.pops.embeddings import LocalEmbedder
from app.modules.pops.models import PopChunk
from app.modules.pops.processing import chunk_text, extract_docx_text
from app.modules.pops.schemas import PopSearchResult


def index_document(
    db: Session,
    document_name: str,
    content: bytes,
    embedder: LocalEmbedder,
) -> int:
    text = extract_docx_text(content)
    if not text.strip():
        raise ValueError("O documento não contém texto para indexar.")

    chunks = chunk_text(text)
    vectors = embedder.embed_documents(chunks)
    if len(vectors) != len(chunks):
        raise ValueError("O modelo retornou quantidade incorreta de embeddings.")

    db.query(PopChunk).filter(
        PopChunk.document_name == document_name
    ).delete(synchronize_session=False)
    db.add_all(
        PopChunk(
            document_name=document_name,
            chunk_index=index,
            content=chunk,
            embedding=vector,
        )
        for index, (chunk, vector) in enumerate(zip(chunks, vectors))
    )
    db.commit()
    return len(chunks)


def search_documents(
    db: Session,
    question: str,
    limit: int,
    embedder: LocalEmbedder,
) -> list[PopSearchResult]:
    query_vector = embedder.embed_query(question)
    distance = PopChunk.embedding.cosine_distance(query_vector)
    matches = (
        db.query(PopChunk, distance.label("distance"))
        .order_by(distance)
        .limit(limit)
        .all()
    )
    return [
        PopSearchResult(
            document_name=chunk.document_name,
            content=chunk.content,
            similarity=max(0.0, min(1.0, 1.0 - float(distance_value))),
        )
        for chunk, distance_value in matches
    ]
