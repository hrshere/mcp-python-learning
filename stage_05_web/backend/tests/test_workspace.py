"""Unit checks for the workspace catalog and temporary chat repository."""

import unittest
from datetime import datetime, timezone
from uuid import uuid4

from pydantic import ValidationError

from stage_05_web.backend.app.config import load_catalog, translation_for, ui_config
from stage_05_web.backend.app.models import ChatMessage, CreateChatRequest
from stage_05_web.backend.app.repository import InMemoryChats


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
        chat = self.repo.create("  Example question  ", translation.mock_reply, translation.suggested_questions)
        self.assertEqual(chat.context, "general")
        self.assertEqual(chat.messages[0].text, "  Example question  ")
        self.assertEqual(chat.messages[0].suggested_questions, [])
        self.assertTrue(chat.messages[1].is_mock)
        self.assertEqual(chat.messages[1].text, translation.mock_reply)
        self.assertEqual(chat.messages[1].suggested_questions, translation.suggested_questions)
        self.assertEqual(self.repo.list()[0].id, chat.id)

    def test_append_preserves_history_and_handles_missing_chat(self) -> None:
        translation = translation_for(self.catalog, None)
        chat = self.repo.create("First", translation.mock_reply, translation.suggested_questions)
        updated = self.repo.append(chat.id, "Second", translation.mock_reply, translation.suggested_questions)
        self.assertIsNotNone(updated)
        self.assertEqual([message.role for message in updated.messages], ["doctor", "assistant"] * 2)
        self.assertEqual(len(chat.messages), 2)
        self.assertIsNone(self.repo.get(uuid4()))
        self.assertIsNone(self.repo.append(uuid4(), "Missing", translation.mock_reply, []))

    def test_message_contract_limits_suggestions_and_rejects_blank_input(self) -> None:
        payload = {
            "id": uuid4(),
            "role": "assistant",
            "text": "Preview",
            "created_at": datetime.now(timezone.utc),
            "is_mock": True,
        }
        self.assertEqual(ChatMessage(**payload).suggested_questions, [])
        with self.assertRaises(ValidationError):
            ChatMessage(**payload, suggested_questions=["one", "two", "three", "four"])
        with self.assertRaises(ValidationError):
            CreateChatRequest(first_message="  ")


if __name__ == "__main__":
    unittest.main()
