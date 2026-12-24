"""Evaluate retrieval settings on a fictional local corpus.

Run with python -m experiments.retrieval_evaluation. The TF-IDF scores here
are a lexical baseline and cannot calibrate Gemini/Pinecone scores.
"""

from collections import Counter
from dataclasses import dataclass
from math import log, sqrt
import re


@dataclass(frozen=True)
class Document:
    id: str
    text: str


@dataclass(frozen=True)
class Question:
    text: str
    relevant_ids: frozenset[str]


# Invented reference snippets, not clinical guidance or patient records.
DOCUMENTS = [
    Document("D1", "A follow-up date is recorded in the visit summary."),
    Document("D2", "The visit summary includes the clinician's approved notes."),
    Document("D3", "The intake form records reported allergies and medications."),
    Document("D4", "The intake form includes the presenting complaint."),
    Document("D5", "The vitals section records the measured temperature and pulse."),
    Document("D6", "A workspace contains patient records for one practice."),
    Document("D7", "Hospital membership grants access to the hospital workspace."),
    Document("D8", "An encounter represents one visit in the patient history."),
    Document("D9", "A draft suggestion requires clinician review before approval."),
    Document("D10", "An audit event records changes to a finalized note."),
    Document("D11", "A follow-up visit creates a new encounter for the patient."),
    Document("D12", "The appointment desk confirms the scheduled visit date."),
]

# Labels are hand-written examples for exercising the evaluator.
QUESTIONS = [
    Question("Where is the follow-up date recorded?", frozenset({"D1"})),
    Question("What does the intake form record about allergies and medications?", frozenset({"D3"})),
    Question("Where is the presenting complaint recorded?", frozenset({"D4"})),
    Question("Which section records temperature and pulse?", frozenset({"D5"})),
    Question("How does hospital membership affect workspace access?", frozenset({"D7"})),
    Question("Does a follow-up visit create a new encounter?", frozenset({"D11"})),
    Question("What records changes to a finalized note?", frozenset({"D10"})),
    Question("Who reviews a draft suggestion before approval?", frozenset({"D9"})),
    Question("Where are drug sensitivities documented?", frozenset({"D3"})),
    Question("Where is heart rate recorded?", frozenset({"D5"})),
    Question("What is the price of an MRI scan?", frozenset()),
    Question("Which pharmacy stocks insulin today?", frozenset()),
    Question("What is the hospital parking fee for a visit?", frozenset()),
    Question("What is the approval deadline for a draft suggestion?", frozenset()),
    Question("Who can delete a finalized note?", frozenset()),
]


STOP_WORDS = frozenset("a an the is are of for to in on and where what which who how do does can".split())


def tokens(text: str) -> Counter:
    return Counter(word for word in re.findall(r"[a-z]+", text.lower()) if word not in STOP_WORDS)


class LocalRetriever:
    """Rank documents by cosine similarity of TF-IDF word vectors."""

    def __init__(self, documents: list[Document]):
        self.documents = documents
        counts = [tokens(doc.text) for doc in documents]
        frequency = Counter(word for count in counts for word in count)
        self.idf = {
            word: log((1 + len(documents)) / (1 + count)) + 1
            for word, count in frequency.items()
        }
        self.vectors = [self._vector(count) for count in counts]

    def _vector(self, counts: Counter) -> dict[str, float]:
        return {word: count * self.idf[word] for word, count in counts.items() if word in self.idf}

    def rank(self, question: str) -> list[tuple[str, float]]:
        query = self._vector(tokens(question))
        query_norm = sqrt(sum(value * value for value in query.values()))
        ranked = []
        for doc, vector in zip(self.documents, self.vectors):
            norm = sqrt(sum(value * value for value in vector.values()))
            dot = sum(value * vector.get(word, 0) for word, value in query.items())
            score = dot / (query_norm * norm) if query_norm and norm else 0.0
            # A lexical search has no evidence of a match without shared terms.
            if score > 0:
                ranked.append((doc.id, score))
        return sorted(ranked, key=lambda item: (-item[1], item[0]))


def evaluate(
    questions: list[Question],
    rankings: list[list[tuple[str, float]]],
    k: int,
    threshold: float | None,
) -> dict[str, float | None]:
    """Score accepted matches; recall is averaged over answerable questions."""
    if k <= 0 or len(questions) != len(rankings) or not questions:
        raise ValueError("Provide questions, matching rankings and a positive k.")
    relevant_returned = returned = unsupported_accepted = unsupported = 0
    recalls = []
    for question, ranking in zip(questions, rankings):
        accepted = {
            doc_id for doc_id, score in ranking[:k]
            if threshold is None or score >= threshold
        }
        hits = len(accepted & question.relevant_ids)
        relevant_returned += hits
        returned += len(accepted)
        if question.relevant_ids:
            recalls.append(hits / len(question.relevant_ids))
        else:
            unsupported += 1
            unsupported_accepted += bool(accepted)
    return {
        "precision": relevant_returned / returned if returned else None,
        "recall": sum(recalls) / len(recalls) if recalls else None,
        "unsupported_acceptance": unsupported_accepted / unsupported if unsupported else None,
        "mean_passages": returned / len(questions),
    }


def main() -> None:
    retriever = LocalRetriever(DOCUMENTS)
    rankings = [retriever.rank(question.text) for question in QUESTIONS]
    print("LOCAL TF-IDF BASELINE — fictional labels, no live services or clinical validation")
    print(f"{len(DOCUMENTS)} documents, {len(QUESTIONS)} questions")
    print(" k  cutoff  precision  recall  unsupported  mean passages")
    for k in (3, 5, 10):
        for threshold in (None, 0.1, 0.3, 0.5, 0.7, 0.8, 0.9):
            result = evaluate(QUESTIONS, rankings, k, threshold)
            def fmt(value):
                return "  n/a" if value is None else f"{value:5.2f}"
            label = "none" if threshold is None else f"{threshold:.1f}"
            print(
                f"{k:2}  {label:>6}     {fmt(result['precision'])}     "
                f"{fmt(result['recall'])}        {fmt(result['unsupported_acceptance'])}          "
                f"{fmt(result['mean_passages'])}"
            )


if __name__ == "__main__":
    main()
