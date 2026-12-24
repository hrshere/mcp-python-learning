"""Verify the experiment's gate and error paths without external services."""

from types import SimpleNamespace
from unittest.mock import Mock

from experiments.grounded_draft_check import (
    GENERATION_FAILED, INSUFFICIENT, SEARCH_FAILED, run_case,
)


def dependencies():
    embedder = Mock()
    embedder.embed.return_value = [0.1] * 768
    store = Mock()
    store.query.return_value = [SimpleNamespace(
        id="known", score=0.91, metadata={"page": 12, "text": "Synthetic reference."}
    )]
    generator = Mock()
    generator.generate.return_value = "Synthetic draft [PDF p. 12]"
    return embedder, store, generator, Mock(return_value=generator)


def test_supported_case_requests_cited_draft():
    """A labeled match supplies the reference and its page to the generator."""
    embedder, store, generator, factory = dependencies()
    row = run_case("Question", ["known"], embedder, store, factory)
    assert row["status"] == "draft" and row["citations_valid"]
    assert row["generation_calls"] == 1
    assert "[PDF p. 12]" in generator.generate.call_args.args[0]
    assert "Synthetic reference." in generator.generate.call_args.args[0]


def test_unsupported_case_skips_generation_even_with_high_score():
    """A high similarity score alone cannot override the fixture gate."""
    embedder, store, generator, factory = dependencies()
    row = run_case("Question", [], embedder, store, factory)
    assert row["status"] == "insufficient_evidence"
    assert row["response"] == INSUFFICIENT and row["generation_calls"] == 0
    factory.assert_not_called()
    generator.generate.assert_not_called()


def test_search_failure_is_distinct_from_insufficient_evidence():
    """A search outage returns a technical message without generation."""
    embedder, store, _, factory = dependencies()
    store.query.side_effect = TimeoutError()
    row = run_case("Question", ["known"], embedder, store, factory)
    assert row["status"] == "search_failed" and row["response"] == SEARCH_FAILED
    factory.assert_not_called()


def test_embedding_failure_is_a_search_failure():
    """An embedding outage never reaches the vector store or generator."""
    embedder, store, _, factory = dependencies()
    embedder.embed.side_effect = TimeoutError()
    row = run_case("Question", ["known"], embedder, store, factory)
    assert row["status"] == "search_failed"
    store.query.assert_not_called()
    factory.assert_not_called()


def test_generation_failure_has_its_own_message():
    """A generation outage differs from a retrieval failure or missing evidence."""
    embedder, store, generator, factory = dependencies()
    generator.generate.side_effect = TimeoutError()
    row = run_case("Question", ["known"], embedder, store, factory)
    assert row["status"] == "generation_failed" and row["response"] == GENERATION_FAILED
    assert row["generation_calls"] == 1


def test_unrecognized_citation_is_flagged():
    """A page absent from the supplied context is flagged for review."""
    embedder, store, generator, factory = dependencies()
    generator.generate.return_value = "Draft [PDF p. 99]"
    row = run_case("Question", ["known"], embedder, store, factory)
    assert not row["citations_valid"]
