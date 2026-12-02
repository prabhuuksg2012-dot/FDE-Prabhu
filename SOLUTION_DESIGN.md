# Docs Q&A Assistant — Solution Design

## Problem statement

Solstice Learning's support team repeatedly answers questions that are already covered in its product documentation. Administrators need a quick way to find those answers without searching through multiple articles. The assistant should return information directly supported by the supplied docs and clearly say when the docs do not answer a question.

## The customer

Solstice Learning provides an online-course platform to corporate training teams. Elena Torres, Head of Support, is the business stakeholder. Her priority is avoiding fabricated answers, even if that means some answerable questions receive the fallback.

## Assumptions

- The six supplied documentation articles are authoritative and available locally in `starter_kit/data/docs.json`.
- The initial collection is small, stable, and read-only; there is one question per submission.
- The article title and document ID are the source information available for attribution. The supplied prose has no section headings.
- Extracting exact supporting text is preferable to generating a paraphrase for this first version.
- The exact fallback is appropriate whenever meaningful terms, relevant supporting sentences, or a requested numeric detail are missing.

## Proposed approach

The application separates a small Streamlit interface (`app.py`) from retrieval and answer validation (`qa_engine.py`). It reads the original JSON articles through the starter utility, then groups complete sentences into passages of roughly 400 characters. This improves the starter chunker, which previously discarded text after its last full chunk. Every passage retains its document ID and title.

Questions and passages are lowercased, punctuation is removed, common function words are ignored, and simple plural/verb endings are normalized. Negations and numbers remain meaningful; `max`/`maximum` are normalized to `limit`. The starter keyword matcher ranks passages by **query-term coverage**: the number of distinct meaningful question terms present in a passage divided by the number of distinct meaningful question terms in the question. The default minimum is **0.75**, and a question must contain at least two meaningful terms. A candidate must also meet the same coverage threshold within the extractable passage. A number explicitly requested in the question must appear in that passage. These gates reject unrelated matches and prevent a matching topic from being treated as evidence for a specific unsupported number.

For an accepted result, the engine returns up to three consecutive sentences verbatim and includes the article title. The supplied documents do not provide section headings. If evidence does not pass validation, the engine returns exactly: “I don't have an answer for that in the available documentation.” The UI reports document-loading errors as errors rather than presenting them as ordinary unanswered questions.

The threshold is a conservative starting point chosen against the actual six-article corpus and its five example questions: the four questions associated with a document retrieve that document, while the Salesforce question returns the fallback. It is an adjustable engine parameter, not a probability or statistically validated confidence score. The threshold is based on a tiny, synthetic test set; before production, it should be evaluated with real support questions and reviewed examples, emphasizing false-positive answers.

## Trade-offs and limitations

Keyword retrieval is easy to inspect, deterministic, inexpensive, and requires no API key or external service. It is less capable than semantic search: paraphrases with different terminology, ambiguous requests, and multi-part questions can be rejected or matched poorly. A passage can share words with a question without answering its intent, so keyword coverage is only one part of validation; the extract-level check and exact-number check provide additional safeguards but cannot prove entailment. Returning excerpts avoids unsupported generated prose but may provide less polished answers.

## With more time or data

I would collect representative, privacy-reviewed support questions and label whether each is answerable and which passage supports it. I would then tune the conservative threshold against false-answer and abstention rates, add focused synonym/phrase handling only where evaluation supports it, and test changes against a held-out set. If the documentation grew substantially, I would assess a lightweight search index while retaining source citations and the explicit abstention behavior.
