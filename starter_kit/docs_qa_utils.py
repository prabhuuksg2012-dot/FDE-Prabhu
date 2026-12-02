"""
Small utility module provided as an optional starting point for the
docs Q&A assistant case study.

Feel free to use, modify, replace, or ignore this entirely -- it is not
guaranteed to be complete or bug-free.
"""
import json
import re

CHUNK_SIZE = 400


def load_docs(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    docs = data.get("docs") if isinstance(data, dict) else None
    if not isinstance(docs, list):
        raise ValueError("The documentation JSON must contain a 'docs' list.")
    for index, doc in enumerate(docs):
        if not isinstance(doc, dict) or not all(
            isinstance(doc.get(key), str) and doc[key].strip()
            for key in ("doc_id", "title", "content")
        ):
            raise ValueError(
                f"Documentation entry {index} must include non-empty "
                "'doc_id', 'title', and 'content' strings."
            )
    return docs


def split_sentences(text):
    """Split prose at sentence boundaries while preserving sentence text."""
    return [
        sentence.strip()
        for paragraph in text.splitlines()
        if paragraph.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph.strip())
        if sentence.strip()
    ]


def chunk_text(text, chunk_size=CHUNK_SIZE):
    """Group whole sentences into searchable passages without dropping text."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero.")

    chunks = []
    current_sentences = []
    current_length = 0
    for sentence in split_sentences(text):
        added_length = len(sentence) + (1 if current_sentences else 0)
        if current_sentences and current_length + added_length > chunk_size:
            chunks.append(" ".join(current_sentences))
            current_sentences = []
            current_length = 0
            added_length = len(sentence)
        current_sentences.append(sentence)
        current_length += added_length

    if current_sentences:
        chunks.append(" ".join(current_sentences))
    return chunks


def chunk_all_docs(docs, chunk_size=CHUNK_SIZE):
    """Return searchable passages with their original document attribution."""
    all_chunks = []
    for doc in docs:
        for idx, chunk in enumerate(chunk_text(doc["content"], chunk_size)):
            all_chunks.append({
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "chunk_index": idx,
                "section": None,
                "text": chunk,
            })
    return all_chunks


def normalize_text(text):
    text = text.lower()
    text = re.sub(r"\bcan't\b", "cannot", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"n't\b", " not", text)
    for suffix, replacement in (
        ("'re", " are"),
        ("'ve", " have"),
        ("'ll", " will"),
        ("'d", " would"),
        ("'m", " am"),
    ):
        text = text.replace(suffix, replacement)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return [_normalize_token(tok) for tok in text.split() if len(tok) > 1 or tok.isdigit()]


def _normalize_token(token):
    if token in {"max", "maximum"}:
        return "limit"
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 4 and token.endswith("ing"):
        return token[:-3]
    if len(token) > 4 and token.endswith("ed"):
        return token[:-2]
    if len(token) > 3 and token.endswith("es"):
        return token[:-2]
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def keyword_overlap_score(query_tokens, chunk_tokens):
    shared = set(query_tokens) & set(chunk_tokens)
    query_terms = set(query_tokens)
    if not query_terms:
        return 0.0
    return len(shared) / len(query_terms)


def find_best_chunks(question, chunks, top_n=3, stop_words=None):
    q_tokens = normalize_text(question)
    if stop_words is not None:
        q_tokens = [token for token in q_tokens if token not in stop_words]
    scored = []
    for chunk in chunks:
        chunk_tokens = normalize_text(chunk["text"])
        if stop_words is not None:
            chunk_tokens = [token for token in chunk_tokens if token not in stop_words]
        score = keyword_overlap_score(q_tokens, chunk_tokens)
        scored.append((score, chunk))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:top_n]
