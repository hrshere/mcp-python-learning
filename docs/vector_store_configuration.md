# Vector store configuration

## Contracts

The Stage 03 pipeline uses `VectorStore` for `upsert(records)` and `query(vector, top_k)`. Records and matches use application types from `03_rag_pipeline/vector_store/interfaces.py`. The MCP tools and ingestion script use the configured store through a factory.

`VectorStoreManager.ensure_index(dimension)` handles index provisioning separately. The Pinecone manager creates a missing index and checks the dimension of an existing index.

## Settings

| Setting | Default | Purpose |
|---|---|---|
| `VECTOR_STORE_PROVIDER` | `pinecone` | Select the store adapter |
| `AI_INDEX_NAME` | `mcp-clinical-harrison` | Select the index for ingestion and retrieval |
| `AI_VECTOR_DIMENSION` | `768` | Expected vector dimension |
| `PINECONE_API_KEY` | None | Pinecone credential |
| `PINECONE_CLOUD` | `aws` | Cloud for a new index |
| `PINECONE_REGION` | `us-east-1` | Region for a new index |

Pinecone is the only implemented adapter. Other values produce a configuration error.

## Setup and ingestion

From the project root, configure the embedding model, index name and dimension, then run the setup command before ingestion.

```bash
python 03_rag_pipeline/setup_vector_store.py
python 03_rag_pipeline/ingest_harrison.py --pages 50
```

These commands contact live services. The setup command can create a billable index. Use an approved sample and the intended development index for experiments.

The setup check verifies dimensions, but it cannot identify which embedding model produced existing vectors. When changing the embedding model or settings, choose a new index name and re-embed the documents. Keep ingestion and retrieval configured to the same index and embedding model.

## Resume and limit embedding usage

Use a local checkpoint to retain confirmed IDs and prepared vectors. A failed upload can be replayed with the same IDs and vectors. Pinecone overwrites existing IDs on upsert. See [Pinecone upsert](https://docs.pinecone.io/reference/api/2024-07/data-plane/upsert).

For a small Gemini experiment, configure a supported model and a **new development index**. The example uses a 768-dimensional output. Provision the index separately only if you approve the possible Pinecone charges.

```bash
export AI_EMBEDDING_MODEL=gemini-embedding-001
export AI_VECTOR_DIMENSION=768
export AI_INDEX_NAME=mcp-clinical-gemini-dev
python 03_rag_pipeline/setup_vector_store.py
python 03_rag_pipeline/ingest_harrison.py --pages 2 --checkpoint .checkpoints/gemini-dev.json --max-embeddings 5
```

Run the same ingestion command to resume. Confirmed chunks are skipped, pending vectors are reused, and failed embeddings are retried. The limit counts calls to the embedding adapter per run. SDK retries and provider billing may differ. A limit stop returns a nonzero exit code until the run is complete.

Keep the same source, page limit, model, dimension and index when resuming. The checkpoint rejects changes to the extracted content or configuration. Use a new checkpoint for a new run. If the index was deleted or recreated, do not reuse the old checkpoint. Use one process per checkpoint. The file contains vectors and must be protected as sensitive data. The default `.checkpoints/` directory is ignored by Git.

The CLI does not guarantee free usage. Check [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) and [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) for your project and model. Free-tier data handling differs from paid-tier handling. Use synthetic or approved non-sensitive material and verify source licensing. Pinecone may also charge separately.

## Adding an adapter

Implement `VectorStore` and `VectorStoreManager` for the new backend, then register them and their configuration validation in the factory. Translate vendor results into `VectorMatch` values. A future pgvector adapter can use the same application contracts.
