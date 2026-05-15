"""
app.py — Streamlit Web Interface
==================================
"""

import streamlit as st
import tempfile
import os

st.set_page_config(
    page_title="Policy Document Q&A",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# FIXED CSS: Added explicit text colors (color: #1f2937;) so it works in Dark Mode
st.markdown("""
<style>
    .main-header { font-size: 2.2rem; font-weight: 700; color: #1e3a5f; margin-bottom: 0.2rem; }
    .sub-header { font-size: 1rem; color: #6b7280; margin-bottom: 2rem; }
    .answer-box { background-color: #f0f7ff; color: #1f2937; border-left: 4px solid #2563eb; padding: 1rem 1.5rem; border-radius: 0 8px 8px 0; margin: 1rem 0; }
    .source-box { background-color: #f9fafb; color: #1f2937; border: 1px solid #e5e7eb; border-radius: 8px; padding: 0.75rem 1rem; margin-top: 0.5rem; font-size: 0.85rem; }
    .stat-card { background-color: #fff; color: #1f2937; border: 1px solid #e5e7eb; border-radius: 8px; padding: 1rem; text-align: center; }
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading AI models...")
def get_pipeline():
    from rag_pipeline import RAGPipeline
    return RAGPipeline()


st.markdown('<div class="main-header">📋 Policy Document Q&A</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Upload a policy document and ask questions in plain English</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Setup")

    api_key_input = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="Paste your API key here",
        help="Get a free key at: https://console.groq.com/keys",
    )

    if api_key_input:
        os.environ["GROQ_API_KEY"] = api_key_input
        st.success("API key set ✓")

    st.divider()

    st.header("📁 Document")
    uploaded_file = st.file_uploader(
        "Upload Policy Document",
        type=["pdf", "docx", "txt"],
    )

    top_k = st.slider(
        "Chunks to retrieve", min_value=2, max_value=10, value=5,
    )

    st.divider()
    st.markdown("**How it works:**")
    st.markdown("""
    1. Upload your policy PDF
    2. We split it into chunks & embed them
    3. Your question finds the most relevant chunks
    4. Groq generates a precise answer
    """)
    st.markdown("---")
    st.markdown("🆓 Powered by **Groq / Llama 3** (free tier)")
    st.markdown("🔒 Embeddings run **locally** on your machine")

col1, col2 = st.columns([3, 2])

# ADDED: Initialize session state to save the latest answer
if "last_result" not in st.session_state:
    st.session_state.last_result = None

with col1:
    pipeline = get_pipeline()

    if uploaded_file is not None:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        if st.session_state.get("indexed_file") != uploaded_file.name:
            with st.spinner(f"📚 Indexing '{uploaded_file.name}'..."):
                try:
                    result = pipeline.index_document(tmp_path, force_reindex=True)
                    st.session_state["indexed_file"] = uploaded_file.name
                    # Clear old result when new document is uploaded
                    st.session_state.last_result = None 
                    st.success(f"✅ Indexed {result['chunks']} chunks from '{uploaded_file.name}'")
                except Exception as e:
                    st.error(f"❌ Indexing failed: {e}")

        os.unlink(tmp_path) 

    st.subheader("💬 Ask a Question")

    question = st.text_area(
        "Your question:",
        height=80,
        placeholder="e.g. What is the deadline for submitting a claim?"
    )

    ask_btn = st.button("🔍 Ask", type="primary", disabled=not pipeline.is_indexed)

    if not pipeline.is_indexed:
        st.info("👈 Upload a document first to start asking questions.")

    # Process the question
    if ask_btn and question.strip():
        if not os.environ.get("GROQ_API_KEY"):
            st.error("Please enter your Groq API key in the sidebar.")
        else:
            with st.spinner("Thinking..."):
                # Save the result into session state so it doesn't disappear
                st.session_state.last_result = pipeline.ask(question, top_k=top_k)

    # Display the result (Always pulled from session state so it survives re-runs)
    if st.session_state.last_result:
        res = st.session_state.last_result
        st.markdown("### 📝 Answer")
        st.markdown(f'<div class="answer-box">{res["answer"]}</div>', unsafe_allow_html=True)

        if res["sources"]:
            with st.expander(f"📚 Sources ({res['retrieved_chunks']} chunks retrieved)"):
                for i, src in enumerate(res["sources"], 1):
                    # Safely handle missing chunk indices if any
                    chunk_idx = src.get("chunk_index", "N/A")
                    st.markdown(
                        f'<div class="source-box"><b>#{i} — {src["source"]}</b> | Chunk {chunk_idx} | Similarity: {src["similarity"]}<br><i>{src["preview"]}</i></div>',
                        unsafe_allow_html=True,
                    )

with col2:
    st.subheader("📊 Pipeline Stats")
    stats = pipeline.stats

    if stats["indexed"]:
        st.markdown(f"""
        <div class="stat-card"><h2 style="color:#1f2937;">{stats['total_chunks']}</h2><p>Total Chunks Indexed</p></div>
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
    | LLM | Groq (Llama 3) | 🆓 Free tier |
    | UI | Streamlit | 🆓 Free |
    """)