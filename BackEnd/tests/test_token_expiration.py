import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt

from app.core.config import settings
from app.core.security import ALGORITHM, create_access_token


def expiration(token: str) -> datetime:
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    return datetime.fromtimestamp(payload["exp"], tz=timezone.utc)


class TestTokenExpiration(unittest.TestCase):
    def assert_expires_in(self, token: str, minutes: int):
        expected = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        self.assertLess(abs((expiration(token) - expected).total_seconds()), 5)

    def test_token_uses_configured_expiration(self):
        with patch.object(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 30):
            token = create_access_token("employee-1")

        self.assert_expires_in(token, 30)

    def test_explicit_expiration_still_wins(self):
        with patch.object(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 30):
            token = create_access_token("employee-1", expires_delta=timedelta(minutes=5))

        self.assert_expires_in(token, 5)


if __name__ == "__main__":
    unittest.main()
