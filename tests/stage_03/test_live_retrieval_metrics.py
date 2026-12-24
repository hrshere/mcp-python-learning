from experiments.live_retrieval_check import metrics


def test_metrics_count_rank_and_unsupported_acceptance():
    """A second-ranked hit and an unsupported result affect separate metrics."""
    rows = [
        {"relevant_ids": ["b"], "matches": [{"id": "a", "score": 0.8}, {"id": "b", "score": 0.7}]},
        {"relevant_ids": [], "matches": [{"id": "c", "score": 0.5}]},
    ]
    baseline = metrics(rows)
    assert baseline["hit_at_3"] == 1
    assert baseline["mrr_at_3"] == 0.5
    assert baseline["labeled_precision"] == 1 / 3
    assert baseline["unsupported_acceptance"] == 1
    filtered = metrics(rows, 0.6)
    assert filtered["hit_at_3"] == 1
    assert filtered["unsupported_acceptance"] == 0
