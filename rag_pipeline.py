"""
rag_pipeline.py — Main Pipeline Orchestrator
=============================================
WHAT THIS FILE DOES:
  Ties all components together into a clean, usable RAG pipeline object.

  Think of this as the "director" file — it doesn't do heavy lifting itself,
  but coordinates document_processor → embedder → vector_store → retriever → llm_handler
  in the right order.

THE COMPLETE RAG FLOW:

  INDEXING PHASE (run once per document):
    Document File
        │
        ▼
    document_processor.py  ──►  List[DocumentChunk]
        │                         (text pieces + metadata)
        ▼
    embedder.py            ──►  np.ndarray of shape (N, 384)
        │                         (each chunk → float vector)
        ▼
    vector_store.py        ──►  FAISS index on disk
                                  (fast similarity search)

  QUERY PHASE (run for every user question):
    User Question
        │
        ▼
    embedder.py            ──►  query vector [384 floats]
        │
        ▼
    retriever.py           ──►  Top-5 relevant chunks
        │
        ▼
    llm_handler.py         ──►  Final answer (grounded in doc)
        │
        ▼
    User sees the answer ✓
"""

import logging
from typing import List, Optional, Dict, Any

from config import (
    VECTOR_STORE_PATH,
    TOP_K_CHUNKS,
    SIMILARITY_THRESHOLD,
    GOOGLE_API_KEY,
)
from document_processor import process_document, process_multiple_documents, DocumentChunk
from embedder import Embedder
from vector_store import VectorStore
from retriever import Retriever
from llm_handler import LLMHandler

