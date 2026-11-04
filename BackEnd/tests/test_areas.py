from assessment_support import AssessmentApiTestCase

from app.modules.people.models import Employee
from app.modules.permissions.models import (
    PermissionGroup,
    PermissionGroupMember,
    PermissionGroupPermission,
)

AREAS = "/api/v1/areas/"


class AreaTestCase(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla", "ana")
        with self.session_factory() as db:
            # A resposta de /people/ exige CPF com 11 dígitos.
            for index, employee in enumerate(db.query(Employee).all()):
                employee.cpf = f"{index:011d}"
            db.commit()

    def create_area(self, name="Tecnologia", **fields):
        response = self.client.post(AREAS, json={"name": name, **fields})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()


class TestAreas(AreaTestCase):
    def test_creates_lists_updates_and_deletes_area(self):
        area = self.create_area("  Tecnologia  ", description="Time de produto")
        self.assertEqual(area["name"], "Tecnologia")
        self.assertEqual(area["members"], [])
        self.create_area("Financeiro")

        self.assertEqual(
            [item["name"] for item in self.client.get(AREAS).json()],
            ["Financeiro", "Tecnologia"],
        )

        updated = self.client.patch(f"{AREAS}{area['id']}", json={"name": "TI"})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["name"], "TI")
        self.assertEqual(updated.json()["description"], "Time de produto")

        self.assertEqual(self.client.delete(f"{AREAS}{area['id']}").status_code, 204)
        self.assertEqual(self.client.get(f"{AREAS}{area['id']}").status_code, 404)

    def test_rejects_duplicate_name(self):
        self.create_area("Tecnologia")

        response = self.client.post(AREAS, json={"name": "tecnologia"})

        self.assertEqual(response.status_code, 409)

    def test_member_belongs_to_one_area_at_a_time(self):
        tech = self.create_area("Tecnologia")
        finance = self.create_area("Financeiro")

        self.client.post(f"{AREAS}{tech['id']}/members/carla")
        moved = self.client.post(f"{AREAS}{finance['id']}/members/carla")

        self.assertEqual([m["id"] for m in moved.json()["members"]], ["carla"])
        self.assertEqual(self.client.get(f"{AREAS}{tech['id']}").json()["members"], [])
        self.assertEqual(
            self.client.delete(f"{AREAS}{tech['id']}/members/carla").status_code, 404
        )
        removed = self.client.delete(f"{AREAS}{finance['id']}/members/carla")
        self.assertEqual(removed.json()["members"], [])
        self.assertEqual(
            self.client.post(f"{AREAS}{tech['id']}/members/ninguem").status_code, 404
        )

    def test_area_with_members_cannot_be_deleted(self):
        area = self.create_area()
        self.client.post(f"{AREAS}{area['id']}/members/ana")

        response = self.client.delete(f"{AREAS}{area['id']}")

        self.assertEqual(response.status_code, 409)

    def test_everyone_lists_but_only_allowed_manage(self):
        area = self.create_area()
        self.login("carla")

        self.assertEqual(self.client.get(AREAS).status_code, 200)
        self.assertEqual(self.client.post(AREAS, json={"name": "RH"}).status_code, 403)
        self.assertEqual(
            self.client.patch(f"{AREAS}{area['id']}", json={"name": "X"}).status_code, 403
        )
        self.assertEqual(
            self.client.post(f"{AREAS}{area['id']}/members/carla").status_code, 403
        )
        self.assertEqual(self.client.delete(f"{AREAS}{area['id']}").status_code, 403)

        with self.session_factory() as db:
            db.add(
                PermissionGroup(
                    id="g1",
                    name="Gestores",
                    permissions=[PermissionGroupPermission(permission_key="areas.create")],
                    members=[PermissionGroupMember(employee_id="carla")],
                )
            )
            db.commit()
        self.assertEqual(self.client.post(AREAS, json={"name": "RH"}).status_code, 201)
        with self.session_factory() as db:
            self.assertIsNone(db.get(Employee, "carla").area_id)
