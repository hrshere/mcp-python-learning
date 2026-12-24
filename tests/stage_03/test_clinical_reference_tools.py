"""Check that clinical suggestions require retrieved reference context."""

from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


server = import_module("03_rag_pipeline.clinical_mcp_server")


@pytest.mark.parametrize("tool_name", ["generate_emergency_differential", "suggest_triage_followup_questions"])
@pytest.mark.parametrize("failure", ["error", "no_matches"])
def test_suggestion_skips_generation_without_reference(monkeypatch, tool_name, failure):
    """A failed or empty search must never be used as medical evidence."""
    embedder = Mock()
    embedder.embed.return_value = [0.1, 0.2, 0.3]
    generator = Mock()
    store = Mock()
    if failure == "error":
        store.query.side_effect = RuntimeError("simulated failure")
    else:
        store.query.return_value = []

    monkeypatch.setattr(server, "get_embedding_provider", lambda: embedder)
    monkeypatch.setattr(server, "get_generation_provider", lambda: generator)
    monkeypatch.setattr(server, "get_vector_store", lambda: store)

    result = getattr(server, tool_name)("Synthetic intake")

    generator.generate.assert_not_called()
    assert "reference" in result.lower()


@pytest.mark.parametrize("tool_name", ["generate_emergency_differential", "suggest_triage_followup_questions"])
def test_suggestion_uses_retrieved_reference(monkeypatch, tool_name):
    """A usable passage still reaches generation for clinician review."""
    embedder = Mock()
    embedder.embed.return_value = [0.1, 0.2, 0.3]
    generator = Mock()
    generator.generate.return_value = "Synthetic draft"
    store = Mock()
    store.query.return_value = [
        SimpleNamespace(id="sample", score=0.9, metadata={"page": 2, "text": "Synthetic reference"})
    ]
    monkeypatch.setattr(server, "get_embedding_provider", lambda: embedder)
    monkeypatch.setattr(server, "get_generation_provider", lambda: generator)
    monkeypatch.setattr(server, "get_vector_store", lambda: store)

    result = getattr(server, tool_name)("Synthetic intake")

    assert result == "Synthetic draft"
    generator.generate.assert_called_once()
    assert "Synthetic reference" in generator.generate.call_args.args[0]


@pytest.mark.parametrize("tool_name", ["generate_emergency_differential", "suggest_triage_followup_questions"])
@pytest.mark.parametrize("failure", ["setup", "generation"])
def test_suggestion_reports_generation_failure_without_provider_details(monkeypatch, tool_name, failure):
    """A failed generation is clearly reported without exposing provider errors."""
    monkeypatch.setattr(server, "_query_harrison_knowledge", lambda _: "Synthetic reference")
    generator = Mock()
    if failure == "setup":
        factory = Mock(side_effect=RuntimeError("Sensitive provider details"))
    else:
        factory = Mock(return_value=generator)
        generator.generate.side_effect = RuntimeError("Sensitive provider details")
    monkeypatch.setattr(server, "get_generation_provider", factory)

    result = getattr(server, tool_name)("Synthetic intake")

    assert "error" in result.lower()
    assert "Sensitive provider details" not in result
    assert "Synthetic reference" in result
