"""Explore the existing retrieval tool with synthetic service responses.

Run from the project root with: python -m experiments.clinical_reference_demo
No Gemini or Pinecone requests are made. All passages and vectors are invented.
"""

from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock, patch


server = import_module("03_rag_pipeline.clinical_mcp_server")
QUERY = "Where should a follow-up date be recorded?"
VECTOR = [0.1, 0.2, 0.3]


def run_scenario(label, matches=None, query_error=None):
    """Call the existing tool while replacing its two external clients."""
    embedder = Mock()
    embedder.embed.return_value = VECTOR
    store = Mock()
    store.query.return_value = matches or []
    if query_error:
        store.query.side_effect = query_error

    with (
        patch.object(server, "get_embedding_provider", return_value=embedder),
        patch.object(server, "get_vector_store", return_value=store),
    ):
        result = server.query_harrison_knowledge(QUERY)

    print(f"\n--- {label} ---")
    print("Embedding requested:", embedder.embed.call_args)
    print("Vector store queried:", store.query.call_args)
    print("Tool response:", result)


def main():
    print("SIMULATION ONLY: passages, vectors and citations are fictional.")
    sample = SimpleNamespace(
        score=0.91,
        metadata={"page": 1, "text": "Synthetic example: record the follow-up date in the visit note."},
    )
    run_scenario("Matching passage", matches=[sample])
    run_scenario("No matches")
    run_scenario("Vector store failure", query_error=RuntimeError("simulated connection failure"))


if __name__ == "__main__":
    main()
