import re

from src.models.schemas import RankedChunk

SYSTEM_PROMPT = """You are a factual credit card information assistant.

Rules:
- Write a clean, well-structured answer in your own words. Never copy raw text from the source documents.
- Use markdown: bullet lists for features/rates, bold for key terms, short paragraphs.
- Do NOT start with phrases like "Based on the provided context" or "According to the documents".
- Include inline citation markers [1], [2], etc. after each factual claim.
- If the context does not contain enough information, respond with exactly: "Insufficient information in curated dataset."
- Do not speculate, infer, or introduce external knowledge.
- Do not provide personalised financial advice."""


def _clean_chunk_text(text: str) -> str:
    """Remove internal section markers (##, ---) that the chunker embeds anywhere in text."""
    # Strip ## markers wherever they appear (start of line or mid-sentence)
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"^-{3,}\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_prompt(query: str, ranked_chunks: list[RankedChunk]) -> list[dict]:
    context_blocks = []
    for i, rc in enumerate(ranked_chunks, start=1):
        chunk = rc.chunk
        clean_text = _clean_chunk_text(chunk.text)
        section = f" — {chunk.section}" if chunk.section else ""
        block = (
            f"[{i}] {chunk.card_name}{section}\n"
            f"{clean_text}"
        )
        context_blocks.append(block)

    context = "\n\n".join(context_blocks)

    user_message = (
        f"{context}\n\n"
        f"Question: {query}\n\n"
        f"Write a clean, concise answer in your own words. "
        f"Cite every factual claim with [N] markers."
    )

    return [
        {"role": "user", "content": user_message},
    ]
