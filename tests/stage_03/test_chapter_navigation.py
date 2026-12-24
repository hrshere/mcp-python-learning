from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock

router = import_module("03_rag_pipeline.navigation.chapter_router")
adapter = import_module("03_rag_pipeline.vector_store.pinecone")


def test_map_has_first_batch_and_valid_page_ranges():
    """The local map covers chapters 1–78, including shared pages."""
    import json

    chapters = json.loads(router.MAP_PATH.read_text())
    assert [item["chapter"] for item in chapters] == list(range(1, 79))
    assert chapters[0]["start_page"] == 47
    assert chapters[-1]["end_page"] == 636
    assert all(item["start_page"] <= item["end_page"] for item in chapters)
    assert chapters[38]["start_page"] == chapters[39]["start_page"]


def test_title_matching_declines_ambiguous_results():
    """Avoid narrowing to arbitrary chapters when a term is too broad."""
    chapters = [{"chapter": i, "title": "Heart disease"} for i in range(1, 5)]
    assert router.select_chapters("heart", chapters) == []
    assert router.select_chapters("unrelated", chapters) == []


def test_navigation_keeps_global_matches_and_deduplicates():
    """A scoped search supplements global retrieval and merges duplicate IDs."""
    store = Mock()
    first = SimpleNamespace(id="a", score=0.9)
    second = SimpleNamespace(id="b", score=0.8)
    store.query.side_effect = [[first], [first, second]]
    assert router.search_with_navigation(store, "palpitations", [0.1]) == [first, second]
    assert store.query.call_count == 2
    assert store.query.call_args.kwargs["page_ranges"]


def test_navigation_failure_uses_global_results():
    """A scoped request failure does not discard a successful global search."""
    store = Mock()
    matches = [SimpleNamespace(id="a", score=0.9)]
    store.query.side_effect = [matches, TimeoutError()]
    assert router.search_with_navigation(store, "palpitations", [0.1]) == matches


def test_pinecone_queries_use_page_filters():
    """Translate multiple inclusive page ranges into a Pinecone filter."""
    index = Mock()
    index.query.return_value = SimpleNamespace(matches=[])
    store = adapter.PineconeVectorStore(index)
    assert store.query([0.1], 3, page_ranges=[(47, 54), (68, 73)]) == []
    index.query.assert_called_once_with(
        vector=[0.1], top_k=3, include_metadata=True,
        filter={"$or": [{"page": {"$gte": 47, "$lte": 54}}, {"page": {"$gte": 68, "$lte": 73}}]},
    )
