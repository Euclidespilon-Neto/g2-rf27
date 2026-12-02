import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from fastapi import HTTPException

from app.core.config import settings
from app.core.security import create_access_token
from app.modules.auth.router import authenticate
from app.modules.people.models import Employee
from app.shared.dependencies import get_admin_user, get_current_user


class FakeQuery:
    def __init__(self, user):
        self.user = user

    def filter(self, _condition):
        return self

    def first(self):
        return self.user


class FakeSession:
    def __init__(self, user):
        self.user = user

    def query(self, _model):
        return FakeQuery(self.user)


class TestAuthUserValidation(unittest.TestCase):
    def setUp(self):
        self.user = SimpleNamespace(
            id="employee-123",
            email="person@company.com",
            role="employee",
            is_active=True,
            hashed_password="password-hash",
            auth_version=0,
        )
        self.db = FakeSession(self.user)

    @patch("app.modules.auth.router.throttle")
    @patch("app.modules.auth.router.security.verify_password", return_value=True)
    def test_login_issues_token_for_persisted_user_id(self, _verify, _throttle):
        result = authenticate(self.user.email, "secret", self.db)

        payload = jwt.decode(
            result.access_token,
            settings.SECRET_KEY,
            algorithms=["HS256"],
        )
        self.assertEqual(payload["sub"], self.user.id)

    def test_token_resolves_current_active_user_and_role(self):
        token = create_access_token(self.user.id)

        current = asyncio.run(get_current_user(token, self.db))

        self.assertEqual(current["user_id"], self.user.id)
        self.assertEqual(current["email"], self.user.email)
        self.assertEqual(current["role"], "employee")

    def test_token_for_inactive_user_is_rejected(self):
        self.user.is_active = False

        with self.assertRaises(HTTPException) as error:
            asyncio.run(get_current_user(create_access_token(self.user.id), self.db))

        self.assertEqual(error.exception.status_code, 401)

    def test_only_admin_can_use_admin_dependency(self):
        with self.assertRaises(HTTPException) as error:
            asyncio.run(get_admin_user({"role": "employee"}))
        self.assertEqual(error.exception.status_code, 403)

        admin = {"role": "admin"}
        self.assertIs(asyncio.run(get_admin_user(admin)), admin)


if __name__ == "__main__":
    unittest.main()
