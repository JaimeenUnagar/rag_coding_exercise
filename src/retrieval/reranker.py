import cohere
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config.settings import settings
from src.models.schemas import ChunkRecord, RankedChunk

_client: cohere.AsyncClientV2 | None = None


def get_client() -> cohere.AsyncClientV2:
    global _client
    if _client is None:
        _client = cohere.AsyncClientV2(api_key=settings.cohere_api_key)
    return _client


class Reranker:
    MODEL = "rerank-english-v3.0"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4))
    async def rerank(
        self,
        query: str,
        chunks: list[ChunkRecord],
        top_n: int = 5,
    ) -> list[RankedChunk]:
        if not chunks:
            return []

        client = get_client()
        response = await client.rerank(
            model=self.MODEL,
            query=query,
            documents=[c.text for c in chunks],
            top_n=top_n,
        )

        return [
            RankedChunk(
                chunk=chunks[result.index],
                relevance_score=result.relevance_score,
            )
            for result in response.results
        ]
