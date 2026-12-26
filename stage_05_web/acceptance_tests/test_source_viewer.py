"""Exercise the public Screen 03 HTTP contract through the local ASGI app."""

import asyncio
import unittest


from asgi_client import asgi_request


class SourceViewerAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from stage_05_web.backend.app.main import app

        cls.app = app

    def request(self, method, url, payload=None, token=None):
        return asyncio.run(asgi_request(self.app, method, url, payload, token))

    def test_message_sources_resolve_to_requested_pages(self):
        """Every assistant reference resolves to a page in its source."""
        status, session = self.request(
            "POST", "/api/v1/auth/demo-session", {"doctor_id": "doctor-mira"}
        )
        self.assertIn(status, (200, 201))
        token = session["access_token"]
        self.addCleanup(self.request, "DELETE", "/api/v1/session", token=token)
        status, chat = self.request(
            "POST", "/api/v1/chats", {"first_message": "Fictional review question"}, token
        )
        self.assertEqual(status, 201)
        self.assertEqual(chat["context"], "general")
        self.assertEqual(chat["messages"][0]["sources"], [])
        assistant = chat["messages"][1]
        self.assertEqual(assistant["role"], "assistant")
        self.assertTrue(assistant["is_mock"])
        self.assertTrue(assistant["sources"])
        for reference in assistant["sources"]:
            with self.subTest(reference=reference):
                self.assertTrue(reference["label"].strip())
                status, source = self.request(
                    "GET", f"/api/v1/sources/{reference['source_id']}"
                )
                self.assertEqual(status, 200)
                self.assertEqual(source["id"], reference["source_id"])
                self.assertTrue(source["title"].strip())
                pages = {page["page_number"]: page["text"] for page in source["pages"]}
                self.assertEqual(len(pages), len(source["pages"]))
                self.assertIn(reference["page_number"], pages)
                self.assertTrue(pages[reference["page_number"]].strip())

        path = f"/api/v1/chats/{chat['id']}"
        status, updated = self.request("POST", f"{path}/messages", {"text": "A follow-up"}, token)
        self.assertIn(status, (200, 201))
        self.assertEqual(updated["messages"][:2], chat["messages"])
        self.assertEqual(updated["messages"][2]["sources"], [])
        self.assertTrue(updated["messages"][3]["sources"])
        status, stored = self.request("GET", path, token=token)
        self.assertEqual(status, 200)
        self.assertEqual(stored, updated)

    def test_localized_source_and_configuration(self):
        """The source and visible labels follow the requested locale."""
        status, en = self.request("GET", "/api/v1/sources/workspace-guide?locale=en")
        self.assertEqual(status, 200)
        status, hi = self.request("GET", "/api/v1/sources/workspace-guide?locale=hi")
        self.assertEqual(status, 200)
        self.assertEqual(en["id"], hi["id"])
        self.assertEqual(
            [page["page_number"] for page in en["pages"]],
            [page["page_number"] for page in hi["pages"]],
        )
        self.assertNotEqual(en["pages"], hi["pages"])
        status, fallback = self.request(
            "GET", "/api/v1/sources/workspace-guide?locale=unknown"
        )
        self.assertEqual(status, 200)
        self.assertEqual(fallback, en)
        _, en_config = self.request("GET", "/api/v1/ui-config?locale=en")
        _, hi_config = self.request("GET", "/api/v1/ui-config?locale=hi")
        self.assertTrue(en_config["features"]["source_viewer"])
        self.assertTrue(hi_config["features"]["source_viewer"])
        self.assertTrue(en_config["labels"]["view_source"].strip())
        self.assertNotEqual(en_config["labels"]["view_source"], hi_config["labels"]["view_source"])

    def test_unknown_source_returns_structured_404(self):
        """A missing source uses the existing API error envelope."""
        status, body = self.request("GET", "/api/v1/sources/unknown-source")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")
        self.assertTrue(body["error"]["message"].strip())
        self.assertIsInstance(body["error"]["details"], list)

    def test_openapi_describes_source_and_reference_shapes(self):
        """Source documents and references are typed in OpenAPI."""
        status, schema = self.request("GET", "/openapi.json")
        self.assertEqual(status, 200)
        operation = schema["paths"]["/api/v1/sources/{source_id}"]["get"]
        models = schema["components"]["schemas"]

        def resolve(ref):
            return models[ref.rsplit("/", 1)[-1]]

        response = operation["responses"]["200"]["content"]["application/json"]["schema"]
        source = resolve(response["$ref"])
        self.assertTrue({"id", "title", "pages"} <= set(source["required"]))
        page = resolve(source["properties"]["pages"]["items"]["$ref"])
        self.assertTrue({"page_number", "text"} <= set(page["required"]))
        reference = resolve(models["ChatMessage"]["properties"]["sources"]["items"]["$ref"])
        self.assertTrue({"source_id", "page_number", "label"} <= set(reference["required"]))
        self.assertIn("404", operation["responses"])


if __name__ == "__main__":
    unittest.main()
