"""Public contracts for the first workspace API slice."""

from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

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
PATIENT_NAME_MAX_LENGTH = 120
PATIENT_NUMBER_MAX_LENGTH = 64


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
    patient_registry: bool = False


class LocaleOption(Contract):
    code: Locale
    label: str


class UILabels(Contract):
    patient_open: str
    patient_new_chat: str
    patient_chats: str
    patient_no_chats: str
    patient_context: str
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
    patient_search: str
    patient_register: str
    patient_name: str
    patient_number: str
    patient_dob: str
    patient_registry_title: str
    patient_details: str
    patient_loading: str
    patient_empty: str
    patient_error: str
    patient_duplicate: str
    patient_back: str
    patient_save: str
    patient_search_empty: str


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
    patient_constraints: "PatientConstraints"


class PatientConstraints(Contract):
    display_name_max_length: int
    local_patient_number_max_length: int


UIConfig.model_rebuild()


class CreateChatRequest(Contract):
    first_message: MessageText
    locale: str | None = None
    patient_id: UUID | None = None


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


class PatientCreate(Contract):
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=PATIENT_NAME_MAX_LENGTH)]
    local_patient_number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=PATIENT_NUMBER_MAX_LENGTH)]
    date_of_birth: date | None = None

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def iso_date(cls, value):
        if value is None or type(value) is date:
            return value
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError("Date of birth must be an ISO date (YYYY-MM-DD).")
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Date of birth must be an ISO date (YYYY-MM-DD).") from exc
        if parsed.isoformat() != value:
            raise ValueError("Date of birth must be an ISO date (YYYY-MM-DD).")
        return parsed

    @field_validator("date_of_birth")
    @classmethod
    def birth_date_not_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Date of birth cannot be in the future.")
        return value


class Patient(PatientCreate):
    id: UUID
    created_at: datetime


class PatientList(Contract):
    items: list[Patient]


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
    context: Literal["general", "patient"]
    patient_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


class ChatDetail(ChatSummary):
    messages: list[ChatMessage]
    simulation: CaseState | None = None
    patient: Patient | None = None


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
