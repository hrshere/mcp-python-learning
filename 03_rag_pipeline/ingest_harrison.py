"""
03_rag_pipeline/ingest_harrison.py
----------------------------------
Script to process Harrison's Principles of Internal Medicine PDF,
extract text, generate Gemini 768-dim embeddings, and index into Pinecone Vector DB.
"""

import os
import sys
from dotenv import load_dotenv
from pypdf import PdfReader

if __package__:
    from .ai_providers import get_embedding_provider, get_vector_dimension, validate_embedding_configuration
    from .vector_store import (
        VectorRecord, get_vector_store, validate_vector_store_configuration,
    )
else:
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


def run_ingestion(max_pages: int = 50):
    """Reads PDF, chunks text, generates embeddings, and upserts to Pinecone."""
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

    reader = PdfReader(PDF_PATH)
    total_pdf_pages = len(reader.pages)
    pages_to_process = min(max_pages, total_pdf_pages)
    print(f"✅ Loaded PDF with {total_pdf_pages} total pages. Processing first {pages_to_process} pages for RAG index...")

    # Extract & Chunk text
    all_chunks = []
    for page_num in range(pages_to_process):
        page_text = reader.pages[page_num].extract_text()
        if page_text and len(page_text.strip()) > 50:
            chunks = chunk_text(page_text)
            for idx, chunk in enumerate(chunks):
                all_chunks.append({
                    "id": f"page_{page_num + 1}_chunk_{idx + 1}",
                    "text": chunk,
                    "page": page_num + 1,
                    "source": "Harrison's Principles of Internal Medicine 20th Ed."
                })

    print(f"✂️ Extracted {len(all_chunks)} semantic chunks from {pages_to_process} pages.")

    # The index is provisioned by the setup command before ingestion.
    embedder = get_embedding_provider()
    dimension = get_vector_dimension()
    store = get_vector_store()

    # Embed and Upsert
    print("🧠 Generating embeddings and uploading vectors...")
    vectors_to_upsert = []
    
    for i, item in enumerate(all_chunks):
        try:
            embedding = embedder.embed(item["text"])
        except Exception as exc:
            sys.stderr.write(f"Embedding error: {exc}\n")
            embedding = None
        if embedding:
            if len(embedding) != dimension:
                raise ValueError(f"Embedding dimension {len(embedding)} does not match index dimension {dimension}")
            vectors_to_upsert.append(VectorRecord(
                id=item["id"],
                values=embedding,
                metadata={
                    "text": item["text"],
                    "page": item["page"],
                    "source": item["source"]
                },
            ))

        # Batch upsert
        if len(vectors_to_upsert) >= BATCH_SIZE or i == len(all_chunks) - 1:
            if vectors_to_upsert:
                store.upsert(vectors_to_upsert)
                print(f"  Uploaded batch of {len(vectors_to_upsert)} vectors (Progress: {i + 1}/{len(all_chunks)})...")
                vectors_to_upsert = []

    print("\nIngestion complete. The vector store is ready for queries.")


if __name__ == "__main__":
    # You can pass max_pages parameter (default 50 pages for fast testing, or full book)
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=int, default=50, help="Number of pages to ingest")
    args = parser.parse_args()

    run_ingestion(max_pages=args.pages)
