# Docs Q&A Assistant

A minimal Streamlit application that answers questions with excerpts from the six supplied Solstice Learning documentation articles. It uses deterministic keyword matching and returns the exact fallback response when evidence is insufficient. It does not use external AI services or require API keys.

## Run locally

Use Python 3.10 or later:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Ask a question in the input and select **Ask Question**. Supported answers display the source document; no section heading is provided in the supplied articles.

## Run tests

```powershell
python -m pytest
```

## Known limitations

- Retrieval is based on normalized keywords, not semantic understanding. Synonyms, complex questions, and multi-part questions can be missed.
- The conservative evidence checks can reject questions whose answer is present but expressed with different terminology. This is preferable to showing unsupported details.
- Answers are short extracts from the original prose; the application does not synthesize or reconcile information across articles.
- The supplied JSON articles contain no section headings, so only article titles are shown as source attribution.
- The small, fixed corpus is loaded locally. A larger or frequently changing collection would need a more robust indexing and document-refresh approach.
