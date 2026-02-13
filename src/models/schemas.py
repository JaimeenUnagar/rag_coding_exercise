from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field
from python_ulid import ULID


def _new_ulid() -> str:
    return str(ULID())


class RawDocument(BaseModel):
    document_id: str = Field(default_factory=_new_ulid)
    card_id: str
    issuer: str
    card_name: str
    category: str
    source_url: str
    source_document: str  # S3 key e.g. "chase/sapphire_preferred.pdf"
    effective_date: date
    text: str
    pages: int


class ChunkRecord(BaseModel):
    chunk_id: str = Field(default_factory=_new_ulid)
    document_id: str
    card_id: str
    issuer: str
    card_name: str
    category: str
    section: str
    source_url: str
    source_document: str
    page_number: Optional[int] = None
    effective_date: date
    text: str
    chunk_index: int
    token_count: int
    ingested_at: datetime = Field(default_factory=datetime.utcnow)
    embedding: Optional[list[float]] = None  # 1536-dim; None until Phase 4


class QueryFilters(BaseModel):
    card_ids: list[str] = []
    issuers: list[str] = []
    categories: list[str] = []
    is_comparison: bool = False


class QueryRequest(BaseModel):
    query: str = Field(..., max_length=500)
    filters: Optional[QueryFilters] = None
    query_id: str = Field(default_factory=_new_ulid)


class Citation(BaseModel):
    number: int
    card_name: str
    issuer: str
    section: str
    source_document: str
    source_url: str
    chunk_id: str


class QueryResponse(BaseModel):
    query_id: str
    answer: str
    citations: list[Citation]
    latency_ms: dict  # keys: embedding, retrieval, rerank, llm, total
    retrieved_chunks: int


class CardMetadata(BaseModel):
    card_id: str
    card_name: str
    issuer: str
    category: str
    effective_date: date
    source_url: str
    chunk_count: Optional[int] = None


class RankedChunk(BaseModel):
    chunk: ChunkRecord
    relevance_score: float
