# Harrison sample — live retrieval check

## Scope

The development index contained 50 vectors in the default namespace.
Pinecone reported cosine similarity and 768 dimensions. The uploaded sample
covered PDF pages 47–51. The check used Gemini Embedding 001 for each question,
then requested the top three Pinecone matches. No generative model was called.

The 12 questions included nine answerable questions and three deliberately
unsupported questions. Relevant chunk IDs were selected by a preliminary local
reading of the sample before querying. Labels are incomplete and have not been
reviewed by a clinician. They cannot establish clinical accuracy.

## Results

| Measure | Result |
|---|---:|
| Successful live queries | 12/12 |
| Answerable questions with a labeled hit at rank 1 | 4/9 (44%) |
| Answerable questions with a labeled hit in top 3 | 7/9 (78%) |
| Mean reciprocal rank, top 3 | 0.593 |
| Labeled matches / returned passages | 9/36 (25%) |
| Unsupported questions returning passages | 3/3 (100%) |

Precision here is relative to the preliminary labels. Unlabeled passages may
still be relevant. Hit rate is the fraction of answerable questions with at
least one labeled hit. Mean reciprocal rank averages the inverse rank of the
first labeled hit, assigning zero to misses.

The two physical-examination documentation questions missed the specifically
pre-labeled passage in the top three. The central-line question retrieved its
labeled passage at rank two, with score 0.6493. Unsupported questions had top
scores of 0.5249, 0.5510 and 0.5287.

## Exploratory score thresholds

| Minimum score | Answerable hit at 3 | Unsupported questions accepted |
|---|---:|---:|
| None | 7/9 | 3/3 |
| 0.60 | 7/9 | 0/3 |
| 0.70 | 5/9 | 0/3 |
| 0.80 | 0/9 | 0/3 |

An unsupported question counts as accepted if any returned passage meets the
cutoff. These thresholds were explored on the same tiny sample. The apparent
separation at 0.60 is not a validated cutoff. Similarity scores are not
probabilities of correctness.

## Conclusion

The live embedding and vector-search path works. Ranking and evidence
rejection need further evaluation. Expand the sample with harder unsupported
questions and independent clinician-reviewed labels before choosing a
threshold. The current application does not enforce one.

## Reproduce

The per-question scores and labels are in
[the JSON report](harrison_retrieval_live_check.json). The following command
makes 12 new embedding requests and 12 Pinecone queries and overwrites the
JSON report by default.

```sh
python -m experiments.live_retrieval_check --run-live
```
