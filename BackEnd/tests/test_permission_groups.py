from assessment_support import AssessmentApiTestCase

from app.modules.permissions.models import (
    PermissionGroupMember,
    PermissionGroupPermission,
)

GROUPS = "/api/v1/permissions/groups"


class TestPermissionGroups(AssessmentApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_employees("hr-1", "carla", "ana")

    def create_group(self, name="Gestores", permissions=("create_goals",)):
        response = self.client.post(
            GROUPS, json={"name": name, "permissions": list(permissions)}
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_lists_permission_catalog(self):
        self.login("carla")

        response = self.client.get("/api/v1/permissions/")

        self.assertEqual(response.status_code, 200)
        keys = [item["key"] for item in response.json()]
        self.assertIn("create_goals", keys)
        self.assertIn("manage_permissions", keys)

    def test_creates_updates_and_deletes_group(self):
        group = self.create_group("  Gestores  ", ["create_goals", "create_goals"])
        self.assertEqual(group["name"], "Gestores")
        self.assertEqual(group["permissions"], ["create_goals"])

        updated = self.client.patch(
            f"{GROUPS}/{group['id']}", json={"name": "Líderes", "description": "Time de gestão"}
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["name"], "Líderes")
        self.assertEqual(updated.json()["description"], "Time de gestão")
        self.assertEqual([g["name"] for g in self.client.get(GROUPS).json()], ["Líderes"])

        self.client.post(f"{GROUPS}/{group['id']}/members/carla")
        self.assertEqual(self.client.delete(f"{GROUPS}/{group['id']}").status_code, 204)
        self.assertEqual(self.client.get(f"{GROUPS}/{group['id']}").status_code, 404)
        with self.session_factory() as db:
            self.assertEqual(db.query(PermissionGroupPermission).count(), 0)
            self.assertEqual(db.query(PermissionGroupMember).count(), 0)

    def test_rejects_duplicate_name_and_unknown_permission(self):
        self.create_group("Gestores")

        duplicate = self.client.post(GROUPS, json={"name": "gestores"})
        unknown = self.client.post(GROUPS, json={"name": "Outro", "permissions": ["voar"]})
        rename = self.client.patch(
            f"{GROUPS}/{self.create_group('RH')['id']}", json={"name": "Gestores"}
        )

        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(unknown.status_code, 422)
        self.assertEqual(rename.status_code, 409)

    def test_adds_removes_and_replaces_permissions(self):
        group_url = f"{GROUPS}/{self.create_group()['id']}"

        added = self.client.post(f"{group_url}/permissions/view_nine_box")
        again = self.client.post(f"{group_url}/permissions/view_nine_box")
        self.assertEqual(added.json()["permissions"], ["create_goals", "view_nine_box"])
        self.assertEqual(again.json()["permissions"], ["create_goals", "view_nine_box"])

        removed = self.client.delete(f"{group_url}/permissions/create_goals")
        self.assertEqual(removed.json()["permissions"], ["view_nine_box"])

        replaced = self.client.put(
            f"{group_url}/permissions", json={"permissions": ["track_goals", "view_nine_box"]}
        )
        self.assertEqual(replaced.json()["permissions"], ["track_goals", "view_nine_box"])
        self.assertEqual(self.client.post(f"{group_url}/permissions/voar").status_code, 404)
        self.assertEqual(
            self.client.put(f"{group_url}/permissions", json={"permissions": ["voar"]}).status_code,
            422,
        )

    def test_adds_and_removes_members(self):
        group_url = f"{GROUPS}/{self.create_group()['id']}"

        added = self.client.post(f"{group_url}/members/carla")
        self.assertEqual(added.status_code, 200, added.text)
        self.assertEqual([m["email"] for m in added.json()["members"]], ["carla@cultureos.com"])
        self.assertEqual(len(self.client.post(f"{group_url}/members/carla").json()["members"]), 1)
        self.assertEqual(self.client.post(f"{group_url}/members/ninguem").status_code, 404)

        self.assertEqual(self.client.delete(f"{group_url}/members/carla").json()["members"], [])
        self.assertEqual(self.client.delete(f"{group_url}/members/carla").status_code, 404)

    def test_missing_group_returns_404(self):
        self.assertEqual(self.client.patch(f"{GROUPS}/x", json={"name": "Novo"}).status_code, 404)
        self.assertEqual(self.client.delete(f"{GROUPS}/x").status_code, 404)
        self.assertEqual(self.client.post(f"{GROUPS}/x/members/carla").status_code, 404)

    def test_effective_permissions_follow_groups(self):
        gestores = self.create_group("Gestores", ["create_goals", "view_nine_box"])
        avaliadores = self.create_group("Avaliadores", ["answer_assessments"])
        self.client.post(f"{GROUPS}/{gestores['id']}/members/carla")
        self.client.post(f"{GROUPS}/{avaliadores['id']}/members/carla")

        self.login("carla")
        mine = self.client.get("/api/v1/permissions/me").json()
        routines = self.client.get("/api/v1/routines/").json()["routines"]

        self.assertEqual(mine, ["answer_assessments", "create_goals", "view_nine_box"])
        self.assertEqual(
            [r["key"] for r in routines], ["answer_assessments", "view_nine_box"]
        )

    def test_without_group_uses_role_default_and_admin_keeps_everything(self):
        self.login("ana")
        self.assertEqual(
            self.client.get("/api/v1/permissions/me").json(),
            ["answer_assessments", "track_goals"],
        )

        group = self.create_group_as_admin("Vazio", [])
        self.client.post(f"{GROUPS}/{group['id']}/members/hr-1")
        self.login("hr-1", "admin")
        self.assertIn("manage_permissions", self.client.get("/api/v1/permissions/me").json())

    def create_group_as_admin(self, name, permissions):
        self.login("hr-1", "admin")
        return self.create_group(name, permissions)

    def test_only_who_manages_permissions_can_change_groups(self):
        group = self.create_group()

        self.login("carla")
        self.assertEqual(self.client.get(GROUPS).status_code, 403)
        self.assertEqual(self.client.post(GROUPS, json={"name": "Meu grupo"}).status_code, 403)
        self.assertEqual(
            self.client.post(f"{GROUPS}/{group['id']}/members/carla").status_code, 403
        )

        self.login("hr-1", "admin")
        admins = self.create_group("Permissões", ["manage_permissions"])
        self.client.post(f"{GROUPS}/{admins['id']}/members/carla")
        self.login("carla")
        self.assertEqual(self.client.get(GROUPS).status_code, 200)
