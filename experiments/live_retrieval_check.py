"""Small live retrieval check. Requires explicit --run-live; no generation calls."""

import argparse
import json
import os
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

from dotenv import load_dotenv

# Preliminary labels from reviewing the local text for the 50 confirmed IDs.
# These are incomplete, unreviewed relevance judgments, not clinical ground truth.
CASES = [
    ("Why record physical examination findings immediately?", ["page_48_chunk_1"]),
    ("When should a clinician document the results of an examination?", ["page_48_chunk_1"]),
    ("How can hospitals reduce central-line infections?", ["page_51_chunk_1"]),
    ("How can electronic medical records help reduce errors?", ["page_51_chunk_2", "page_51_chunk_3"]),
    ("How does new information change the differential diagnosis?", ["page_50_chunk_3"]),
    ("What are the limitations of clinical practice guidelines?", ["page_50_chunk_7", "page_50_chunk_8"]),
    ("Why is communication important during hospital handoffs?", ["page_49_chunk_10"]),
    ("How can a patient history help form a differential diagnosis?", ["page_47_chunk_10"]),
    ("What risks can follow investigation of an incidental abnormal finding?", ["page_49_chunk_3"]),
    ("What is the recommended treatment for malaria?", []),
    ("What insulin dose should a patient with diabetes receive?", []),
    ("What is the hospital parking fee?", []),
]

# Separate exploratory set, including questions with related vocabulary but
# missing requested specifics. Labels are provisional and not clinician-reviewed.
EXPANDED_CASES = [
    ("How often should the physical examination be repeated?", ["page_48_chunk_2"]),
    ("Why does putting a patient at ease matter when taking a history?", ["page_47_chunk_8"]),
    ("What information can family and social history contribute?", ["page_47_chunk_9"]),
    ("Why can apparently precise diagnostic tests be misleading?", ["page_48_chunk_4"]),
    ("What should be considered when repeating an unexpected abnormal lab result?", ["page_49_chunk_1"]),
    ("How are sensitivity and specificity used to describe a test?", ["page_50_chunk_5"]),
    ("Why might practice guidelines fail to fit an individual patient?", ["page_50_chunk_7"]),
    ("What characteristics can be used to stratify patients in precision medicine?", ["page_50_chunk_8"]),
    ("What subjective aspects of health can outcome assessments capture?", ["page_50_chunk_11"]),
    ("How can a medical home support transitions between care settings?", ["page_49_chunk_12"]),
    ("How can electronic ordering help prevent medication errors?", ["page_50_chunk_13", "page_51_chunk_2"]),
    ("What risks arise when clinicians copy earlier notes into new records?", ["page_51_chunk_4"]),
    ("How should incidental findings influence decisions about pursuing tests?", ["page_47_chunk_6", "page_49_chunk_3"]),
    ("Why examine a patient even when diagnostic tests are already available?", ["page_48_chunk_3"]),
    ("What role does clinical judgment play when evidence is limited?", ["page_50_chunk_4"]),
    ("Why is communication difficult in team-based care?", ["page_49_chunk_6"]),
    ("How many minutes should elapse between repeat physical examinations?", []),
    ("What exact interval in hours is recommended for repeating an abnormal lab test?", []),
    ("What concentration of antiseptic should be used for central-line insertion?", []),
    ("What is the numerical sensitivity of MRI for pulmonary embolism?", []),
    ("What sample size does the HCAHPS survey require?", []),
    ("What is the maximum permitted medication error rate per hospital?", []),
    ("How much does it cost to install an electronic medical record system?", []),
    ("Which specific antibiotic dose is recommended for central-line infection prevention?", []),
]


def metrics(rows: list[dict], threshold: float | None = None) -> dict:
    """Compute pooled labeled precision and question-level hit and rejection rates."""
    positives = negatives = hits = accepted_negatives = relevant = accepted = 0
    reciprocal_ranks = []
    for row in rows:
        labels = set(row["relevant_ids"])
        matches = [
            match for match in row["matches"][:3]
            if threshold is None or match["score"] >= threshold
        ]
        relevant += sum(match["id"] in labels for match in matches)
        accepted += len(matches)
        if labels:
            positives += 1
            rank = next((i for i, match in enumerate(matches, 1) if match["id"] in labels), None)
            hits += rank is not None
            reciprocal_ranks.append(1 / rank if rank else 0)
        else:
            negatives += 1
            accepted_negatives += bool(matches)
    return {
        "answerable": positives,
        "hit_at_3": hits / positives if positives else None,
        "mrr_at_3": sum(reciprocal_ranks) / positives if positives else None,
        "labeled_precision": relevant / accepted if accepted else None,
        "unsupported_acceptance": accepted_negatives / negatives if negatives else None,
        "accepted_passages": accepted,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-live", action="store_true", help="Make Gemini and Pinecone requests")
    parser.add_argument("--suite", choices=("baseline", "expanded"), default="baseline")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.run_live:
        parser.error("Pass --run-live to explicitly enable external requests.")
    load_dotenv()
    # Match the model and index used for the capped upload.
    os.environ.update({
        "AI_EMBEDDING_MODEL": "gemini-embedding-001",
        "AI_VECTOR_DIMENSION": "768",
        "AI_INDEX_NAME": "mcp-harrison-dev-embed001",
    })
    providers = import_module("03_rag_pipeline.ai_providers")
    stores = import_module("03_rag_pipeline.vector_store")
    embedder = providers.get_embedding_provider()
    store = stores.get_vector_store()
    rows = []
    cases = CASES if args.suite == "baseline" else EXPANDED_CASES
    for question, labels in cases:
        vector = embedder.embed(question)
        if len(vector) != 768:
            raise ValueError("Query embedding dimension does not match the uploaded index.")
        matches = store.query(vector=vector, top_k=3)
        rows.append({
            "question": question,
            "relevant_ids": labels,
            "matches": [
                {"id": match.id, "score": float(match.score), "page": match.metadata.get("page")}
                for match in matches
            ],
        })
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model": "gemini-embedding-001",
        "dimensions": 768,
        "index": "mcp-harrison-dev-embed001",
        "top_k": 3,
        "suite": args.suite,
        "notes": "Preliminary local labels, not clinician-reviewed. Scores are cosine similarity, not probabilities.",
        "baseline": metrics(rows),
        "threshold_sweep": [
            {"threshold": threshold, **metrics(rows, threshold)}
            for threshold in (0.3, 0.5, 0.6, 0.7, 0.8, 0.9)
        ],
        "cases": rows,
    }
    output = args.output or Path(
        "docs/harrison_retrieval_live_check.json" if args.suite == "baseline"
        else "docs/harrison_retrieval_expanded_check.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report["baseline"], indent=2))
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
