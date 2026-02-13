import re
from typing import Optional

from rank_bm25 import BM25Okapi

from src.models.schemas import ChunkRecord, QueryFilters


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", text.lower())


class BM25Retriever:
    def __init__(self) -> None:
        self._chunks: list[ChunkRecord] = []
        self._bm25: BM25Okapi | None = None

    def build_index(self, chunks: list[ChunkRecord]) -> None:
        self._chunks = chunks
        corpus = [_tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(corpus)

    @property
    def is_ready(self) -> bool:
        return self._bm25 is not None and len(self._chunks) > 0

    def query(
        self,
        query: str,
        top_k: int = 15,
        filters: Optional[QueryFilters] = None,
    ) -> list[ChunkRecord]:
        if not self.is_ready:
            return []

        tokens = _tokenize(query)
        scores = self._bm25.get_scores(tokens)

        # Pair each chunk with its BM25 score
        scored = list(zip(self._chunks, scores))

        # Apply filters post-scoring
        if filters:
            if filters.card_ids:
                scored = [(c, s) for c, s in scored if c.card_id in filters.card_ids]
            if filters.issuers:
                scored = [(c, s) for c, s in scored if c.issuer in filters.issuers]
            if filters.categories:
                scored = [(c, s) for c, s in scored if c.category in filters.categories]

        # Sort by score descending, return top_k
        scored.sort(key=lambda x: x[1], reverse=True)
        return [chunk for chunk, _ in scored[:top_k]]
