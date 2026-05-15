"""
document_processor.py — Document Loading & Chunking
=====================================================
WHAT THIS FILE DOES:
  1. Loads policy documents (PDF, DOCX, TXT) from disk
  2. Cleans the raw text (removes junk characters, normalizes whitespace)
  3. Splits the text into semantic chunks (keeps sentences & paragraphs together)

WHY SEMANTIC CHUNKING?
  Hardcoded chunking slices text blindly (e.g. cutting a word or sentence in half).
  Semantic chunking recursively looks for structural boundaries (paragraphs -> 
  sentences -> words) so that complete thoughts stay intact, giving the LLM 
  much better context.
"""

import re
import logging
from pathlib import Path
from typing import List, Dict, Any

# NEW: Import LangChain's semantic splitter
from langchain_text_splitters import RecursiveCharacterTextSplitter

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
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"^\s*[-–—]?\s*\d+\s*[-–—]?\s*$", "", text, flags=re.MULTILINE)

    return text.strip()


# ─────────────────────────────────────────────────────────────────────────────
# Chunker: splits text semantically
# ─────────────────────────────────────────────────────────────────────────────
def split_into_chunks(
    text: str,
    source_name: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> List[DocumentChunk]:
    """
    Split `text` into semantic chunks using LangChain's Recursive splitter.
    
    This replaces the hardcoded slice method. It respects semantic boundaries
    by prioritizing paragraph breaks, then sentence breaks, then word breaks.
    """
    # Initialize the smart semantic chunker
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        is_separator_regex=False,
        # These separators define the semantic boundaries (Paragraph -> Sentence -> Word)
        separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""]
    )

    # Let LangChain do the heavy lifting of semantic splitting
    raw_chunks = text_splitter.split_text(text)

    chunks = []
    current_search_start = 0

    for chunk_index, chunk_text in enumerate(raw_chunks):
        clean_chunk = chunk_text.strip()
        
        # Skip tiny garbage chunks
        if len(clean_chunk) < 50:
            continue

        # Try to find the exact start character index for metadata
        try:
            start_char = text.index(clean_chunk, current_search_start)
            # Advance search pointer to avoid finding earlier duplicate strings
            current_search_start = start_char + len(clean_chunk) // 2
        except ValueError:
            start_char = -1

        chunks.append(
            DocumentChunk(
                text=clean_chunk,
                metadata={
                    "source": source_name,
                    "chunk_index": chunk_index,
                    "start_char": start_char,
                    "end_char": start_char + len(clean_chunk) if start_char != -1 else -1,
                },
            )
        )

    logger.info(f"Split '{source_name}' into {len(chunks)} semantic chunks")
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