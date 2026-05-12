"""
embedder.py — Text → Vector Embeddings
========================================
WHAT THIS FILE DOES:
  Converts text strings into numeric vectors (embeddings) so that
  mathematically similar texts end up "close" in vector space.

WHY FREE / LOCAL?
  We use sentence-transformers (runs on your CPU, no API key needed).
  The model "all-MiniLM-L6-v2" is 90MB, downloads once, then works offline.

HOW EMBEDDINGS WORK (intuition):
  "The insured must notify within 30 days"  → [0.12, -0.45, 0.88, ...]
  "Policyholder notification deadline"       → [0.11, -0.43, 0.85, ...]  ← close!
  "The sky is blue"                          → [-0.9,  0.22, 0.01, ...]  ← far away

  When you ask a question, we embed the question and find chunks
  with vectors that are "close" (high cosine similarity).

COSINE SIMILARITY:
  Score = cos(angle between two vectors)
  1.0  = identical direction  (very similar)
  0.0  = perpendicular        (unrelated)
  -1.0 = opposite direction   (antonyms / opposites)
"""

import logging
import numpy as np
from typing import List

from config import EMBEDDING_MODEL

logger = logging.getLogger(__name__)


class Embedder:
    """
    Wraps sentence-transformers to embed texts into float32 numpy arrays.
    Singleton-style: load the model once, reuse for all encode() calls.
    """

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        """
        Load the embedding model.
        First run downloads ~90MB to ~/.cache/huggingface/
        Subsequent runs load from cache (instant).
        """
        logger.info(f"Loading embedding model: {model_name}")
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise ImportError("Run: pip install sentence-transformers")

        # device="cpu" makes it work on any machine without a GPU
        self.model = SentenceTransformer(model_name, device="cpu")
        self.model_name = model_name
        logger.info("Embedding model loaded ✓")

    def embed_text(self, text: str) -> np.ndarray:
        """
        Embed a single string → 1D float32 array of shape (384,)

        Used for:
          - Embedding a user's question at query time
        """
        # convert_to_numpy=True → returns np.ndarray instead of torch.Tensor
        vector = self.model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
        return vector.astype(np.float32)

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Embed a list of strings → 2D float32 array of shape (N, 384)

        Processing in batches (default 32) keeps RAM usage manageable
        for large documents with thousands of chunks.

        Used for:
          - Embedding all document chunks during indexing
        """
        if not texts:
            return np.array([])

        logger.info(f"Embedding {len(texts)} texts in batches of {batch_size}...")

        vectors = self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,   # L2-normalize → cosine sim == dot product
            show_progress_bar=len(texts) > 100,  # Show progress for large batches
        )

        logger.info(f"Embedding complete. Shape: {vectors.shape}")
        return vectors.astype(np.float32)

    def embed_chunks(self, chunks) -> np.ndarray:
        """
        Convenience: embed a list of DocumentChunk objects.
        Extracts .text from each chunk and calls embed_texts().
        """
        texts = [chunk.text for chunk in chunks]
        return self.embed_texts(texts)
