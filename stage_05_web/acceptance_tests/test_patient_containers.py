import asyncio
import unittest
from uuid import uuid4

from asgi_client import asgi_request
from stage_05_web.backend.app.main import app


class PatientContainerAcceptance(unittest.TestCase):
    def call(self, method, path, payload=None, token=None):
        return asyncio.run(asgi_request(app, method, "/api/v1" + path, payload, token))

    def login(self, doctor):
        status, session = self.call("POST", "/auth/demo-session", {"doctor_id": doctor})
        self.assertEqual(status, 200)
        token = session["access_token"]
        self.addCleanup(self.call, "DELETE", "/session", token=token)
        return token

    def patient(self, token, name):
        status, result = self.call("POST", "/patients", {
            "display_name": name, "local_patient_number": str(uuid4()),
        }, token)
        self.assertEqual(status, 201)
        return result

    def test_chats_are_grouped_by_patient_and_workspace(self):
        mira, arjun = self.login("doctor-mira"), self.login("doctor-arjun")
        asha, dev = self.patient(mira, "Fictional Asha"), self.patient(mira, "Fictional Dev")
        status, first = self.call("POST", "/chats", {"first_message": "First consultation", "patient_id": asha["id"]}, mira)
        self.assertEqual(status, 201)
        self.assertEqual(first["context"], "patient")
        self.assertEqual(first["patient"]["id"], asha["id"])
        self.assertIn("Fictional Asha", first["messages"][-1]["text"])
        _, second = self.call("POST", "/chats", {"first_message": "Follow-up", "patient_id": asha["id"]}, mira)
        _, other = self.call("POST", "/chats", {"first_message": "Other consultation", "patient_id": dev["id"]}, mira)
        _, general = self.call("POST", "/chats", {"first_message": "General question"}, mira)
        _, listing = self.call("GET", "/chats?patient_id=" + asha["id"], token=mira)
        self.assertEqual({c["id"] for c in listing["items"]}, {first["id"], second["id"]})
        _, listing = self.call("GET", "/chats?scope=general", token=mira)
        self.assertIn(general["id"], {c["id"] for c in listing["items"]})
        self.assertNotIn(other["id"], {c["id"] for c in listing["items"]})
        self.assertEqual(self.call("GET", "/chats?patient_id=" + asha["id"], token=arjun)[0], 404)
        self.assertEqual(self.call("POST", "/chats", {"first_message": "Unauthorized", "patient_id": asha["id"]}, arjun)[0], 404)
        self.assertEqual(self.call("GET", "/chats/" + first["id"], token=arjun)[0], 404)
        _, updated = self.call("POST", "/chats/" + first["id"] + "/messages", {"text": "Next question"}, mira)
        self.assertEqual(updated["patient_id"], asha["id"])
        self.assertEqual(updated["patient"]["id"], asha["id"])


if __name__ == "__main__":
    unittest.main()
