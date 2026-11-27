from io import BytesIO
from zipfile import ZipFile

from assessment_support import AssessmentApiTestCase

from app.main import app
from app.modules.documents.models import Document, DocumentChunk
from app.modules.people.models import Employee
from app.modules.pops.router import get_embedder
from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS

DOCS = "/api/v1/documents/"
AREAS = "/api/v1/areas/"


class FakeEmbedder:
    def __init__(self):
        self.calls = []

    def embed_documents(self, texts):
        self.calls.append(texts)
        return [[0.1] * EMBEDDING_DIMENSIONS for _ in texts]

    def embed_query(self, text):
        return [0.1] * EMBEDDING_DIMENSIONS


def docx_bytes(text):
    content = BytesIO()
    with ZipFile(content, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Override PartName="/word/document.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        archive.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>",
        )
    return content.getvalue()


class TestDocuments(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla", "ana")
        self.embedder = FakeEmbedder()
        app.dependency_overrides[get_embedder] = lambda: self.embedder
        self.tech = self.client.post(AREAS, json={"name": "Tecnologia"}).json()
        self.finance = self.client.post(AREAS, json={"name": "Financeiro"}).json()

    def upload(self, name="Manual", area=None, file_name="manual.txt", content=b"Texto do manual."):
        return self.client.post(
            DOCS,
            data={"name": name, "area_id": (area or self.tech)["id"]},
            files={"file": (file_name, content, "text/plain")},
        )

    def test_upload_extracts_text_and_stores_embeddings(self):
        response = self.upload(
            "Política de férias",
            file_name="ferias.docx",
            content=docx_bytes("Férias podem ser divididas em até três períodos."),
        )

        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body["name"], "Política de férias")
        self.assertEqual(body["area_name"], "Tecnologia")
        self.assertEqual(body["file_name"], "ferias.docx")
        self.assertEqual(body["chunk_count"], 1)
        self.assertEqual(body["uploaded_by_id"], "hr-1")
        self.assertEqual(
            self.embedder.calls, [["Férias podem ser divididas em até três períodos."]]
        )
        with self.session_factory() as db:
            chunk = db.query(DocumentChunk).one()
            self.assertEqual(chunk.document_id, body["id"])
            self.assertEqual(len(chunk.embedding), EMBEDDING_DIMENSIONS)

    def test_long_text_becomes_several_chunks(self):
        response = self.upload(content=("palavra " * 600).encode())

        self.assertGreater(response.json()["chunk_count"], 1)
        self.assertEqual(len(self.embedder.calls[0]), response.json()["chunk_count"])

    def test_rejects_invalid_uploads(self):
        self.assertEqual(self.upload(file_name="planilha.xlsx").status_code, 415)
        self.assertEqual(self.upload(content=b"   ").status_code, 422)
        self.assertEqual(self.upload(content="ç".encode("latin-1")).status_code, 422)
        self.assertEqual(self.upload(file_name="x.docx", content=b"zip?").status_code, 422)
        self.assertEqual(self.upload(name=" a ").status_code, 422)
        self.assertEqual(self.upload(area={"id": "nao-existe"}).status_code, 404)
        self.assertEqual(self.client.get(DOCS).json(), [])

    def test_lists_filters_downloads_and_deletes(self):
        manual = self.upload("Manual").json()
        self.upload("Orçamento", area=self.finance)

        self.assertEqual([d["name"] for d in self.client.get(DOCS).json()], ["Orçamento", "Manual"])
        filtered = self.client.get(DOCS, params={"area_id": self.tech["id"]}).json()
        self.assertEqual([d["name"] for d in filtered], ["Manual"])

        file = self.client.get(f"{DOCS}{manual['id']}/file")
        self.assertEqual(file.status_code, 200)
        self.assertEqual(file.content, b"Texto do manual.")
        self.assertIn("manual.txt", file.headers["content-disposition"])

        self.assertEqual(self.client.delete(f"{DOCS}{manual['id']}").status_code, 204)
        self.assertEqual(self.client.get(f"{DOCS}{manual['id']}").status_code, 404)
        with self.session_factory() as db:
            self.assertEqual(db.query(DocumentChunk).count(), 1)

    def test_employee_sees_only_own_area(self):
        manual = self.upload("Manual").json()
        budget = self.upload("Orçamento", area=self.finance).json()
        self.client.post(f"{AREAS}{self.tech['id']}/members/carla")

        self.login("carla")

        self.assertEqual([d["name"] for d in self.client.get(DOCS).json()], ["Manual"])
        self.assertEqual(self.client.get(f"{DOCS}{manual['id']}/file").status_code, 200)
        self.assertEqual(self.client.get(f"{DOCS}{budget['id']}").status_code, 404)
        self.assertEqual(self.client.get(f"{DOCS}{budget['id']}/file").status_code, 404)

        self.login("ana")
        self.assertEqual(self.client.get(DOCS).json(), [])

    def test_employee_uploads_only_for_own_area(self):
        self.login("carla")
        self.assertEqual(self.upload().status_code, 409)

        self.login("hr-1", "admin")
        self.client.post(f"{AREAS}{self.tech['id']}/members/carla")
        self.login("carla")
        mine = self.client.post(DOCS, data={"name": "Deploy"}, files={"file": ("d.txt", b"Passos", "text/plain")})
        self.assertEqual(mine.status_code, 201, mine.text)
        self.assertEqual((mine.json()["area_name"], mine.json()["uploaded_by_name"]), ("Tecnologia", "carla"))
        self.assertEqual(self.upload().status_code, 201)
        self.assertEqual(self.upload(area=self.finance).status_code, 403)

        self.login("hr-1", "admin")
        no_area = self.client.post(DOCS, data={"name": "X"}, files={"file": ("x.txt", b"x", "text/plain")})
        self.assertEqual(no_area.status_code, 422)

    def test_author_deletes_own_until_published_and_others_need_permission(self):
        hr_doc = self.upload("Do RH").json()
        self.client.post(f"{AREAS}{self.tech['id']}/members/carla")
        self.login("carla")
        mine = self.upload("Da Carla").json()

        self.assertEqual(self.client.delete(f"{DOCS}{hr_doc['id']}").status_code, 403)
        with self.session_factory() as db:
            db.get(Document, mine["id"]).status = "pending_supervisor"
            db.commit()
        self.assertEqual(self.client.delete(f"{DOCS}{mine['id']}").status_code, 204)

    def test_unpublished_documents_are_seen_only_by_the_author(self):
        self.client.post(f"{AREAS}{self.tech['id']}/members/carla")
        self.client.post(f"{AREAS}{self.tech['id']}/members/ana")
        self.login("carla")
        draft = self.upload("Rascunho da Carla").json()
        with self.session_factory() as db:
            db.get(Document, draft["id"]).status = "pending_supervisor"
            db.commit()
        self.assertEqual([d["status"] for d in self.client.get(DOCS).json()], ["pending_supervisor"])

        self.login("ana")
        self.assertEqual(self.client.get(DOCS).json(), [])
        self.assertEqual(self.client.get(f"{DOCS}{draft['id']}/file").status_code, 404)

    def test_area_with_documents_cannot_be_deleted(self):
        self.upload()

        response = self.client.delete(f"{AREAS}{self.tech['id']}")

        self.assertEqual(response.status_code, 409)
        with self.session_factory() as db:
            self.assertIsNone(db.get(Employee, "carla").area_id)


    def test_reads_markdown_and_docx_and_respects_visibility(self):
        md = self.upload("Guia", file_name="guia.md", content="# Guia\n- passo **um**".encode()).json()
        docx = self.upload("Férias", file_name="ferias.docx", content=docx_bytes("Trinta dias por ano.")).json()
        other = self.upload("Orçamento", area=self.finance).json()

        read = self.client.get(f"{DOCS}{md['id']}/text").json()
        self.assertEqual((read["format"], read["content"]), ("markdown", "# Guia\n- passo **um**"))
        read = self.client.get(f"{DOCS}{docx['id']}/text").json()
        self.assertEqual((read["format"], read["content"], read["file_name"]), ("text", "Trinta dias por ano.", "ferias.docx"))

        self.client.post(f"{AREAS}{self.tech['id']}/members/carla")
        self.login("carla")
        self.assertEqual(self.client.get(f"{DOCS}{md['id']}/text").status_code, 200)
        self.assertEqual(self.client.get(f"{DOCS}{other['id']}/text").status_code, 404)
