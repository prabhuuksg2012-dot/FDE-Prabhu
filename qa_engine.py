"""Deterministic, extractive question answering over the supplied documents."""

from dataclasses import dataclass
import re

from starter_kit.docs_qa_utils import (
    find_best_chunks,
    normalize_text,
    split_sentences,
)

FALLBACK_ANSWER = "I don't have an answer for that in the available documentation."
MIN_RELEVANCE_SCORE = 0.75
MAX_ANSWER_SENTENCES = 3

_STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
    "before", "by", "can", "could", "did", "do", "does", "for", "from",
    "had", "often", "start",
    "has", "have", "he", "her", "hers", "him", "his", "how", "i", "if",
    "in", "is", "it", "its", "long", "many", "may", "me", "might", "must",
    "my", "number", "of", "on", "or", "our", "ours", "shall", "she",
    "should", "so", "than", "the",
    "their", "theirs", "them", "they", "this", "those", "through", "to",
    "us", "use", "was", "we", "were", "what", "when", "where", "which",
    "who", "whom", "why", "will", "with", "would", "you", "your", "yours",
})
_NEGATIONS = frozenset({"no", "not", "never", "without", "cannot"})
_NUMBER_PATTERN = re.compile(r"\b\d[\d,]*\b")


@dataclass(frozen=True)
class AnswerResult:
    answer: str
    source_title: str | None = None
    section: str | None = None

    @property
    def supported(self):
        return self.source_title is not None


def _meaningful_tokens(text):
    return [
        token
        for token in normalize_text(text)
        if token not in _STOP_WORDS or token in _NEGATIONS
    ]


def _best_answer_passage(text, query_tokens):
    sentences = split_sentences(text)
    if not sentences:
        return "", 0.0

    query_terms = set(query_tokens)
    best_text = ""
    best_score = 0.0
    best_length = 0
    for start in range(len(sentences)):
        for size in range(1, min(MAX_ANSWER_SENTENCES, len(sentences) - start) + 1):
            passage = " ".join(sentences[start:start + size])
            passage_terms = set(_meaningful_tokens(passage))
            score = len(query_terms & passage_terms) / len(query_terms)
            if score > best_score or (score == best_score and size < best_length):
                best_text = passage
                best_score = score
                best_length = size

    # Short questions often need a little more surrounding context to be useful.
    if len(query_terms) <= 2 and best_score > 0 and best_length < MAX_ANSWER_SENTENCES:
        for start in range(len(sentences)):
            for size in range(best_length + 1, min(MAX_ANSWER_SENTENCES, len(sentences) - start) + 1):
                passage = " ".join(sentences[start:start + size])
                passage_terms = set(_meaningful_tokens(passage))
                score = len(query_terms & passage_terms) / len(query_terms)
                if score == best_score:
                    best_text = passage
                    best_length = size
                    break
            if best_length == MAX_ANSWER_SENTENCES:
                break

    return best_text, best_score


def answer_question(question, chunks, min_relevance_score=MIN_RELEVANCE_SCORE):
    """Return a source-backed excerpt, or the exact no-answer response."""
    query_tokens = _meaningful_tokens(question)
    query_terms = set(query_tokens)
    if len(query_terms) < 2:
        return AnswerResult(FALLBACK_ANSWER)

    ranked_chunks = find_best_chunks(
        question,
        chunks,
        top_n=len(chunks),
        stop_words=_STOP_WORDS,
    )
    for chunk_score, chunk in ranked_chunks:
        if chunk_score < min_relevance_score:
            break
        passage, passage_score = _best_answer_passage(chunk["text"], query_tokens)
        if passage_score < min_relevance_score:
            continue

        # A specific number in a question must be present in its supporting text.
        question_numbers = set(_NUMBER_PATTERN.findall(question))
        question_numbers = {number.replace(",", "") for number in question_numbers}
        passage_numbers = {
            number.replace(",", "") for number in _NUMBER_PATTERN.findall(passage)
        }
        if not question_numbers.issubset(passage_numbers):
            continue

        query_negations = query_terms & _NEGATIONS
        if not query_negations.issubset(set(_meaningful_tokens(passage))):
            continue

        return AnswerResult(
            answer=passage,
            source_title=chunk["title"],
            section=chunk.get("section"),
        )

    return AnswerResult(FALLBACK_ANSWER)
