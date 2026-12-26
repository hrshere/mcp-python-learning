"""Temporary, process local storage for fictional workspace conversations."""

from datetime import datetime, timezone
from threading import Lock
from uuid import UUID, uuid4

from .models import ChatDetail, ChatMessage, ChatSummary


class InMemoryChats:
    def __init__(self) -> None:
        self._chats: dict[UUID, ChatDetail] = {}
        self._lock = Lock()

    def create(self, text: str, reply: str, suggestions: list[str]) -> ChatDetail:
        now = datetime.now(timezone.utc)
        title = text if len(text) <= 60 else text[:57].rstrip() + "..."
        chat = ChatDetail(
            id=uuid4(),
            title=title,
            context="general",
            created_at=now,
            updated_at=now,
            messages=self._messages(text, now, reply, suggestions),
        )
        with self._lock:
            self._chats[chat.id] = chat
        return chat.model_copy(deep=True)

    def list(self) -> list[ChatSummary]:
        with self._lock:
            chats = sorted(self._chats.values(), key=lambda chat: chat.updated_at, reverse=True)
            return [ChatSummary.model_validate(chat.model_dump(exclude={"messages"})) for chat in chats]

    def get(self, chat_id: UUID) -> ChatDetail | None:
        with self._lock:
            chat = self._chats.get(chat_id)
            return chat.model_copy(deep=True) if chat else None

    def append(
        self, chat_id: UUID, text: str, reply: str, suggestions: list[str]
    ) -> ChatDetail | None:
        with self._lock:
            chat = self._chats.get(chat_id)
            if chat is None:
                return None
            now = datetime.now(timezone.utc)
            updated = chat.model_copy(
                update={
                    "messages": [*chat.messages, *self._messages(text, now, reply, suggestions)],
                    "updated_at": now,
                }
            )
            self._chats[chat_id] = updated
            return updated.model_copy(deep=True)

    @staticmethod
    def _messages(
        text: str, now: datetime, reply: str, suggestions: list[str]
    ) -> list[ChatMessage]:
        return [
            ChatMessage(id=uuid4(), role="doctor", text=text, created_at=now, is_mock=False),
            ChatMessage(
                id=uuid4(),
                role="assistant",
                text=reply,
                created_at=now,
                is_mock=True,
                suggested_questions=suggestions,
            ),
        ]
