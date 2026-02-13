from src.config.settings import settings
from src.models.schemas import RankedChunk

FALLBACK_MESSAGE = "Insufficient information in curated dataset."


class RetrievalGate:
    def check(self, ranked_chunks: list[RankedChunk]) -> tuple[bool, str | None]:
        """
        Returns (True, None) if top relevance score meets threshold → proceed to LLM.
        Returns (False, fallback_message) if below threshold → skip LLM.
        """
        if not ranked_chunks:
            return False, FALLBACK_MESSAGE

        top_score = ranked_chunks[0].relevance_score
        if top_score < settings.retrieval_gate_threshold:
            return False, FALLBACK_MESSAGE

        return True, None
