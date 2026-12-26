"""Independent HTTP contract checks for fictional identity and workspace isolation."""

import asyncio
import unittest


from asgi_client import asgi_request


class IdentityWorkspaceAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from stage_05_web.backend.app.main import app

        cls.app = app

    def call(self, method, url, payload=None, token=None):
        return asyncio.run(asgi_request(self.app, method, url, payload, token))

    def sign_in(self, doctor_id):
        status, session = self.call("POST", "/api/v1/auth/demo-session", {"doctor_id": doctor_id})
        self.assertIn(status, (200, 201))
        self.assertEqual(session["token_type"], "bearer")
        self.assertTrue(session["access_token"])
        self.assertEqual(session["doctor"]["id"], doctor_id)
        self.assertTrue(session["workspace"]["id"])
        token = session["access_token"]
        self.addCleanup(self.call, "DELETE", "/api/v1/session", token=token)
        return token, session

    def doctor_ids(self):
        status, doctors = self.call("GET", "/api/v1/demo/doctors")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(doctors["items"]), 2)
        for doctor in doctors["items"]:
            self.assertTrue(doctor["id"])
            self.assertTrue(doctor["display_name"])
        return [doctor["id"] for doctor in doctors["items"]]

    def assert_error(self, status, body, expected):
        self.assertEqual(status, expected)
        self.assertTrue(body["error"]["code"])
        self.assertTrue(body["error"]["message"])
        self.assertIsInstance(body["error"]["details"], list)

    def test_two_doctors_see_only_their_own_chats(self):
        first_id, second_id = self.doctor_ids()[:2]
        first, first_session = self.sign_in(first_id)
        second, second_session = self.sign_in(second_id)
        self.assertNotEqual(first_session["workspace"]["id"], second_session["workspace"]["id"])
        status, current = self.call("GET", "/api/v1/session", token=first)
        self.assertEqual(status, 200)
        self.assertEqual(current["doctor"], first_session["doctor"])
        self.assertEqual(current["workspace"], first_session["workspace"])
        status, chat_a = self.call("POST", "/api/v1/chats", {"first_message": "Fictional A"}, first)
        self.assertEqual(status, 201)
        status, chat_b = self.call("POST", "/api/v1/chats", {"first_message": "Fictional B"}, second)
        self.assertEqual(status, 201)
        for token, own, other in ((first, chat_a, chat_b), (second, chat_b, chat_a)):
            status, listing = self.call("GET", "/api/v1/chats", token=token)
            self.assertEqual(status, 200)
            ids = {item["id"] for item in listing["items"]}
            self.assertIn(own["id"], ids)
            self.assertNotIn(other["id"], ids)
            path = f"/api/v1/chats/{other['id']}"
            self.assert_error(*self.call("GET", path, token=token), 404)
            self.assert_error(*self.call("POST", f"{path}/messages", {"text": "Intrusion"}, token), 404)
        status, stored = self.call("GET", f"/api/v1/chats/{chat_b['id']}", token=second)
        self.assertEqual(status, 200)
        self.assertEqual(stored["messages"], chat_b["messages"])

    def test_missing_invalid_and_revoked_sessions(self):
        for token in (None, "invalid-demo-token"):
            for method, path, payload in (
                ("GET", "/api/v1/session", None),
                ("GET", "/api/v1/chats", None),
                ("POST", "/api/v1/chats", {"first_message": "Fictional"}),
            ):
                with self.subTest(token_present=token is not None, method=method, path=path):
                    self.assert_error(*self.call(method, path, payload, token), 401)
        token, _ = self.sign_in(self.doctor_ids()[0])
        status, body = self.call("DELETE", "/api/v1/session", token=token)
        self.assertEqual(status, 204)
        self.assertIsNone(body)
        self.assert_error(*self.call("GET", "/api/v1/session", token=token), 401)
        self.assert_error(*self.call("GET", "/api/v1/chats", token=token), 401)

    def test_workspace_authority_cannot_be_supplied_by_client(self):
        token, _ = self.sign_in(self.doctor_ids()[0])
        status, body = self.call(
            "POST", "/api/v1/chats",
            {"first_message": "Fictional", "workspace_id": "another-workspace"}, token,
        )
        self.assert_error(status, body, 422)

    def test_existing_shapes_and_locales_remain_available(self):
        token, _ = self.sign_in(self.doctor_ids()[0])
        status, config = self.call("GET", "/api/v1/ui-config?locale=hi")
        self.assertEqual(status, 200)
        self.assertEqual(config["locale"], "hi")
        self.assertIn("dark", config["themes"])
        status, chat = self.call("POST", "/api/v1/chats", {"first_message": "Fictional"}, token)
        self.assertEqual(status, 201)
        self.assertEqual(chat["context"], "general")
        self.assertEqual(chat["messages"][0]["sources"], [])
        self.assertTrue(chat["messages"][1]["suggested_questions"])
        reference = chat["messages"][1]["sources"][0]
        status, source = self.call("GET", f"/api/v1/sources/{reference['source_id']}")
        self.assertEqual(status, 200)
        self.assertIn(reference["page_number"], [p["page_number"] for p in source["pages"]])

    def test_openapi_describes_identity_and_session_contracts(self):
        status, schema = self.call("GET", "/openapi.json")
        self.assertEqual(status, 200)
        paths = schema["paths"]
        for path, methods in (
            ("/api/v1/demo/doctors", ("get",)),
            ("/api/v1/auth/demo-session", ("post",)),
            ("/api/v1/session", ("get", "delete")),
        ):
            for method in methods:
                self.assertIn(method, paths[path])
        self.assertIn("204", paths["/api/v1/session"]["delete"]["responses"])
        models = schema["components"]["schemas"]
        self.assertTrue(any(
            {"access_token", "token_type", "doctor", "workspace"} <= set(model.get("properties", {}))
            for model in models.values()
        ))
        self.assertTrue(any(
            {"doctor", "workspace"} <= set(model.get("properties", {}))
            for model in models.values()
        ))


if __name__ == "__main__":
    unittest.main()
