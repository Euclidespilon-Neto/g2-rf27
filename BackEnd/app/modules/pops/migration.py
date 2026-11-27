"""Atualiza os vetores antigos sem perder os textos já indexados."""

from itertools import groupby

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.modules.documents.service import extract_text
from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS, LocalEmbedder
from app.modules.pops.processing import chunk_text


def update_embedding_dimensions(engine: Engine, embedder: LocalEmbedder | None = None) -> None:
    """Refaz trechos de 384 dimensões em uma transação, antes de servir buscas."""
    with engine.begin() as connection:
        dimensions = {}
        for table in ("pop_chunks", "document_chunks"):
            dimensions[table] = connection.execute(
                text(
                    "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                    "WHERE attrelid = to_regclass(:table) AND attname = 'embedding' "
                    "AND NOT attisdropped"
                ),
                {"table": table},
            ).scalar_one()
            if dimensions[table] not in ("vector(384)", f"vector({EMBEDDING_DIMENSIONS})"):
                raise RuntimeError(f"Dimensão desconhecida em {table}: {dimensions[table]}")

        for table, key in (("pop_chunks", "document_name"), ("document_chunks", "document_id")):
            if dimensions[table] == f"vector({EMBEDDING_DIMENSIONS})":
                continue
            if table == "document_chunks":
                sources = (
                    (row[0], chunk_text(extract_text(row[1], bytes(row[2]))))
                    for row in connection.exec_driver_sql(
                        "SELECT id, file_name, content FROM documents "
                        "WHERE id IN (SELECT DISTINCT document_id FROM document_chunks) "
                        "ORDER BY id"
                    )
                )
            else:
                rows = connection.exec_driver_sql(
                    "SELECT document_name, content FROM pop_chunks "
                    "ORDER BY document_name, chunk_index"
                ).all()
                sources = (
                    (document, [part for row in old_chunks for part in chunk_text(row[1])])
                    for document, old_chunks in groupby(rows, key=lambda row: row[0])
                )
            replacement = []
            for document, chunks in sources:
                if not chunks:
                    continue
                if embedder is None:
                    embedder = LocalEmbedder()
                vectors = embedder.embed_documents(chunks)
                if len(vectors) != len(chunks):
                    raise ValueError("O modelo retornou quantidade incorreta de embeddings.")
                replacement.extend(
                    {"document": document, "index": index, "content": chunk,
                     "embedding": "[" + ",".join(map(str, vector)) + "]"}
                    for index, (chunk, vector) in enumerate(zip(chunks, vectors))
                )
                if table == "document_chunks":
                    connection.execute(
                        text("UPDATE documents SET chunk_count = :count WHERE id = :document"),
                        {"count": len(chunks), "document": document},
                    )

            connection.exec_driver_sql(f"DELETE FROM {table}")
            connection.exec_driver_sql(
                f"ALTER TABLE {table} ALTER COLUMN embedding TYPE vector({EMBEDDING_DIMENSIONS})"
            )
            if replacement:
                connection.execute(
                    text(
                        f"INSERT INTO {table} ({key}, chunk_index, content, embedding) "
                        f"VALUES (:document, :index, :content, "
                        f"CAST(:embedding AS vector({EMBEDDING_DIMENSIONS})))"
                    ),
                    replacement,
                )
