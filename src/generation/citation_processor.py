import re

from src.models.schemas import Citation, RankedChunk


class CitationProcessor:
    _MARKER_RE = re.compile(r"\[(\d+)\]")

    def process(
        self, answer: str, ranked_chunks: list[RankedChunk]
    ) -> list[Citation]:
        """
        Extract [N] markers from the answer and map them to RankedChunk metadata.
        Returns only citations that are actually referenced in the answer,
        in the order they first appear.
        """
        seen: set[int] = set()
        citations: list[Citation] = []

        for match in self._MARKER_RE.finditer(answer):
            n = int(match.group(1))
            if n in seen:
                continue
            seen.add(n)

            idx = n - 1  # [1] maps to index 0
            if idx < 0 or idx >= len(ranked_chunks):
                continue

            chunk = ranked_chunks[idx].chunk
            citations.append(
                Citation(
                    number=n,
                    card_name=chunk.card_name,
                    issuer=chunk.issuer,
                    section=chunk.section,
                    source_document=chunk.source_document,
                    source_url=chunk.source_url,
                    chunk_id=chunk.chunk_id,
                )
            )

        return citations
