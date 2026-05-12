"""
app.py — Streamlit Web Interface
==================================
WHAT THIS FILE DOES:
  Provides a browser-based UI for the RAG pipeline.
  Users can upload a policy PDF and ask questions without writing any code.

HOW TO RUN:
  streamlit run app.py

WHAT IS STREAMLIT?
  A Python library that turns Python scripts into interactive web apps.
  No HTML/CSS/JS knowledge required. st.button() creates a button, etc.
  The script re-runs top-to-bottom every time the user interacts with it.
  st.session_state persists variables across re-runs.
"""

import streamlit as st
import tempfile
import os

# Page configuration — must be first Streamlit call
st.set_page_config(
    page_title="Policy Document Q&A",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for a clean look
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1e3a5f;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    .answer-box {
        background-color: #f0f7ff;
        border-left: 4px solid #2563eb;
        padding: 1rem 1.5rem;
        border-radius: 0 8px 8px 0;
        margin: 1rem 0;
    }
    .source-box {
        background-color: #f9fafb;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-top: 0.5rem;
        font-size: 0.85rem;
    }
    .stat-card {
        background-color: #fff;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


# ─── Initialize pipeline (cached so it loads only once) ──────────────────────

@st.cache_resource(show_spinner="Loading AI models...")
def get_pipeline():
    """
    st.cache_resource: runs only once per session.
    Reuse the same pipeline object across all re-runs.
    This prevents re-loading the 90MB embedding model on every interaction.
    """
    from rag_pipeline import RAGPipeline
    return RAGPipeline()


# ─── UI Layout ────────────────────────────────────────────────────────────────

st.markdown('<div class="main-header">📋 Policy Document Q&A</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Upload a policy document and ask questions in plain English</div>', unsafe_allow_html=True)

# Sidebar — settings + document upload
with st.sidebar:
    st.header("⚙️ Setup")

    # API Key input
    api_key_input = st.text_input(
        "Google Gemini API Key",
        type="password",
        placeholder="Paste your API key here",
        help="Get a free key at: https://aistudio.google.com/app/apikey",
    )

    if api_key_input:
        os.environ["GOOGLE_API_KEY"] = api_key_input
        st.success("API key set ✓")

    st.divider()

    # Document upload
    st.header("📁 Document")
    uploaded_file = st.file_uploader(
        "Upload Policy Document",
        type=["pdf", "docx", "txt"],
        help="Supported: PDF, Word (.docx), plain text",
    )

    top_k = st.slider(
        "Chunks to retrieve",
        min_value=2,
        max_value=10,
        value=5,
        help="More chunks = more context but slower. 4-6 is optimal.",
    )

    st.divider()
    st.markdown("**How it works:**")
    st.markdown("""
    1. Upload your policy PDF
    2. We split it into chunks & embed them
    3. Your question finds the most relevant chunks
    4. Gemini generates a precise answer
    """)
    st.markdown("---")
    st.markdown("🆓 Powered by **Google Gemini** (free tier)")
    st.markdown("🔒 Embeddings run **locally** on your machine")

# Main area
col1, col2 = st.columns([3, 2])

with col1:
    pipeline = get_pipeline()

    # Handle document upload and indexing
    if uploaded_file is not None:
        # Save to a temp file (Streamlit gives us bytes, not a path)
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=f".{uploaded_file.name.split('.')[-1]}"
        ) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        # Only re-index if the file changed
        if st.session_state.get("indexed_file") != uploaded_file.name:
            with st.spinner(f"📚 Indexing '{uploaded_file.name}'... (this takes ~30s for large PDFs)"):
                try:
                    result = pipeline.index_document(tmp_path, force_reindex=True)
                    st.session_state["indexed_file"] = uploaded_file.name
                    st.success(f"✅ Indexed {result['chunks']} chunks from '{uploaded_file.name}'")
                except Exception as e:
                    st.error(f"❌ Indexing failed: {e}")

        os.unlink(tmp_path)  # clean up temp file

    # Q&A area
    st.subheader("💬 Ask a Question")

    # Example questions
    example_questions = [
        "What is the claim submission deadline?",
        "What exclusions apply to this policy?",
        "How is the premium calculated?",
        "What documents are required for a claim?",
        "What is the coverage limit?",
    ]
    selected_example = st.selectbox(
        "Or pick an example question:",
        ["(type your own below)"] + example_questions,
    )

    question = st.text_area(
        "Your question:",
        value="" if selected_example == "(type your own below)" else selected_example,
        height=80,
        placeholder="e.g. What is the deadline for submitting a claim?",
    )

    ask_btn = st.button("🔍 Ask", type="primary", disabled=not pipeline.is_indexed)

    if not pipeline.is_indexed:
        st.info("👈 Upload a document first to start asking questions.")

    if ask_btn and question.strip():
        if not os.environ.get("GOOGLE_API_KEY"):
            st.error("Please enter your Google Gemini API key in the sidebar.")
        else:
            with st.spinner("Thinking..."):
                result = pipeline.ask(question, top_k=top_k)

            # Display answer
            st.markdown("### 📝 Answer")
            st.markdown(
                f'<div class="answer-box">{result["answer"]}</div>',
                unsafe_allow_html=True,
            )

            # Display sources
            if result["sources"]:
                with st.expander(f"📚 Sources ({result['retrieved_chunks']} chunks retrieved)"):
                    for i, src in enumerate(result["sources"], 1):
                        st.markdown(
                            f'<div class="source-box">'
                            f'<b>#{i} — {src["source"]}</b> | Chunk {src["chunk_index"]} | '
                            f'Similarity: {src["similarity"]}<br>'
                            f'<i>{src["preview"]}</i>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

# Right column — stats
with col2:
    st.subheader("📊 Pipeline Stats")
    stats = pipeline.stats

    if stats["indexed"]:
        st.markdown(f"""
        <div class="stat-card">
            <h2>{stats['total_chunks']}</h2>
            <p>Total Chunks Indexed</p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(f"**Sources:** {', '.join(stats['sources'])}")
        st.markdown(f"**Embedding model:** `{stats['embedding_model']}`")
        st.markdown(f"**LLM:** `{stats['llm_model']}`")
    else:
        st.info("No document indexed yet.")

    st.subheader("🔬 About This Pipeline")
    st.markdown("""
    | Component | Tool | Cost |
    |-----------|------|------|
    | Embeddings | sentence-transformers | 🆓 Free |
    | Vector DB | FAISS (local) | 🆓 Free |
    | LLM | Gemini 1.5 Flash | 🆓 Free tier |
    | UI | Streamlit | 🆓 Free |
    """)
