"""Workspace scoped, process local registry for fictional patients."""

from datetime import datetime, timezone
from threading import Lock
from uuid import UUID, uuid4

from .models import Patient, PatientCreate


class DuplicatePatientNumber(ValueError):
    pass


class InMemoryPatients:
    def __init__(self) -> None:
        self._patients: dict[str, dict[UUID, Patient]] = {}
        self._lock = Lock()

    def list(self, workspace_id: str, query: str | None = None) -> list[Patient]:
        term = (query or "").strip().casefold()
        with self._lock:
            records = self._patients.get(workspace_id, {}).values()
            return [
                patient.model_copy(deep=True)
                for patient in sorted(records, key=lambda item: item.created_at, reverse=True)
                if not term or term in patient.display_name.casefold()
                or term in patient.local_patient_number.casefold()
            ]

    def create(self, workspace_id: str, request: PatientCreate) -> Patient:
        with self._lock:
            records = self._patients.setdefault(workspace_id, {})
            number = request.local_patient_number.casefold()
            if any(patient.local_patient_number.casefold() == number for patient in records.values()):
                raise DuplicatePatientNumber()
            patient = Patient(**request.model_dump(), id=uuid4(), created_at=datetime.now(timezone.utc))
            records[patient.id] = patient
            return patient.model_copy(deep=True)

    def get(self, workspace_id: str, patient_id: UUID) -> Patient | None:
        with self._lock:
            patient = self._patients.get(workspace_id, {}).get(patient_id)
            return patient.model_copy(deep=True) if patient else None
