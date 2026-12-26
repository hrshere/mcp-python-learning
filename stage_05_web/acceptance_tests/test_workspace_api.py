"""Black box checks for the Stage 05 workspace API over local HTTP."""

import json
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[2]
LOCAL_HTTP = build_opener(ProxyHandler({}))


class WorkspaceAPIAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Use a fresh process and an ephemeral loopback port for every run.
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.base = f"http://127.0.0.1:{port}"
        cls.log = tempfile.TemporaryFile(mode="w+b")
        cls.server = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn",
                "stage_05_web.backend.app.main:app",
                "--host", "127.0.0.1", "--port", str(port),
                "--log-level", "error",
            ],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=cls.log,
        )
        cls.addClassCleanup(cls._stop_server)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline and cls.server.poll() is None:
            try:
                status, body = cls.request("GET", "/api/v1/health")
                if status == 200 and body.get("status") == "ok":
                    return
            except (OSError, URLError, ValueError):
                pass
            time.sleep(0.1)
        cls.log.seek(0)
        output = cls.log.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Workspace API did not start. Install backend requirements. {output}")

    @classmethod
    def _stop_server(cls):
        if cls.server.poll() is None:
            cls.server.terminate()
            try:
                cls.server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.server.kill()
                cls.server.wait(timeout=5)
        cls.log.close()

    @classmethod
    def request(cls, method, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = Request(
            cls.base + path, data=data, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            response = LOCAL_HTTP.open(req, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_localized_configuration_and_fallback(self):
        """Both locales have a stable shape and unknown locales fall back."""
        status, english = self.request("GET", "/api/v1/ui-config?locale=en")
        self.assertEqual(status, 200)
        status, hindi = self.request("GET", "/api/v1/ui-config?locale=hi")
        self.assertEqual(status, 200)
        status, fallback = self.request("GET", "/api/v1/ui-config?locale=unknown")
        self.assertEqual(status, 200)
        self.assertEqual(english["locale"], "en")
        self.assertEqual(hindi["locale"], "hi")
        self.assertEqual(fallback, english)
        self.assertEqual(set(english["labels"]), set(hindi["labels"]))
        self.assertEqual({item["code"] for item in english["locales"]}, {"en", "hi"})
        self.assertEqual(set(english["themes"]), {"system", "light", "dark"})
        self.assertEqual(
            {item["id"] for item in english["starting_points"]},
            {"explore_topic", "review_document", "draft_followups"},
        )
        self.assertTrue(all(item["prompt"] for item in english["starting_points"]))
        self.assertTrue(all(isinstance(value, bool) for value in english["features"].values()))

    def test_openapi_exposes_typed_client_contracts(self):
        """Clients can generate models from the public OpenAPI schema."""
        status, schema = self.request("GET", "/openapi.json")
        self.assertEqual(status, 200)
        paths = schema["paths"]
        for path, method, response_code, model in (
            ("/api/v1/ui-config", "get", "200", "UIConfig"),
            ("/api/v1/chats", "get", "200", "ChatList"),
            ("/api/v1/chats", "post", "201", "ChatDetail"),
            ("/api/v1/chats/{chat_id}", "get", "200", "ChatDetail"),
            ("/api/v1/chats/{chat_id}/messages", "post", "200", "ChatDetail"),
        ):
            with self.subTest(path=path, method=method):
                response = paths[path][method]["responses"][response_code]
                ref = response["content"]["application/json"]["schema"]["$ref"]
                self.assertEqual(ref, f"#/components/schemas/{model}")
        models = schema["components"]["schemas"]
        self.assertIn("first_message", models["CreateChatRequest"]["required"])
        self.assertIn("messages", models["ChatDetail"]["required"])
        self.assertIn("locale", models["UIConfig"]["required"])
        suggestions = models["ChatMessage"]["properties"]["suggested_questions"]
        self.assertEqual(suggestions["type"], "array")
        self.assertEqual(suggestions["maxItems"], 3)
        self.assertEqual(suggestions["items"]["type"], "string")

    def test_create_and_continue_general_chat(self):
        """A general conversation round trips with explicit mock replies."""
        status, chat = self.request(
            "POST", "/api/v1/chats", {"first_message": "  Fictional workspace question  "}
        )
        self.assertIn(status, (200, 201))
        chat_id = str(UUID(chat["id"]))
        self.assertEqual(chat["context"], "general")
        self.assertEqual([m["role"] for m in chat["messages"]], ["doctor", "assistant"])
        self.assertEqual(chat["messages"][0]["text"], "Fictional workspace question")
        self.assertFalse(chat["messages"][0]["is_mock"])
        self.assertTrue(chat["messages"][1]["is_mock"])
        self.assertEqual(chat["messages"][0]["suggested_questions"], [])
        suggestions = chat["messages"][1]["suggested_questions"]
        self.assertTrue(1 <= len(suggestions) <= 3)
        self.assertTrue(all(isinstance(question, str) and question.strip() for question in suggestions))
        self.assertEqual(len(suggestions), len(set(suggestions)))

        status, updated = self.request(
            "POST", f"/api/v1/chats/{chat_id}/messages", {"text": "A custom follow-up"}
        )
        self.assertIn(status, (200, 201))
        self.assertEqual(len(updated["messages"]), 4)
        self.assertEqual(updated["messages"][2]["text"], "A custom follow-up")
        self.assertTrue(updated["messages"][3]["is_mock"])
        self.assertEqual(updated["messages"][3]["suggested_questions"], suggestions)
        status, stored = self.request("GET", f"/api/v1/chats/{chat_id}")
        self.assertEqual(status, 200)
        self.assertEqual(stored, updated)
        status, listing = self.request("GET", "/api/v1/chats")
        self.assertEqual(status, 200)
        self.assertIn(chat_id, [item["id"] for item in listing["items"]])
        self.assertTrue(all("messages" not in item for item in listing["items"]))

    def test_conversations_keep_separate_histories(self):
        """Messages from one general chat do not appear in another."""
        _, first = self.request("POST", "/api/v1/chats", {"first_message": "First fictional case"})
        _, second = self.request("POST", "/api/v1/chats", {"first_message": "Second fictional case"})
        self.assertNotEqual(first["id"], second["id"])
        self.request("POST", f"/api/v1/chats/{first['id']}/messages", {"text": "First only"})
        status, second_after = self.request("GET", f"/api/v1/chats/{second['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(second_after["messages"], second["messages"])

    def test_invalid_messages_have_structured_errors(self):
        """Reject blank, oversized and unexpected request fields."""
        for payload in (
            {"first_message": "  "},
            {"first_message": "x" * 8001},
            {"first_message": "Question", "unexpected": True},
        ):
            with self.subTest(payload_keys=list(payload)):
                status, body = self.request("POST", "/api/v1/chats", payload)
                self.assertEqual(status, 422)
                self.assertIsInstance(body["error"]["code"], str)
                self.assertIsInstance(body["error"]["message"], str)
                self.assertIsInstance(body["error"]["details"], list)

    def test_unknown_chat_is_a_structured_not_found(self):
        """Missing chats return the documented error shape."""
        missing = str(uuid4())
        for method, path, payload in (
            ("GET", f"/api/v1/chats/{missing}", None),
            ("POST", f"/api/v1/chats/{missing}/messages", {"text": "Question"}),
        ):
            with self.subTest(method=method):
                status, body = self.request(method, path, payload)
                self.assertEqual(status, 404)
                self.assertIsInstance(body["error"]["code"], str)
                self.assertIsInstance(body["error"]["details"], list)

    def test_invalid_followup_does_not_modify_history(self):
        """Rejected messages leave the existing conversation unchanged."""
        _, chat = self.request("POST", "/api/v1/chats", {"first_message": "Fictional question"})
        path = f"/api/v1/chats/{chat['id']}"
        status, body = self.request("POST", f"{path}/messages", {"text": "  "})
        self.assertEqual(status, 422)
        self.assertEqual(body["error"]["code"], "validation_error")
        status, stored = self.request("GET", path)
        self.assertEqual(status, 200)
        self.assertEqual(stored["messages"], chat["messages"])


if __name__ == "__main__":
    unittest.main()
