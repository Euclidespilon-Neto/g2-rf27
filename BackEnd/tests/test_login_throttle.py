import unittest
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import get_password_hash
from app.main import app
from app.modules.areas.models import Area
from app.modules.auth import throttle
from app.modules.auth.models import LoginAttempt, utc_now
from app.modules.people.models import Employee
from app.shared.db import get_db

LOGIN = "/api/v1/auth/login/json"


class TestLoginThrottle(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        for model in (Area, Employee, LoginAttempt):
            model.__table__.create(bind=self.engine)
        self.sessions = sessionmaker(bind=self.engine)

        def override_get_db():
            with self.sessions() as db:
                yield db

        self.previous_overrides = dict(app.dependency_overrides)
        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        with self.sessions() as db:
            for user_id in ("ana", "bruno"):
                db.add(Employee(
                    id=user_id, full_name=user_id.title(),
                    email=f"{user_id}@exemplo.cultureos.com",
                    hashed_password=get_password_hash("senha-certa"), cpf=f"cpf-{user_id}",
                ))
            db.commit()

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()

    def login(self, email="ana@exemplo.cultureos.com", password="senha-errada"):
        return self.client.post(LOGIN, json={"email": email, "password": password})

    def fail(self, times, email="ana@exemplo.cultureos.com"):
        for _ in range(times):
            self.assertEqual(self.login(email).status_code, 401)

    def attempts(self):
        with self.sessions() as db:
            return db.query(LoginAttempt).all()

    def test_blocks_email_after_five_failures_even_with_right_password(self):
        self.fail(throttle.MAX_FAILURES_PER_EMAIL)

        blocked = self.login(password="senha-certa")

        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.json()["detail"], throttle.TOO_MANY_ATTEMPTS)
        self.assertEqual(blocked.headers["Retry-After"], "900")

    def test_block_on_one_email_does_not_affect_another(self):
        self.fail(throttle.MAX_FAILURES_PER_EMAIL)

        other = self.login("bruno@exemplo.cultureos.com", "senha-certa")

        self.assertEqual(other.status_code, 200)

    def test_email_is_counted_without_case_difference(self):
        self.fail(throttle.MAX_FAILURES_PER_EMAIL, "ANA@exemplo.cultureos.com")

        self.assertEqual(self.login().status_code, 429)

    def test_successful_login_clears_failures_of_that_email(self):
        self.fail(throttle.MAX_FAILURES_PER_EMAIL - 1)

        self.assertEqual(self.login(password="senha-certa").status_code, 200)

        self.assertEqual(self.attempts(), [])
        self.fail(throttle.MAX_FAILURES_PER_EMAIL - 1)
        self.assertEqual(self.login(password="senha-certa").status_code, 200)

    def test_unknown_email_is_also_limited(self):
        self.fail(throttle.MAX_FAILURES_PER_EMAIL, "ninguem@exemplo.cultureos.com")

        self.assertEqual(self.login("ninguem@exemplo.cultureos.com").status_code, 429)

    def test_blocks_source_after_many_failures_on_different_emails(self):
        for index in range(throttle.MAX_FAILURES_PER_SOURCE):
            self.fail(1, f"pessoa{index}@exemplo.cultureos.com")

        blocked = self.login("bruno@exemplo.cultureos.com", "senha-certa")

        self.assertEqual(blocked.status_code, 429)

    def test_failures_outside_the_window_do_not_count(self):
        self.fail(throttle.MAX_FAILURES_PER_EMAIL)
        with self.sessions() as db:
            old = utc_now() - throttle.WINDOW - timedelta(seconds=1)
            db.query(LoginAttempt).update({LoginAttempt.created_at: old})
            db.commit()

        self.assertEqual(self.login(password="senha-certa").status_code, 200)

    def test_stores_only_digests_of_email_and_source(self):
        self.fail(1)

        [attempt] = self.attempts()
        self.assertNotIn("ana", attempt.email_digest)
        self.assertEqual(len(attempt.email_digest), 64)
        self.assertEqual(len(attempt.requester_digest), 64)

    def test_old_attempts_are_removed_when_a_new_failure_is_recorded(self):
        with self.sessions() as db:
            db.add(LoginAttempt(
                email_digest="a" * 64, requester_digest="b" * 64,
                created_at=utc_now() - throttle.RETENTION - timedelta(minutes=1),
            ))
            db.commit()

        self.fail(1)

        self.assertEqual(len(self.attempts()), 1)


if __name__ == "__main__":
    unittest.main()
