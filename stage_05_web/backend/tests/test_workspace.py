"""Unit checks for the workspace catalog and temporary chat repository."""

import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from uuid import uuid4

from pydantic import ValidationError

from stage_05_web.backend.app.config import load_catalog, translation_for, ui_config
from stage_05_web.backend.app.identity import DemoSessions, SESSION_SECONDS
from stage_05_web.backend.app.models import ChatMessage, CreateChatRequest, SourceReference
from stage_05_web.backend.app.repository import InMemoryChats
from stage_05_web.backend.app.sources import get_source, load_sources


class WorkspaceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = load_catalog()
        self.repo = InMemoryChats()

    def test_catalog_and_locale_fallback(self) -> None:
        english = ui_config(self.catalog, "en")
        hindi = ui_config(self.catalog, "hi")
        fallback = ui_config(self.catalog, "unknown")
        self.assertEqual(fallback.locale, "en")
        self.assertEqual(fallback.labels.heading, english.labels.heading)
        self.assertNotEqual(hindi.labels.heading, english.labels.heading)
        self.assertEqual(len(english.starting_points), 3)
        self.assertFalse(english.features.live_voice)

    def test_chat_contains_localized_mock_suggestions(self) -> None:
        translation = translation_for(self.catalog, "hi")
        chat = self.repo.create("workspace-mira", "  Example question  ", translation.mock_reply, translation.suggested_questions)
        self.assertEqual(chat.context, "general")
        self.assertEqual(chat.messages[0].text, "  Example question  ")
        self.assertEqual(chat.messages[0].suggested_questions, [])
        self.assertTrue(chat.messages[1].is_mock)
        self.assertEqual(chat.messages[1].text, translation.mock_reply)
        self.assertEqual(chat.messages[1].suggested_questions, translation.suggested_questions)
        self.assertEqual(self.repo.list("workspace-mira")[0].id, chat.id)

    def test_append_preserves_history_and_handles_missing_chat(self) -> None:
        translation = translation_for(self.catalog, None)
        chat = self.repo.create("workspace-mira", "First", translation.mock_reply, translation.suggested_questions)
        updated = self.repo.append("workspace-mira", chat.id, "Second", translation.mock_reply, translation.suggested_questions)
        self.assertIsNotNone(updated)
        self.assertEqual([message.role for message in updated.messages], ["doctor", "assistant"] * 2)
        self.assertEqual(len(chat.messages), 2)
        self.assertIsNone(self.repo.get("workspace-mira", uuid4()))
        self.assertIsNone(self.repo.append("workspace-mira", uuid4(), "Missing", translation.mock_reply, []))

    def test_message_contract_limits_suggestions_and_rejects_blank_input(self) -> None:
        payload = {
            "id": uuid4(),
            "role": "assistant",
            "text": "Preview",
            "created_at": datetime.now(timezone.utc),
            "is_mock": True,
        }
        self.assertEqual(ChatMessage(**payload).suggested_questions, [])
        self.assertEqual(len(ChatMessage(**payload, suggested_questions=["1", "2", "3", "4", "5"]).suggested_questions), 5)
        with self.assertRaises(ValidationError):
            ChatMessage(**payload, suggested_questions=["1", "2", "3", "4", "5", "6"])
        with self.assertRaises(ValidationError):
            CreateChatRequest(first_message="  ")

    def test_localized_sources_and_missing_ids(self) -> None:
        sources = load_sources()
        english = get_source(sources, "en", "workspace-guide")
        hindi = get_source(sources, "hi", "workspace-guide")
        self.assertIsNotNone(english)
        self.assertIsNotNone(hindi)
        self.assertEqual([page.page_number for page in english.pages], [1, 2])
        self.assertNotEqual(english.title, hindi.title)
        self.assertIsNone(get_source(sources, "en", "missing"))
        with self.assertRaises(ValidationError):
            SourceReference(source_id="workspace-guide", page_number=0, label="Guide")

    def test_sources_are_attached_only_to_assistant_messages(self) -> None:
        translation = translation_for(self.catalog, "en")
        reference = SourceReference(source_id="workspace-guide", page_number=1, label="Guide")
        chat = self.repo.create("workspace-mira", "Example", translation.mock_reply, [], [reference])
        self.assertEqual(chat.messages[0].sources, [])
        self.assertEqual(chat.messages[1].sources, [reference])
        updated = self.repo.append("workspace-mira", chat.id, "Follow-up", translation.mock_reply, [], [reference])
        self.assertEqual(updated.messages[2].sources, [])
        self.assertEqual(updated.messages[3].sources, [reference])

    def test_demo_sessions_expire_and_revoke(self) -> None:
        sessions = DemoSessions()
        self.assertEqual(len(sessions.doctors()), 2)
        self.assertIsNone(sessions.create("unknown"))
        with patch("stage_05_web.backend.app.identity.monotonic", return_value=10):
            first = sessions.create("doctor-mira")
            second = sessions.create("doctor-arjun")
        self.assertNotEqual(first.token, second.token)
        self.assertNotEqual(first.context.workspace.id, second.context.workspace.id)
        with patch("stage_05_web.backend.app.identity.monotonic", return_value=11):
            self.assertIsNotNone(sessions.resolve(first.token))
            sessions.revoke(first.token)
            self.assertIsNone(sessions.resolve(first.token))
        with patch("stage_05_web.backend.app.identity.monotonic", return_value=10 + SESSION_SECONDS):
            self.assertIsNone(sessions.resolve(second.token))

    def test_workspace_chat_reads_and_writes_are_isolated(self) -> None:
        chat = self.repo.create("workspace-mira", "Private example", "Mock", [])
        self.assertEqual(self.repo.list("workspace-arjun"), [])
        self.assertIsNone(self.repo.get("workspace-arjun", chat.id))
        self.assertIsNone(self.repo.append("workspace-arjun", chat.id, "Attempt", "Mock", []))
        self.assertEqual(len(self.repo.get("workspace-mira", chat.id).messages), 2)


if __name__ == "__main__":
    unittest.main()
