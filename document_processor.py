"""
document_processor.py — Document Loading & Chunking
=====================================================
WHAT THIS FILE DOES:
  1. Loads policy documents (PDF, DOCX, TXT) from disk
  2. Cleans the raw text (removes junk characters, normalizes whitespace)
  3. Splits the text into overlapping chunks suitable for embedding

WHY CHUNKING?
  LLMs have a context window limit. A 200-page policy PDF might be 600,000
  characters — far too large to send at once. We split it into ~1200-char
  pieces and only send the relevant 5-6 pieces per query.

WHY OVERLAP?
  If a key sentence sits right at a chunk boundary, it would be split in half.
  By repeating 200 chars from the previous chunk, we ensure no information
  is lost at boundaries.
"""

import re
import logging
from pathlib import Path
from typing import List, Dict, Any

from config import CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Data class: represents one chunk with its metadata
# ─────────────────────────────────────────────────────────────────────────────
class DocumentChunk:
    """A piece of text + where it came from."""

    def __init__(self, text: str, metadata: Dict[str, Any]):
        self.text = text          # The actual text content
        self.metadata = metadata  # Source file, page number, chunk index, etc.

    def __repr__(self):
        preview = self.text[:80].replace("\n", " ")
        return f"DocumentChunk(chars={len(self.text)}, preview='{preview}...')"


# ─────────────────────────────────────────────────────────────────────────────
# Text cleaner
# ─────────────────────────────────────────────────────────────────────────────
def clean_text(text: str) -> str:
    """
    Remove noise from extracted PDF/DOCX text.
    PDFs often have:
      - Multiple consecutive blank lines (page separators)
      - Weird unicode characters from bad OCR
      - Excessive whitespace
    """
    # Replace non-breaking spaces and other weird unicode spaces
    text = text.replace("\xa0", " ").replace("\u200b", "")

    # Collapse 3+ consecutive newlines into 2 (paragraph break)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Collapse multiple spaces into one
    text = re.sub(r"[ \t]{2,}", " ", text)

    # Remove lines that are just page numbers (e.g. "— 42 —" or just "42")
    text = re.sub(r"^\s*[-–—]?\s*\d+\s*[-–—]?\s*$", "", text, flags=re.MULTILINE)

    return text.strip()


# ─────────────────────────────────────────────────────────────────────────────
# Chunker: splits text into overlapping pieces
# ─────────────────────────────────────────────────────────────────────────────
def split_into_chunks(
    text: str,
    source_name: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> List[DocumentChunk]:
    """
    Split `text` into overlapping chunks.

    Algorithm:
      - Walk through text in steps of (chunk_size - chunk_overlap)
      - Each chunk starts `step` characters after the previous one
      - Each chunk is `chunk_size` characters long
      - The `chunk_overlap` chars at the end of chunk N = start of chunk N+1

    Example with chunk_size=10, overlap=3, text="ABCDEFGHIJKLMNOP":
      Chunk 0: ABCDEFGHIJ  (0 → 10)
      Chunk 1: HIJKLMNOP   (7 → 17)   ← "HIJ" overlaps with chunk 0
    """
    chunks = []
    step = chunk_size - chunk_overlap  # how far we advance each iteration
    chunk_index = 0

    for start in range(0, len(text), step):
        end = start + chunk_size
        chunk_text = text[start:end].strip()

        # Skip tiny chunks (e.g., the last few words of a document)
        if len(chunk_text) < 50:
            continue

        chunks.append(
            DocumentChunk(
                text=chunk_text,
                metadata={
                    "source": source_name,
                    "chunk_index": chunk_index,
                    "start_char": start,
                    "end_char": min(end, len(text)),
                },
            )
        )
        chunk_index += 1

    logger.info(f"Split '{source_name}' into {len(chunks)} chunks")
    return chunks


# ─────────────────────────────────────────────────────────────────────────────
# Loaders — one function per file type
# ─────────────────────────────────────────────────────────────────────────────
def load_pdf(file_path: str) -> str:
    """Extract text from a PDF using pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("Run: pip install pypdf")

    reader = PdfReader(file_path)
    pages_text = []

    for page_num, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        if page_text.strip():
            # Prepend a page marker so we can reference pages in answers
            pages_text.append(f"[Page {page_num + 1}]\n{page_text}")

    full_text = "\n\n".join(pages_text)
    logger.info(f"Loaded PDF: {file_path} ({len(reader.pages)} pages)")
    return full_text


def load_docx(file_path: str) -> str:
    """Extract text from a Word document (.docx)."""
    try:
        from docx import Document
    except ImportError:
        raise ImportError("Run: pip install python-docx")

    doc = Document(file_path)
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    full_text = "\n\n".join(paragraphs)
    logger.info(f"Loaded DOCX: {file_path} ({len(paragraphs)} paragraphs)")
    return full_text


def load_txt(file_path: str) -> str:
    """Load a plain text file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    logger.info(f"Loaded TXT: {file_path} ({len(text)} chars)")
    return text


# ─────────────────────────────────────────────────────────────────────────────
# Main public function: load + clean + chunk
# ─────────────────────────────────────────────────────────────────────────────
def process_document(file_path: str) -> List[DocumentChunk]:
    """
    Full pipeline for a single document:
      load → clean → chunk → return list of DocumentChunk

    Supports: .pdf, .docx, .txt
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    suffix = path.suffix.lower()

    # Step 1: Load raw text
    if suffix == ".pdf":
        raw_text = load_pdf(file_path)
    elif suffix == ".docx":
        raw_text = load_docx(file_path)
    elif suffix == ".txt":
        raw_text = load_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}. Use .pdf, .docx, or .txt")

    # Step 2: Clean
    cleaned_text = clean_text(raw_text)

    if not cleaned_text:
        raise ValueError(f"No text could be extracted from: {file_path}")

    logger.info(f"Extracted {len(cleaned_text)} characters from {path.name}")

    # Step 3: Chunk
    chunks = split_into_chunks(cleaned_text, source_name=path.name)
    return chunks


def process_multiple_documents(file_paths: List[str]) -> List[DocumentChunk]:
    """Process several documents and combine all chunks."""
    all_chunks = []
    for file_path in file_paths:
        try:
            chunks = process_document(file_path)
            all_chunks.extend(chunks)
        except Exception as e:
            logger.error(f"Failed to process {file_path}: {e}")
    logger.info(f"Total chunks from {len(file_paths)} documents: {len(all_chunks)}")
    return all_chunks
