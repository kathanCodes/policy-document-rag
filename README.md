# 🔍 RAG Pipeline for Policy Documents

A complete Retrieval-Augmented Generation (RAG) pipeline using **free LLMs** (Google Gemini) to answer precise questions from large policy documents.

## 📁 Project Structure

```
rag-pipeline/
├── README.md               ← This file
├── requirements.txt        ← Python dependencies
├── .env.example            ← API key template
├── config.py               ← Central configuration
├── document_processor.py   ← PDF/DOCX loading & chunking
├── embedder.py             ← Text → vector embeddings (free)
├── vector_store.py         ← FAISS vector database
├── retriever.py            ← Semantic search logic
├── llm_handler.py          ← Gemini LLM integration (free)
├── rag_pipeline.py         ← Main pipeline orchestrator
├── app.py                  ← Streamlit web UI
└── test_pipeline.py        ← Test & demo script
```

## 🚀 Quick Start

### 1. Get Your FREE API Key
- Go to: https://aistudio.google.com/app/apikey
- Sign in with Google → Click "Create API Key"
- Copy your key

### 2. Install & Setup
```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env and paste your API key
```

### 3. Run
```bash
# Option A: Web UI
streamlit run app.py

# Option B: Command line test
python test_pipeline.py
```

## 🆓 Why Google Gemini?
- **Free tier**: 15 requests/minute, 1500 requests/day
- **Gemini 1.5 Flash**: Fast, accurate, handles long contexts
- **No credit card required**
