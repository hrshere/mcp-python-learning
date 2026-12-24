"""Test the Gemini generation adapter without live API calls."""

from importlib import import_module
from unittest.mock import Mock

import pytest

gemini = import_module("03_rag_pipeline.ai_providers.gemini")


def test_gemini_generation_returns_text():
    """Return generated text and pass the configured model and prompt."""
    client = Mock()
    client.models.generate_content.return_value.text = "Synthetic draft"
    provider = gemini.GeminiGenerationProvider(client, "test-model")

    assert provider.generate("Synthetic prompt") == "Synthetic draft"
    client.models.generate_content.assert_called_once_with(model="test-model", contents="Synthetic prompt")


@pytest.mark.parametrize("text", [None, ""])
def test_gemini_generation_rejects_empty_response(text):
    """An empty response raises a clear error."""
    client = Mock()
    client.models.generate_content.return_value.text = text
    provider = gemini.GeminiGenerationProvider(client, "test-model")

    with pytest.raises(ValueError, match="no text"):
        provider.generate("Synthetic prompt")


def test_gemini_generation_propagates_timeout():
    """A generation timeout reaches the calling workflow."""
    client = Mock()
    client.models.generate_content.side_effect = TimeoutError("simulated timeout")
    provider = gemini.GeminiGenerationProvider(client, "test-model")

    with pytest.raises(TimeoutError, match="simulated timeout"):
        provider.generate("Synthetic prompt")
