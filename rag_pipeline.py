"""
rag_pipeline.py — Main Pipeline Orchestrator
=============================================
"""

import logging
from typing import List, Optional, Dict, Any

from config import (
    VECTOR_STORE_PATH,
    TOP_K_CHUNKS,
    SIMILARITY_THRESHOLD,
    GROQ_API_KEY, # Changed from GOOGLE_API_KEY
)
from document_processor import process_document, process_multiple_documents, DocumentChunk
from embedder import Embedder
from vector_store import VectorStore
from retriever import Retriever
from llm_handler import LLMHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


class RAGPipeline:
    """High-level RAG pipeline interface."""

    def __init__(self, api_key: str = GROQ_API_KEY): # Changed default param
        """Initialize all components. Models are loaded here."""
        logger.info("Initializing RAG Pipeline...")

        self.embedder = Embedder()
        self.llm = LLMHandler(api_key=api_key)

        self.vector_store: Optional[VectorStore] = None
        self.retriever: Optional[Retriever] = None

        if VectorStore.exists(VECTOR_STORE_PATH):
            logger.info("Found existing vector store — loading from disk")
            self._load_existing_store()
        else:
            logger.info("No existing vector store found. Index a document first.")

        logger.info("RAG Pipeline ready ✓")

    def index_document(self, file_path: str, force_reindex: bool = False) -> Dict[str, Any]:
        if not force_reindex and VectorStore.exists(VECTOR_STORE_PATH):
            if self.vector_store:
                existing_sources = {
                    c.metadata.get("source") for c in self.vector_store.chunks
                }
                import os
                if os.path.basename(file_path) in existing_sources:
                    logger.info(f"'{file_path}' is already indexed.")
                    return {
                        "status": "already_indexed",
                        "chunks": self.vector_store.total_chunks,
                        "source": file_path,
                    }

        logger.info(f"Indexing document: {file_path}")
        chunks = process_document(file_path)
        logger.info(f"Document split into {len(chunks)} chunks")
        embeddings = self.embedder.embed_chunks(chunks)

        self.vector_store = VectorStore()
        self.vector_store.add_chunks(chunks, embeddings)
        self.vector_store.save(VECTOR_STORE_PATH)

        self.retriever = Retriever(self.vector_store, self.embedder)
        logger.info(f"Indexing complete. {len(chunks)} chunks indexed.")
        return {"status": "indexed", "chunks": len(chunks), "source": file_path}

    def index_multiple_documents(self, file_paths: List[str]) -> Dict[str, Any]:
        logger.info(f"Indexing {len(file_paths)} documents...")
        all_chunks = process_multiple_documents(file_paths)
        embeddings = self.embedder.embed_chunks(all_chunks)

        self.vector_store = VectorStore()
        self.vector_store.add_chunks(all_chunks, embeddings)
        self.vector_store.save(VECTOR_STORE_PATH)

        self.retriever = Retriever(self.vector_store, self.embedder)
        return {"status": "indexed", "chunks": len(all_chunks), "sources": file_paths}

    def ask(self, question: str, top_k: int = TOP_K_CHUNKS, return_sources: bool = True) -> Dict[str, Any]:
        if not self.retriever:
            return {
                "answer": "❌ No document has been indexed yet. Call index_document() first.",
                "sources": [],
                "retrieved_chunks": 0,
                "question": question,
            }

        logger.info(f"Question: {question}")
        results = self.retriever.retrieve(question, top_k=top_k)

        if not results:
            return {
                "answer": "I could not find relevant information in the document.",
                "sources": [],
                "retrieved_chunks": 0,
                "question": question,
            }

        context = self.retriever.retrieve_with_context(question, top_k=top_k)
        answer = self.llm.generate_answer(question=question, context=context)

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

    def _load_existing_store(self) -> None:
        try:
            self.vector_store = VectorStore.load(VECTOR_STORE_PATH)
            self.retriever = Retriever(self.vector_store, self.embedder)
        except Exception as e:
            logger.warning(f"Could not load existing vector store: {e}")
            self.vector_store = None
            self.retriever = None

    def test_api_connection(self) -> bool:
        """Verify the Groq API key is working."""
        return self.llm.test_connection()

    @property
    def is_indexed(self) -> bool:
        return self.retriever is not None and self.vector_store is not None

    @property
    def stats(self) -> Dict[str, Any]:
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