# Expanded live retrieval check

## Outcome

The expanded check completed 24 live Gemini embedding and Pinecone queries
against the same 50-vector sample. No generation calls were made.

| Measure | Result |
|---|---:|
| Answerable questions | 16 |
| Labeled hit at rank 1 | 14/16 (87.5%) |
| Labeled hit in top 3 | 15/16 (93.75%) |
| Mean reciprocal rank at 3 | 0.896 |
| Unsupported questions returning passages | 8/8 (100%) |
| Labeled matches / returned passages | 16/72 (22.2%) |

The labeled precision is a lower-confidence measure because only a small
set of known relevant chunks was labeled. Other returned chunks may also
be relevant. Labels are preliminary and have not been reviewed by a clinician.
This set was designed after the first check, using the same five PDF pages.
It is not an independent clinical validation set.

## Threshold trade-offs

| Minimum cosine score | Answerable hit at 3 | Unsupported accepted |
|---|---:|---:|
| None | 15/16 (93.75%) | 8/8 |
| 0.60 | 15/16 (93.75%) | 6/8 |
| 0.70 | 12/16 (75%) | 0/8 |
| 0.80 | 1/16 (6.25%) | 0/8 |

The highest unsupported top score was 0.6812. One answerable question's top
score was only 0.6464. A single cutoff cannot separate these examples
perfectly. A score is a similarity measure, not a probability of correctness.

## Decision

Keep the current threshold policy unresolved. Test on a broader, independently
reviewed set, including questions that ask for details missing from otherwise
related passages. Evaluate evidence sufficiency separately from similarity.
Do not use this result as clinical validation.

## Records

- [Expanded per-question results](harrison_retrieval_expanded_check.json)
- [Original check](harrison_retrieval_live_check.md)

To repeat the expanded live check:

```sh
python -m experiments.live_retrieval_check --run-live --suite expanded
```

This makes 24 new embedding requests and 24 Pinecone queries and overwrites
the expanded JSON report by default.
