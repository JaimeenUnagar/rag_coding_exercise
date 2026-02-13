from datetime import date, datetime
from typing import Optional

import asyncpg

from src.db.client import get_pool
from src.models.schemas import CardMetadata, ChunkRecord, QueryFilters


class VectorStore:

    async def upsert(self, chunks: list[ChunkRecord]) -> int:
        pool = await get_pool()
        sql = """
            INSERT INTO chunks (
                chunk_id, document_id, card_id, issuer, card_name, category,
                section, source_url, source_document, page_number,
                effective_date, text, chunk_index, token_count, ingested_at, embedding
            ) VALUES (
                $1, $2, $3, $4, $5, $6,
                $7, $8, $9, $10,
                $11, $12, $13, $14, $15, $16::vector
            )
            ON CONFLICT (chunk_id) DO UPDATE SET
                text = EXCLUDED.text,
                embedding = EXCLUDED.embedding,
                ingested_at = EXCLUDED.ingested_at
        """
        count = 0
        async with pool.acquire() as conn:
            for chunk in chunks:
                if chunk.embedding is None:
                    continue
                await conn.execute(
                    sql,
                    chunk.chunk_id,
                    chunk.document_id,
                    chunk.card_id,
                    chunk.issuer,
                    chunk.card_name,
                    chunk.category,
                    chunk.section,
                    chunk.source_url,
                    chunk.source_document,
                    chunk.page_number,
                    chunk.effective_date,
                    chunk.text,
                    chunk.chunk_index,
                    chunk.token_count,
                    chunk.ingested_at,
                    str(chunk.embedding),  # pgvector expects '[f1,f2,...]' string
                )
                count += 1
        return count

    async def query(
        self,
        embedding: list[float],
        top_k: int = 15,
        filters: Optional[QueryFilters] = None,
    ) -> list[ChunkRecord]:
        pool = await get_pool()

        # Build WHERE clauses using inline literals for list filters
        # to avoid asyncpg array type inference issues with mixed param types
        where_parts = []

        if filters:
            if filters.card_ids:
                ids = ", ".join(f"'{v}'" for v in filters.card_ids)
                where_parts.append(f"card_id IN ({ids})")
            if filters.issuers:
                issuers = ", ".join(f"'{v}'" for v in filters.issuers)
                where_parts.append(f"issuer IN ({issuers})")
            if filters.categories:
                cats = ", ".join(f"'{v}'" for v in filters.categories)
                where_parts.append(f"category IN ({cats})")

        where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

        # Pass embedding as literal string, top_k as single param
        embedding_str = "[" + ",".join(str(v) for v in embedding) + "]"

        sql = f"""
            SELECT chunk_id, document_id, card_id, issuer, card_name, category,
                   section, source_url, source_document, page_number,
                   effective_date, text, chunk_index, token_count, ingested_at
            FROM chunks
            {where_sql}
            ORDER BY embedding <=> '{embedding_str}'::vector
            LIMIT $1
        """

        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, top_k)

        return [_row_to_chunk(row) for row in rows]

    async def get_all_chunks(self) -> list[ChunkRecord]:
        pool = await get_pool()
        sql = """
            SELECT chunk_id, document_id, card_id, issuer, card_name, category,
                   section, source_url, source_document, page_number,
                   effective_date, text, chunk_index, token_count, ingested_at
            FROM chunks
            ORDER BY card_id, chunk_index
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql)
        return [_row_to_chunk(row) for row in rows]

    async def get_cards(self) -> list[CardMetadata]:
        pool = await get_pool()
        sql = """
            SELECT card_id, card_name, issuer, category, effective_date, source_url,
                   COUNT(*) AS chunk_count
            FROM chunks
            GROUP BY card_id, card_name, issuer, category, effective_date, source_url
            ORDER BY issuer, card_name
        """
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql)
        return [
            CardMetadata(
                card_id=row["card_id"],
                card_name=row["card_name"],
                issuer=row["issuer"],
                category=row["category"],
                effective_date=row["effective_date"],
                source_url=row["source_url"],
                chunk_count=row["chunk_count"],
            )
            for row in rows
        ]


def _row_to_chunk(row: asyncpg.Record) -> ChunkRecord:
    return ChunkRecord(
        chunk_id=row["chunk_id"],
        document_id=row["document_id"],
        card_id=row["card_id"],
        issuer=row["issuer"],
        card_name=row["card_name"],
        category=row["category"],
        section=row["section"],
        source_url=row["source_url"],
        source_document=row["source_document"],
        page_number=row["page_number"],
        effective_date=row["effective_date"],
        text=row["text"],
        chunk_index=row["chunk_index"],
        token_count=row["token_count"],
        ingested_at=row["ingested_at"],
        embedding=None,
    )
