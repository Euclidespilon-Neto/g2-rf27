import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.main import app
from app.modules.areas.models import Area
from app.modules.people.models import Employee
from app.modules.people.photo import get_photo_directory
from app.shared.db import get_db


def image_bytes(format: str, color: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (640, 480), color)
    output = BytesIO()
    image.save(output, format=format)
    return output.getvalue()


class TestProfilePhoto(unittest.TestCase):
    def setUp(self):
        self.photos = tempfile.TemporaryDirectory()
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Area.__table__.create(bind=self.engine)
        Employee.__table__.create(bind=self.engine)
        self.sessions = sessionmaker(bind=self.engine)

        def override_get_db():
            with self.sessions() as db:
                yield db

        self.previous = dict(app.dependency_overrides)
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_photo_directory] = lambda: Path(self.photos.name)
        self.client = TestClient(app)
        with self.sessions() as db:
            db.add_all([
                Employee(id="maria", full_name="Maria", email="maria@example.com",
                         hashed_password="hash", cpf="11111111111"),
                Employee(id="ana", full_name="Ana", email="ana@example.com",
                         hashed_password="hash", cpf="22222222222"),
            ])
            db.commit()

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous)
        self.engine.dispose()
        self.photos.cleanup()

    def headers(self, user_id="maria"):
        return {"Authorization": f"Bearer {create_access_token(user_id)}"}

    def upload(self, content: bytes, content_type="image/png", user_id="maria"):
        return self.client.put("/api/v1/profile/photo", headers=self.headers(user_id),
                               files={"photo": ("foto", content, content_type)})

    def test_upload_replace_and_remove_photo(self):
        original = image_bytes("PNG", (220, 30, 30))
        self.assertEqual(self.upload(original).status_code, 204)
        first = self.client.get("/api/v1/profile/photo", headers=self.headers())
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.headers["content-type"], "image/webp")
        self.assertEqual(first.headers["cache-control"], "private, no-store")
        with Image.open(BytesIO(first.content)) as result:
            self.assertEqual(result.format, "WEBP")
            self.assertEqual(result.size, (256, 256))

        replacement = image_bytes("JPEG", (30, 30, 220))
        self.assertEqual(self.upload(replacement, "image/jpeg").status_code, 204)
        second = self.client.get("/api/v1/profile/photo", headers=self.headers())
        self.assertNotEqual(first.content, second.content)

        self.client.close()
        self.client = TestClient(app)
        self.assertEqual(self.client.get("/api/v1/profile/photo", headers=self.headers()).status_code, 200)
        self.assertEqual(self.client.delete("/api/v1/profile/photo", headers=self.headers()).status_code, 204)
        self.assertEqual(self.client.get("/api/v1/profile/photo", headers=self.headers()).status_code, 404)

    def test_rejects_invalid_type_content_and_oversized_file(self):
        png = image_bytes("PNG", (100, 100, 100))
        self.assertEqual(self.upload(png, "application/pdf").status_code, 422)
        self.assertEqual(self.upload(png, "image/jpeg").status_code, 422)
        self.assertEqual(self.upload(b"not an image", "image/png").status_code, 422)
        self.assertEqual(self.upload(b"x" * (2 * 1024 * 1024 + 1)).status_code, 413)
        self.assertEqual(self.client.get("/api/v1/profile/photo", headers=self.headers()).status_code, 404)

    def test_each_account_can_change_only_its_own_photo(self):
        self.assertEqual(self.upload(image_bytes("WEBP", (210, 20, 20)), "image/webp").status_code, 204)
        maria_photo = self.client.get("/api/v1/profile/photo", headers=self.headers()).content
        self.assertEqual(self.client.get("/api/v1/profile/photo", headers=self.headers("ana")).status_code, 404)
        self.assertEqual(self.client.delete("/api/v1/profile/photo", headers=self.headers("ana")).status_code, 204)
        self.assertEqual(self.client.get("/api/v1/profile/photo", headers=self.headers()).content, maria_photo)
        self.assertEqual(self.upload(image_bytes("PNG", (20, 210, 20)), user_id="ana").status_code, 204)
        self.assertNotEqual(self.client.get("/api/v1/profile/photo", headers=self.headers("ana")).content, maria_photo)
        self.assertEqual(self.client.get("/api/v1/profile/maria/photo", headers=self.headers("ana")).status_code, 404)

    def test_requires_authentication(self):
        self.assertEqual(self.client.get("/api/v1/profile/photo").status_code, 401)
        self.assertEqual(self.client.put("/api/v1/profile/photo", files={
            "photo": ("foto.png", image_bytes("PNG", (0, 0, 0)), "image/png")
        }).status_code, 401)
        self.assertEqual(self.client.delete("/api/v1/profile/photo").status_code, 401)


if __name__ == "__main__":
    unittest.main()
