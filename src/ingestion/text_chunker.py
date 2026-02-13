import io
import re
from datetime import date, datetime
from typing import Optional

import pdfplumber
import tiktoken
from ulid import ULID

from src.models.schemas import ChunkRecord, RawDocument

ENCODER = tiktoken.get_encoding("cl100k_base")

# Section heading patterns (in priority order)
_SECTION_PATTERNS = [
    re.compile(r"^\d+\.\d+\s+[A-Z]"),           # 1.1 HEADING
    re.compile(r"^\d+\.\s+[A-Z]"),               # 1. HEADING
    re.compile(r"^[A-Z][A-Z\s]{4,}$"),           # ALL CAPS LINE
    re.compile(r"^(SECTION|PART|ARTICLE)\s+\w"), # SECTION / PART / ARTICLE
]

CHUNK_TARGET = 512
CHUNK_MIN = 400
OVERLAP_TOKENS = 50


def _is_section_heading(line: str) -> bool:
    line = line.strip()
    if not line or len(line) > 120:
        return False
    return any(p.match(line) for p in _SECTION_PATTERNS)


def _tokenize(text: str) -> list[int]:
    return ENCODER.encode(text)


def _decode(tokens: list[int]) -> str:
    return ENCODER.decode(tokens)


def _split_into_chunks(text: str, overlap: int = OVERLAP_TOKENS) -> list[str]:
    """Split text into chunks of CHUNK_TARGET tokens with overlap."""
    tokens = _tokenize(text)
    chunks = []
    start = 0

    while start < len(tokens):
        end = min(start + CHUNK_TARGET, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = _decode(chunk_tokens)

        # Try to end at a sentence boundary if we're not at the end
        if end < len(tokens):
            # Find last sentence-ending punctuation within last 20 tokens
            tail = chunk_text
            for punct in (". ", ".\n", "? ", "! "):
                idx = tail.rfind(punct, max(0, len(tail) - 150))
                if idx != -1:
                    chunk_text = tail[: idx + 1]
                    break

        chunks.append(chunk_text.strip())

        # Next chunk starts with overlap
        overlap_text = _decode(tokens[max(0, end - overlap) : end])
        start = end - len(_tokenize(overlap_text))
        if start <= 0 or end == len(tokens):
            break

    return [c for c in chunks if c]


def _extract_tables(page) -> list[str]:
    """Extract tables as tab-separated atomic text blocks."""
    atomic_chunks = []
    for table in page.extract_tables():
        if not table:
            continue
        rows = []
        for row in table:
            rows.append("\t".join(cell or "" for cell in row))
        atomic_chunks.append("\n".join(rows))
    return atomic_chunks


def extract_chunks(raw_doc: RawDocument) -> list[ChunkRecord]:
    pdf_bytes = raw_doc.text.encode("latin-1") if isinstance(raw_doc.text, str) else raw_doc.text
    raise NotImplementedError("Use chunk_pdf_bytes directly")


def chunk_pdf_bytes(
    pdf_bytes: bytes,
    document_id: str,
    card_id: str,
    issuer: str,
    card_name: str,
    category: str,
    source_url: str,
    source_document: str,
    effective_date: date,
) -> list[ChunkRecord]:
    chunks: list[ChunkRecord] = []
    current_section = "General"
    chunk_index = 0
    pending_text = ""
    pending_page: Optional[int] = None
    table_chunks: list[tuple[str, int]] = []  # (text, page_number)

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            # Extract tables first (atomic chunks)
            for table_text in _extract_tables(page):
                table_chunks.append((table_text, page_num))

            # Extract text, stripping table bounding boxes
            text = page.extract_text(x_tolerance=3, y_tolerance=3) or ""

            for line in text.splitlines():
                stripped = line.strip()
                if not stripped:
                    continue

                if _is_section_heading(stripped):
                    # Flush pending text before switching section
                    if pending_text.strip():
                        for chunk_text in _split_into_chunks(pending_text):
                            if chunk_text:
                                token_count = len(_tokenize(chunk_text))
                                chunks.append(
                                    ChunkRecord(
                                        chunk_id=str(ULID()),
                                        document_id=document_id,
                                        card_id=card_id,
                                        issuer=issuer,
                                        card_name=card_name,
                                        category=category,
                                        section=current_section,
                                        source_url=source_url,
                                        source_document=source_document,
                                        page_number=pending_page,
                                        effective_date=effective_date,
                                        text=chunk_text,
                                        chunk_index=chunk_index,
                                        token_count=token_count,
                                        ingested_at=datetime.utcnow(),
                                    )
                                )
                                chunk_index += 1
                    pending_text = ""
                    pending_page = page_num
                    current_section = stripped
                else:
                    if pending_page is None:
                        pending_page = page_num
                    pending_text += " " + stripped

        # Flush remaining text
        if pending_text.strip():
            for chunk_text in _split_into_chunks(pending_text):
                if chunk_text:
                    token_count = len(_tokenize(chunk_text))
                    chunks.append(
                        ChunkRecord(
                            chunk_id=str(ULID()),
                            document_id=document_id,
                            card_id=card_id,
                            issuer=issuer,
                            card_name=card_name,
                            category=category,
                            section=current_section,
                            source_url=source_url,
                            source_document=source_document,
                            page_number=pending_page,
                            effective_date=effective_date,
                            text=chunk_text,
                            chunk_index=chunk_index,
                            token_count=token_count,
                            ingested_at=datetime.utcnow(),
                        )
                    )
                    chunk_index += 1

    # Add table chunks as atomic entries
    for table_text, page_num in table_chunks:
        token_count = len(_tokenize(table_text))
        chunks.append(
            ChunkRecord(
                chunk_id=str(ULID()),
                document_id=document_id,
                card_id=card_id,
                issuer=issuer,
                card_name=card_name,
                category=category,
                section=f"{current_section} [Table]",
                source_url=source_url,
                source_document=source_document,
                page_number=page_num,
                effective_date=effective_date,
                text=table_text,
                chunk_index=chunk_index,
                token_count=token_count,
                ingested_at=datetime.utcnow(),
            )
        )
        chunk_index += 1

    return chunks
