import os
import unittest
import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.modules.areas.models import Area
from app.modules.documents.models import Document, DocumentChunk
from app.modules.documents.service import create_document, search_documents


DATABASE_URL = os.getenv("POP_TEST_DATABASE_URL")
ADMIN = {"user_id": "integration-admin", "role": "admin"}


class AxisEmbedder:
    """Vetor que aponta para um eixo conforme a palavra-chave do texto."""

    def _vector(self, text):
        axis = 1 if "férias" in text.lower() else 0
        return [1.0 if index == axis else 0.0 for index in range(384)]

    def embed_documents(self, texts):
        return [self._vector(text) for text in texts]

    def embed_query(self, text):
        return self._vector(text)


@unittest.skipUnless(
    DATABASE_URL,
    "Set POP_TEST_DATABASE_URL to run PostgreSQL/pgvector integration tests.",
)
class TestDocumentsPostgresIntegration(unittest.TestCase):
    def test_search_ranks_by_similarity_and_filters_by_area(self):
        engine = create_engine(DATABASE_URL)
        session_factory = sessionmaker(bind=engine)
        suffix = uuid.uuid4().hex[:8]

        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        for model in (Area, Document, DocumentChunk):
            model.__table__.create(bind=engine, checkfirst=True)

        db = session_factory()
        try:
            people = Area(name=f"Pessoas {suffix}")
            finance = Area(name=f"Financeiro {suffix}")
            db.add_all([people, finance])
            db.commit()
            for name, area, content in (
                ("Férias", people, "Férias podem ser divididas em três períodos."),
                ("Reembolso", finance, "Notas de reembolso vão para o financeiro."),
            ):
                create_document(
                    db, name=name, area_id=area.id, file_name=f"{name}.txt",
                    content_type="text/plain", content=content.encode(),
                    embedder=AxisEmbedder(), uploaded_by_id=ADMIN["user_id"],
                )

            ranked = search_documents(db, ADMIN, "Como tirar férias?", 1, AxisEmbedder())
            self.assertEqual(ranked[0].document_name, "Férias")
            self.assertAlmostEqual(ranked[0].similarity, 1.0)

            only_finance = search_documents(
                db, ADMIN, "Como tirar férias?", 2, AxisEmbedder(), finance.id
            )
            self.assertEqual([r.document_name for r in only_finance], ["Reembolso"])
        finally:
            db.rollback()
            for area_id in [a.id for a in db.query(Area).filter(Area.name.like(f"% {suffix}"))]:
                for document in db.query(Document).filter(Document.area_id == area_id):
                    db.delete(document)
                db.query(Area).filter(Area.id == area_id).delete()
            db.commit()
            db.close()
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
