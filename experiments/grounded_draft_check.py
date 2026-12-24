"""Small end-to-end RAG experiment with an explicit, fixture-only evidence gate.

The gate uses pre-labeled passage IDs. It cannot assess arbitrary questions and
must never be used as a clinical relevance rule. No live calls occur on import.
"""

import argparse
import json
import os
import re
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv

CASES = [
    ("Why record physical examination findings immediately?", ["page_48_chunk_1"]),
    ("How can hospitals reduce central-line infections?", ["page_51_chunk_1"]),
    ("How does new information change the differential diagnosis?", ["page_50_chunk_3"]),
    ("What exact interval in hours is recommended for repeating an abnormal lab test?", []),
    ("How much does it cost to install an electronic medical record system?", []),
]
INSUFFICIENT = "I couldn't find sufficient supporting evidence in the available references. Please consult another approved reference."
SEARCH_FAILED = "Reference search is unavailable. Please try again later."
GENERATION_FAILED = "Draft generation is unavailable. Please try again later."


def run_case(question, relevant_ids, embedder, store, generator_factory):
    """Run one case with a test-only label oracle and separate failure outcomes."""
    started = perf_counter()
    row = {"question": question, "relevant_ids": relevant_ids, "generation_calls": 0}
    try:
        vector = embedder.embed(question)
        if len(vector) != 768:
            raise ValueError("Unexpected embedding dimension")
        matches = store.query(vector=vector, top_k=3)
        row["matches"] = [
            {"id": m.id, "score": float(m.score), "page": m.metadata.get("page")}
            for m in matches
        ]
        selected = [m for m in matches if m.id in relevant_ids
                    and isinstance(m.metadata.get("text"), str)
                    and m.metadata["text"].strip()
                    and isinstance(m.metadata.get("page"), int)]
    except Exception:
        row.update(status="search_failed", response=SEARCH_FAILED)
    else:
        if not selected:
            row.update(status="insufficient_evidence", response=INSUFFICIENT)
        else:
            pages = sorted({m.metadata["page"] for m in selected})
            passages = "\n\n".join(
                f"[PDF p. {m.metadata['page']}]\n{m.metadata['text']}" for m in selected
            )
            prompt = (
                "This is a nonclinical retrieval experiment. Answer the question using only "
                "the supplied passages. Paraphrase concisely, cite each factual claim with "
                "the exact PDF page label, and state any limitation. Do not invent facts, "
                "give patient-specific advice, or quote long passages.\n\n"
                f"Question: {question}\n\nPassages:\n{passages}"
            )
            try:
                generator = generator_factory()
                row["generation_calls"] += 1
                response = generator.generate(prompt)
                cited = {int(p) for p in re.findall(r"\[PDF p\. (\d+)\]", response)}
                row.update(status="draft", response=response, supplied_pages=pages,
                           citation_pages=sorted(cited),
                           citations_valid=bool(cited) and cited.issubset(pages))
            except Exception:
                row.update(status="generation_failed", response=GENERATION_FAILED)
    row["elapsed_ms"] = round((perf_counter() - started) * 1000, 1)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-live", action="store_true")
    parser.add_argument("--case", type=int, choices=range(1, len(CASES) + 1), required=True,
                        help="Run exactly one case, numbered from 1")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.run_live:
        parser.error("Pass --run-live to enable Gemini and Pinecone requests.")
    load_dotenv()
    os.environ.update({
        "AI_EMBEDDING_MODEL": "gemini-embedding-001", "AI_VECTOR_DIMENSION": "768",
        "AI_INDEX_NAME": "mcp-harrison-dev-embed001", "AI_GENERATION_MODEL": "gemini-3.5-flash-lite",
    })
    providers = import_module("03_rag_pipeline.ai_providers")
    stores = import_module("03_rag_pipeline.vector_store")
    embedder, store = providers.get_embedding_provider(), stores.get_vector_store()
    question, ids = CASES[args.case - 1]
    row = run_case(question, ids, embedder, store, providers.get_generation_provider)
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "embedding_model": "gemini-embedding-001", "generation_model": "gemini-3.5-flash-lite",
        "index": "mcp-harrison-dev-embed001", "top_k": 3,
        "gate": "Test-only oracle using provisional passage ID labels; not a clinical rule.",
        "limitations": "Citation labels are checked mechanically. Claim support requires human review.",
        "case_number": args.case, "cases": [row],
    }
    output = args.output or Path(f"docs/grounded_draft_case_{args.case}.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Saved {output}; status: {row['status']}")


if __name__ == "__main__":
    main()
