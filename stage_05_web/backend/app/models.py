"""Public contracts for the first workspace API slice."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .case_simulation import AnswerOption, CaseState


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


Locale = Literal["en", "hi"]
Theme = Literal["system", "light", "dark"]
StarterId = Literal["explore_topic", "review_document", "draft_followups"]
StarterAction = Literal["prefill", "select_file"]
MessageText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
]


class FeatureFlags(Contract):
    new_chat: bool
    starting_points: bool
    attachments: bool
    dictation: bool
    live_voice: bool
    patient_linking: bool
    source_viewer: bool
    theme_switcher: bool
    language_switcher: bool
    case_simulation: bool = True


class LocaleOption(Contract):
    code: Locale
    label: str


class UILabels(Contract):
    app_name: str
    workspace: str
    personal_workspace: str
    new_chat: str
    recent_chats: str
    patients: str
    general_chat: str
    patient_linked: str
    heading: str
    subtitle: str
    input_placeholder: str
    attach: str
    dictate: str
    live_voice: str
    send: str
    starting_points: str
    appearance: str
    language: str
    light: str
    dark: str
    system: str
    no_recent_chats: str
    no_patients: str
    draft_for_review: str
    view_source: str
    unavailable: str
    loading: str
    close: str
    menu: str
    cancel: str
    jump_to_latest: str
    assistant: str
    doctor: str
    demo_notice: str
    retry: str
    network_error: str
    settings: str
    mock_notice: str
    source_title: str
    source_page: str
    source_missing: str
    source_error: str
    source_loading: str
    source_close: str
    source_resize: str
    demo_sign_in: str
    demo_sign_out: str
    choose_doctor: str
    demo_identity_notice: str
    workspace_label: str
    sign_in_error: str
    session_expired: str
    sign_out_error: str
    signout_confirm_title: str
    signout_confirm_message: str
    signout_confirm_action: str
    case_custom_answer: str
    case_change_answer: str
    case_answer_label: str
    case_apply_answer: str


class StartingPoint(Contract):
    id: StarterId
    label: str
    prompt: str
    action: StarterAction


class UIConfig(Contract):
    version: str
    locale: Locale
    default_locale: Locale
    locales: list[LocaleOption]
    themes: list[Theme]
    default_theme: Theme
    features: FeatureFlags
    labels: UILabels
    starting_points: list[StartingPoint]


class CreateChatRequest(Contract):
    first_message: MessageText
    locale: str | None = None


class SendMessageRequest(Contract):
    text: MessageText
    locale: str | None = None


class Doctor(Contract):
    id: str
    display_name: str


class Workspace(Contract):
    id: str
    name: str


class DoctorList(Contract):
    items: list[Doctor]


class DemoSessionRequest(Contract):
    doctor_id: str = Field(min_length=1, max_length=100)


class SessionContext(Contract):
    doctor: Doctor
    workspace: Workspace


class DemoSessionResponse(SessionContext):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class SourceReference(Contract):
    source_id: str
    page_number: int = Field(ge=1)
    label: str


class SourcePage(Contract):
    page_number: int = Field(ge=1)
    text: str


class SourceDocument(Contract):
    id: str
    title: str
    pages: list[SourcePage]


class ChatMessage(Contract):
    id: UUID
    role: Literal["doctor", "assistant"]
    text: str
    created_at: datetime
    is_mock: bool
    suggested_questions: list[str] = Field(default_factory=list, max_length=5)
    sources: list[SourceReference] = Field(default_factory=list)
    case_reply: "CaseReply | None" = None


class CaseReply(Contract):
    question_id: str
    selected_id: str
    options: list[AnswerOption]


ChatMessage.model_rebuild()


class CaseReplyRequest(Contract):
    answer_id: str = Field(min_length=1, max_length=100)
    custom_answer: str | None = Field(default=None, min_length=1, max_length=2000)


class ChatSummary(Contract):
    id: UUID
    title: str
    context: Literal["general"]
    created_at: datetime
    updated_at: datetime


class ChatDetail(ChatSummary):
    messages: list[ChatMessage]
    simulation: CaseState | None = None


class ChatList(Contract):
    items: list[ChatSummary]


class ErrorDetail(Contract):
    field: str
    message: str


class ErrorBody(Contract):
    code: str
    message: str
    details: list[ErrorDetail]


class ErrorResponse(Contract):
    error: ErrorBody


class HealthResponse(Contract):
    status: Literal["ok"]
