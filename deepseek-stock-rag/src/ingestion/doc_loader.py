"""
Document loader and text chunker for PDF, DOCX, TXT files.
Supports batch ingestion into the vector store.
"""
import logging
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import config

logger = logging.getLogger(__name__)

# Chinese-friendly separators for text splitting
CHINESE_SEPARATORS = [
    "\n\n", "\n", "。", "！", "？", "；", "，",
    ".", "!", "?", ";", ",",
    " ", "",
]


def load_pdf(file_path: str | Path) -> str:
    """Extract text from a PDF file."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"Failed to load PDF '{file_path}': {e}")
        raise


def load_docx(file_path: str | Path) -> str:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(str(file_path))
        text_parts = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"Failed to load DOCX '{file_path}': {e}")
        raise


def load_txt(file_path: str | Path) -> str:
    """Read text from a plain text file."""
    try:
        return Path(file_path).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        # Try common Chinese encodings
        for enc in ["gbk", "gb2312", "gb18030"]:
            try:
                return Path(file_path).read_text(encoding=enc)
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Could not decode file '{file_path}' with any encoding")


def load_markdown(file_path: str | Path) -> str:
    """Read text from a Markdown file."""
    return Path(file_path).read_text(encoding="utf-8")


def load_document(file_path: str | Path) -> str:
    """
    Auto-detect file format and extract text.
    Supports: PDF, DOCX, TXT, MD.
    """
    file_path = Path(file_path)
    suffix = file_path.suffix.lower()

    loaders = {
        ".pdf": load_pdf,
        ".docx": load_docx,
        ".txt": load_txt,
        ".md": load_markdown,
        ".markdown": load_markdown,
    }

    loader = loaders.get(suffix)
    if loader is None:
        raise ValueError(f"Unsupported file format: {suffix}. Supported: {list(loaders.keys())}")

    return loader(file_path)


def chunk_document(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    metadata: dict | None = None,
) -> list[dict[str, str | dict]]:
    """
    Split a document text into chunks suitable for embedding.

    Args:
        text: The full document text.
        chunk_size: Max characters per chunk.
        chunk_overlap: Overlap characters between chunks.
        metadata: Optional metadata to attach to each chunk.

    Returns:
        List of dicts with 'text' and 'metadata' keys.
    """
    chunk_size = chunk_size or config.CHUNK_SIZE
    chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP

    splitter = RecursiveCharacterTextSplitter(
        separators=CHINESE_SEPARATORS,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        is_separator_regex=False,
    )

    chunks = splitter.split_text(text)
    metadata = metadata or {}

    return [
        {
            "text": chunk.strip(),
            "metadata": {**metadata, "chunk_index": i, "chunk_count": len(chunks)},
        }
        for i, chunk in enumerate(chunks)
        if chunk.strip()
    ]


def ingest_file(
    file_path: str | Path,
    vector_store=None,
) -> int:
    """
    Load a file, chunk it, and store chunks in the vector database.

    Args:
        file_path: Path to the file to ingest.
        vector_store: VectorStore instance (uses singleton if None).

    Returns:
        Number of chunks created and stored.
    """
    file_path = Path(file_path)

    # Load text
    text = load_document(file_path)
    if not text.strip():
        logger.warning(f"No text extracted from '{file_path}'")
        return 0

    # Chunk
    meta = {
        "source": str(file_path.name),
        "source_path": str(file_path.absolute()),
        "file_type": file_path.suffix.lower(),
    }
    chunks = chunk_document(text, metadata=meta)

    if not chunks:
        return 0

    # Store
    from src.vectordb.store import get_store
    store = vector_store or get_store()

    texts = [c["text"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]

    store.add_documents(texts=texts, metadatas=metadatas)

    logger.info(f"Ingested '{file_path.name}': {len(chunks)} chunks")
    return len(chunks)


def ingest_directory(
    dir_path: str | Path,
    vector_store=None,
) -> dict[str, int]:
    """
    Ingest all supported files from a directory.

    Args:
        dir_path: Directory containing documents.
        vector_store: VectorStore instance.

    Returns:
        Dict mapping filenames to chunk counts.
    """
    dir_path = Path(dir_path)
    supported_exts = {".pdf", ".docx", ".txt", ".md"}

    results = {}
    for file_path in dir_path.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in supported_exts:
            try:
                count = ingest_file(file_path, vector_store)
                results[file_path.name] = count
            except Exception as e:
                logger.error(f"Failed to ingest '{file_path.name}': {e}")
                results[file_path.name] = -1

    return results
