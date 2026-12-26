# Stage 03 Testing and Mocking Plan

> **Paused for UI work.** Stage 03 is frozen at the selected-passage generation
> diagnostic. See the [handoff and pending checks](docs/stage_03_pause_and_ui_handoff.md)
> for the latest verification results and the proposed UI starting point.

## Current status

### Scope and reference decisions

- Agreed scope is doctor-facing diagnostic support that suggests follow-up questions and flags important possibilities for the doctor to assess.
- Harrison's is the current private development reference. No rights for product use have been established. Licensing and permitted uses remain open. Private experimentation alone does not establish permission. Confirm the relevant permissions before further use or external processing of protected material, and before any product rollout.
- Clinician review of representative questions and passages remains pending.

### Proposed clinician onboarding

Start with a short, offline review session using fictional cases and approved reference excerpts. The developer runs the prototype locally and shares only the case worksheet or screen. The clinician first identifies important follow-up questions and concerning possibilities, then reviews the assistant's suggestions for relevance, omissions, unsupported claims and appropriate escalation. Record feedback without patient identifiers.

This is an early review, not clinical validation. Clearly label simulated outputs. Evaluating actual model behavior requires approved inputs and a separately authorized model run. A production interface and remote access to the development environment are unnecessary for this first review.

| Area | Status |
|---|---|
| Chunking | Unit tested |
| AI and vector store interfaces | Implemented, with mocked workflow tests |
| Pinecone adapter | 14 mocked cases passed, including provisioning and failures |
| Retrieval | Input and response validation tested. Local cutoff experiments complete. Clinical relevance policy remains open. |
| Ingestion | Complete, partial and failed outcomes covered with mocks |
| Gemini adapter edge cases | Timeout propagation, empty responses and configured embedding dimensions are mock tested |
| Live AI and Pinecone | Unverified. Model migration and exit checklist remain open. |

Latest local verification produced **111 passing tests**. Checkpoint resume and embedding-call limits are covered with mocks. The TF-IDF exercise is synthetic and does not validate clinical retrieval quality.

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
- [x] Test that the adapter propagates API exceptions and callers handle them.
- [x] Test missing or empty embeddings and define the adapter's error contract.
- [x] Test configured embedding dimensions and generation success, empty responses and timeouts.

## 3. Ingestion

- [x] Exit with code 1 when either API key is missing or the PDF is absent
- [x] Mock `PdfReader` and service clients to verify the page limit.
- [x] Check that empty or very short pages are skipped.
- [x] Check IDs, text, page and source metadata in uploaded vectors.
- [x] Check index reuse and creation in the separate Pinecone adapter tests.
- [x] Check full batches and the final partial batch.
- [x] Check that a failed embedding is skipped and other vectors still upload.
- [x] Check complete, partial and failed reports, invalid vectors, extraction errors and unconfirmed uploads.
- [x] Test local checkpoint resume, cached vectors, changed configuration and per-run embedding limits with mocks.

The CLI exits unsuccessfully for partial or failed ingestion. A failed upload request has an unknown server outcome, so its batch is reported as unconfirmed and processing stops. These checks use mocks. Verify real write outcomes and recovery during the Stage 03 exit checks.

The optional checkpoint skips confirmed IDs and reuses prepared vectors on resume. The embedding limit counts adapter calls, excluding any internal SDK retries. See [the setup guide](docs/vector_store_configuration.md) for the command and checkpoint precautions.

## 4. MCP retrieval and tools

- [x] Mock embedding and vector store results to check passage formatting and page references.
- [x] Check empty results, blank queries, invalid embeddings, malformed matches and service errors.
- [ ] Decide on a relevance threshold and test it if adopted.
- [x] Mock generation for both clinical tools and check that retrieved context is supplied.
- [x] Test generation failures and skip generation when retrieval fails. Report generation errors without exposing provider details.

Retrieval unit tests use synthetic responses. The implementation rejects blank queries and invalid query vectors, skips malformed matches, and reports an error when no usable passages remain. It still accepts low finite scores. Select a relevance policy only after evaluating representative queries and citations with an appropriate reviewer. The current formatter assumes all results come from Harrison's, so keep the index dedicated to that source until source validation and citation handling are extended.

### References for retrieval evaluation

No universal healthcare `top_k` or similarity cutoff was identified in the sources reviewed. Use these references to guide evaluation rather than treating example values as clinical standards.

