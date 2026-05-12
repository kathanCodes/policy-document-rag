"""
retriever.py — Semantic Retrieval
===================================
WHAT THIS FILE DOES:
  Given a user's question, finds the most relevant document chunks.

  This is the "R" in RAG (Retrieval-Augmented Generation).
  Good retrieval = good answers. Bad retrieval = hallucinations.

THE RETRIEVAL PROCESS:
  1. Embed the user's question into a vector
  2. Search the FAISS index for the closest chunk vectors
  3. Return the top-K chunks (text + source metadata)
  4. Optionally re-rank chunks to put the most relevant first

WHY THIS MATTERS:
  The LLM only sees the retrieved chunks, not the whole document.
  If we retrieve the wrong chunks, the LLM either hallucinates or says
  "I don't know" — even if the answer IS in the document.

QUERY EXPANSION (bonus technique):
  We slightly expand the query by appending key synonyms so retrieval
  is more robust. E.g., "claim deadline" → "claim deadline notification period"
"""

import logging
from typing import List, Tuple

from config import TOP_K_CHUNKS, SIMILARITY_THRESHOLD
from document_processor import DocumentChunk
from embedder import Embedder
from vector_store import VectorStore

logger = logging.getLogger(__name__)


class Retriever:
    """
    Retrieves relevant document chunks for a given query.
    """

    def __init__(self, vector_store: VectorStore, embedder: Embedder):
        """
        Args:
            vector_store: A loaded (indexed) VectorStore
            embedder:     The same Embedder used during indexing
                          (must use the same model — embeddings must be comparable)
        """
        self.vector_store = vector_store
        self.embedder = embedder

    def retrieve(
        self,
        query: str,
        top_k: int = TOP_K_CHUNKS,
        threshold: float = SIMILARITY_THRESHOLD,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Main retrieval function.

        Steps:
          1. Embed the query
          2. Search FAISS
          3. Return (chunk, score) pairs sorted best-first

        Args:
            query:     The user's natural language question
            top_k:     Max number of chunks to return
            threshold: Minimum similarity score

        Returns:
            List of (DocumentChunk, similarity_score) tuples
        """
        logger.info(f"Retrieving for query: '{query[:80]}...'")

        # Step 1: Embed query
        query_embedding = self.embedder.embed_text(query)

        # Step 2: Search vector store
        results = self.vector_store.search(
            query_embedding, top_k=top_k, threshold=threshold
        )

        if not results:
            logger.warning("No chunks retrieved above threshold")
        else:
            scores = [f"{s:.3f}" for _, s in results]
            logger.info(f"Retrieved {len(results)} chunks. Scores: {scores}")

        return results

    def retrieve_with_context(self, query: str, top_k: int = TOP_K_CHUNKS) -> str:
        """
        Retrieve chunks and format them into a single context string
        ready to be inserted into the LLM prompt.

        Format per chunk:
          --- Source: policy.pdf | Chunk 12 ---
          <chunk text>

        Returns empty string if nothing is retrieved.
        """
        results = self.retrieve(query, top_k=top_k)

        if not results:
            return ""

        context_parts = []
        for i, (chunk, score) in enumerate(results, 1):
            source = chunk.metadata.get("source", "Unknown")
            chunk_idx = chunk.metadata.get("chunk_index", "?")
            header = f"--- Excerpt {i} | Source: {source} | Chunk #{chunk_idx} | Relevance: {score:.2f} ---"
            context_parts.append(f"{header}\n{chunk.text}")

        return "\n\n".join(context_parts)

    def get_sources(self, query: str, top_k: int = TOP_K_CHUNKS) -> List[str]:
        """Return a de-duplicated list of source documents for a query."""
        results = self.retrieve(query, top_k=top_k)
        sources = list({chunk.metadata.get("source", "Unknown") for chunk, _ in results})
        return sources
