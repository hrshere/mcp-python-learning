"""Local demonstration API for the clinical workspace."""

import os
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException as StarletteHTTPException

from .case_simulation import matches_case
from .config import load_catalog, resolve_locale, translation_for, ui_config
from .identity import ActiveSession, DemoSessions
from .patient_registry import DuplicatePatientNumber, InMemoryPatients
from .models import (
    ChatDetail,
    ChatList,
    CaseReplyRequest,
    CreateChatRequest,
    DemoSessionRequest,
    DemoSessionResponse,
    DoctorList,
    ErrorBody,
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    Patient,
    PatientCreate,
    PatientList,
    SendMessageRequest,
    SessionContext,
    SourceDocument,
    SourceReference,
    UIConfig,
)
from .repository import InMemoryChats
from .sources import get_source, load_sources

catalog = load_catalog()
source_catalog = load_sources()
chats = InMemoryChats()
sessions = DemoSessions()
patients = InMemoryPatients()
bearer = HTTPBearer(auto_error=False, scheme_name="DemoBearer")
errors = {
    401: {"model": ErrorResponse}, 404: {"model": ErrorResponse},
    422: {"model": ErrorResponse}, 500: {"model": ErrorResponse},
}
app = FastAPI(
    title="Clinical Workspace API",
    version="1.0",
    description="Local workspace preview with fictional conversations and mock replies.",
    responses=errors,
)
origins = os.getenv("STAGE05_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


def error_response(status: int, code: str, message: str, details: list[ErrorDetail] | None = None) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details or []))
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        ErrorDetail(field=".".join(str(part) for part in error["loc"]), message=error["msg"])
        for error in exc.errors()
    ]
    return error_response(422, "validation_error", "Request validation failed.", details)


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code == 401:
        response = error_response(401, "unauthorized", "A valid demo session is required.")
        response.headers["WWW-Authenticate"] = "Bearer"
        return response
    code = "not_found" if exc.status_code == 404 else "http_error"
    message = "Resource not found." if exc.status_code == 404 else "Request could not be completed."
    return error_response(exc.status_code, code, message)


@app.exception_handler(Exception)
async def unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    return error_response(500, "internal_error", "The service could not complete the request.")


@app.get("/api/v1/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/api/v1/ui-config", response_model=UIConfig)
def get_ui_config(locale: str | None = None) -> UIConfig:
    return ui_config(catalog, locale)


