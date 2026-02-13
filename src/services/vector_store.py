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

        where_clauses = []
        params: list = [str(embedding), top_k]
        param_idx = 3

        if filters:
            if filters.card_ids:
                where_clauses.append(f"card_id = ANY(${param_idx})")
                params.append(filters.card_ids)
                param_idx += 1
            if filters.issuers:
                where_clauses.append(f"issuer = ANY(${param_idx})")
                params.append(filters.issuers)
                param_idx += 1
            if filters.categories:
                where_clauses.append(f"category = ANY(${param_idx})")
                params.append(filters.categories)
                param_idx += 1

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        sql = f"""
            SELECT chunk_id, document_id, card_id, issuer, card_name, category,
                   section, source_url, source_document, page_number,
                   effective_date, text, chunk_index, token_count, ingested_at
            FROM chunks
            {where_sql}
            ORDER BY embedding <=> $1::vector
            LIMIT $2
        """

        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, *params)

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
