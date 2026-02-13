import asyncio
import json
import time
from typing import AsyncGenerator

from src.generation.citation_processor import CitationProcessor
from src.generation.llm_generator import LLMGenerator
from src.generation.prompt_builder import build_prompt
from src.models.schemas import QueryFilters, QueryRequest, RankedChunk
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.entity_extractor import extract_filters
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.reranker import Reranker
from src.retrieval.retrieval_gate import FALLBACK_MESSAGE, RetrievalGate
from src.services.embedding_service import EmbeddingService
from src.services.vector_store import VectorStore


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


class RAGPipeline:
    def __init__(self) -> None:
        self._embedding_service = EmbeddingService()
        self._vector_store = VectorStore()
        self._bm25 = BM25Retriever()
        self._hybrid_retriever = HybridRetriever(
            vector_store=self._vector_store,
            bm25_retriever=self._bm25,
            embedding_service=self._embedding_service,
        )
        self._reranker = Reranker()
        self._gate = RetrievalGate()
        self._llm = LLMGenerator()
        self._citation_processor = CitationProcessor()

    async def build_bm25_index(self) -> None:
        chunks = await self._vector_store.get_all_chunks()
        self._bm25.build_index(chunks)

    @property
    def bm25_ready(self) -> bool:
        return self._bm25.is_ready

    async def stream(self, request: QueryRequest) -> AsyncGenerator[str, None]:
        total_start = time.monotonic()
        latency: dict[str, int] = {}

        yield _sse("start", {"query_id": request.query_id, "query": request.query})

        try:
            # 1. Extract filters
            filters = extract_filters(request.query)
            if request.filters:
                # Merge explicit filters from request with auto-detected ones
                filters.card_ids = list(set(filters.card_ids + request.filters.card_ids))
                filters.issuers = list(set(filters.issuers + request.filters.issuers))
                filters.categories = list(set(filters.categories + request.filters.categories))
                filters.is_comparison = filters.is_comparison or request.filters.is_comparison

            # 2. Hybrid retrieval (embedding + BM25 + RRF)
            t0 = time.monotonic()
            # Only use card_ids and issuers for DB filtering (categories are semantic labels, not DB values)
            from src.models.schemas import QueryFilters as QF
            # Only card_ids and issuers are real DB columns — categories are semantic labels
            active_filters = QueryFilters(
                card_ids=filters.card_ids,
                issuers=filters.issuers,
                is_comparison=filters.is_comparison,
            ) if (filters.card_ids or filters.issuers) else None
            candidates = await self._hybrid_retriever.retrieve(
                query=request.query,
                filters=active_filters,
            )
            latency["retrieval"] = int((time.monotonic() - t0) * 1000)

            # 3. Rerank
            t0 = time.monotonic()
            ranked_chunks = await self._reranker.rerank(request.query, candidates)
            latency["rerank"] = int((time.monotonic() - t0) * 1000)

            # 4. Retrieval gate
            should_proceed, fallback = self._gate.check(ranked_chunks)
            if not should_proceed:
                latency["llm"] = 0
                latency["total"] = int((time.monotonic() - total_start) * 1000)
                yield _sse("done", {
                    "query_id": request.query_id,
                    "answer": fallback,
                    "citations": [],
                    "latency_ms": latency,
                    "retrieved_chunks": 0,
                })
                return

            # 5. Build prompt
            messages = build_prompt(request.query, ranked_chunks)

            # 6. Stream LLM response
            t0 = time.monotonic()
            full_answer = ""
            async for token in self._llm.generate_stream(messages):
                full_answer += token
                yield _sse("token", {"text": token})
            latency["llm"] = int((time.monotonic() - t0) * 1000)

            # 7. Process citations
            citations = self._citation_processor.process(full_answer, ranked_chunks)

            latency["total"] = int((time.monotonic() - total_start) * 1000)

            yield _sse("done", {
                "query_id": request.query_id,
                "answer": full_answer,
                "citations": [c.model_dump() for c in citations],
                "latency_ms": latency,
                "retrieved_chunks": len(ranked_chunks),
            })

        except Exception as e:
            yield _sse("error", {
                "query_id": request.query_id,
                "message": str(e),
            })
