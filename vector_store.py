"""
vector_store.py — FAISS Vector Database
=========================================
WHAT THIS FILE DOES:
  Stores all chunk embeddings in a FAISS index so we can instantly find
  the most semantically similar chunks for any query.

WHAT IS FAISS?
  Facebook AI Similarity Search — an open-source library that makes
  searching through millions of vectors extremely fast using clever
  mathematical tricks (approximate nearest neighbor search).

  Without FAISS, searching 10,000 chunks would require 10,000 dot products.
  FAISS uses an Inverted File index to skip most of them.

WHY NOT A DATABASE LIKE POSTGRES / SQLITE?
  Regular DBs search by exact value (WHERE name = 'John').
  We need "fuzzy" search: find the 5 most similar vectors.
  That's what FAISS is built for.

PERSISTENCE:
  After indexing, the FAISS index and chunk metadata are saved to disk.
  Next time, we load them instead of re-embedding (saves minutes on large docs).
"""

import os
import json
import pickle
import logging
import numpy as np
from typing import List, Tuple, Optional

from config import EMBEDDING_DIMENSION, VECTOR_STORE_PATH, TOP_K_CHUNKS, SIMILARITY_THRESHOLD
from document_processor import DocumentChunk

logger = logging.getLogger(__name__)


class VectorStore:
    """
    A thin wrapper around FAISS that also stores chunk metadata.

    FAISS only stores vectors — it doesn't know about the original text.
    We keep a parallel list `self.chunks` where chunks[i] corresponds
    to the i-th vector in the FAISS index.
    """

    def __init__(self, dimension: int = EMBEDDING_DIMENSION):
        """
        Create an empty FAISS IndexFlatIP index.

        IndexFlatIP = "Flat" (brute-force exact search) + "IP" (Inner Product).
        Since our embeddings are L2-normalized, inner product == cosine similarity.

        For very large collections (100k+ chunks), swap to IndexIVFFlat for speed.
        For this use case (policy docs = typically <5k chunks), Flat is perfect.
        """
        try:
            import faiss
        except ImportError:
            raise ImportError("Run: pip install faiss-cpu")

        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension)   # IP = inner product (cosine sim)
        self.chunks: List[DocumentChunk] = []       # parallel list of chunk objects
        logger.info(f"Created FAISS IndexFlatIP (dim={dimension})")

    def add_chunks(self, chunks: List[DocumentChunk], embeddings: np.ndarray) -> None:
        """
        Add document chunks + their embeddings to the index.

        Args:
            chunks:     List of DocumentChunk objects
            embeddings: np.ndarray of shape (len(chunks), dimension)
        """
        if len(chunks) != len(embeddings):
            raise ValueError(
                f"Mismatch: {len(chunks)} chunks but {len(embeddings)} embeddings"
            )

        # FAISS requires float32
        embeddings = embeddings.astype(np.float32)

        # faiss.add() expects a 2D C-contiguous array
        if not embeddings.flags["C_CONTIGUOUS"]:
            embeddings = np.ascontiguousarray(embeddings)

        self.index.add(embeddings)
        self.chunks.extend(chunks)

        logger.info(
            f"Added {len(chunks)} chunks. Total in index: {self.index.ntotal}"
        )

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = TOP_K_CHUNKS,
        threshold: float = SIMILARITY_THRESHOLD,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Find the `top_k` most similar chunks to a query vector.

        Returns a list of (chunk, similarity_score) tuples, sorted by score desc.
        Only returns results above `threshold` to filter irrelevant chunks.

        Args:
            query_embedding: 1D array of shape (dimension,)
            top_k:           how many results to return
            threshold:       minimum cosine similarity (0.0 – 1.0)

        Returns:
            [(DocumentChunk, float), ...]  sorted best-first
        """
        if self.index.ntotal == 0:
            logger.warning("Vector store is empty — call add_chunks() first")
            return []

        # FAISS search() needs a 2D array: shape (1, dimension)
        query_vec = query_embedding.astype(np.float32).reshape(1, -1)

        # D = distances (cosine similarities), I = indices
        distances, indices = self.index.search(query_vec, min(top_k, self.index.ntotal))

        results = []
        for score, idx in zip(distances[0], indices[0]):
            if idx == -1:          # FAISS returns -1 for empty slots
                continue
            if score < threshold:  # below relevance threshold
                continue
            results.append((self.chunks[idx], float(score)))

        logger.info(
            f"Search returned {len(results)} chunks above threshold={threshold}"
        )
        return results

    # ─── Persistence ─────────────────────────────────────────────────────────

    def save(self, path: str = VECTOR_STORE_PATH) -> None:
        """
        Save FAISS index + chunk metadata to disk.

        Creates two files:
          <path>/index.faiss  — the FAISS binary index
          <path>/chunks.pkl   — pickled list of DocumentChunk objects
        """
        import faiss

        os.makedirs(path, exist_ok=True)
        faiss.write_index(self.index, os.path.join(path, "index.faiss"))

        with open(os.path.join(path, "chunks.pkl"), "wb") as f:
            pickle.dump(self.chunks, f)

        # Human-readable stats file
        stats = {
            "total_chunks": self.index.ntotal,
            "dimension": self.dimension,
            "sources": list({c.metadata.get("source", "?") for c in self.chunks}),
        }
        with open(os.path.join(path, "stats.json"), "w") as f:
            json.dump(stats, f, indent=2)

        logger.info(f"Vector store saved to '{path}' ({self.index.ntotal} vectors)")

    @classmethod
    def load(cls, path: str = VECTOR_STORE_PATH) -> "VectorStore":
        """
        Load a previously saved vector store from disk.
        Returns a fully ready VectorStore instance.
        """
        import faiss

        index_path = os.path.join(path, "index.faiss")
        chunks_path = os.path.join(path, "chunks.pkl")

        if not os.path.exists(index_path) or not os.path.exists(chunks_path):
            raise FileNotFoundError(
                f"No saved vector store found at '{path}'. "
                "Run the indexing step first."
            )

        store = cls.__new__(cls)   # create instance without calling __init__
        store.index = faiss.read_index(index_path)
        store.dimension = store.index.d

        with open(chunks_path, "rb") as f:
            store.chunks = pickle.load(f)

        logger.info(
            f"Loaded vector store from '{path}' ({store.index.ntotal} vectors)"
        )
        return store

    @classmethod
    def exists(cls, path: str = VECTOR_STORE_PATH) -> bool:
        """Check if a saved vector store exists at path."""
        return (
            os.path.exists(os.path.join(path, "index.faiss"))
            and os.path.exists(os.path.join(path, "chunks.pkl"))
        )

    @property
    def total_chunks(self) -> int:
        return self.index.ntotal
