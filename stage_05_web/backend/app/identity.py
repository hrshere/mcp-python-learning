"""Local demo identities and revocable, expiring in-memory sessions."""

import secrets
from dataclasses import dataclass
from threading import Lock
from time import monotonic

from .models import Doctor, SessionContext, Workspace

DEMO_IDENTITIES = (
    SessionContext(
        doctor=Doctor(id="doctor-mira", display_name="Dr. Mira Shah"),
        workspace=Workspace(id="workspace-mira", name="Mira's personal workspace"),
    ),
    SessionContext(
        doctor=Doctor(id="doctor-arjun", display_name="Dr. Arjun Mehta"),
        workspace=Workspace(id="workspace-arjun", name="Arjun's personal workspace"),
    ),
)
SESSION_SECONDS = 8 * 60 * 60


@dataclass(frozen=True)
class ActiveSession:
    token: str
    context: SessionContext


class DemoSessions:
    def __init__(self) -> None:
        self._sessions: dict[str, tuple[SessionContext, float]] = {}
        self._lock = Lock()

    def doctors(self) -> list[Doctor]:
        return [identity.doctor.model_copy(deep=True) for identity in DEMO_IDENTITIES]

    def create(self, doctor_id: str) -> ActiveSession | None:
        identity = next((item for item in DEMO_IDENTITIES if item.doctor.id == doctor_id), None)
        if identity is None:
            return None
        token = secrets.token_urlsafe(32)
        context = identity.model_copy(deep=True)
        with self._lock:
            self._sessions[token] = (context, monotonic() + SESSION_SECONDS)
        return ActiveSession(token, context.model_copy(deep=True))

    def resolve(self, token: str) -> ActiveSession | None:
        with self._lock:
            stored = self._sessions.get(token)
            if stored is None:
                return None
            context, expires_at = stored
            if monotonic() >= expires_at:
                del self._sessions[token]
                return None
            return ActiveSession(token, context.model_copy(deep=True))

    def revoke(self, token: str) -> None:
        with self._lock:
            self._sessions.pop(token, None)
