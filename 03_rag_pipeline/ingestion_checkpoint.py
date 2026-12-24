"""Local, atomic checkpoint for a single ingestion process."""

import json
import os
import tempfile
from math import isfinite
from pathlib import Path


class IngestionCheckpoint:
    """Keep confirmed IDs and prepared vectors so failed writes can be replayed."""

    def __init__(self, path: str, identity: str, chunk_ids: set[str], dimension: int):
        self.path = Path(path)
        self.identity = identity
        self.completed: set[str] = set()
        self.pending: dict[str, list[float]] = {}
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("version") != 1 or data.get("identity") != identity:
                raise ValueError("Checkpoint does not match this ingestion configuration.")
            completed = data.get("completed")
            pending = data.get("pending")
            if not isinstance(completed, list) or not all(isinstance(key, str) for key in completed):
                raise ValueError("Invalid checkpoint completed IDs.")
            if not isinstance(pending, dict):
                raise ValueError("Invalid checkpoint pending vectors.")
            self.completed = set(completed)
            if not self.completed <= chunk_ids or not set(pending) <= chunk_ids or self.completed & set(pending):
                raise ValueError("Invalid checkpoint chunk IDs.")
            for vector in pending.values():
                if not isinstance(vector, list) or len(vector) != dimension or not all(
                    type(value) in (int, float) and isfinite(value) for value in vector
                ):
                    raise ValueError("Invalid checkpoint vector.")
            self.pending = pending
        else:
            self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(dir=self.path.parent, prefix=".checkpoint-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump({
                    "version": 1, "identity": self.identity,
                    "completed": sorted(self.completed), "pending": self.pending,
                }, file, allow_nan=False)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def remember(self, chunk_id: str, vector: list[float]) -> None:
        self.pending[chunk_id] = vector
        self._save()

    def confirm(self, chunk_ids: list[str]) -> None:
        for chunk_id in chunk_ids:
            self.completed.add(chunk_id)
            self.pending.pop(chunk_id, None)
        self._save()
