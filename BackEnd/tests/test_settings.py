import unittest

from app.core.config import (
    DEVELOPMENT_SECRET_KEY,
    InsecureSecretKeyError,
    Settings,
    ensure_secret_key_is_safe,
)

STRONG_KEY = "k" * 48


def build(**values):
    settings = Settings(_env_file=None, **values)
    ensure_secret_key_is_safe(settings)
    return settings


class TestSecretKeySettings(unittest.TestCase):
    def test_development_accepts_the_default_key(self):
        settings = build(ENVIRONMENT="development", SECRET_KEY=DEVELOPMENT_SECRET_KEY)

        self.assertEqual(settings.SECRET_KEY, DEVELOPMENT_SECRET_KEY)

    def test_environment_defaults_to_development(self):
        self.assertEqual(build().ENVIRONMENT, "development")

    def test_production_refuses_the_default_key(self):
        with self.assertRaises(InsecureSecretKeyError) as error:
            build(ENVIRONMENT="production", SECRET_KEY=DEVELOPMENT_SECRET_KEY)

        self.assertIn("SECRET_KEY insegura", str(error.exception))
        self.assertNotIn(DEVELOPMENT_SECRET_KEY, str(error.exception))

    def test_production_refuses_the_env_example_key(self):
        with self.assertRaises(InsecureSecretKeyError):
            build(ENVIRONMENT="production", SECRET_KEY="replace-with-a-long-random-secret")

    def test_production_refuses_a_short_key(self):
        with self.assertRaises(InsecureSecretKeyError):
            build(ENVIRONMENT="production", SECRET_KEY="k" * 31)

    def test_production_accepts_an_own_long_key(self):
        settings = build(ENVIRONMENT="production", SECRET_KEY=STRONG_KEY)

        self.assertEqual(settings.SECRET_KEY, STRONG_KEY)

    def test_development_name_ignores_case_and_spaces(self):
        settings = build(ENVIRONMENT=" Development ", SECRET_KEY=DEVELOPMENT_SECRET_KEY)

        self.assertEqual(settings.SECRET_KEY, DEVELOPMENT_SECRET_KEY)


if __name__ == "__main__":
    unittest.main()
