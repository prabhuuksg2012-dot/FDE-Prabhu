"""Streamlit interface for the Docs Q&A Assistant."""

from pathlib import Path

import streamlit as st

from qa_engine import answer_question
from starter_kit.docs_qa_utils import chunk_all_docs, load_docs

DOCS_PATH = Path(__file__).parent / "starter_kit" / "data" / "docs.json"


@st.cache_data
def load_chunks():
    return chunk_all_docs(load_docs(DOCS_PATH))


st.title("Docs Q&A Assistant")
st.caption("Ask a question about Solstice Learning's documentation.")

try:
    chunks = load_chunks()
except (OSError, ValueError) as error:
    st.error(f"Could not load the documentation: {error}")
    st.stop()

with st.form("question_form"):
    question = st.text_input("Question", placeholder="Enter your question here...")
    submitted = st.form_submit_button("Ask Question")

if submitted:
    result = answer_question(question, chunks)
    if result.supported:
        st.subheader("Answer")
        st.write(result.answer)
        st.caption(f"Source document: {result.source_title}")
        if result.section:
            st.caption(f"Section: {result.section}")
    else:
        st.warning(result.answer)
