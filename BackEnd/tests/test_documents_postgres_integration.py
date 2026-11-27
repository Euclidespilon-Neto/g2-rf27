import os
import unittest
import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import app.main  # noqa: F401  registra todos os modelos no Base
from app.modules.areas.models import Area
from app.modules.documents.models import Document, DocumentCategory
from app.modules.documents.service import create_document, search_documents
from app.modules.people.models import Employee
from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS
from app.shared.db import Base


DATABASE_URL = os.getenv("POP_TEST_DATABASE_URL")


class AxisEmbedder:
    """Vetor que aponta para um eixo conforme a palavra-chave do texto."""

    def _vector(self, text):
        axis = 1 if "férias" in text.lower() else 0
        return [1.0 if index == axis else 0.0 for index in range(EMBEDDING_DIMENSIONS)]

    def embed_documents(self, texts):
        return [self._vector(text) for text in texts]

    def embed_query(self, text):
        return self._vector(text)


@unittest.skipUnless(
    DATABASE_URL,
    "Set POP_TEST_DATABASE_URL to run PostgreSQL/pgvector integration tests.",
)
class TestDocumentsPostgresIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(DATABASE_URL)
        with self.engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(bind=self.engine)
        self.db = sessionmaker(bind=self.engine)()
        self.suffix = uuid.uuid4().hex[:8]

        self.people = Area(name=f"Pessoas {self.suffix}")
        self.finance = Area(name=f"Financeiro {self.suffix}")
        self.policy = DocumentCategory(name=f"Políticas {self.suffix}")
        self.db.add_all([self.people, self.finance, self.policy])
        self.db.commit()
        # O admin também é colaborador: o envio do documento fica no histórico com ele.
        self.admin, self.employee = (
            Employee(full_name=name, email=f"{key}.{self.suffix}@exemplo.cultureos.com",
                     hashed_password="x", cpf=f"{key}-{self.suffix}", role=role, area_id=self.people.id)
            for key, name, role in (("admin", "Admin da integração", "admin"),
                                    ("pessoa", "Pessoa da integração", "employee"))
        )
        self.db.add_all([self.admin, self.employee])
        self.db.commit()
        self.as_admin = {"user_id": self.admin.id, "role": "admin"}

        for name, area, category, content in (
            ("Férias", self.people, self.policy, "Férias podem ser divididas em três períodos."),
            ("Reembolso", self.finance, None, "Notas de reembolso vão para o financeiro."),
            ("Férias em revisão", self.people, None, "Rascunho sobre férias coletivas."),
            ("Escala de férias", self.people, None, "Escala de férias da equipe de atendimento."),
        ):
            create_document(
                self.db, name=name, area_id=area.id, file_name=f"{name}.txt",
                content_type="text/plain", content=content.encode(),
                embedder=AxisEmbedder(), user=self.as_admin,
                category_id=category.id if category else None,
            )
        draft = self.db.query(Document).filter(Document.name == "Férias em revisão",
                                               Document.area_id == self.people.id).one()
        draft.status = "pending_supervisor"
        self.db.commit()

    def tearDown(self):
        self.db.rollback()
        for area in (self.people, self.finance):
            for document in self.db.query(Document).filter(Document.area_id == area.id):
                self.db.delete(document)
        self.db.delete(self.employee)
        self.db.delete(self.admin)
        self.db.commit()
        for area in (self.people, self.finance):
            self.db.delete(area)
        self.db.delete(self.policy)
        self.db.commit()
        self.db.close()
        self.engine.dispose()

    def names(self, user, area_id=None, category_id=None):
        """Nomes encontrados nas áreas deste teste (o banco pode ter outros documentos)."""
        ours = {self.people.name, self.finance.name}
        results = search_documents(
            self.db, user, "Como tirar férias?", 10, AxisEmbedder(), area_id, category_id
        )
        return [result.document_name for result in results if result.area_name in ours]

    def test_search_ranks_by_similarity_and_filters_by_area(self):
        ranked = search_documents(self.db, self.as_admin, "Como tirar férias?", 1, AxisEmbedder(), self.people.id)
        self.assertEqual(ranked[0].document_name, "Férias")
        self.assertAlmostEqual(ranked[0].similarity, 1.0)

        self.assertEqual(self.names(self.as_admin, self.finance.id), ["Reembolso"])

    def test_search_filters_by_category(self):
        self.assertEqual(self.names(self.as_admin, category_id=self.policy.id), ["Férias"])
        self.assertIn("Escala de férias", self.names(self.as_admin))

    def test_search_only_returns_published_documents(self):
        self.assertNotIn("Férias em revisão", self.names(self.as_admin))

    def test_employee_without_view_permission_only_sees_own_area(self):
        user = {"user_id": self.employee.id, "role": "employee"}
        self.assertEqual(sorted(self.names(user)), ["Escala de férias", "Férias"])
        self.assertEqual(self.names(user, self.finance.id), [])


if __name__ == "__main__":
    unittest.main()