def require_session(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> ActiveSession:
    session = sessions.resolve(credentials.credentials) if credentials else None
    if session is None:
        raise HTTPException(status_code=401)
    return session


Session = Annotated[ActiveSession, Depends(require_session)]


def require_patient_registry() -> None:
    if not catalog.features.patient_registry:
        raise HTTPException(status_code=404)


def require_patient(workspace_id: str, patient_id: UUID) -> Patient:
    if not catalog.features.patient_registry or not catalog.features.patient_linking:
        raise HTTPException(status_code=404)
    patient = patients.get(workspace_id, patient_id)
    if patient is None:
        raise HTTPException(status_code=404)
    return patient


@app.get("/api/v1/patients", response_model=PatientList, dependencies=[Depends(require_patient_registry)])
def list_patients(session: Session, query: Annotated[str | None, Query(max_length=120)] = None) -> PatientList:
    return PatientList(items=patients.list(session.context.workspace.id, query))


@app.post("/api/v1/patients", response_model=Patient, status_code=201,
          dependencies=[Depends(require_patient_registry)], responses={409: {"model": ErrorResponse}})
def register_patient(request: PatientCreate, session: Session) -> Patient:
    try:
        return patients.create(session.context.workspace.id, request)
    except DuplicatePatientNumber:
        return error_response(409, "duplicate_patient_number", "This patient number is already registered.")


@app.get("/api/v1/patients/{patient_id}", response_model=Patient, dependencies=[Depends(require_patient_registry)])
def get_patient(patient_id: UUID, session: Session) -> Patient:
    patient = patients.get(session.context.workspace.id, patient_id)
    if patient is None:
        raise HTTPException(status_code=404)
    return patient


@app.get("/api/v1/demo/doctors", response_model=DoctorList)
def demo_doctors() -> DoctorList:
    return DoctorList(items=sessions.doctors())


@app.post("/api/v1/auth/demo-session", response_model=DemoSessionResponse)
def create_demo_session(request: DemoSessionRequest) -> DemoSessionResponse:
    session = sessions.create(request.doctor_id)
    if session is None:
        raise HTTPException(status_code=404)
    return DemoSessionResponse(
        access_token=session.token, doctor=session.context.doctor, workspace=session.context.workspace
    )


@app.get("/api/v1/session", response_model=SessionContext)
def get_session(session: Session) -> SessionContext:
    return session.context


@app.delete("/api/v1/session", status_code=204, response_class=Response)
def delete_session(session: Session) -> Response:
    sessions.revoke(session.token)
    return Response(status_code=204)


@app.get("/api/v1/chats", response_model=ChatList)
def list_chats(session: Session, patient_id: UUID | None = None,
               scope: Literal["all", "general"] = "all") -> ChatList:
    workspace = session.context.workspace.id
    if patient_id is not None:
        if scope == "general":
            raise HTTPException(status_code=422)
        require_patient(workspace, patient_id)
    return ChatList(items=chats.list(workspace, patient_id, scope == "general"))


def preview_sources(locale: str | None) -> list[SourceReference]:
    if not catalog.features.source_viewer:
        return []
    document = get_source(source_catalog, resolve_locale(catalog, locale), "workspace-guide")
    if document is None:
        return []
    return [
        SourceReference(source_id=document.id, page_number=document.pages[0].page_number, label=document.title)
    ]


@app.get("/api/v1/sources/{source_id}", response_model=SourceDocument)
def get_source_document(source_id: str, locale: str | None = None) -> SourceDocument:
    if not catalog.features.source_viewer:
        raise HTTPException(status_code=404)
    document = get_source(source_catalog, resolve_locale(catalog, locale), source_id)
    if document is None:
        raise HTTPException(status_code=404)
    return document


@app.post("/api/v1/chats", response_model=ChatDetail, status_code=201)
def create_chat(request: CreateChatRequest, session: Session) -> ChatDetail:
    translation = translation_for(catalog, request.locale)
    workspace = session.context.workspace.id
    patient = require_patient(workspace, request.patient_id) if request.patient_id else None
    if catalog.features.case_simulation and matches_case(request.first_message):
        return chats.create_case_conversation(workspace, request.first_message, translation.case_copy, patient)
    reply = translation.patient_mock_reply.format(name=patient.display_name) if patient else translation.mock_reply
    return chats.create(
        workspace, request.first_message, reply, translation.suggested_questions,
        preview_sources(request.locale), patient,
    )


@app.get("/api/v1/chats/{chat_id}", response_model=ChatDetail)
def get_chat(chat_id: UUID, session: Session) -> ChatDetail:
    chat = chats.get(session.context.workspace.id, chat_id)
    if chat is None:
        raise HTTPException(status_code=404)
    return chat


@app.post("/api/v1/chats/{chat_id}/case-reply", response_model=ChatDetail)
def revise_case_reply(chat_id: UUID, request: CaseReplyRequest, session: Session,
                      locale: str | None = None) -> ChatDetail:
    if not catalog.features.case_simulation:
        raise HTTPException(status_code=404)
    try:
        chat = chats.revise_case_reply(session.context.workspace.id, chat_id, request,
                                       translation_for(catalog, locale).case_copy)
    except ValueError as exc:
        return error_response(422, "invalid_case_answer", str(exc))
    if chat is None:
        raise HTTPException(status_code=404)
    return chat


@app.post("/api/v1/chats/{chat_id}/messages", response_model=ChatDetail)
def send_message(chat_id: UUID, request: SendMessageRequest, session: Session) -> ChatDetail:
    translation = translation_for(catalog, request.locale)
    current = chats.get(session.context.workspace.id, chat_id)
    if current is None:
        raise HTTPException(status_code=404)
    try:
        if current.simulation and catalog.features.case_simulation:
            chat = chats.append_case_conversation(session.context.workspace.id, chat_id, request.text, translation.case_copy)
        elif catalog.features.case_simulation and matches_case(request.text):
            chat = chats.begin_case_conversation(session.context.workspace.id, chat_id, request.text, translation.case_copy)
        else:
            reply = (translation.patient_mock_reply.format(name=current.patient.display_name)
                     if current.patient else translation.mock_reply)
            chat = chats.append(
                session.context.workspace.id, chat_id, request.text, reply, translation.suggested_questions,
                preview_sources(request.locale),
            )
    except ValueError as exc:
        return error_response(409, "case_answer_required", str(exc))
    if chat is None:
        raise HTTPException(status_code=404)
    return chat
