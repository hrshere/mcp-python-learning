"""
03_rag_pipeline/ingest_harrison.py
----------------------------------
Script to process Harrison's Principles of Internal Medicine PDF,
extract text, generate Gemini 768-dim embeddings, and index into Pinecone Vector DB.
"""

import os
import sys
import hashlib
import json
from dataclasses import dataclass
from math import isfinite
from numbers import Real
from dotenv import load_dotenv
from pypdf import PdfReader

if __package__:
    from .ingestion_checkpoint import IngestionCheckpoint
    from .ai_providers import get_embedding_provider, get_vector_dimension, validate_embedding_configuration
    from .vector_store import (
        VectorRecord, get_vector_store, validate_vector_store_configuration,
    )
else:
    from ingestion_checkpoint import IngestionCheckpoint
    from ai_providers import get_embedding_provider, get_vector_dimension, validate_embedding_configuration
    from vector_store import (
        VectorRecord, get_vector_store, validate_vector_store_configuration,
    )

load_dotenv()

# Configuration
PDF_PATH = "/Users/himanshu/Downloads/Harrisons-Principles-of-Internal-Medicine-20th-Edition-Vol.1-Vol.2-Part-1.pdf"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
BATCH_SIZE = 50  # Batch size for Pinecone upserts


@dataclass
class IngestionReport:
    total_chunks: int = 0
    uploaded: int = 0
    embedding_failures: int = 0
    unconfirmed_uploads: int = 0
    resumed: int = 0
    error: str | None = None

    @property
    def status(self) -> str:
        if self.total_chunks > 0 and self.uploaded == self.total_chunks and not self.error:
            return "complete"
        return "partial" if self.uploaded else "failed"

    @property
    def not_uploaded(self) -> int:
        return self.total_chunks - self.uploaded - self.embedding_failures - self.unconfirmed_uploads


def _finish_ingestion(report: IngestionReport) -> IngestionReport:
    print(
        f"Ingestion {report.status}: {report.uploaded}/{report.total_chunks} uploaded, "
        f"{report.embedding_failures} embedding failures, "
        f"{report.unconfirmed_uploads} unconfirmed uploads, {report.not_uploaded} not uploaded "
        f"({report.resumed} previously confirmed)."
    )
    if report.error:
        print(report.error, file=sys.stderr)
    return report


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """Splits text into overlapping chunks."""
    chunks = []
    start = 0
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0:
        raise ValueError("overlap cannot be negative")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start += chunk_size - overlap
    return chunks


def _checkpoint_identity(chunks: list[dict], dimension: int, max_pages: int) -> str:
    # Bind the checkpoint to the exact extracted content and destination.
    # Only the digest is persisted, including a digest of the Pinecone key.
    config = {
        "chunks": chunks,
        "max_pages": max_pages,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "dimension": dimension,
        "embedding_provider": os.getenv("AI_EMBEDDING_PROVIDER", "gemini"),
        "embedding_model": os.getenv("AI_EMBEDDING_MODEL", "text-embedding-004"),
        "output_dimension_setting": os.getenv("AI_VECTOR_DIMENSION"),
        "store_provider": os.getenv("VECTOR_STORE_PROVIDER", "pinecone"),
        "index": os.getenv("AI_INDEX_NAME", "mcp-clinical-harrison"),
        "cloud": os.getenv("PINECONE_CLOUD", "aws"),
        "region": os.getenv("PINECONE_REGION", "us-east-1"),
        "store_account": hashlib.sha256(os.getenv("PINECONE_API_KEY", "").encode()).hexdigest(),
    }
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


