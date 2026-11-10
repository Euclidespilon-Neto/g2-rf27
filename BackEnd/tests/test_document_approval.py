from assessment_support import AssessmentApiTestCase
from test_documents import FakeEmbedder

from app.main import app
from app.modules.documents.models import DocumentChunk
from app.modules.people.models import Employee
from app.modules.pops.router import get_embedder

DOCS = "/api/v1/documents/"
AREAS = "/api/v1/areas/"


class DocumentApprovalTestCase(AssessmentApiTestCase):
    """Ana > Carla (gestora) > Diretor (gerente), todos na Tecnologia; hr-1 é o RH."""

    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "ana", "carla", "diretor", "bia")
        self.embedder = FakeEmbedder()
        app.dependency_overrides[get_embedder] = lambda: self.embedder
        self.tech = self.client.post(AREAS, json={"name": "Tecnologia"}).json()
        for person in ("ana", "carla", "diretor", "bia"):
            self.client.post(f"{AREAS}{self.tech['id']}/members/{person}")
        with self.session_factory() as db:
            db.get(Employee, "ana").manager_id = "carla"
            db.get(Employee, "carla").manager_id = "diretor"
            db.commit()
        self.login("ana")
        self.document = self.send("Deploy seguro")
        self.url = f"{DOCS}{self.document['id']}"

    def send(self, name, content=b"Passos do deploy."):
        response = self.client.post(DOCS, data={"name": name}, files={"file": ("d.md", content, "text/markdown")})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def act(self, action, comment=None):
        body = {} if comment is None else {"comment": comment}
        return self.client.post(f"{self.url}/{action}", json=body)

    def names(self):
        return [d["name"] for d in self.client.get(DOCS).json()]


class TestApprovalFlow(DocumentApprovalTestCase):
    def test_supervisor_then_manager_publish(self):
        self.assertEqual(
            (self.document["status"], self.document["current_reviewer_name"]),
            ("pending_supervisor", "carla"),
        )
        self.assertEqual(self.act("approve").status_code, 403)
        self.login("bia")
        self.assertEqual(self.names(), [])

        self.login("diretor")
        self.assertEqual(self.act("approve").status_code, 403)

        self.login("carla")
        step = self.act("approve", "Ok para mim").json()
        self.assertEqual((step["status"], step["current_reviewer_name"]), ("pending_manager", "diretor"))

        self.login("diretor")
        published = self.act("approve").json()
        self.assertEqual(published["status"], "published")
        self.assertEqual([r["action"] for r in published["reviews"]], ["submitted", "approved", "approved"])
        self.assertEqual(published["reviews"][1]["comment"], "Ok para mim")
        self.assertEqual(self.act("approve").status_code, 409)

        self.login("bia")
        self.assertEqual(self.names(), ["Deploy seguro"])

    def test_reject_needs_reason_and_author_sends_fixed_file(self):
        self.login("carla")
        self.assertEqual(self.act("reject").status_code, 422)
        rejected = self.act("reject", "Faltou o passo de rollback").json()
        self.assertEqual((rejected["status"], rejected["rejection_reason"]), ("rejected", "Faltou o passo de rollback"))

        fixed = ("d.md", b"Passos do deploy.\n\nRollback: voltar a tag.", "text/markdown")
        # Devolvido volta só para o autor.
        self.assertEqual(self.client.put(f"{self.url}/file", files={"file": fixed}).status_code, 404)

        self.login("ana")
        resent = self.client.put(f"{self.url}/file", files={"file": fixed})
        self.assertEqual(resent.status_code, 200, resent.text)
        self.assertEqual((resent.json()["status"], resent.json()["rejection_reason"]), ("pending_supervisor", None))
        self.assertEqual(len(self.embedder.calls), 2)
        with self.session_factory() as db:
            chunks = db.query(DocumentChunk).filter_by(document_id=self.document["id"]).all()
            self.assertEqual([c.content for c in chunks], ["Passos do deploy. Rollback: voltar a tag."])

    def test_missing_links_are_skipped(self):
        with self.session_factory() as db:
            db.get(Employee, "carla").manager_id = None
            db.commit()
        self.login("carla")
        self.assertEqual(self.act("approve").json()["status"], "published")

        self.login("diretor")
        self.assertEqual(self.send("Do diretor")["status"], "published")

    def test_hr_reviews_any_step_and_publishes_own_upload(self):
        self.login("hr-1", "admin")
        self.assertEqual(self.names(), ["Deploy seguro"])
        self.assertEqual(self.act("approve").json()["status"], "pending_manager")

        hr_doc = self.client.post(
            DOCS, data={"name": "Do RH", "area_id": self.tech["id"]},
            files={"file": ("r.txt", b"Regras", "text/plain")},
        ).json()
        self.assertEqual(hr_doc["status"], "published")

    def test_published_document_cannot_be_replaced(self):
        self.login("carla")
        self.act("approve")
        self.login("diretor")
        self.act("approve")

        self.login("ana")
        response = self.client.put(f"{self.url}/file", files={"file": ("d.md", b"Novo", "text/markdown")})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.delete(self.url).status_code, 403)


class TestApprovalQueue(DocumentApprovalTestCase):
    def queue(self):
        return [d["name"] for d in self.client.get(f"{DOCS}approvals").json()]

    def bell(self):
        return [n["text"] for n in self.client.get("/api/v1/notifications/").json()
                if n["id"].startswith("document-")]

    def test_queue_and_bell_follow_the_current_step(self):
        self.login("carla")
        self.assertEqual(self.queue(), ["Deploy seguro"])
        self.assertEqual(self.bell(), ["Aprovar documento: Deploy seguro"])
        self.login("diretor")
        self.assertEqual(self.queue(), [])

        self.login("carla")
        self.act("approve")
        self.assertEqual(self.queue(), [])
        self.login("diretor")
        self.assertEqual(self.queue(), ["Deploy seguro"])
        self.login("ana")
        self.assertEqual(self.queue(), [])
