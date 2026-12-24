"""Vector storage contracts and configured adapters."""

from .factory import get_vector_store, get_vector_store_manager, validate_vector_store_configuration
from .interfaces import VectorMatch, VectorRecord, VectorStore, VectorStoreManager

__all__ = [
    "VectorMatch",
    "VectorRecord",
    "VectorStore",
    "VectorStoreManager",
    "get_vector_store",
    "get_vector_store_manager",
    "validate_vector_store_configuration",
]
