# Docs Q&A Assistant

A small, local question-answering app for Solstice Learning administrators. Enter a question about the supplied product documentation and the app returns a short extract from a relevant article with its title. If the documentation does not provide enough evidence, it responds:

> I don't have an answer for that in the available documentation.

The app uses deterministic keyword matching and extractive answers. It does not call an LLM or external service, and it requires no API key.

## Requirements

- Python 3.10 or later
- Internet access for the initial installation of the Python packages in `requirements.txt`
- Windows PowerShell commands are shown below; the app itself is cross-platform

## Install and run on Windows

Open a terminal in the project root (the directory containing `app.py`), then run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit prints a local address, usually `http://localhost:8501`, and opens the app in your browser. To stop the app, press **Ctrl+C** in the terminal.

If `python` is not recognized, install Python 3.10+ and ensure it is available on `PATH`, or replace `python` with the full path to your Python executable.

## Ask a question

1. Type a plain-English question into **Enter your question here...**
2. Select **Ask Question**.
3. If relevant evidence is found, read the extract under **Answer** and check its source document.
4. If evidence is insufficient, the app displays the exact fallback message above.

Example questions covered by the provided articles:

- How do I reset my password?
- How long do I have to use a password reset link before it expires?
- What's the maximum number of rows I can export to CSV?
- What are the API rate limits for the Growth plan?
- Can I connect Solstice to Salesforce? *(Intentionally unsupported; expect the fallback.)*

The full, unchanged example set is in [`starter_kit/data/example_questions.json`](./starter_kit/data/example_questions.json).

## Documentation included

The source corpus is the six articles in [`starter_kit/data/docs.json`](./starter_kit/data/docs.json):

- Resetting Your Password
- Inviting Team Members
- Exporting Reports to CSV
- Understanding Billing Cycles
- Setting Up Single Sign-On (SSO)
- API Rate Limits

The corpus is supplied as JSON. Each article has a document ID, title, and original content. The articles do not contain section headings, so the app attributes answers to the article title only. The original documentation and examples are not modified by the app.

## How it works

1. **Load:** `app.py` reads and caches the local JSON documentation via `starter_kit/docs_qa_utils.py`. Invalid document data or file access problems are shown as an error in the interface.
2. **Chunk:** The starter helper groups complete sentences into passages of around 400 characters and retains the document ID, title, and passage text. It does not drop a trailing partial chunk.
3. **Normalize:** Matching is case-insensitive, removes punctuation, handles common contractions and simple word endings, and ignores common stop words. Numbers and negations are retained; `max` and `maximum` are normalized to `limit`.
4. **Rank:** The engine compares distinct meaningful terms in the question with terms in each passage. The score is **query-term coverage**: matching question terms divided by all meaningful question terms. It is not a probability.
5. **Validate and answer:** The default minimum query coverage is `0.75`; questions need at least two meaningful terms. The selected extract must also meet the coverage threshold. If the question includes a number, that number must occur in the extract; queried negations must also be present. Accepted answers contain up to three consecutive sentences copied from the article. Otherwise, the engine returns the exact fallback.

The threshold is an initial conservative setting informed by this small synthetic corpus and its five supplied questions, not a statistically validated confidence threshold. It can be adjusted through `MIN_RELEVANCE_SCORE` in `qa_engine.py` or overridden in a call to `answer_question`.

## Project layout

```text
app.py                         Streamlit UI and document loading
qa_engine.py                   Retrieval, evidence checks, extractive answers
starter_kit/
  docs_qa_utils.py             JSON loading, chunking, and keyword helpers
  data/
    docs.json                  Six source articles
    example_questions.json     Five provided examples
tests/
  test_qa_engine.py            Focused retrieval and answer tests
requirements.txt               Streamlit and pytest
README.md                      Run instructions and project guide
SOLUTION_DESIGN.md             Assumptions, design choices, and trade-offs
```

## Run tests

From the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The test suite checks all five supplied questions, relevant and irrelevant questions, unsupported requests that share keywords, empty input, punctuation and capitalization, a paraphrase, number and negation handling, source attribution, and document chunking/loading behavior.

## Dependencies

- [Streamlit](https://streamlit.io/) provides the single-page web interface.
- [pytest](https://pytest.org/) runs the automated tests.
- Document loading and text processing use Python's standard library.

No database, external AI API, vector store, or backend service is used.

## Limitations

- Keyword search is not semantic search. Questions using unrelated synonyms, ambiguous wording, or multiple independent requests may be missed or rejected.
- Shared keywords cannot prove that a passage answers the user's intent. The coverage, numeric, and negation checks reduce some unsupported matches, but do not establish logical entailment.
- The conservative gates can reject a supported question; this version favors abstaining over guessing.
- Answers are copied excerpts, not synthesized explanations, and information spread across multiple passages is not combined.
- The supplied corpus is small and static. There is no document upload, editing, authentication, conversation history, analytics, or production hosting setup.

For design assumptions, rationale, trade-offs, and possible next steps, see [`SOLUTION_DESIGN.md`](./SOLUTION_DESIGN.md).
