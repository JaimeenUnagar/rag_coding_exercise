"""
Read chunks from JSONL, embed via OpenAI, upsert into Supabase pgvector.

Usage:
    source venv/bin/activate
    python scripts/run_embedding.py --input data/chunks.jsonl
"""

import argparse
import asyncio
import json
import sys
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db.client import close_pool, init_pool  # noqa: E402
from src.models.schemas import ChunkRecord  # noqa: E402
from src.services.embedding_service import EmbeddingService  # noqa: E402
from src.services.vector_store import VectorStore  # noqa: E402

BATCH_SIZE = 100
# OpenAI text-embedding-3-small pricing: $0.02 per 1M tokens
COST_PER_TOKEN = 0.02 / 1_000_000


def load_chunks(path: Path) -> list[ChunkRecord]:
    chunks = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        # Deserialise date fields
        if isinstance(data.get("effective_date"), str):
            data["effective_date"] = date.fromisoformat(data["effective_date"])
        if isinstance(data.get("ingested_at"), str):
            data["ingested_at"] = datetime.fromisoformat(data["ingested_at"])
        chunks.append(ChunkRecord(**data))
    return chunks


async def run(input_path: Path) -> None:
    from src.config.settings import settings

    print(f"Loading chunks from {input_path}...")
    chunks = load_chunks(input_path)
    print(f"Loaded {len(chunks)} chunks\n")

    await init_pool(settings.database_url)
    embedding_service = EmbeddingService()
    vector_store = VectorStore()

    total_upserted = 0
    total_tokens = 0

    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i : i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        total_batches = (len(chunks) + BATCH_SIZE - 1) // BATCH_SIZE

        print(
            f"  Batch {batch_num}/{total_batches} — embedding {len(batch)} chunks...",
            end=" ",
            flush=True,
        )

        texts = [c.text for c in batch]
        embeddings = await embedding_service.embed_documents(texts)

        for chunk, embedding in zip(batch, embeddings, strict=False):
            chunk.embedding = embedding

        batch_tokens = sum(c.token_count for c in batch)
        upserted = await vector_store.upsert(batch)
        total_upserted += upserted
        total_tokens += batch_tokens

        print(f"upserted {upserted}, ~{batch_tokens:,} tokens")

    await close_pool()

    estimated_cost = total_tokens * COST_PER_TOKEN

    print(f"\n{'='*50}")
    print(f"Total chunks upserted : {total_upserted}")
    print(f"Total tokens embedded : {total_tokens:,}")
    print(f"Estimated OpenAI cost : ${estimated_cost:.4f}")
    print("\nNext step: run IVFFlat index in Supabase SQL editor:")
    print("  CREATE INDEX chunks_embedding_idx ON chunks")
    print("      USING ivfflat (embedding vector_cosine_ops) WITH (lists = 45);")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/chunks.jsonl")
    args = parser.parse_args()
    asyncio.run(run(Path(args.input)))
