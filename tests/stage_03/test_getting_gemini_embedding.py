from importlib import import_module
from unittest.mock import MagicMock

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
