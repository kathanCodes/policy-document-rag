"""
config.py — Central Configuration
==================================
Single source of truth for all tunable parameters in the RAG pipeline.
Change values here and they propagate everywhere automatically.

Why a config file?
- No magic numbers scattered across files
- Easy to experiment (just change one value)
- Easy to understand what each parameter does
"""

import os
from dotenv import load_dotenv

# Load .env file so os.getenv() picks up GOOGLE_API_KEY
load_dotenv()


# ─────────────────────────────────────────────
# 🔑  API Keys
# ─────────────────────────────────────────────
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")


# ─────────────────────────────────────────────
# 🤖  LLM Settings  (Google Gemini — FREE)
# ─────────────────────────────────────────────
# gemini-1.5-flash  → fastest, free, good quality   ✅ RECOMMENDED
# gemini-1.5-pro    → slower, free with limits, higher quality
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

# How "creative" vs "deterministic" the LLM answers are.
# 0.0 = always picks the most likely token (precise, consistent)
# 1.0 = more random / creative
# For policy Q&A we want low temperature → factual, consistent answers
LLM_TEMPERATURE = 0.1

# Max tokens the LLM can output in a single response
LLM_MAX_OUTPUT_TOKENS = 1024


# ─────────────────────────────────────────────
# 📄  Document Chunking
# ─────────────────────────────────────────────
# How many characters per chunk.
# Too large  → LLM gets too much irrelevant text, misses the point
# Too small  → context is cut mid-sentence, answers are incomplete
# 1000-1500 chars is the sweet spot for policy docs.
CHUNK_SIZE = 1200

# How many characters two adjacent chunks overlap.
# Overlap ensures that sentences crossing chunk boundaries are captured.
CHUNK_OVERLAP = 200


# ─────────────────────────────────────────────
# 🔢  Embeddings  (100% FREE — runs locally)
# ─────────────────────────────────────────────
# This model runs on your machine — no API key, no cost.
# It converts text → 384-dimensional vectors.
# "all-MiniLM-L6-v2" is tiny (90MB), fast, and surprisingly good.
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Vector dimension must match the embedding model output
# all-MiniLM-L6-v2 → 384 dimensions
EMBEDDING_DIMENSION = 384


# ─────────────────────────────────────────────
# 🗃️  Vector Store (FAISS — local, FREE)
# ─────────────────────────────────────────────
# Directory to save the FAISS index so you don't re-embed on every run
VECTOR_STORE_PATH = "./vector_store_index"


# ─────────────────────────────────────────────
# 🔍  Retrieval Settings
# ─────────────────────────────────────────────
# How many chunks to fetch from the vector store per query.
# More chunks = more context for LLM = slower + potentially noisier.
# 4-6 is the sweet spot for most policy documents.
TOP_K_CHUNKS = 5

# Minimum similarity score (cosine) to include a chunk.
# 0.0 = include everything | 1.0 = only exact matches
# 0.3 means "at least somewhat related" — filters garbage chunks
SIMILARITY_THRESHOLD = 0.3


# ─────────────────────────────────────────────
# 📝  Prompt Template
# ─────────────────────────────────────────────
# This is the exact prompt sent to Gemini.
# {context} → replaced with retrieved chunks
# {question} → replaced with user's question
RAG_PROMPT_TEMPLATE = """You are an expert policy analyst. Use ONLY the provided context 
to answer the question. If the answer is not in the context, say 
"I could not find information about this in the provided document."

Be precise, concise, and cite specific sections or clauses when possible.

CONTEXT FROM POLICY DOCUMENT:
{context}

QUESTION:
{question}

ANSWER:"""
