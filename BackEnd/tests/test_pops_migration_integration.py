import os
import unittest
import uuid

from sqlalchemy import create_engine, text

from app.modules.pops.migration import update_embedding_dimensions


DATABASE_URL = os.getenv("POP_TEST_DATABASE_URL")


class FakeEmbedder:
    def embed_documents(self, texts):
        return [[1.0] + [0.0] * 767 for _ in texts]


@unittest.skipUnless(DATABASE_URL, "Defina POP_TEST_DATABASE_URL para testar a migração.")
class TestPopsMigrationIntegration(unittest.TestCase):
    def setUp(self):
        self.schema = f"pop_upgrade_{uuid.uuid4().hex[:8]}"
        self.admin_engine = create_engine(DATABASE_URL)
        with self.admin_engine.begin() as connection:
            connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
            connection.exec_driver_sql(f"CREATE SCHEMA {self.schema}")
        self.engine = create_engine(
            DATABASE_URL, connect_args={"options": f"-csearch_path={self.schema},public"}
        )
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE pop_chunks (id serial PRIMARY KEY, document_name text, "
                "chunk_index integer, content text, embedding vector(384) NOT NULL)"
            )
            connection.exec_driver_sql(
                "CREATE TABLE documents (id text PRIMARY KEY, file_name text, "
                "content bytea, chunk_count integer)"
            )
            connection.exec_driver_sql(
                "CREATE TABLE document_chunks (id serial PRIMARY KEY, document_id text, "
                "chunk_index integer, content text, embedding vector(384) NOT NULL)"
            )
            old_vector = "[1," + ",".join(["0"] * 383) + "]"
            connection.execute(
                text("INSERT INTO pop_chunks (document_name, chunk_index, content, embedding) "
                     "VALUES ('POP_01.docx', 0, :content, CAST(:vector AS vector(384)))"),
                {"content": "avaliação " * 100, "vector": old_vector},
            )
            connection.execute(
                text("INSERT INTO documents (id, file_name, content, chunk_count) "
                     "VALUES ('doc-1', 'procedimento.txt', :content, 1)"),
                {"content": ("registro " * 100).encode()},
            )
            connection.execute(
                text("INSERT INTO document_chunks (document_id, chunk_index, content, embedding) "
                     "VALUES ('doc-1', 0, 'texto antigo', CAST(:vector AS vector(384)))"),
                {"vector": old_vector},
            )

    def tearDown(self):
        self.engine.dispose()
        with self.admin_engine.begin() as connection:
            connection.exec_driver_sql(f"DROP SCHEMA {self.schema} CASCADE")
        self.admin_engine.dispose()

    def test_reindexes_old_vectors_and_keeps_document_text(self):
        update_embedding_dimensions(self.engine, FakeEmbedder())
        update_embedding_dimensions(self.engine, FakeEmbedder())

        with self.engine.connect() as connection:
            for table in ("pop_chunks", "document_chunks"):
                sizes = connection.exec_driver_sql(
                    f"SELECT length(content), vector_dims(embedding) FROM {table}"
                ).all()
                self.assertGreater(len(sizes), 1)
                self.assertTrue(all(length <= 500 and dimensions == 768 for length, dimensions in sizes))
            self.assertEqual(
                connection.exec_driver_sql("SELECT chunk_count FROM documents").scalar_one(),
                connection.exec_driver_sql("SELECT count(*) FROM document_chunks").scalar_one(),
            )

    def test_failed_reindex_keeps_old_rows(self):
        class FailingEmbedder:
            def embed_documents(self, texts):
                raise RuntimeError("falha no modelo")

        with self.assertRaisesRegex(RuntimeError, "falha no modelo"):
            update_embedding_dimensions(self.engine, FailingEmbedder())

        with self.engine.connect() as connection:
            self.assertEqual(
                connection.exec_driver_sql(
                    "SELECT vector_dims(embedding) FROM pop_chunks"
                ).scalar_one(),
                384,
            )
            self.assertEqual(
                connection.exec_driver_sql("SELECT count(*) FROM document_chunks").scalar_one(),
                1,
            )
