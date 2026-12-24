"""Application types and contracts for vector storage."""

from dataclasses import dataclass
from typing import Any, Protocol, Sequence


@dataclass
class VectorRecord:
    id: str
    values: list[float]
    metadata: dict[str, Any]


@dataclass
class VectorMatch:
    id: str
    score: float
    metadata: dict[str, Any]


class VectorStore(Protocol):
    def upsert(self, records: Sequence[VectorRecord]) -> None:
        """Insert or replace records by ID."""
        ...

    def query(
        self, vector: list[float], top_k: int, page_ranges: list[tuple[int, int]] | None = None
    ) -> list[VectorMatch]:
        """Return the closest matches with their metadata and scores."""
        ...


class VectorStoreManager(Protocol):
    def ensure_index(self, dimension: int) -> None:
        """Create the configured index if it does not exist."""
        ...
