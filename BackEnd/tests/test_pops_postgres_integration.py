import os
import unittest
import uuid
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS
from app.modules.pops.models import PopChunk
from app.modules.pops.processing import extract_docx_text
from app.modules.pops.service import index_document, search_documents


DATABASE_URL = os.getenv("POP_TEST_DATABASE_URL")


class IntegrationEmbedder:
    def embed_documents(self, texts):
        return [[1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 1) for _ in texts]

    def embed_query(self, text):
        return [1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 1)


@unittest.skipUnless(
    DATABASE_URL,
    "Set POP_TEST_DATABASE_URL to run PostgreSQL/pgvector integration tests.",
)
class TestPopsPostgresIntegration(unittest.TestCase):
    def test_index_and_similarity_search_use_pgvector(self):
        engine = create_engine(DATABASE_URL)
        document_name = f"test-{uuid.uuid4()}.docx"
        session_factory = sessionmaker(bind=engine)

        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            PopChunk.__table__.create(bind=engine, checkfirst=True)

            document = (
                Path(__file__).parents[2]
                / "arquivos"
                / "POP_01_Avaliacao_360.docx"
            )
            db = session_factory()
            try:
                index_document(
                    db,
                    document_name,
                    extract_docx_text(document.read_bytes()),
                    IntegrationEmbedder(),
                )
                results = search_documents(
                    db,
                    "Busca de teste",
                    5,
                    IntegrationEmbedder(),
                )
                self.assertTrue(results)
                self.assertEqual(results[0].document_name, document_name)
                self.assertAlmostEqual(results[0].similarity, 1.0)
            finally:
                db.query(PopChunk).filter(
                    PopChunk.document_name == document_name
                ).delete(synchronize_session=False)
                db.commit()
                db.close()
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
