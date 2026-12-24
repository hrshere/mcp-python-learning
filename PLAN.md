# Stage 03 Testing and Mocking Plan

## Working method

Work through one behavior at a time. Predict the result, write a test, run it, and inspect the result. If it fails, explain why and make the smallest fix. Run the related tests again before committing the small change. Use fake data and mocks for external services.

## 1. Chunking

- [x] Empty text, short text, overlap, and zero overlap
- [x] Reject negative overlap and overlap equal to chunk size
- [x] Cover whitespace-only windows followed by text, and whitespace-only input. A bounded subprocess guards against a future loop stall.
- [x] Reject zero and negative chunk sizes with a size-specific error.
- [x] Cover overlap greater than chunk size and text exactly one chunk long.

## 2. Gemini embeddings

- [x] Return the vector and send the expected model and text
- [ ] Simulate an API exception with mock `side_effect` and check for `None`.
- [ ] Simulate an empty embeddings list and check the current fallback behavior.

## 3. Ingestion

- [x] Exit with code 1 when either API key is missing or the PDF is absent
- [ ] Mock `PdfReader` and service clients to verify the page limit.
- [ ] Check that empty or very short pages are skipped.
- [ ] Check IDs, text, page and source metadata in uploaded vectors.
- [ ] Check reuse of an existing Pinecone index and creation when absent.
- [ ] Check full batches and the final partial batch.
- [ ] Check that a failed embedding is skipped and other vectors still upload.

## 4. MCP retrieval and tools

- [ ] Mock embedding and Pinecone query results to check passage formatting and page references.
- [ ] Check empty results and service errors.
- [ ] Decide on a relevance threshold and test it if adopted.
- [ ] Mock generation for both clinical tools and check that retrieved context is supplied.
- [ ] Test generation failures and decide how to handle missing or failed retrieval before generation.

## 5. Integration checkpoint

- [ ] Run the full local test suite.
- [ ] Separately verify a small, non-sensitive sample with real services when credentials and a suitable index are available.

## Review notes

Checked items describe tests already present, not proof of live service behavior. Keep external calls mocked in unit tests. Review each result and record remaining decisions before moving to the next section.
