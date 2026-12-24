# Module 03: RAG Pipeline with Pinecone Vector DB

The pipeline uses separate [AI provider contracts](../docs/ai_provider_configuration.md) and a [vector store contract](../docs/vector_store_configuration.md). Pinecone is the current store adapter.

Run `python 03_rag_pipeline/setup_vector_store.py` from the project root to provision the configured index before ingestion. This command contacts Pinecone and can create a billable index.

In this module, we build an end-to-end RAG (Retrieval-Augmented Generation) pipeline integrated with an MCP tool:

## 🎯 Architecture
1. **Document Ingestion (`ingest.py`)**:
   - Loads custom domain documents.
   - Chunks text recursively into overlapping segments.
   - Generates 768-dimensional embeddings using Gemini `text-embedding-004`.
   - Upserts vectors & text metadata into a **Pinecone Vector Database** serverless index.
2. **MCP RAG Tool (`rag_tool.py`)**:
   - Exposes `@mcp.tool()` `query_knowledge_base(query: str) -> str`.
   - Performs vector similarity search on Pinecone to retrieve top match text chunks.

## 🔑 Environment Setup
Ensure your `.env` contains:
```env
GEMINI_API_KEY=your_gemini_api_key
PINECONE_API_KEY=your_pinecone_api_key
```
