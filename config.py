"""
config.py — Central Configuration
==================================
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# 🔑  API Keys (Switched to Groq)
# ─────────────────────────────────────────────
# 1. First try regular environment variables (for local development)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# 2. If empty, try Streamlit Secrets (for Streamlit Cloud deployment)
if not GROQ_API_KEY and "GROQ_API_KEY" in st.secrets:
    GROQ_API_KEY = st.secrets["GROQ_API_KEY"]

# ─────────────────────────────────────────────
# 🤖  LLM Settings (Groq / Llama 3)
# ─────────────────────────────────────────────
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
LLM_TEMPERATURE = 0.1
LLM_MAX_OUTPUT_TOKENS = 1024

# ─────────────────────────────────────────────
# 📄  Document Chunking
# ─────────────────────────────────────────────
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

# ─────────────────────────────────────────────
# 🔢  Embeddings  (100% FREE — runs locally)
# ─────────────────────────────────────────────
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

# ─────────────────────────────────────────────
# 🗃️  Vector Store (FAISS — local, FREE)
# ─────────────────────────────────────────────
VECTOR_STORE_PATH = "./vector_store_index"

# ─────────────────────────────────────────────
# 🔍  Retrieval Settings
# ─────────────────────────────────────────────
TOP_K_CHUNKS = 5

# FIXED: Increased from 0.01 to 0.25 to filter out irrelevant garbage context
SIMILARITY_THRESHOLD = 0.25 

# ─────────────────────────────────────────────
# 📝  Prompt Template
# ─────────────────────────────────────────────
# FIXED: Made the persona general-purpose so it works well for research papers, 
# articles, and general documents instead of just "Policy Documents"
RAG_PROMPT_TEMPLATE = """You are a highly capable AI research assistant. 
Use ONLY the provided context to answer the question. 

If the answer is not explicitly contained within the context, simply state: 
"I could not find information about this in the provided document." 
Do not hallucinate or guess.

Be precise, concise, and cite specific sections or concepts from the text when possible.

CONTEXT FROM UPLOADED DOCUMENT:
{context}

QUESTION:
{question}

ANSWER:"""
