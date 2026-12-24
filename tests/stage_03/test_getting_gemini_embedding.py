from importlib import import_module
from unittest.mock import MagicMock
import pytest

gemini = import_module("03_rag_pipeline.ai_providers.gemini")





def test_gemini_embedding_provider_returns_vector():
    client = MagicMock()
    client.models.embed_content.return_value.embeddings[0].values = [0.1, 0.2, 0.3]
    provider = gemini.GeminiEmbeddingProvider(client, "text-embedding-004")
    vector = provider.embed("some text")
    assert vector == [0.1, 0.2, 0.3]
    client.models.embed_content.assert_called_once_with(
        model="text-embedding-004",
        contents="some text"
    )


def test_gemini_embedding_provider_propagates_timeout():
    """A provider timeout remains visible to the caller."""
    client = MagicMock()
    client.models.embed_content.side_effect = TimeoutError("simulated timeout")
    provider = gemini.GeminiEmbeddingProvider(client, "test-model")

    with pytest.raises(TimeoutError, match="simulated timeout"):
        provider.embed("Synthetic text")


@pytest.mark.parametrize("embeddings", [None, []])
def test_gemini_embedding_provider_rejects_missing_embeddings(embeddings):
    """An empty embedding response raises a clear error."""
    client = MagicMock()
    client.models.embed_content.return_value.embeddings = embeddings
    provider = gemini.GeminiEmbeddingProvider(client, "test-model")

    with pytest.raises(ValueError, match="empty vector"):
        provider.embed("Synthetic text")


@pytest.mark.parametrize("values", [None, []])
def test_gemini_embedding_provider_rejects_empty_vector(values):
    """An embedding without values is not returned as a usable vector."""
    client = MagicMock()
    client.models.embed_content.return_value.embeddings[0].values = values
    provider = gemini.GeminiEmbeddingProvider(client, "test-model")

    with pytest.raises(ValueError, match="empty vector"):
        provider.embed("Synthetic text")


def test_gemini_embedding_provider_requests_configured_dimension():
    """The configured vector dimension is sent to Gemini."""
    client = MagicMock()
    client.models.embed_content.return_value.embeddings[0].values = [0.1, 0.2]
    provider = gemini.GeminiEmbeddingProvider(client, "test-model", output_dimension=2)

    assert provider.embed("Synthetic text") == [0.1, 0.2]
    client.models.embed_content.assert_called_once_with(
        model="test-model", contents="Synthetic text", config={"output_dimensionality": 2}
    )
