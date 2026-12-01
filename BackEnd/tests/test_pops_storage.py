import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi import HTTPException
from starlette.datastructures import UploadFile

from app.modules.pops.models import PopChunk
from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS
from app.modules.pops.processing import extract_docx_text
from app.modules.pops.router import MAX_UPLOAD_BYTES, index_pop
from app.modules.pops.service import index_document, search_documents


class FakeEmbedder:
    def embed_documents(self, texts):
        return [[0.1] * EMBEDDING_DIMENSIONS for _ in texts]

    def embed_query(self, text):
        return [0.1] * EMBEDDING_DIMENSIONS


class FakeQuery:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.deleted = False

    def filter(self, _condition):
        return self

    def delete(self, synchronize_session=False):
        self.deleted = True

    def order_by(self, _expression):
        return self

    def limit(self, _limit):
        return self

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, rows=None):
        self.query_result = FakeQuery(rows)
        self.added = []
        self.committed = False

    def query(self, *_entities):
        return self.query_result

    def add_all(self, rows):
        self.added.extend(rows)

    def commit(self):
        self.committed = True

    def rollback(self):
        pass


class TestPopsStorage(unittest.TestCase):
    def test_index_rejects_zip_without_docx_content_types(self):
        content = BytesIO()
        with ZipFile(content, "w") as archive:
            archive.writestr("word/document.xml", "<document />")
        file = UploadFile(filename="invalid.docx", file=BytesIO(content.getvalue()))

        with self.assertRaises(HTTPException) as error:
            index_pop(file=file, db=FakeSession(), _user={})

        self.assertEqual(error.exception.status_code, 422)

    def test_index_rejects_uploads_above_size_limit(self):
        file = UploadFile(
            filename="large.docx",
            file=BytesIO(b"x" * (MAX_UPLOAD_BYTES + 1)),
        )

        with self.assertRaises(HTTPException) as error:
            index_pop(file=file, db=FakeSession(), _user={})

        self.assertEqual(error.exception.status_code, 413)

    def test_index_replaces_document_chunks_and_commits(self):
        document = Path(__file__).parents[2] / "arquivos" / "POP_01_Avaliacao_360.docx"
        db = FakeSession()

        count = index_document(
            db,
            document.name,
            extract_docx_text(document.read_bytes()),
            FakeEmbedder(),
        )

        self.assertGreater(count, 0)
        self.assertEqual(len(db.added), count)
        self.assertTrue(db.query_result.deleted)
        self.assertTrue(db.committed)
        self.assertTrue(all(isinstance(chunk, PopChunk) for chunk in db.added))
        self.assertEqual({chunk.document_name for chunk in db.added}, {document.name})

    def test_search_returns_similarity_ranked_results(self):
        chunk = PopChunk(
            document_name="POP_04.docx",
            chunk_index=0,
            content="Procedimento para registrar faltas.",
            embedding=[0.1] * EMBEDDING_DIMENSIONS,
        )
        db = FakeSession([(chunk, 0.18)])

        results = search_documents(db, "Como registrar faltas?", 3, FakeEmbedder())

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].document_name, "POP_04.docx")
        self.assertAlmostEqual(results[0].similarity, 0.82)


if __name__ == "__main__":
    unittest.main()
