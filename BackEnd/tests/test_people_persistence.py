import asyncio
import unittest
from datetime import datetime

from app.core.security import verify_password
from app.modules.people.router import create_employee, list_employees
from app.modules.people.schemas import EmployeeCreate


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

    def query(self, _model):
        return FakeQuery(self)

    def add(self, employee):
        employee.id = "persisted-user-id"
        employee.created_at = datetime.utcnow()
        self.employees.append(employee)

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

        employee = asyncio.run(create_employee(payload, db, {"role": "admin"}))

        self.assertEqual(db.employees, [employee])
        self.assertNotEqual(employee.hashed_password, payload.password)
        self.assertTrue(verify_password(payload.password, employee.hashed_password))
        self.assertEqual(employee.monthly_working_hours, 176)
        self.assertEqual(employee.role, "employee")

    def test_list_reads_users_from_database(self):
        db = FakeSession()

        result = asyncio.run(list_employees(db, {"role": "admin"}))
        self.assertEqual(result, db.employees)


if __name__ == "__main__":
    unittest.main()
