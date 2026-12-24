"""Experimental chapter routing with a collection-wide fallback."""

import json
import logging
import re
from pathlib import Path

MAP_PATH = Path(__file__).with_name("harrison_chapters.json")
STOP_WORDS = {
    "the", "and", "for", "with", "from", "of", "in", "to", "a", "an",
    "on", "or", "is", "what", "how", "patient", "approach",
}


def _terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP_WORDS


def select_chapters(query: str, chapters: list[dict], limit: int = 3) -> list[dict]:
    """Select title matches; decline ambiguous ties at the cutoff."""
    if limit < 1:
        raise ValueError("limit must be positive")
    terms = _terms(query)
    ranked = sorted(
        ((len(terms & _terms(chapter["title"])), chapter) for chapter in chapters),
        key=lambda item: (-item[0], item[1]["chapter"]),
    )
    ranked = [item for item in ranked if item[0] > 0]
    if len(ranked) > limit and ranked[limit - 1][0] == ranked[limit][0]:
        return []
    return [chapter for _, chapter in ranked[:limit]]


def search_with_navigation(store, query: str, vector: list[float], top_k: int = 3):
    """Keep global results and add scoped candidates when titles match."""
    global_matches = store.query(vector=vector, top_k=top_k)
    try:
        chapters = json.loads(MAP_PATH.read_text(encoding="utf-8"))
        selected = select_chapters(query, chapters)
        if not selected:
            return global_matches
        ranges = [(chapter["start_page"], chapter["end_page"]) for chapter in selected]
        scoped = store.query(vector=vector, top_k=top_k, page_ranges=ranges)
    except Exception:
        logging.getLogger(__name__).warning("Chapter navigation unavailable; using global results.")
        return global_matches

    matches = {}
    for match in [*global_matches, *scoped]:
        if match.id not in matches or match.score > matches[match.id].score:
            matches[match.id] = match
    return sorted(matches.values(), key=lambda match: match.score, reverse=True)[:top_k]
