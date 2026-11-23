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

    def create_group(self, name="Gestores", permissions=("goals.create",)):
        response = self.client.post(
            GROUPS, json={"name": name, "permissions": list(permissions)}
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_lists_permission_catalog(self):
        self.login("carla")

        response = self.client.get("/api/v1/permissions/")

        self.assertEqual(response.status_code, 200)
        modules = {module["key"]: module for module in response.json()}
        self.assertEqual(
            [action["action"] for action in modules["goals"]["actions"]],
            ["view", "export", "create", "update", "delete"],
        )
        self.assertEqual(
            [action["key"] for action in modules["nine_box"]["actions"]],
            ["nine_box.view"],
        )
        self.assertEqual(modules["goals"]["actions"][2]["description"], "Cadastrar metas")

    def test_creates_updates_and_deletes_group(self):
        group = self.create_group("  Gestores  ", ["goals.create", "goals.create"])
        self.assertEqual(group["name"], "Gestores")
        self.assertEqual(group["permissions"], ["goals.create"])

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

    def test_audit_records_changes_and_is_restricted(self):
        group = self.create_group("Antes")
        self.client.patch(f"{GROUPS}/{group['id']}", json={"name": "Depois"})
        entry = next(log for log in self.client.get("/api/v1/permissions/audit?entity_type=permission_group").json()
                     if log["action"] == "permissions.group.updated")
        self.assertEqual((entry["actor_id"], entry["before"]["name"], entry["after"]["name"]), ("hr-1", "Antes", "Depois"))
        self.login("ana")
        self.assertEqual(self.client.get("/api/v1/permissions/audit").status_code, 403)

    def test_rejects_duplicate_name_and_unknown_permission(self):
        self.create_group("Gestores")

        duplicate = self.client.post(GROUPS, json={"name": "gestores"})
        unknown = self.client.post(GROUPS, json={"name": "Outro", "permissions": ["goals.voar"]})
        rename = self.client.patch(
            f"{GROUPS}/{self.create_group('RH')['id']}", json={"name": "Gestores"}
        )

        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(unknown.status_code, 422)
        self.assertEqual(rename.status_code, 409)

    def test_adds_removes_and_replaces_permissions(self):
        group_url = f"{GROUPS}/{self.create_group()['id']}"

        added = self.client.post(f"{group_url}/permissions/nine_box.view")
        again = self.client.post(f"{group_url}/permissions/nine_box.view")
        self.assertEqual(added.json()["permissions"], ["goals.create", "nine_box.view"])
        self.assertEqual(again.json()["permissions"], ["goals.create", "nine_box.view"])

        removed = self.client.delete(f"{group_url}/permissions/goals.create")
        self.assertEqual(removed.json()["permissions"], ["nine_box.view"])

        replaced = self.client.put(
            f"{group_url}/permissions", json={"permissions": ["goals.delete", "nine_box.view"]}
        )
        self.assertEqual(replaced.json()["permissions"], ["goals.delete", "nine_box.view"])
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

    def test_group_without_answer_blocks_answering(self):
        group = self.create_group("Sem resposta", ["goals.view"])
        self.client.post(f"{GROUPS}/{group['id']}/members/ana")

        self.login("ana")
        routines = self.client.get("/api/v1/routines/").json()["routines"]
        response = self.client.post("/api/v1/assessment/360/qualquer/finalize")

        self.assertNotIn("answer_assessments", [r["key"] for r in routines])
        self.assertEqual(response.status_code, 403)

    def test_ignores_keys_removed_from_catalog(self):
        group = self.create_group("Antigo", ["goals.create"])
        with self.session_factory() as db:
            db.add(PermissionGroupPermission(group_id=group["id"], permission_key="create_goals"))
            db.add(PermissionGroupMember(group_id=group["id"], employee_id="carla"))
            db.commit()

        self.assertEqual(self.client.get(f"{GROUPS}/{group['id']}").json()["permissions"], ["goals.create"])
        self.login("carla")
        self.assertEqual(self.client.get("/api/v1/permissions/me").json(), ["goals.create"])

    def test_missing_group_returns_404(self):
        self.assertEqual(self.client.patch(f"{GROUPS}/x", json={"name": "Novo"}).status_code, 404)
        self.assertEqual(self.client.delete(f"{GROUPS}/x").status_code, 404)
        self.assertEqual(self.client.post(f"{GROUPS}/x/members/carla").status_code, 404)

    def test_effective_permissions_follow_groups(self):
        gestores = self.create_group("Gestores", ["goals.create", "nine_box.view"])
        avaliadores = self.create_group("Avaliadores", ["goals.delete", "assessments.answer"])
        self.client.post(f"{GROUPS}/{gestores['id']}/members/carla")
        self.client.post(f"{GROUPS}/{avaliadores['id']}/members/carla")

        self.login("carla")
        mine = self.client.get("/api/v1/permissions/me").json()
        routines = self.client.get("/api/v1/routines/").json()["routines"]

        self.assertEqual(
            mine, ["assessments.answer", "goals.create", "goals.delete", "nine_box.view"]
        )
        self.assertEqual(
            [r["key"] for r in routines],
            ["answer_assessments", "track_goals", "read_documents", "my_nine_box", "my_attendance", "view_org_chart", "manage_goals", "view_nine_box"],
        )

    def test_without_group_uses_role_default_and_admin_keeps_everything(self):
        self.login("ana")
        self.assertEqual(
            self.client.get("/api/v1/permissions/me").json(),
            ["assessments.answer"],
        )
        self.assertEqual(
            [r["key"] for r in self.client.get("/api/v1/routines/").json()["routines"]],
            ["answer_assessments", "track_goals", "read_documents", "my_nine_box", "my_attendance", "view_org_chart"],
        )

        group = self.create_group_as_admin("Vazio", [])
        self.client.post(f"{GROUPS}/{group['id']}/members/hr-1")
        self.login("hr-1", "admin")
        self.assertIn("permissions.delete", self.client.get("/api/v1/permissions/me").json())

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
        viewers = self.create_group("Leitura", ["permissions.view", "permissions.update"])
        self.client.post(f"{GROUPS}/{viewers['id']}/members/carla")
        self.login("carla")
        self.assertEqual(self.client.get(GROUPS).status_code, 200)
        self.assertEqual(
            self.client.post(f"{GROUPS}/{group['id']}/members/ana").status_code, 200
        )
        self.assertEqual(self.client.post(GROUPS, json={"name": "Outro"}).status_code, 403)
        self.assertEqual(self.client.delete(f"{GROUPS}/{group['id']}").status_code, 403)
