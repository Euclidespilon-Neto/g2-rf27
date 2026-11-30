import contextlib
import io
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

import criar_admin_inicial
from app.core.security import get_password_hash, verify_password
from app.modules.areas.models import Area
from app.modules.people.models import Employee


class TestAdminBootstrap(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Area.__table__.create(bind=self.engine)
        Employee.__table__.create(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)
        self.patches = [
            patch.object(criar_admin_inicial, "SessionLocal", self.session_factory),
        ]
        for active_patch in self.patches:
            active_patch.start()
            self.addCleanup(active_patch.stop)

    def tearDown(self):
        self.engine.dispose()

    def run_main(self, inputs, passwords):
        with (
            patch("builtins.input", side_effect=inputs),
            patch.object(criar_admin_inicial, "getpass", side_effect=passwords),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            criar_admin_inicial.main()

    def add_employee(self, **changes):
        password_hash = get_password_hash("senha-antiga")
        employee = Employee(
            id="existing",
            full_name="Pessoa existente",
            email="admin@example.com",
            cpf="12345678901",
            hashed_password=password_hash,
            role="employee",
            is_active=False,
            **changes,
        )
        with self.session_factory() as db:
            db.add(employee)
            db.commit()
        return password_hash

    def assert_existing_employee_unchanged(self, password_hash):
        with self.session_factory() as db:
            employee = db.get(Employee, "existing")
            self.assertEqual(employee.role, "employee")
            self.assertFalse(employee.is_active)
            self.assertEqual(employee.hashed_password, password_hash)

    def test_existing_employee_can_confirm_admin_password_reset(self):
        self.add_employee()
        self.run_main(["ADMIN@example.com", "s"], ["senha-nova", "senha-nova"])

        with self.session_factory() as db:
            employee = db.get(Employee, "existing")
            self.assertEqual(employee.role, "admin")
            self.assertTrue(employee.is_active)
            self.assertTrue(verify_password("senha-nova", employee.hashed_password))

    def test_existing_employee_password_reset_decline_keeps_account_unchanged(self):
        password_hash = self.add_employee()

        self.run_main(["admin@example.com", "n"], [])

        self.assert_existing_employee_unchanged(password_hash)

    def test_existing_employee_password_reset_rejects_mismatch(self):
        password_hash = self.add_employee()

        self.run_main(["admin@example.com", "s"], ["senha-nova", "diferente"])

        self.assert_existing_employee_unchanged(password_hash)

    def test_existing_employee_password_reset_rejects_short_and_oversized_passwords(self):
        password_hash = self.add_employee()

        for password in ("abc", "é" * 37):
            with self.subTest(password_length=len(password.encode("utf-8"))):
                self.run_main(
                    ["admin@example.com", "s"],
                    [password, password],
                )

        self.assert_existing_employee_unchanged(password_hash)

    def test_new_admin_requires_identity_fields_and_valid_cpf(self):
        invalid_details = (
            ("", "Novo Admin", "12345678901"),
            ("novo@example.com", "", "12345678901"),
            ("novo@example.com", "Novo Admin", ""),
            ("novo@example.com", "Novo Admin", "1234567890"),
            ("novo@example.com", "Novo Admin", "123456789012345"),
        )

        for email, name, cpf in invalid_details:
            with self.subTest(email=email, name=name, cpf=cpf):
                self.run_main(
                    [email, name, cpf],
                    ["senha-segura", "senha-segura"],
                )
                with self.session_factory() as db:
                    self.assertEqual(db.query(Employee).count(), 0)

    def test_new_admin_rejects_short_mismatched_and_oversized_passwords(self):
        invalid_passwords = (
            ("curta", "curta"),
            ("senha-segura", "diferente"),
            ("é" * 37, "é" * 37),
        )

        for index, (password, confirmation) in enumerate(invalid_passwords):
            with self.subTest(password_length=len(password.encode("utf-8"))):
                self.run_main(
                    [f"novo{index}@example.com", "Novo Admin", f"1234567890{index}"],
                    [password, confirmation],
                )
                with self.session_factory() as db:
                    self.assertEqual(db.query(Employee).count(), 0)

    def test_new_admin_rejects_duplicate_cpf(self):
        self.add_employee()

        self.run_main(
            ["novo@example.com", "Novo Admin", "12345678901"],
            ["senha-segura", "senha-segura"],
        )

        with self.session_factory() as db:
            self.assertEqual(db.query(Employee).count(), 1)

    def test_new_admin_integrity_error_rolls_back(self):
        session = self.session_factory()
        self.addCleanup(session.close)
        with (
            patch.object(criar_admin_inicial, "SessionLocal", return_value=session),
            patch.object(
                session,
                "commit",
                side_effect=IntegrityError("INSERT", {}, Exception("duplicate")),
            ),
        ):
            self.run_main(
                ["novo@example.com", "Novo Admin", "12345678901"],
                ["senha-segura", "senha-segura"],
            )

        with self.session_factory() as db:
            self.assertEqual(db.query(Employee).count(), 0)

    def test_new_admin_is_created_with_validated_password(self):
        self.run_main(
            ["novo@example.com", "Novo Admin", "12345678901"],
            ["senha-nova", "senha-nova"],
        )

        with self.session_factory() as db:
            employee = db.query(Employee).filter_by(email="novo@example.com").one()
            self.assertEqual(employee.role, "admin")
            self.assertTrue(employee.is_active)
            self.assertTrue(verify_password("senha-nova", employee.hashed_password))


if __name__ == "__main__":
    unittest.main()
