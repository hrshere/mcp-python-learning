# AI provider configuration

## Responsibilities

The Stage 03 pipeline uses two independent contracts in `03_rag_pipeline/ai_providers`.

- `EmbeddingProvider.embed(text)` returns a vector for document ingestion and query retrieval.
- `GenerationProvider.generate(prompt)` returns text for a clinician to review.

The MCP tools and ingestion script use these contracts. The Gemini adapters contain the SDK calls. The factories select implementations from environment settings. Vector storage uses a separate [vector store interface](vector_store_configuration.md) with Pinecone as the current adapter.

## Current configuration

| Setting | Default | Purpose |
|---|---|---|
| `AI_EMBEDDING_PROVIDER` | `gemini` | Select the embedding adapter |
| `AI_GENERATION_PROVIDER` | `gemini` | Select the generation adapter |
| `AI_EMBEDDING_MODEL` | `text-embedding-004` | Embedding model used by the legacy index |
| `AI_GENERATION_MODEL` | `gemini-3.6-flash` | Generation model |
| `AI_VECTOR_DIMENSION` | `768` | Index dimension. If explicitly set, the Gemini adapter requests this output dimension. |
| `AI_INDEX_NAME` | `mcp-clinical-harrison` | Pinecone index name for ingestion and retrieval |
| `GEMINI_API_KEY` | None | Gemini credential |
| `PINECONE_API_KEY` | None | Pinecone credential |

Only Gemini adapters are implemented. Selecting another provider currently raises a configuration error. The legacy embedding default is retired according to [Google's deprecation schedule](https://ai.google.dev/gemini-api/docs/deprecations#embedding-deprecated-models). Choose a supported model and verify generation model availability before a live run.

## Changing providers

To add OpenAI or Claude generation, implement `GenerationProvider.generate`, register the adapter and validate its credentials in the factory. The clinical tools can then select it through configuration. Generation can change while retaining the same embedding model and index.

To change embeddings, implement `EmbeddingProvider.embed` and register its configuration. Use the same model and settings for documents and queries. Re-embed the source documents into a new index and configure its name and dimension for both ingestion and retrieval. Equal vector dimensions alone do not make models compatible. Avoid mixing vectors from different models in one index.

Claude generation can use a separately selected embedding provider. See [Claude's embedding guidance](https://platform.claude.com/docs/en/build-with-claude/embeddings).

## Boundaries

Provider errors propagate to the calling workflow. Clinical suggestions stop when reference retrieval fails. Ingestion logs and skips individual embedding failures. Keep credentials in the environment and review provider data handling before sending patient information.
