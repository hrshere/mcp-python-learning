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

## Adding an adapter

Implement `VectorStore` and `VectorStoreManager` for the new backend, then register them and their configuration validation in the factory. Translate vendor results into `VectorMatch` values. A future pgvector adapter can use the same application contracts.
