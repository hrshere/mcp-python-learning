"""Generate one diagnostic draft from a known local passage, bypassing search.

This tests generation with supplied evidence. It does not test retrieval quality.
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-live", action="store_true")
    parser.add_argument("--model", default="gemini-3.5-flash-lite")
    args = parser.parse_args()
    if not args.run_live:
        parser.error("Pass --run-live to send the selected passage to Gemini.")
    load_dotenv()
    os.environ["AI_GENERATION_MODEL"] = args.model
    ingest = import_module("03_rag_pipeline.ingest_harrison")
    providers = import_module("03_rag_pipeline.ai_providers")
    from pypdf import PdfReader

    page_text = PdfReader(ingest.PDF_PATH).pages[47].extract_text()
    passage = ingest.chunk_text(page_text)[0]
    question = "Why record physical examination findings immediately?"
    prompt = (
        "This is a nonclinical generation experiment. Answer the question concisely "
        "using only the supplied passage. Paraphrase and cite the exact page label "
        "[PDF p. 48]. Do not invent facts or give patient-specific advice.\n\n"
        f"Question: {question}\n\n[PDF p. 48]\n{passage}"
    )
    started = perf_counter()
    try:
        response = providers.get_generation_provider().generate(prompt)
        error = None
    except Exception as exc:
        response = ""
        error = {"type": type(exc).__name__, "code": getattr(exc, "code", None)}
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "question": question, "source_id": "page_48_chunk_1", "source_pdf_page": 48,
        "generation_model": args.model, "generation_calls": 1, "error": error,
        "retrieval_calls": 0, "response": response,
        "cites_supplied_page": "[PDF p. 48]" in response,
        "citation_pages": [int(p) for p in re.findall(r"\[PDF p\. (\d+)\]", response)],
        "elapsed_ms": round((perf_counter() - started) * 1000, 1),
        "note": "Selected-passage diagnostic only. Citation presence does not prove claim support.",
    }
    output = Path("docs/selected_passage_draft_check.json")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {output}; cites supplied page: {report['cites_supplied_page']}")


if __name__ == "__main__":
    main()
