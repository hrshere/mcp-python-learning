"""Temporary, process local storage for fictional workspace conversations."""

from datetime import datetime, timezone
from threading import Lock
from uuid import UUID, uuid4

from .case_simulation import (
    CaseAnswerRequest, CaseQuestion, CaseState, advance_case, default_answer,
    match_question, start_case, undo_case,
)
from .config import CaseCopy
from .models import CaseReply, CaseReplyRequest, ChatDetail, ChatMessage, ChatSummary, Patient, SourceReference


class InMemoryChats:
    def __init__(self) -> None:
        self._chats: dict[str, dict[UUID, ChatDetail]] = {}
        self._lock = Lock()

    def create(
        self, workspace_id: str, text: str, reply: str, suggestions: list[str],
        sources: list[SourceReference] | None = None, patient: Patient | None = None,
    ) -> ChatDetail:
        now = datetime.now(timezone.utc)
        title = text if len(text) <= 60 else text[:57].rstrip() + "..."
        chat = ChatDetail(
            id=uuid4(),
            title=title,
            context="patient" if patient else "general", patient_id=patient.id if patient else None, patient=patient,
            created_at=now,
            updated_at=now,
            messages=self._messages(text, now, reply, suggestions, sources or []),
        )
        with self._lock:
            self._chats.setdefault(workspace_id, {})[chat.id] = chat
        return chat.model_copy(deep=True)

    def list(self, workspace_id: str, patient_id: UUID | None = None, general_only: bool = False) -> list[ChatSummary]:
        with self._lock:
            chats = sorted(self._chats.get(workspace_id, {}).values(), key=lambda chat: chat.updated_at, reverse=True)
            return [ChatSummary.model_validate(chat.model_dump(exclude={"messages", "simulation", "patient"}))
                    for chat in chats if (patient_id is None or chat.patient_id == patient_id)
                    and (not general_only or chat.patient_id is None)]

    def create_case_conversation(self, workspace_id: str, text: str, copy: CaseCopy,
                                 patient: Patient | None = None) -> ChatDetail:
        state = start_case()
        now = datetime.now(timezone.utc)
        chat = ChatDetail(
            id=uuid4(), title=state.title, context="patient" if patient else "general",
            patient_id=patient.id if patient else None, patient=patient, created_at=now, updated_at=now,
            simulation=state, messages=[
                ChatMessage(id=uuid4(), role="doctor", text=text, created_at=now, is_mock=False),
                ChatMessage(id=uuid4(), role="assistant", text=copy.intro, created_at=now, is_mock=True,
                            suggested_questions=[q.text for q in state.questions]),
            ],
        )
        with self._lock:
            self._chats.setdefault(workspace_id, {})[chat.id] = chat
        return chat.model_copy(deep=True)

    def begin_case_conversation(self, workspace_id: str, chat_id: UUID, text: str,
                                copy: CaseCopy) -> ChatDetail | None:
        with self._lock:
            workspace_chats = self._chats.get(workspace_id, {})
            chat = workspace_chats.get(chat_id)
            if chat is None:
                return None
            if chat.simulation:
                raise ValueError("This conversation already has a case simulation.")
            state = start_case()
            now = datetime.now(timezone.utc)
            messages = [
                ChatMessage(id=uuid4(), role="doctor", text=text, created_at=now, is_mock=False),
                ChatMessage(id=uuid4(), role="assistant", text=copy.intro, created_at=now, is_mock=True,
                            suggested_questions=[q.text for q in state.questions]),
            ]
            updated = chat.model_copy(update={"simulation": state, "messages": [*chat.messages, *messages],
                                               "updated_at": now})
            workspace_chats[chat_id] = updated
            return updated.model_copy(deep=True)

    @staticmethod
    def _case_message(state: CaseState, copy: CaseCopy, question: CaseQuestion,
                      now: datetime) -> ChatMessage:
        turn = state.history[-1]
        parts = [f"{copy.patient_prefix} {turn.answer}"]
        if state.assessment:
            parts.append(f"{copy.assessment_prefix} {state.assessment.summary}")
            if state.assessment.provisional_assessment:
                parts.append(state.assessment.provisional_assessment)
            parts.extend(state.assessment.possible_diagnoses or state.assessment.considerations)
            parts.append(state.assessment.recommendation)
        else:
            parts.append(copy.next_prompt)
        return ChatMessage(
            id=uuid4(), role="assistant", text="\n\n".join(parts), created_at=now, is_mock=True,
            suggested_questions=[q.text for q in state.questions],
            case_reply=CaseReply(question_id=question.id, selected_id=turn.answer_id, options=question.options),
        )

    def append_case_conversation(self, workspace_id: str, chat_id: UUID, text: str,
                                 copy: CaseCopy) -> ChatDetail | None:
        with self._lock:
            workspace_chats = self._chats.get(workspace_id, {})
            chat = workspace_chats.get(chat_id)
            if chat is None:
                return None
            if chat.simulation is None:
                raise ValueError("This conversation is not a case simulation.")
            state = chat.simulation
            now = datetime.now(timezone.utc)
            question = match_question(state, text)
            if question:
                state = advance_case(state, CaseAnswerRequest(
                    question_id=question.id, answer_id=default_answer(question.id),
                ))
                response = self._case_message(state, copy, question, now)
            else:
                response = ChatMessage(
                    id=uuid4(), role="assistant", text=copy.finished if state.status == "concluded" else copy.unmatched,
                    created_at=now, is_mock=True, suggested_questions=[q.text for q in state.questions],
                )
            doctor = ChatMessage(id=uuid4(), role="doctor", text=text, created_at=now, is_mock=False)
            updated = chat.model_copy(update={"simulation": state, "messages": [*chat.messages, doctor, response],
                                               "updated_at": now})
            workspace_chats[chat_id] = updated
            return updated.model_copy(deep=True)

    def revise_case_reply(self, workspace_id: str, chat_id: UUID, request: CaseReplyRequest,
                          copy: CaseCopy) -> ChatDetail | None:
        with self._lock:
            workspace_chats = self._chats.get(workspace_id, {})
            chat = workspace_chats.get(chat_id)
            if chat is None:
                return None
            if not chat.simulation or not chat.messages or not chat.messages[-1].case_reply:
                raise ValueError("There is no latest simulated answer to change.")
            reply = chat.messages[-1].case_reply
            previous = undo_case(chat.simulation)
            question = next((q for q in previous.questions if q.id == reply.question_id), None)
            if question is None:
                raise ValueError("The previous question is no longer available.")
            state = advance_case(previous, CaseAnswerRequest(question_id=question.id, answer_id=request.answer_id,
                                                             custom_answer=request.custom_answer))
            now = datetime.now(timezone.utc)
            message = self._case_message(state, copy, question, now)
            message = message.model_copy(update={"id": chat.messages[-1].id})
            updated = chat.model_copy(update={"simulation": state, "messages": [*chat.messages[:-1], message],
                                               "updated_at": now})
            workspace_chats[chat_id] = updated
            return updated.model_copy(deep=True)

    def get(self, workspace_id: str, chat_id: UUID) -> ChatDetail | None:
        with self._lock:
            chat = self._chats.get(workspace_id, {}).get(chat_id)
            return chat.model_copy(deep=True) if chat else None

    def append(
        self, workspace_id: str, chat_id: UUID, text: str, reply: str, suggestions: list[str],
        sources: list[SourceReference] | None = None,
    ) -> ChatDetail | None:
        with self._lock:
            workspace_chats = self._chats.get(workspace_id, {})
            chat = workspace_chats.get(chat_id)
            if chat is None:
                return None
            if chat.simulation is not None:
                raise ValueError("Use the structured case answer endpoint.")
            now = datetime.now(timezone.utc)
            updated = chat.model_copy(
                update={
                    "messages": [*chat.messages, *self._messages(text, now, reply, suggestions, sources or [])],
                    "updated_at": now,
                }
            )
            workspace_chats[chat_id] = updated
            return updated.model_copy(deep=True)

    @staticmethod
    def _messages(
        text: str, now: datetime, reply: str, suggestions: list[str], sources: list[SourceReference]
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
                sources=sources,
            ),
        ]
