import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.modules.assessment.assessment_360.models import Assessment360
from app.modules.documents.models import Document, DocumentCategory
from app.modules.goals.models import Goal, GoalProgressRequest
from app.modules.people.models import Employee
from app.modules.pops.router import get_embedder
from app.modules.pops.embeddings import EMBEDDING_DIMENSIONS
from app.scripts import seed
from app.shared.db import Base, get_db

PASSWORD = "senha-do-seed-123"


class FakeEmbedder:
    def embed_documents(self, texts):
        return [[0.1] * EMBEDDING_DIMENSIONS for _ in texts]

    def embed_query(self, text):
        return [0.1] * EMBEDDING_DIMENSIONS


class TestSeed(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        def override_get_db():
            with self.session_factory() as db:
                yield db

        self.previous = dict(app.dependency_overrides)
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_embedder] = FakeEmbedder
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous)
        self.engine.dispose()

    def run_seed(self, **kwargs):
        return seed.run(self.client, self.session_factory, PASSWORD, log=lambda _: None, **kwargs)

    def test_populates_the_whole_company(self):
        summary = self.run_seed()

        self.assertEqual(summary["people"], len(seed.PEOPLE))
        self.assertEqual(summary["pending"], len(seed.PENDING_MANAGER))
        self.assertEqual(summary["completed"], len(seed.PEOPLE) - len(seed.PENDING_MANAGER))
        self.assertGreaterEqual(len(summary["quadrants"]), 4)
        self.assertEqual(summary["incongruences"], 1)
        with self.session_factory() as db:
            people = {e.email: e for e in db.query(Employee).all()}
            juliana = people[f"juliana.rocha@{seed.DOMAIN}"]
            self.assertEqual(db.get(Employee, juliana.manager_id).full_name, "Marcos Teixeira")
            self.assertEqual(juliana.area.name, "Tecnologia")
            self.assertEqual(people[f"helena.prado@{seed.DOMAIN}"].role, "hr")
            self.assertTrue(all(e.monthly_working_hours == 176 for e in people.values()))
            scored = db.query(Assessment360).filter(Assessment360.score.isnot(None)).count()
            self.assertEqual(scored, summary["completed"])
            self.assertEqual(db.query(Document).count(), len(seed.DOCUMENTS) + len(seed.PENDING_DOCUMENTS))
            statuses = sorted(d.status for d in db.query(Document).filter(Document.status != "published"))
            categorized = db.query(Document).filter(Document.category_id.isnot(None)).count()
            self.assertEqual(categorized, len(seed.CATEGORY_OF))
            self.assertEqual(sorted(c.name for c in db.query(DocumentCategory).all()), sorted(seed.DOCUMENT_CATEGORIES))
            self.assertEqual(statuses, ["pending_manager", "pending_supervisor"])
            plans = [a for a in db.query(Assessment360).all() if a.pdca.get("development_actions")]
            self.assertEqual(len(plans), len(seed.DEVELOPMENT_PLANS))
            unaccepted = db.query(Goal).filter(Goal.accepted_at.is_(None)).count()
            self.assertEqual(unaccepted, len(seed.PENDING_ACCEPTANCE))
            pending = db.query(GoalProgressRequest).filter_by(status="pending").count()
            self.assertEqual(pending, len(seed.PROGRESS_REQUESTS))

    def test_refuses_to_run_twice_and_resets(self):
        self.run_seed()

        with self.assertRaises(seed.SeedError):
            self.run_seed()
        summary = self.run_seed(do_reset=True)

        self.assertEqual(summary["people"], len(seed.PEOPLE))
        with self.session_factory() as db:
            self.assertEqual(db.query(Employee).count(), len(seed.PEOPLE))
            self.assertEqual(db.query(Document).count(), len(seed.DOCUMENTS) + len(seed.PENDING_DOCUMENTS))


if __name__ == "__main__":
    unittest.main()
