from test_areas import AREAS, AreaTestCase


class TestPeopleArea(AreaTestCase):
    def test_employee_list_shows_area_name(self):
        area = self.create_area()
        self.client.post(f"{AREAS}{area['id']}/members/ana")

        people = {p["id"]: p for p in self.client.get("/api/v1/people/").json()}

        self.assertEqual(people["ana"]["area_id"], area["id"])
        self.assertEqual(people["ana"]["area_name"], "Tecnologia")
        self.assertIsNone(people["carla"]["area_name"])

    def test_new_employee_gets_area_and_working_hours(self):
        area = self.create_area()
        payload = {
            "full_name": "Davi",
            "email": "davi@cultureos.com",
            "cpf": "12345678901",
            "password": "SenhaSegura123",
            "monthly_working_hours": 176,
            "area_id": area["id"],
        }

        response = self.client.post("/api/v1/people/", json=payload)

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["area_name"], "Tecnologia")
        self.assertEqual(response.json()["monthly_working_hours"], 176)

        payload.update(email="eva@cultureos.com", cpf="10987654321", area_id="nao-existe")
        self.assertEqual(self.client.post("/api/v1/people/", json=payload).status_code, 422)
