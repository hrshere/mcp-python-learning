from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

adapter = import_module("03_rag_pipeline.vector_store.pinecone")
types = import_module("03_rag_pipeline.vector_store.interfaces")


def test_upsert_converts_records_to_pinecone_format():
    """Verify that vector records are converted to Pinecone's expected format."""
    # Arrange
    index = Mock()
    store = adapter.PineconeVectorStore(index)
    record = types.VectorRecord(
        id="test-1",
        values=[0.1, 0.2, 0.3],
        metadata={"text": "Example passage"},
    )

    # Act
    store.upsert([record])

    # Assert
    index.upsert.assert_called_once_with(
        vectors=[
            {
                "id": "test-1",
                "values": [0.1, 0.2, 0.3],
                "metadata": {"text": "Example passage"},
            }
        ]
    )


def test_upsert_skips_empty_records():
    """Verify that an empty record list does not trigger a Pinecone call."""
    index = Mock()
    store = adapter.PineconeVectorStore(index)

    store.upsert([])

    index.upsert.assert_not_called()


def test_query_converts_pinecone_matches():
    """Verify that Pinecone results become VectorMatch objects."""
    index = Mock()
    index.query.return_value = SimpleNamespace(
        matches=[SimpleNamespace(id="test-1", score=0.9, metadata={"text": "Example passage"})]
    )
    store = adapter.PineconeVectorStore(index)
    vector = [0.1, 0.2, 0.3]
    expected = [types.VectorMatch(id="test-1", score=0.9, metadata={"text": "Example passage"})]

    result = store.query(vector, top_k=3)

    assert result == expected
    index.query.assert_called_once_with(vector=vector, top_k=3, include_metadata=True)


def test_query_returns_empty_list_when_no_matches():
    """Verify that an empty Pinecone response returns an empty list."""
    index = Mock()
    index.query.return_value = SimpleNamespace(matches=[])
    store = adapter.PineconeVectorStore(index)

    result = store.query([0.1], top_k=3)

    assert result == []


def test_query_handles_missing_metadata():
    """Verify that null metadata becomes an empty dictionary."""
    index = Mock()
    index.query.return_value = SimpleNamespace(
        matches=[SimpleNamespace(id="test-1", score=0.8, metadata=None)]
    )
    store = adapter.PineconeVectorStore(index)

    result = store.query([0.1], top_k=1)

    assert result == [types.VectorMatch(id="test-1", score=0.8, metadata={})]


def test_ensure_index_creates_missing_index(monkeypatch):
    """Verify that a missing index is created with the configured dimension."""
    spec = Mock()
    monkeypatch.setattr("pinecone.ServerlessSpec", spec)
    client = Mock()
    client.list_indexes.return_value = []
    client.create_index.return_value = SimpleNamespace(dimension=3)
    manager = adapter.PineconeIndexManager(client, "test-index", "aws", "us-east-1")

    manager.ensure_index(3)

    spec.assert_called_once_with(cloud="aws", region="us-east-1")
    client.create_index.assert_called_once_with(
        name="test-index", dimension=3, metric="cosine", spec=spec.return_value, timeout=60
    )


def test_ensure_index_reuses_existing_index():
    """Verify that a compatible index is not recreated."""
    client = Mock()
    client.list_indexes.return_value = [SimpleNamespace(name="test-index")]
    client.describe_index.return_value = SimpleNamespace(dimension=3)
    manager = adapter.PineconeIndexManager(client, "test-index", "aws", "us-east-1")

    manager.ensure_index(3)

    client.describe_index.assert_called_once_with("test-index")
    client.create_index.assert_not_called()


def test_ensure_index_rejects_dimension_mismatch():
    """Verify that an existing index with a different dimension is rejected."""
    client = Mock()
    client.list_indexes.return_value = [SimpleNamespace(name="test-index")]
    client.describe_index.return_value = SimpleNamespace(dimension=4)
    manager = adapter.PineconeIndexManager(client, "test-index", "aws", "us-east-1")

    with pytest.raises(ValueError, match="dimension"):
        manager.ensure_index(3)

    client.create_index.assert_not_called()


@pytest.mark.parametrize("error", [ConnectionError, TimeoutError])
def test_upsert_propagates_network_errors(error):
    """Verify that network errors and timeouts reach the caller during upsert."""
    index = Mock()
    index.upsert.side_effect = error("Simulated failure")
    store = adapter.PineconeVectorStore(index)
    record = types.VectorRecord(id="test-1", values=[0.1], metadata={})

    with pytest.raises(error, match="Simulated failure"):
        store.upsert([record])

    index.upsert.assert_called_once()


@pytest.mark.parametrize("error", [ConnectionError, TimeoutError, RuntimeError])
def test_query_propagates_store_errors(error):
    """Verify that simulated network, timeout and server errors reach the caller."""
    index = Mock()
    index.query.side_effect = error("Simulated failure")
    store = adapter.PineconeVectorStore(index)

    with pytest.raises(error, match="Simulated failure"):
        store.query([0.1], top_k=1)

    index.query.assert_called_once()


def test_ensure_index_propagates_creation_error():
    """Verify that index creation failures reach the caller."""
    client = Mock()
    client.list_indexes.return_value = []
    client.create_index.side_effect = RuntimeError("Simulated creation failure")
    manager = adapter.PineconeIndexManager(client, "test-index", "aws", "us-east-1")

    with pytest.raises(RuntimeError, match="Simulated creation failure"):
        manager.ensure_index(3)

    client.create_index.assert_called_once()
