import asyncio
import unittest
from datetime import datetime

from pydantic import ValidationError

from app.core.security import verify_password
from app.modules.audit import AuditLog
from app.modules.people.models import Employee
from app.modules.people.router import create_employee, list_employees
from app.modules.people.schemas import EmployeeCreate, EmployeeResponse


class FakeQuery:
    def __init__(self, db):
        self.db = db

    def filter(self, _condition):
        return self

    def first(self):
        return None

    def order_by(self, _order):
        return self

    def all(self):
        return self.db.employees


class FakeSession:
    def __init__(self):
        self.employees = []
        self.history = []
        self.audit = []

    def query(self, _model):
        return FakeQuery(self)

    def add(self, employee):
        if isinstance(employee, AuditLog):
            self.audit.append(employee)
        elif isinstance(employee, Employee):
            employee.id = "persisted-user-id"
            employee.created_at = datetime.utcnow()
            self.employees.append(employee)
        else:
            self.history.append(employee)

    def flush(self):
        pass

    def commit(self):
        pass

    def refresh(self, _employee):
        pass


class TestPeoplePersistence(unittest.TestCase):
    def test_create_persists_user_with_password_hash_and_safe_role(self):
        db = FakeSession()
        payload = EmployeeCreate(
            full_name="Pessoa Teste",
            email="pessoa@example.com",
            cpf="12345678900",
            password="senha-segura",
            monthly_working_hours=176,
        )

        employee = asyncio.run(create_employee(payload, db, {"role": "admin", "user_id": "admin-id"}))

        self.assertEqual(db.employees, [employee])
        self.assertEqual(len(db.history), 1)
        self.assertEqual(db.audit[0].after["cpf"], "[redigido]")
        self.assertEqual(db.audit[0].after["hashed_password"], "[redigido]")
        self.assertNotEqual(employee.hashed_password, payload.password)
        self.assertTrue(verify_password(payload.password, employee.hashed_password))
        self.assertEqual(employee.monthly_working_hours, 176)
        self.assertEqual(employee.role, "employee")

    def test_list_reads_users_from_database(self):
        db = FakeSession()

        result = asyncio.run(list_employees(db, {"role": "admin"}))
        self.assertEqual(result, db.employees)

    def test_response_serializes_legacy_cpf_while_create_rejects_it(self):
        legacy = Employee(
            id="legacy-1",
            full_name="Usuário Legado",
            email="legado@example.com",
            hashed_password="hash",
            cpf="teste-08df5118ad1940e6b7814e15b88836d3",
            role="admin",
            is_active=True,
            created_at=datetime.utcnow(),
        )
        serialized = EmployeeResponse.model_validate(legacy)
        self.assertEqual(serialized.cpf, legacy.cpf)

        with self.assertRaises(ValidationError):
            EmployeeCreate(
                full_name="Novo",
                email="novo@example.com",
                cpf="teste-08df5118ad1940e6b7814e15b88836d3",
                password="senha-segura",
            )


if __name__ == "__main__":
    unittest.main()
