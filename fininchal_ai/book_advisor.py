import re

import google.generativeai as genai
import PyPDF2
import streamlit as st


def _get_model():
    api_key = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-1.5-flash")


def _truncate_words(text, max_words=12000):
    words = str(text or "").split()
    return " ".join(words[:max_words])


def extract_book_text(pdf_file):
    try:
        reader = PyPDF2.PdfReader(pdf_file)
        chunks = []
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
        return re.sub(r"\s+", " ", " ".join(chunks)).strip()
    except Exception:
        return ""


def identify_book(book_text):
    text = str(book_text or "").lower()
    if "rich dad" in text:
        return "Rich Dad Poor Dad - Robert Kiyosaki"
    if "intelligent investor" in text:
        return "The Intelligent Investor - Benjamin Graham"
    if "think and grow" in text:
        return "Think and Grow Rich - Napoleon Hill"
    if "psychology of money" in text:
        return "Psychology of Money - Morgan Housel"
    return "Your Uploaded Book"


def get_book_advice(book_text, user_expenses_summary):
    prompt = (
        "You are a practical Indian financial advisor. Use this book text and user spending "
        "summary to give 5 specific, concise action points.\n\n"
        f"User spending summary:\n{user_expenses_summary}\n\n"
        f"Book text:\n{_truncate_words(book_text)}"
    )
    try:
        model = _get_model()
        response = model.generate_content(prompt)
        return response.text
    except Exception:
        book = identify_book(book_text)
        return (
            f"1. Use the core lesson from {book}: track cash flow before chasing returns.\n"
            f"2. Review your spending summary ({user_expenses_summary}) and cut one weak category this month.\n"
            "3. Move savings first, then spend what remains.\n"
            "4. Build an emergency buffer before taking risky investments.\n"
            "5. Convert one recurring expense into a monthly SIP contribution."
        )


def show_book_advisor():
    st.subheader("📚 Book Advisor")
    uploaded_pdf = st.file_uploader("Upload a finance book PDF", type=["pdf"])

    if uploaded_pdf is None:
        return

    cache_key = f"book_text_{uploaded_pdf.name}_{uploaded_pdf.size}"
    if st.session_state.get("book_cache_key") != cache_key:
        st.session_state.book_cache_key = cache_key
        st.session_state.book_text = extract_book_text(uploaded_pdf)

    book_text = st.session_state.get("book_text", "")
    if not book_text:
        st.warning("Could not extract text from this PDF.")
        return

    st.success(f"Loaded {identify_book(book_text)}")

    question = ""
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Summarise Book", use_container_width=True):
            question = "Summarise this book in simple, practical language."
    with col2:
        if st.button("Top 5 Tips", use_container_width=True):
            question = "Give the top 5 personal finance tips from this book."
    with col3:
        if st.button("India Relevance", use_container_width=True):
            question = "Explain how this book applies to Indian users, including SIP, PPF, ELSS, NPS, and tax planning."

    custom_question = st.text_input("Ask a custom question about this book")
    if custom_question:
        question = custom_question

    if not question:
        return

    prompt = (
        "You are a helpful Indian personal finance advisor. Answer using the uploaded book. "
        "Be practical, concise, and relevant for Indian users.\n\n"
        f"Book text:\n{_truncate_words(book_text)}\n\n"
        f"Question: {question}"
    )
    try:
        model = _get_model()
        with st.spinner("Asking Gemini..."):
            response = model.generate_content(prompt)
        st.write(response.text)
    except Exception as exc:
        st.error(f"Book Advisor error: {exc}")
