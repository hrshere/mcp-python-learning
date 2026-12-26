"""Local demonstration API for the clinical workspace."""

import os
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import load_catalog, resolve_locale, translation_for, ui_config
from .models import (
    ChatDetail,
    ChatList,
    CreateChatRequest,
    ErrorBody,
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    SendMessageRequest,
    SourceDocument,
    SourceReference,
    UIConfig,
)
from .repository import InMemoryChats
from .sources import get_source, load_sources

catalog = load_catalog()
source_catalog = load_sources()
chats = InMemoryChats()
errors = {404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}}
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
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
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


@app.get("/api/v1/chats", response_model=ChatList)
def list_chats() -> ChatList:
    return ChatList(items=chats.list())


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
def create_chat(request: CreateChatRequest) -> ChatDetail:
    translation = translation_for(catalog, request.locale)
    return chats.create(
        request.first_message, translation.mock_reply, translation.suggested_questions,
        preview_sources(request.locale),
    )


@app.get("/api/v1/chats/{chat_id}", response_model=ChatDetail)
def get_chat(chat_id: UUID) -> ChatDetail:
    chat = chats.get(chat_id)
    if chat is None:
        raise HTTPException(status_code=404)
    return chat


@app.post("/api/v1/chats/{chat_id}/messages", response_model=ChatDetail)
def send_message(chat_id: UUID, request: SendMessageRequest) -> ChatDetail:
    translation = translation_for(catalog, request.locale)
    chat = chats.append(
        chat_id, request.text, translation.mock_reply, translation.suggested_questions,
        preview_sources(request.locale),
    )
    if chat is None:
        raise HTTPException(status_code=404)
    return chat
