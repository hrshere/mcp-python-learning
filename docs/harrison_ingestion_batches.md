# Harrison PDF ingestion batches

This plan uses the physical page numbers of the supplied 2,223-page PDF.
The table of contents lists material beyond this PDF. Chapters 1–313 are
complete here, and chapter 314 begins on the final page.

## Batch boundaries

| Batch | Chapters | PDF pages, inclusive | Page count |
|---|---|---|---:|
| 1 | 1–78 | 47–636 | 590 |
| 2 | 79–157 | 637–1207 | 571 |
| 3 | 158–235 | 1208–1728 | 521 |
| 4 | 236–313, start of 314 | 1729–2223 | 495 |

Pages 1–46 contain front matter. Some chapter transitions occur mid-page,
so these page-based batches may include a preceding chapter's final
references. The final page contains only the beginning of chapter 314.

## Preview batch 1 locally

From the project root with the virtual environment activated

```sh
python -m 03_rag_pipeline.ingest_harrison --start-page 47 --pages 590 --preview
```

The local preview found 6,209 chunks. It makes no embedding or vector-store
requests. At 768 dimensions, estimated storage is roughly 25 MB including
text metadata. Actual metering can differ.

## Run and resume batch 1

Use the same embedding model and dimension for ingestion and retrieval.
Configure a dedicated development index matching that model and dimension.
The following example selects Gemini's text embedding model and a separate
index name to avoid mixing vectors from different models.

```sh
export AI_EMBEDDING_MODEL=gemini-embedding-001
export AI_VECTOR_DIMENSION=768
export AI_INDEX_NAME=mcp-harrison-dev-embed001

python -m 03_rag_pipeline.setup_vector_store

python -m 03_rag_pipeline.ingest_harrison \
  --start-page 47 --pages 590 \
  --checkpoint .checkpoints/harrison-batch-1.json \
  --max-embeddings 50
```

The first run caps new embedding calls at 50. Reaching the cap reports a
partial result and exits with a nonzero status. Resume using the same
range, environment and checkpoint, removing or increasing the cap.

```sh
python -m 03_rag_pipeline.ingest_harrison \
  --start-page 47 --pages 590 \
  --checkpoint .checkpoints/harrison-batch-1.json
```

Use a separate checkpoint for each subsequent batch, with the start page
and page count from the table. Chunk IDs retain the original PDF page
number. Monthly provider quotas accumulate across batches. Keep the same
model configuration when querying the index.

## Optional chapter navigation

The local chapter map is in `03_rag_pipeline/navigation/harrison_chapters.json`.
It contains titles and inclusive physical PDF page ranges for chapters 1–78.
Adjacent chapters can share a page. The map does not contain chapter passages.

The experimental router matches query words against chapter titles. When
enabled, it supplements the collection-wide search with a page-filtered
search and merges results by vector ID and score. The global search remains
available when titles do not match or the scoped search fails. This adds
one query when routing finds candidates.

Enable it in the MCP server's environment with

```sh
export HARRISON_CHAPTER_ROUTING=true
```

It is disabled by default. Compare routed and ordinary retrieval on the same
review cases before relying on it. Title matching does not understand medical
synonyms or establish clinical relevance. Add later chapters to the map as
their batches are prepared.
