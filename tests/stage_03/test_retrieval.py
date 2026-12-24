"""Exercise reference retrieval with synthetic provider responses only."""

from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


server = import_module("03_rag_pipeline.clinical_mcp_server")


@pytest.fixture
def providers(monkeypatch):
    embedder = Mock()
    embedder.embed.return_value = [0.1, 0.2, 0.3]
    store = Mock()
    store.query.return_value = []
    monkeypatch.setattr(server, "get_embedding_provider", Mock(return_value=embedder))
    monkeypatch.setattr(server, "get_vector_store", Mock(return_value=store))
    return embedder, store


def match(score=0.91, metadata=None):
    return SimpleNamespace(score=score, metadata=metadata)


def test_retrieval_formats_passages_and_queries_with_embedding(providers):
    """Pass the query vector to the store and preserve result order and citations."""
    embedder, store = providers
    store.query.return_value = [
        match(0.912345, {"page": 2, "text": "First synthetic passage"}),
        match(0.8, {"page": 5, "text": "Second synthetic passage"}),
    ]

    result = server._query_harrison_knowledge("Synthetic question")

    embedder.embed.assert_called_once_with("Synthetic question")
    store.query.assert_called_once_with(vector=[0.1, 0.2, 0.3], top_k=3)
    assert result == (
        "--- [Ref: Harrison's 20th Ed, Page 2 | Relevance Score: 0.9123] ---\n"
        "First synthetic passage\n\n"
        "--- [Ref: Harrison's 20th Ed, Page 5 | Relevance Score: 0.8] ---\n"
        "Second synthetic passage"
    )


def test_retrieval_can_opt_into_chapter_navigation(providers, monkeypatch):
    """The MCP retrieval path uses navigation only when explicitly enabled."""
    _, store = providers
    monkeypatch.setenv("HARRISON_CHAPTER_ROUTING", "true")
    navigation = Mock(return_value=[match(0.9, {"page": 54, "text": "Synthetic passage"})])
    monkeypatch.setattr(server, "search_with_navigation", navigation)
    assert "Synthetic passage" in server._query_harrison_knowledge("Synthetic query")
    navigation.assert_called_once_with(store, "Synthetic query", [0.1, 0.2, 0.3], top_k=3)
    store.query.assert_not_called()


def test_retrieval_raises_when_no_matches(providers):
    """Report an empty search as unavailable."""
    with pytest.raises(server.ReferenceUnavailableError, match="No matching"):
        server._query_harrison_knowledge("Synthetic question")


def test_retrieval_skips_blank_passages_and_defaults_missing_page(providers):
    """Keep usable text when other matches are blank or lack a page."""
    _, store = providers
    store.query.return_value = [
        match(0.95, {"page": 1, "text": "  "}),
        match(0.8, {"text": "Usable synthetic passage"}),
    ]

    result = server._query_harrison_knowledge("Synthetic question")

    assert "Page Unknown" in result
    assert "Usable synthetic passage" in result
    assert "Page 1" not in result


@pytest.mark.parametrize("metadata", [None, {}, {"text": None}, {"text": 123}, {"text": "  "}])
def test_retrieval_rejects_unusable_metadata(providers, metadata):
    """Malformed or blank text must not become reference evidence."""
    _, store = providers
    store.query.return_value = [match(metadata=metadata)]

    with pytest.raises(server.ReferenceUnavailableError, match="No matching"):
        server._query_harrison_knowledge("Synthetic question")


@pytest.mark.parametrize("score", [None, "invalid", float("nan"), float("inf")])
def test_retrieval_skips_invalid_scores(providers, score):
    """Invalid scores must not be displayed as reference evidence."""
    _, store = providers
    store.query.return_value = [match(score, {"text": "Synthetic passage"})]

    with pytest.raises(server.ReferenceUnavailableError, match="No matching"):
        server._query_harrison_knowledge("Synthetic question")


@pytest.mark.parametrize("query", ["", "  \n"])
def test_retrieval_rejects_blank_queries_before_calling_providers(providers, query):
    """Blank questions should not make external requests."""
    embedder, store = providers

    with pytest.raises(server.ReferenceUnavailableError, match="blank"):
        server._query_harrison_knowledge(query)

    server.get_embedding_provider.assert_not_called()
    server.get_vector_store.assert_not_called()
    embedder.embed.assert_not_called()
    store.query.assert_not_called()


@pytest.mark.parametrize("failure", [ConnectionError, TimeoutError, RuntimeError])
@pytest.mark.parametrize("service", ["embedding", "store"])
def test_retrieval_wraps_provider_failures(providers, service, failure):
    """Expose a stable retrieval error while preserving the provider cause."""
    embedder, store = providers
    error = failure("Simulated failure")
    if service == "embedding":
        embedder.embed.side_effect = error
    else:
        store.query.side_effect = error

    with pytest.raises(server.ReferenceUnavailableError, match="retrieval failed") as exc:
        server._query_harrison_knowledge("Synthetic question")

    assert exc.value.__cause__ is error
    if service == "embedding":
        store.query.assert_not_called()


@pytest.mark.parametrize("factory", ["get_embedding_provider", "get_vector_store"])
def test_retrieval_wraps_configuration_failures(providers, factory):
    """Provider setup errors also become retrieval errors."""
    error = ValueError("Missing configuration")
    getattr(server, factory).side_effect = error

    with pytest.raises(server.ReferenceUnavailableError, match="retrieval failed") as exc:
        server._query_harrison_knowledge("Synthetic question")

    assert exc.value.__cause__ is error


def test_public_tool_returns_safe_message_on_failure(providers):
    """The MCP tool does not expose provider exception details."""
    _, store = providers
    store.query.side_effect = RuntimeError("Sensitive provider details")

    assert server.query_harrison_knowledge("Synthetic question") == "Reference retrieval failed."


def test_retrieval_keeps_valid_matches_when_others_are_malformed(providers):
    """One malformed match must not discard valid reference passages."""
    _, store = providers
    store.query.return_value = [
        match(0.9, None),
        match(0.8, {"page": 7, "text": "Valid synthetic passage"}),
        match(float("nan"), {"text": "Invalid score"}),
    ]

    result = server._query_harrison_knowledge("Synthetic question")

    assert "Valid synthetic passage" in result
    assert "Invalid score" not in result


def test_retrieval_currently_returns_low_scoring_matches(providers):
    """Document the current lack of a relevance cutoff pending evaluation."""
    _, store = providers
    store.query.return_value = [match(0.01, {"page": 1, "text": "Low-score synthetic passage"})]

    result = server._query_harrison_knowledge("Synthetic question")

    assert "Low-score synthetic passage" in result


@pytest.mark.parametrize("vector", [None, [], [float("nan")], [float("inf")], ["invalid"]])
def test_retrieval_does_not_search_with_invalid_embedding(providers, vector):
    """Reject unusable embeddings before querying the vector store."""
    embedder, store = providers
    embedder.embed.return_value = vector

    with pytest.raises(server.ReferenceUnavailableError, match="retrieval failed"):
        server._query_harrison_knowledge("Synthetic question")

    store.query.assert_not_called()


def test_public_tool_reports_no_matches(providers):
    """Expose the no-match message through the public MCP tool."""
    assert server.query_harrison_knowledge("Synthetic question") == "No matching reference passages found."