# Configure logging — shows timestamps and which module each message comes from
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    High-level RAG pipeline interface.

    Usage:
        pipeline = RAGPipeline()
        pipeline.index_document("policy.pdf")
        answer = pipeline.ask("What is the claim submission deadline?")
        print(answer["answer"])
    """

    def __init__(self, api_key: str = GOOGLE_API_KEY):
        """Initialize all components. Models are loaded here."""
        logger.info("Initializing RAG Pipeline...")

        # Load embedding model (downloads ~90MB on first run)
        self.embedder = Embedder()

        # Initialize LLM (validates API key)
        self.llm = LLMHandler(api_key=api_key)

        # These are set after indexing
        self.vector_store: Optional[VectorStore] = None
        self.retriever: Optional[Retriever] = None

        # Try to load existing index from disk
        if VectorStore.exists(VECTOR_STORE_PATH):
            logger.info("Found existing vector store — loading from disk")
            self._load_existing_store()
        else:
            logger.info("No existing vector store found. Index a document first.")

        logger.info("RAG Pipeline ready ✓")

    # ─── Indexing ─────────────────────────────────────────────────────────────

    def index_document(self, file_path: str, force_reindex: bool = False) -> Dict[str, Any]:
        """
        Load, chunk, embed, and index a document.

        Args:
            file_path:     Path to .pdf, .docx, or .txt file
            force_reindex: If True, re-index even if a saved index exists

        Returns:
            Stats dict: {"chunks": int, "source": str, "status": str}
        """
        if not force_reindex and VectorStore.exists(VECTOR_STORE_PATH):
            # Check if this source is already indexed
            if self.vector_store:
                existing_sources = {
                    c.metadata.get("source") for c in self.vector_store.chunks
                }
                import os
                if os.path.basename(file_path) in existing_sources:
                    logger.info(f"'{file_path}' is already indexed. Pass force_reindex=True to re-index.")
                    return {
                        "status": "already_indexed",
                        "chunks": self.vector_store.total_chunks,
                        "source": file_path,
                    }

        logger.info(f"Indexing document: {file_path}")

        # Step 1: Load and chunk the document
        chunks = process_document(file_path)
        logger.info(f"Document split into {len(chunks)} chunks")

        # Step 2: Embed all chunks (batch processing)
        embeddings = self.embedder.embed_chunks(chunks)

        # Step 3: Build/update vector store
        self.vector_store = VectorStore()
        self.vector_store.add_chunks(chunks, embeddings)

        # Step 4: Save to disk (so we don't re-embed next time)
        self.vector_store.save(VECTOR_STORE_PATH)

        # Step 5: Wire up retriever
        self.retriever = Retriever(self.vector_store, self.embedder)

        logger.info(f"Indexing complete. {len(chunks)} chunks indexed and saved.")
        return {
            "status": "indexed",
            "chunks": len(chunks),
            "source": file_path,
        }

    def index_multiple_documents(self, file_paths: List[str]) -> Dict[str, Any]:
        """Index multiple documents at once into a combined vector store."""
        logger.info(f"Indexing {len(file_paths)} documents...")

        all_chunks = process_multiple_documents(file_paths)
        embeddings = self.embedder.embed_chunks(all_chunks)

        self.vector_store = VectorStore()
        self.vector_store.add_chunks(all_chunks, embeddings)
        self.vector_store.save(VECTOR_STORE_PATH)

        self.retriever = Retriever(self.vector_store, self.embedder)

        return {
            "status": "indexed",
            "chunks": len(all_chunks),
            "sources": file_paths,
        }

    # ─── Querying ─────────────────────────────────────────────────────────────

    def ask(
        self,
        question: str,
        top_k: int = TOP_K_CHUNKS,
        return_sources: bool = True,
    ) -> Dict[str, Any]:
        """
        Answer a question using the indexed documents.

        Args:
            question:       The user's question in natural language
            top_k:          How many chunks to retrieve
            return_sources: Whether to include source info in the result

        Returns:
            {
              "answer":         str,   ← the LLM's answer
              "sources":        list,  ← which doc/chunk the answer came from
              "retrieved_chunks": int, ← how many chunks were found
              "question":       str,
            }
        """
        if not self.retriever:
            return {
                "answer": "❌ No document has been indexed yet. Call index_document() first.",
                "sources": [],
                "retrieved_chunks": 0,
                "question": question,
            }

        logger.info(f"Question: {question}")

        # Step 1: Retrieve relevant chunks
        results = self.retriever.retrieve(question, top_k=top_k)

        if not results:
            return {
                "answer": (
                    "I could not find relevant information in the document to answer this question. "
                    "The topic may not be covered in the indexed policy document."
                ),
                "sources": [],
                "retrieved_chunks": 0,
                "question": question,
            }

        # Step 2: Format retrieved chunks into context string
        context = self.retriever.retrieve_with_context(question, top_k=top_k)

        # Step 3: Generate answer with LLM
        answer = self.llm.generate_answer(question=question, context=context)

        # Build result
        sources = []
        if return_sources:
            for chunk, score in results:
                sources.append({
                    "source": chunk.metadata.get("source", "Unknown"),
                    "chunk_index": chunk.metadata.get("chunk_index"),
                    "similarity": round(score, 3),
                    "preview": chunk.text[:200] + "..." if len(chunk.text) > 200 else chunk.text,
                })

        return {
            "answer": answer,
            "sources": sources,
            "retrieved_chunks": len(results),
            "question": question,
        }

    # ─── Utilities ───────────────────────────────────────────────────────────

    def _load_existing_store(self) -> None:
        """Load a saved vector store and set up the retriever."""
        try:
            self.vector_store = VectorStore.load(VECTOR_STORE_PATH)
            self.retriever = Retriever(self.vector_store, self.embedder)
        except Exception as e:
            logger.warning(f"Could not load existing vector store: {e}")
            self.vector_store = None
            self.retriever = None

    def test_api_connection(self) -> bool:
        """Verify the Gemini API key is working."""
        return self.llm.test_connection()

    @property
    def is_indexed(self) -> bool:
        """True if a document has been indexed and is ready to query."""
        return self.retriever is not None and self.vector_store is not None

    @property
    def stats(self) -> Dict[str, Any]:
        """Return current pipeline stats."""
        if not self.vector_store:
            return {"indexed": False}
        sources = list({c.metadata.get("source") for c in self.vector_store.chunks})
        return {
            "indexed": True,
            "total_chunks": self.vector_store.total_chunks,
            "sources": sources,
            "embedding_model": self.embedder.model_name,
            "llm_model": self.llm.model_name,
        }
