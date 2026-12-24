from experiments.retrieval_evaluation import Document, LocalRetriever, Question, evaluate

import pytest


def test_local_retriever_ranks_matching_document_first():
    """The lexical baseline ranks a matching document ahead of an unrelated one."""
    retriever = LocalRetriever([Document("A", "visit notes"), Document("B", "allergy history")])
    assert retriever.rank("allergy history")[0][0] == "B"


def test_evaluation_respects_k_and_inclusive_threshold():
    """Only top-k results at or above the cutoff count as accepted."""
    questions = [Question("answerable", frozenset({"A", "B"})), Question("unsupported", frozenset())]
    rankings = [[("A", 0.8), ("B", 0.7), ("C", 0.6)], [("C", 0.7)]]
    result = evaluate(questions, rankings, k=1, threshold=0.8)
    assert result == {
        "precision": 1.0, "recall": 0.5, "unsupported_acceptance": 0.0, "mean_passages": 0.5
    }


def test_evaluation_handles_no_accepted_results():
    """Recall is zero when evidence is missed and precision is undefined."""
    result = evaluate([Question("q", frozenset({"A"}))], [[("A", 0.2)]], 3, 0.9)
    assert result["precision"] is None
    assert result["recall"] == 0
    assert result["unsupported_acceptance"] is None


@pytest.mark.parametrize("k", [0, -1])
def test_evaluation_rejects_invalid_k(k):
    """A candidate count must be positive."""
    with pytest.raises(ValueError):
        evaluate([Question("q", frozenset())], [[]], k, None)


def test_evaluation_rejects_mismatched_rankings():
    """Each question needs its own ranking."""
    with pytest.raises(ValueError):
        evaluate([Question("q", frozenset())], [], 3, None)
