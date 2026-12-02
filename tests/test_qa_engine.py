import json
from pathlib import Path

import pytest

from qa_engine import FALLBACK_ANSWER, answer_question
from starter_kit.docs_qa_utils import chunk_all_docs, chunk_text, load_docs

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "starter_kit" / "data"


@pytest.fixture(scope="module")
def docs():
    return load_docs(DATA_DIR / "docs.json")


@pytest.fixture(scope="module")
def chunks(docs):
    return chunk_all_docs(docs)


@pytest.fixture(scope="module")
def examples():
    data = json.loads((DATA_DIR / "example_questions.json").read_text(encoding="utf-8"))
    return data["example_questions"]


def test_all_example_questions_match_expected_document_or_fallback(chunks, examples):
    for example in examples:
        result = answer_question(example["question"], chunks)
        if example["expected_doc_id"] is None:
            assert result.answer == FALLBACK_ANSWER
            assert not result.supported
        else:
            assert result.supported
            matching_chunks = [
                chunk for chunk in chunks
                if chunk["doc_id"] == example["expected_doc_id"]
            ]
            assert result.source_title == matching_chunks[0]["title"]
            assert any(result.answer in chunk["text"] for chunk in matching_chunks)


@pytest.mark.parametrize(
    ("question", "expected_title", "answer_fragment"),
    [
        ("Where do I start a password reset?", "Resetting Your Password", "Forgot password?"),
        ("What's the CSV export limit?", "Exporting Reports to CSV", "10,000 rows"),
        ("How often does billing renew?", "Understanding Billing Cycles", "renews monthly"),
    ],
)
def test_supported_questions_return_extracts_and_sources(chunks, question, expected_title, answer_fragment):
    result = answer_question(question, chunks)

    assert result.supported
    assert result.source_title == expected_title
    assert answer_fragment in result.answer


@pytest.mark.parametrize(
    "question",
    [
        "What's the CSV export file size limit?",
        "How many Salesforce integrations are supported?",
        "What is the office address?",
    ],
)
def test_unsupported_or_keyword_adjacent_questions_use_exact_fallback(chunks, question):
    assert answer_question(question, chunks).answer == FALLBACK_ANSWER


def test_empty_question_uses_exact_fallback(chunks):
    assert answer_question(" \t\n ", chunks).answer == FALLBACK_ANSWER


def test_uppercase_and_punctuation_are_normalized(chunks):
    result = answer_question("WHAT'S the MAXIMUM number of CSV rows?!", chunks)

    assert result.supported
    assert result.source_title == "Exporting Reports to CSV"
    assert "10,000 rows" in result.answer


def test_paraphrased_supported_question_returns_relevant_source(chunks):
    result = answer_question("What is the maximum row count for a CSV export?", chunks)

    assert result.supported
    assert result.source_title == "Exporting Reports to CSV"
    assert "10,000 rows" in result.answer


def test_specific_number_must_be_supported_by_passage(chunks):
    assert answer_question("Can I export 50000 rows to CSV?", chunks).answer == FALLBACK_ANSWER


def test_negation_is_preserved_in_support_checks(chunks):
    result = answer_question("Can I not use an expired password reset link?", chunks)

    assert result.supported
    assert "don't try to reuse" in result.answer


def test_comma_formatted_document_number_matches_question(chunks):
    result = answer_question("Can I export 10,000 rows as CSV?", chunks)

    assert result.supported
    assert "10,000 rows" in result.answer


def test_chunking_preserves_the_final_sentence():
    text = "First complete sentence. " + "Additional details " * 25 + ". Final retained sentence."

    chunks = chunk_text(text, chunk_size=40)

    assert chunks[-1] == "Final retained sentence."
    assert "First complete sentence." in " ".join(chunks)
    assert "Additional details" in " ".join(chunks)


def test_loader_reports_invalid_document_shape(tmp_path):
    invalid_data = tmp_path / "invalid.json"
    invalid_data.write_text('{"docs": [{"title": "Missing fields"}]}', encoding="utf-8")

    with pytest.raises(ValueError, match="doc_id"):
        load_docs(invalid_data)
