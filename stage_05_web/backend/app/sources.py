"""Fictional, localized source documents for the workspace preview."""

import json
from pathlib import Path

from pydantic import TypeAdapter

from .models import Locale, SourceDocument

SourceCatalog = dict[Locale, dict[str, SourceDocument]]


def load_sources() -> SourceCatalog:
    path = Path(__file__).parent / "data" / "source_catalog.json"
    sources = TypeAdapter(SourceCatalog).validate_python(json.loads(path.read_text(encoding="utf-8")))
    for documents in sources.values():
        for source_id, document in documents.items():
            if source_id != document.id or not document.pages:
                raise ValueError("Source IDs must match and documents must contain pages")
            numbers = [page.page_number for page in document.pages]
            if len(numbers) != len(set(numbers)):
                raise ValueError("Source page numbers must be unique")
    return sources


def get_source(sources: SourceCatalog, locale: Locale, source_id: str) -> SourceDocument | None:
    return sources.get(locale, {}).get(source_id)
