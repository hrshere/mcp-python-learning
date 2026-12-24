# Grounded draft and fallback experiment

## Decision record

- Validate the small end-to-end flow before ingesting the full first quarter.
- A supported case should request a concise draft with source-page citations.
- An unsupported case should return a fixed insufficient-evidence message without
  invoking generation. Search and generation outages get separate messages.
- The gate in this experiment uses pre-labeled passage IDs for fixed test cases.
  It is an evaluation fixture, **not** a general relevance detector or clinical rule.
- Record results and decisions here. Clinical review and a validated evidence gate
  remain necessary before clinical use.

## Current experiment

`experiments/grounded_draft_check.py` runs the embedding, Pinecone search and
generation adapters with the capped development index. It selects only labeled
passages for the prompt. The test cases contain no patient records. The live run
requires an explicit flag and makes external requests.

The experiment checks whether cited pages were supplied to the generator. This
does not establish that every claim is supported. Review the draft against the
source passages and have a clinician review clinical usefulness separately.

## Results and limitations

- Local automated suite: **129 passed**. Tests cover supported drafts, skipping
  generation for unsupported cases even with a high score, search and embedding
  failures, generation failures, and an invalid citation.
- The Gemini account listed the selected Flash Lite generation model. Model
  availability does not establish free quota or successful generation.
- Case 1 ran live on its own. Search returned pages 48, 47 and 47 with scores
  0.7082, 0.6977 and 0.6803. The labeled passage on page 48 was outside the top
  three. The fixture returned insufficient evidence with zero generation calls.
  Local inspection confirmed the labeled passage contains the requested
  rationale. This is a retrieval miss; the live generation path remains untested.
  See [the recorded result](grounded_draft_case_1.json).
- The initial five-case live request was declined. The review process now runs
  one case at a time and pauses for inspection between cases.
- The experiment is separate from the deployed MCP tools. Their existing
  retrieval behavior has not been changed to use this fixture gate.
- Earlier retrieval evaluation on the 50-vector sample found 15 of 16 labeled
  answerable questions in the top three, and all eight unsupported questions
  returned matches. The experimental 0.7 cutoff is not validated.

## Case 1 review notes

Local comparison of the retrieved chunks with the labeled chunk found:

| Chunk | Interpretation |
| --- | --- |
| Page 48, chunk 2 | Discusses recognizing findings and repeating examinations as circumstances change. It does not explain immediate recording. |
| Page 47, chunk 12 | Discusses what physical signs can establish and conducting a methodical examination. |
| Page 47, chunk 11 | Introduces physical examination and its relationship to the patient history. |
| Page 48, chunk 1 | Directly explains that delayed recording can distort recollection. This was the labeled passage. |

The top match is related to physical examination but misses the specific reason
asked about. The labeled passage should remain a candidate for this question.
Review ranking or chunking before deciding on a fix. No second live case has run.

A follow-up live search requested five results for the same question. The
labeled passage (page 48, chunk 1) ranked **fifth**, with score 0.6696. The
fourth result was page 48, chunk 3, with score 0.6794. No generation call was
made. See [the top-five ranking](grounded_draft_case_1_top5.json). Increasing
top-k can recover this example, but does not establish that five is best across
the evaluation set.

## Selected-passage generation diagnostic

We supplied the known supporting passage locally to Gemini, bypassing Pinecone.
The initial Flash Lite model request failed with HTTP 404 because it was no
longer available to new users. The retry with Gemini 3.5 Flash Lite succeeded.
The draft explained that delayed recording can distort recollection and cited
PDF page 48, matching the supplied passage. This is one manually checked example.

- [Initial model failure](selected_passage_draft_initial_failure.json)
- [Successful draft and citation](selected_passage_draft_check.json)

The successful request took about two seconds. No retrieval or upload occurred
during this diagnostic. The test bypassed the normal top-three search, so it
does not establish end-to-end retrieval quality. The experiment now selects the
model that succeeded; the application-wide default was left unchanged.

## Reproduce

Run the local tests from the project root.

```sh
python -m pytest -q
```

When external requests are approved, run the live experiment explicitly.

```sh
python -m experiments.grounded_draft_check --run-live --case 1
```

The live command uses the configured Gemini and Pinecone credentials, queries the
existing development index, and may incur usage charges. It writes per-case
scores, statuses, call counts, draft text and citation checks to
`docs/grounded_draft_case_1.json` for the first case. Each case has its own file.
Review the file before sharing it.

## Next checkpoint

Review live drafts for claim support and citation accuracy, and confirm the
unsupported cases make zero generation calls. If this succeeds, ingest the
first quarter resumably and repeat retrieval and fallback evaluation against
the larger collection. Reevaluate evidence rules with clinician-reviewed cases;
do not promote the fixture gate or a similarity cutoff to clinical use.
