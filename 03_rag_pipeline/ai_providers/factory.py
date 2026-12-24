"""Select providers and models from environment configuration."""

import os

from .gemini import GeminiEmbeddingProvider, GeminiGenerationProvider
from .interfaces import EmbeddingProvider, GenerationProvider


def _gemini_client():
    # Import the SDK only when this provider is selected.
    from google import genai

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set")
    return genai.Client(api_key=api_key)


def get_vector_dimension() -> int:
    dimension = int(os.getenv("AI_VECTOR_DIMENSION", "768"))
    if dimension <= 0:
        raise ValueError("AI_VECTOR_DIMENSION must be positive")
    return dimension


def validate_embedding_configuration() -> None:
    provider = os.getenv("AI_EMBEDDING_PROVIDER", "gemini").lower()
    if provider != "gemini":
        raise ValueError(f"Unsupported embedding provider: {provider}")
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY not set")
    get_vector_dimension()


def get_embedding_provider() -> EmbeddingProvider:
    validate_embedding_configuration()
    # Preserve the existing index's model until it is explicitly migrated.
    model = os.getenv("AI_EMBEDDING_MODEL", "text-embedding-004")
    # Request an explicit output size only when the operator configures one.
    dimension = get_vector_dimension() if "AI_VECTOR_DIMENSION" in os.environ else None
    return GeminiEmbeddingProvider(_gemini_client(), model, dimension)


def get_generation_provider() -> GenerationProvider:
    provider = os.getenv("AI_GENERATION_PROVIDER", "gemini").lower()
    if provider != "gemini":
        raise ValueError(f"Unsupported generation provider: {provider}")
    model = os.getenv("AI_GENERATION_MODEL", "gemini-3.6-flash")
    return GeminiGenerationProvider(_gemini_client(), model)
