import unittest
from datetime import timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.security import get_password_hash
from app.modules.areas.models import Area
from app.modules.auth.models import LoginAttempt, PasswordResetRequest, utc_now
from app.modules.people.models import Employee
from app.shared.db import get_db


class TestPasswordReset(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        for model in (Area, Employee, PasswordResetRequest, LoginAttempt):
            model.__table__.create(bind=self.engine)
        self.sessions = sessionmaker(bind=self.engine)

        def override_get_db():
            with self.sessions() as db:
                yield db

        self.previous_overrides = dict(app.dependency_overrides)
        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        with self.sessions() as db:
            db.add(Employee(
                id="gabriela", full_name="Gabriela", email="gabriela@example.com",
                hashed_password=get_password_hash("senha-antiga"), cpf="12345678900",
            ))
            db.commit()

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()

    def request_link(self, email="gabriela@example.com"):
        return self.client.post("/api/v1/auth/password-reset/request", json={"email": email})

    def test_complete_flow_changes_password_and_revokes_old_session(self):
        old_login = self.client.post("/api/v1/auth/login/json", json={
            "email": "gabriela@example.com", "password": "senha-antiga"
        })
        self.assertEqual(old_login.status_code, 200)
        old_token = old_login.json()["access_token"]

        with patch("app.modules.auth.router.send_password_reset") as mail, \
             patch("app.modules.auth.router.send_password_changed") as changed:
            request = self.request_link()
            self.assertEqual(request.status_code, 200)
            self.assertNotIn("token", request.text.lower())
            token = mail.call_args.args[1]
            self.assertEqual(mail.call_args.args[0], "gabriela@example.com")

            reset = self.client.post("/api/v1/auth/password-reset/confirm", json={
                "token": token, "password": "nova-senha-123",
                "confirm_password": "nova-senha-123",
            })
            self.assertEqual(reset.status_code, 200, reset.text)
            changed.assert_called_once_with("gabriela@example.com")

        self.assertEqual(self.client.post("/api/v1/auth/login/json", json={
            "email": "gabriela@example.com", "password": "senha-antiga"
        }).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/auth/login/json", json={
            "email": "gabriela@example.com", "password": "nova-senha-123"
        }).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/me", headers={
            "Authorization": f"Bearer {old_token}"
        }).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/auth/password-reset/confirm", json={
            "token": token, "password": "outra-senha-123",
            "confirm_password": "outra-senha-123",
        }).status_code, 400)

    def test_unknown_and_inactive_email_get_the_same_response_without_mail(self):
        with self.sessions() as db:
            user = db.get(Employee, "gabriela")
            user.is_active = False
            db.commit()
        with patch("app.modules.auth.router.send_password_reset") as mail:
            inactive = self.request_link()
            unknown = self.request_link("ninguem@example.com")
        self.assertEqual(inactive.status_code, 200)
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(inactive.json(), unknown.json())
        mail.assert_not_called()

    def test_expired_link_cannot_change_password(self):
        with patch("app.modules.auth.router.send_password_reset") as mail:
            self.request_link()
            token = mail.call_args.args[1]
        with self.sessions() as db:
            record = db.query(PasswordResetRequest).first()
            record.expires_at = utc_now() - timedelta(seconds=1)
            db.commit()
        response = self.client.post("/api/v1/auth/password-reset/confirm", json={
            "token": token, "password": "nova-senha-123",
            "confirm_password": "nova-senha-123",
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.post("/api/v1/auth/login/json", json={
            "email": "gabriela@example.com", "password": "senha-antiga"
        }).status_code, 200)

    def test_repeated_requests_are_limited_and_response_stays_generic(self):
        with patch("app.modules.auth.router.send_password_reset") as mail:
            responses = [self.request_link() for _ in range(4)]
        self.assertTrue(all(response.status_code == 200 for response in responses))
        self.assertTrue(all(response.json() == responses[0].json() for response in responses))
        self.assertEqual(mail.call_count, 3)
        with self.sessions() as db:
            self.assertEqual(db.query(PasswordResetRequest).count(), 3)

    def test_new_link_invalidates_older_outstanding_link(self):
        with patch("app.modules.auth.router.send_password_reset") as mail, \
             patch("app.modules.auth.router.send_password_changed"):
            self.request_link()
            first_token = mail.call_args.args[1]
            self.request_link()
            second_token = mail.call_args.args[1]
            self.assertEqual(self.client.post("/api/v1/auth/password-reset/confirm", json={
                "token": second_token, "password": "nova-senha-123",
                "confirm_password": "nova-senha-123",
            }).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/auth/password-reset/confirm", json={
            "token": first_token, "password": "outra-senha-123",
            "confirm_password": "outra-senha-123",
        }).status_code, 400)


if __name__ == "__main__":
    unittest.main()
