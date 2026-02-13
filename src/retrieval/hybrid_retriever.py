import asyncio
from typing import Optional

from src.models.schemas import ChunkRecord, QueryFilters
from src.retrieval.bm25_retriever import BM25Retriever
from src.services.embedding_service import EmbeddingService
from src.services.vector_store import VectorStore


def _rrf_score(rank: int, k: int = 60) -> float:
    return 1.0 / (k + rank)


def _fuse(
    dense_results: list[ChunkRecord],
    sparse_results: list[ChunkRecord],
    k: int = 60,
    top_n: int = 20,
) -> list[ChunkRecord]:
    scores: dict[str, float] = {}
    chunk_map: dict[str, ChunkRecord] = {}

    for rank, chunk in enumerate(dense_results):
        scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + _rrf_score(rank, k)
        chunk_map[chunk.chunk_id] = chunk

    for rank, chunk in enumerate(sparse_results):
        scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + _rrf_score(rank, k)
        chunk_map[chunk.chunk_id] = chunk

    sorted_ids = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    return [chunk_map[cid] for cid in sorted_ids[:top_n]]


class HybridRetriever:
    def __init__(
        self,
        vector_store: VectorStore,
        bm25_retriever: BM25Retriever,
        embedding_service: EmbeddingService,
    ) -> None:
        self._vector_store = vector_store
        self._bm25 = bm25_retriever
        self._embedding_service = embedding_service

    async def retrieve(
        self,
        query: str,
        filters: Optional[QueryFilters] = None,
        dense_top_k: int = 15,
        sparse_top_k: int = 15,
        rrf_k: int = 60,
        top_n: int = 20,
    ) -> list[ChunkRecord]:
        # Embed query and run dense + sparse in parallel
        query_embedding = await self._embedding_service.embed_query(query)

        dense_results, sparse_results = await asyncio.gather(
            self._vector_store.query(query_embedding, top_k=dense_top_k, filters=filters),
            asyncio.to_thread(self._bm25.query, query, top_k=sparse_top_k, filters=filters),
        )

        return _fuse(dense_results, sparse_results, k=rrf_k, top_n=top_n)
