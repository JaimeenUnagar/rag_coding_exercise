from src.models.schemas import RankedChunk

SYSTEM_PROMPT = """You are a factual credit card information assistant. Your job is to answer questions \
using only the provided context from official credit card documents.

Rules you must follow:
- Answer only using information from the numbered context blocks below.
- Include citation markers [1], [2], etc. whenever you reference specific information.
- If the context does not contain enough information to answer, respond with exactly: \
"Insufficient information in curated dataset."
- Do not speculate, infer, or introduce external knowledge.
- Do not provide personalised financial advice or recommend cards subjectively.
- Keep answers clear, factual, and concise."""


def build_prompt(query: str, ranked_chunks: list[RankedChunk]) -> list[dict]:
    context_blocks = []
    for i, rc in enumerate(ranked_chunks, start=1):
        chunk = rc.chunk
        block = (
            f"[{i}] {chunk.card_name} — {chunk.section}\n"
            f"Source: {chunk.source_document}\n"
            f"---\n"
            f"{chunk.text}"
        )
        context_blocks.append(block)

    context = "\n\n".join(context_blocks)

    user_message = (
        f"{context}\n\n"
        f"Question: {query}\n\n"
        f"Answer using only the context above. "
        f"Include [N] citation markers for every factual claim."
    )

    return [
        {"role": "user", "content": user_message},
    ]