- [MIRAGE / MedRAG, Findings of ACL 2024](https://aclanthology.org/2024.findings-acl.372/) provides a medical RAG benchmark and compares retrievers, corpora and models.
- [WHO, Generating evidence for AI-based medical devices](https://www.who.int/publications/i/item/9789240038462) describes broader evidence and validation principles for medical devices. Applicability to this prototype depends on its intended use.
- [Microsoft vector search guidance](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-query) explains why nearest neighbors can be weak matches and why score thresholds depend on the scoring method.

Further evidence on parameter selection

- [MIRAGE / MedRAG, section 6.1](https://aclanthology.org/2024.findings-acl.372.pdf) varies the number of snippets from 1 to 64. Results differ by task and can fall as irrelevant context accumulates. These are medical QA benchmark results.
- [PLOS Digital Health systematic review](https://journals.plos.org/digitalhealth/article?id=10.1371/journal.pdig.0000877) describes similarity filtering and abstention as techniques used in healthcare RAG.
- [Hip-joint decision-support study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13424293/) used top-k 8 and a 0.65 threshold in its own hybrid system, selected on 15 development cases. These settings are study-specific and cannot be transferred to our embedding model and corpus without evaluation.
- [Clinical diagnostics comparison, Table 2](https://www.mdpi.com/2076-3417/16/7/3499) examines k values of 3, 5, 10, 15 and 20 and thresholds from 0 to 0.6 using a different retrieval setup. Its score scale is not a Pinecone cosine cutoff.
- [NIST AI RMF, Measure](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) calls for documented testing, benchmarks and uncertainty assessment. It provides a risk-management framework, not a medical RAG parameter specification.

For our pilot, label representative answerable, ambiguous and unsupported questions with clinician input. Compare candidate counts and cutoffs on a development set, then check a held-out set. Record precision@k, recall@k, unsupported-query acceptance, missed relevant evidence and latency. Evaluate generated answers and citation accuracy separately. Values chosen for experiments remain provisional until validated for the intended use.

### Local evaluation exercise

Run `python -m experiments.retrieval_evaluation` from the project root. This uses a lexical TF-IDF cosine baseline over 12 fictional snippets and 15 hand-labeled questions. It does not call the Stage 03 embedding provider or Pinecone and is not clinician-reviewed.

Across k = 3, 5 and 10, the 0.7 cutoff yielded 1.00 accepted-result precision, 0.70 mean answerable-query recall and 0 of 5 unsupported queries accepted. At 0.8, recall fell to 0.40 with the same observed precision and unsupported acceptance. At 0.3, precision was 0.53, recall 0.80 and 3 of 5 unsupported queries were accepted. These are small, synthetic examples and cannot establish a safe cutoff. The printed precision is pooled over accepted results, and recall is averaged over answerable questions.

Next, repeat with clinician-reviewed labels, an approved reference corpus and the actual embedding model and vector index. Use separate development and held-out questions. Keep live latency, service failure checks and costs in the exit checklist. Production retrieval settings remain unchanged.

## 5. Integration checkpoint

- [x] Run the full local test suite. Latest run produced 111 passing tests.
- [ ] Separately verify a small, non-sensitive sample with real services when credentials and a suitable index are available.

## Review notes

Checked items describe tests already present, not proof of live service behavior. Keep external calls mocked in unit tests. Review each result and record remaining decisions before moving to the next section.

## Stage 03 exit checklist — deferred real-service verification

**When marking Stage 03 complete, explicitly review and flag every unchecked item below in the completion summary.** Mocked exception tests verify propagation only. Keep this checklist open until the corresponding behavior has been verified with real services in an approved development environment.

- [ ] Verify a supported embedding model and generation model with synthetic inputs. Use a compatible development index and the same embedding model and dimensions for ingestion and queries.
- [ ] Verify Pinecone index provisioning, upsert and query against a small synthetic dataset. Check returned metadata and retrieval relevance.
- [ ] Measure request latency for embedding, generation, upsert and query. Record sample size, timings and acceptable budgets.
- [ ] Configure and verify request timeouts for each provider. Check actual SDK timeout and network error behavior, including exception types and whether calls terminate within the budget.
- [ ] Verify retry limits, backoff and recovery for transient failures if retries are introduced. Check that permanent failures are surfaced and retries do not cause unintended duplicate writes.
- [ ] Verify partial and failed ingestion outcomes with real-service failures where safely reproducible. Record any cases that cannot be reproduced and the remaining risk.

Use synthetic data only. Live checks may incur charges or create resources, so use an approved development index and budget. Record the date, configuration, results and unresolved issues here or link the run report before closing each item.
