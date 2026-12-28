"""Independent HTTP checks for the fictional, workspace-scoped patient registry."""

import asyncio
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from asgi_client import asgi_request
from stage_05_web.backend.app.main import app, catalog


class PatientRegistryAcceptance(unittest.TestCase):
    def call(self, method, path, payload=None, token=None):
        return asyncio.run(asgi_request(app, method, "/api/v1" + path, payload, token))

    def login(self, doctor):
        status, session = self.call("POST", "/auth/demo-session", {"doctor_id": doctor})
        self.assertEqual(status, 200)
        token = session["access_token"]
        self.addCleanup(self.call, "DELETE", "/session", token=token)
        return token

    def create(self, token, name, number, **extra):
        status, patient = self.call("POST", "/patients", {
            "display_name": name, "local_patient_number": number, **extra,
        }, token)
        self.assertIn(status, (200, 201))
        UUID(patient["id"])
        self.assertTrue(patient["created_at"])
        return patient

    def assert_error(self, result, status):
        actual, body = result
        self.assertEqual(actual, status)
        self.assertTrue(body["error"]["code"])
        self.assertTrue(body["error"]["message"])
        self.assertIsInstance(body["error"]["details"], list)

    def test_registration_search_detail_and_workspace_isolation(self):
        first, second = self.login("doctor-mira"), self.login("doctor-arjun")
        number = "TEST-" + uuid4().hex[:12]
        patient = self.create(first, "Fictional Cedar", number, date_of_birth="1990-04-12")
        self.assertEqual(patient["date_of_birth"], "1990-04-12")
        self.assertEqual(self.call("GET", "/patients/" + patient["id"], token=first)[1], patient)
        self.assert_error(self.call("GET", "/patients/" + patient["id"], token=second), 404)
        self.assert_error(self.call("POST", "/patients", {
            "display_name": "Duplicate", "local_patient_number": number,
        }, first), 409)
        other = self.create(second, "Fictional Birch", number)
        self.assertIsNone(other["date_of_birth"])
        for token, expected, excluded in ((first, patient, other), (second, other, patient)):
            for query in (number, expected["display_name"].split()[-1].lower()):
                status, listing = self.call("GET", "/patients?query=" + query, token=token)
                self.assertEqual(status, 200)
                ids = {p["id"] for p in listing["items"]}
                self.assertIn(expected["id"], ids)
                self.assertNotIn(excluded["id"], ids)

    def test_authentication_and_invalid_input(self):
        for method, path, body in (
            ("GET", "/patients", None), ("GET", "/patients/" + str(uuid4()), None),
            ("POST", "/patients", {"display_name": "Fictional", "local_patient_number": "TEST"}),
        ):
            self.assert_error(self.call(method, path, body), 401)
        token = self.login("doctor-mira")
        for payload in (
            {}, {"display_name": " ", "local_patient_number": "TEST"},
            {"display_name": "Fictional", "local_patient_number": " "},
            {"display_name": "Fictional", "local_patient_number": "TEST", "date_of_birth": "not-a-date"},
            {"display_name": "Fictional", "local_patient_number": "TEST", "date_of_birth": "9999-01-01"},
            {"display_name": "Fictional", "local_patient_number": "TEST", "workspace_id": "other"},
        ):
            with self.subTest(payload=payload):
                self.assert_error(self.call("POST", "/patients", payload, token), 422)
        self.assert_error(self.call("GET", "/patients/" + str(uuid4()), token=token), 404)

    def test_feature_disabled_is_enforced_on_server(self):
        token = self.login("doctor-mira")
        with patch.object(catalog.features, "patient_registry", False):
            status, config = self.call("GET", "/ui-config?locale=hi")
            self.assertEqual(status, 200)
            self.assertFalse(config["features"]["patient_registry"])
            self.assert_error(self.call("GET", "/patients", token=token), 404)
            self.assert_error(self.call("GET", "/patients/" + str(uuid4()), token=token), 404)
            self.assert_error(self.call("POST", "/patients", {
                "display_name": "Fictional", "local_patient_number": "TEST",
            }, token), 404)

    def test_openapi_and_localized_configuration(self):
        _, schema = asyncio.run(asgi_request(app, "GET", "/openapi.json"))
        paths = schema["paths"]
        self.assertIn("get", paths["/api/v1/patients"])
        self.assertIn("post", paths["/api/v1/patients"])
        self.assertIn("get", paths["/api/v1/patients/{patient_id}"])
        patient = schema["components"]["schemas"]["Patient"]["properties"]
        self.assertTrue({"id", "display_name", "local_patient_number", "date_of_birth", "created_at"} <= patient.keys())
        _, en = self.call("GET", "/ui-config?locale=en")
        _, hi = self.call("GET", "/ui-config?locale=hi")
        self.assertTrue(en["features"]["patient_registry"])
        self.assertEqual(en["patient_constraints"]["display_name_max_length"], 120)
        self.assertEqual(en["patient_constraints"]["local_patient_number_max_length"], 64)
        self.assertNotEqual(en["labels"]["patients"], hi["labels"]["patients"])


if __name__ == "__main__":
    unittest.main()
