"""Select the vector store and its index manager from configuration."""

import os

from .interfaces import VectorStore, VectorStoreManager
from .pinecone import PineconeIndexManager, PineconeVectorStore


def validate_vector_store_configuration() -> None:
    provider = os.getenv("VECTOR_STORE_PROVIDER", "pinecone").lower()
    if provider != "pinecone":
        raise ValueError(f"Unsupported vector store provider: {provider}")
    if not os.getenv("PINECONE_API_KEY"):
        raise ValueError("PINECONE_API_KEY not set")


def _pinecone_client():
    validate_vector_store_configuration()
    from pinecone import Pinecone

    return Pinecone(api_key=os.environ["PINECONE_API_KEY"])


def _index_name() -> str:
    return os.getenv("AI_INDEX_NAME", "mcp-clinical-harrison")


def get_vector_store() -> VectorStore:
    client = _pinecone_client()
    return PineconeVectorStore(client.Index(_index_name()))


def get_vector_store_manager() -> VectorStoreManager:
    return PineconeIndexManager(
        _pinecone_client(),
        _index_name(),
        os.getenv("PINECONE_CLOUD", "aws"),
        os.getenv("PINECONE_REGION", "us-east-1"),
    )
