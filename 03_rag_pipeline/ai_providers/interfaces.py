"""Provider contracts used by the application. Errors propagate to callers."""

from typing import Protocol


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]:
        """Return a vector for the supplied text."""
        ...


class GenerationProvider(Protocol):
    def generate(self, prompt: str) -> str:
        """Return text generated from the supplied prompt."""
        ...