def run_ingestion(
    max_pages: int = 50, checkpoint_path: str | None = None, max_embeddings: int | None = None
) -> IngestionReport:
    """Reads PDF, chunks text, generates embeddings, and upserts to Pinecone."""
    if max_pages <= 0:
        raise ValueError("max_pages must be positive")
    if max_embeddings is not None and max_embeddings <= 0:
        raise ValueError("max_embeddings must be positive")
    try:
        validate_vector_store_configuration()
        validate_embedding_configuration()
    except ValueError as exc:
        print(f"❌ Error: {exc}")
        sys.exit(1)

    print(f"📖 Loading PDF from: {PDF_PATH}")
    if not os.path.exists(PDF_PATH):
        print(f"❌ File not found at {PDF_PATH}")
        sys.exit(1)

    all_chunks = []
    try:
        reader = PdfReader(PDF_PATH)
        total_pdf_pages = len(reader.pages)
        pages_to_process = min(max_pages, total_pdf_pages)
        print(f"Loaded PDF with {total_pdf_pages} pages. Processing the first {pages_to_process}.")
        for page_num in range(pages_to_process):
            page_text = reader.pages[page_num].extract_text()
            if page_text and len(page_text.strip()) > 50:
                for idx, chunk in enumerate(chunk_text(page_text)):
                    all_chunks.append({
                        "id": f"page_{page_num + 1}_chunk_{idx + 1}",
                        "text": chunk,
                        "page": page_num + 1,
                        "source": "Harrison's Principles of Internal Medicine 20th Ed."
                    })
    except Exception as exc:
        return _finish_ingestion(IngestionReport(error=f"PDF processing failed ({type(exc).__name__})."))

    print(f"✂️ Extracted {len(all_chunks)} semantic chunks from {pages_to_process} pages.")

    report = IngestionReport(total_chunks=len(all_chunks))
    if not all_chunks:
        report.error = "No usable text was extracted."
        return _finish_ingestion(report)

    checkpoint = None
    try:
        dimension = get_vector_dimension()
        if checkpoint_path:
            checkpoint = IngestionCheckpoint(
                checkpoint_path, _checkpoint_identity(all_chunks, dimension, max_pages),
                {item["id"] for item in all_chunks}, dimension,
            )
            report.resumed = report.uploaded = len(checkpoint.completed)
    except Exception as exc:
        report.error = f"Checkpoint or configuration could not be loaded ({type(exc).__name__})."
        return _finish_ingestion(report)
    if report.resumed == report.total_chunks:
        return _finish_ingestion(report)
    try:
        embedder = get_embedding_provider()
        store = get_vector_store()
    except Exception as exc:
        report.error = f"Provider setup failed ({type(exc).__name__})."
        return _finish_ingestion(report)

    vectors_to_upsert = []

    def upload_batch() -> bool:
        if not vectors_to_upsert:
            return True
        try:
            store.upsert(list(vectors_to_upsert))
        except Exception as exc:
            # A failed request may have reached the server. Do not claim these writes failed or succeeded.
            report.unconfirmed_uploads += len(vectors_to_upsert)
            report.error = f"Vector upload failed ({type(exc).__name__}); batch outcome is unconfirmed."
            return False
        report.uploaded += len(vectors_to_upsert)
        if checkpoint:
            try:
                checkpoint.confirm([record.id for record in vectors_to_upsert])
            except Exception as exc:
                report.error = f"Checkpoint update failed ({type(exc).__name__}); stop and resume with the same file."
                return False
        vectors_to_upsert.clear()
        return True

    embedding_calls = 0
    for item in all_chunks:
        if checkpoint and item["id"] in checkpoint.completed:
            continue
        if checkpoint and item["id"] in checkpoint.pending:
            embedding = checkpoint.pending[item["id"]]
        else:
            if max_embeddings is not None and embedding_calls >= max_embeddings:
                if upload_batch():
                    report.error = (
                        "Embedding call limit reached; resume with the same checkpoint."
                        if checkpoint else "Embedding call limit reached without a checkpoint."
                    )
                break
            embedding_calls += 1
            try:
                embedding = embedder.embed(item["text"])
                if not isinstance(embedding, list) or len(embedding) != dimension or any(
                    isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value)
                    for value in embedding
                ):
                    raise ValueError("Invalid embedding or dimension mismatch")
            except Exception as exc:
                report.embedding_failures += 1
                print(f"Embedding failed for {item['id']} ({type(exc).__name__}).", file=sys.stderr)
                continue
            if checkpoint:
                try:
                    checkpoint.remember(item["id"], embedding)
                except Exception as exc:
                    report.error = f"Checkpoint write failed ({type(exc).__name__}); upload stopped."
                    break
        vectors_to_upsert.append(VectorRecord(
            id=item["id"],
            values=embedding,
            metadata={"text": item["text"], "page": item["page"], "source": item["source"]},
        ))
        if len(vectors_to_upsert) >= BATCH_SIZE and not upload_batch():
            break
    else:
        upload_batch()

    return _finish_ingestion(report)


if __name__ == "__main__":
    # You can pass max_pages parameter (default 50 pages for fast testing, or full book)
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=int, default=50, help="Number of pages to ingest")
    parser.add_argument("--checkpoint", help="Local checkpoint file to create or resume")
    parser.add_argument("--max-embeddings", type=int, help="Maximum embedding calls in this run")
    args = parser.parse_args()
    if args.pages <= 0:
        parser.error("--pages must be positive")
    if args.max_embeddings is not None and args.max_embeddings <= 0:
        parser.error("--max-embeddings must be positive")

    result = run_ingestion(
        max_pages=args.pages, checkpoint_path=args.checkpoint, max_embeddings=args.max_embeddings
    )
    sys.exit(0 if result.status == "complete" else 1)
