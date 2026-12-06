from __future__ import annotations

import json
from uuid import UUID

import asyncpg
from pgvector.asyncpg import register_vector

from knowledge_mcp.chunk_ids import parent_document_id
from knowledge_mcp.models import DocumentDetail, ExportedHit, SearchHit


class DatabaseError(Exception):
    """Database operation failed."""


class VectorRepository:
    def __init__(self, database_url: str, timeout: float) -> None:
        self._database_url = database_url
        self._timeout = timeout
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        if self._pool is not None:
            return

        async def init(conn: asyncpg.Connection) -> None:
            await register_vector(conn)

        self._pool = await asyncpg.create_pool(
            self._database_url,
            init=init,
            command_timeout=self._timeout,
            min_size=1,
            max_size=5,
        )

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    async def search(
        self, embedding: list[float], top_k: int, offset: int = 0
    ) -> list[SearchHit]:
        hits: list[SearchHit] = []
        for row in await self._ranked_rows(embedding, top_k, offset):
            content = row["content"]
            excerpt = content[:240] + ("..." if len(content) > 240 else "")
            hits.append(
                SearchHit(
                    document_id=row["id"],
                    title=row["title"],
                    excerpt=excerpt,
                    source=row["source"],
                    similarity=float(row["similarity"]),
                )
            )
        return hits

    async def search_all(self, embedding: list[float]) -> list[ExportedHit]:
        rows = await self._ranked_rows(embedding, None, 0)
        return [
            ExportedHit(
                document_id=row["id"],
                title=row["title"],
                content=row["content"],
                source=row["source"],
                similarity=float(row["similarity"]),
            )
            for row in rows
        ]

    async def _ranked_rows(
        self, embedding: list[float], limit: int | None, offset: int
    ) -> list[asyncpg.Record]:
        # LIMIT NULL returns every ranked row.
        pool = self._require_pool()
        try:
            # ponytail: exact O(N) distances prevent HNSW's scan cap truncating deep pages.
            # Revisit indexed candidate paging when the local knowledge base outgrows this path.
            rows = await pool.fetch(
                """
                WITH distances AS MATERIALIZED (
                    SELECT id, embedding <=> $1::vector AS distance
                    FROM documents
                    WHERE embedding IS NOT NULL
                ), page AS (
                    SELECT id, distance
                    FROM distances
                    ORDER BY distance, id
                    LIMIT $2 OFFSET $3
                )
                SELECT documents.id::text,
                       documents.title,
                       documents.content,
                       documents.source,
                       1 - page.distance AS similarity
                FROM page JOIN documents ON documents.id = page.id
                ORDER BY page.distance, page.id
                """,
                embedding,
                limit,
                offset,
            )
        except asyncpg.PostgresError as exc:
            raise DatabaseError(
                "Vector search failed. Ensure pgvector is installed and documents are seeded."
            ) from exc
        return rows

    async def get_document(self, document_id: str) -> DocumentDetail | None:
        pool = self._require_pool()
        try:
            row = await pool.fetchrow(
                """
                SELECT id::text, title, content, source
                FROM documents
                WHERE id = $1::uuid
                """,
                document_id,
            )
        except asyncpg.PostgresError as exc:
            raise DatabaseError("Document lookup failed.") from exc
        if row is None:
            return None
        return DocumentDetail(
            document_id=row["id"],
            title=row["title"],
            content=row["content"],
            source=row["source"],
        )

    async def count_documents(self) -> int:
        pool = self._require_pool()
        return int(await pool.fetchval("SELECT COUNT(*) FROM documents"))

    async def list_chunk_fingerprints(self, document_id: UUID) -> list[dict]:
        pool = self._require_pool()
        rows = await pool.fetch(
            """
            SELECT chunk_index, content_hash, embedding_model
            FROM documents
            WHERE document_id = $1::uuid
            ORDER BY chunk_index
            """,
            str(document_id),
        )
        return [
            {
                "chunk_index": row["chunk_index"],
                "content_hash": row["content_hash"],
                "embedding_model": row["embedding_model"],
            }
            for row in rows
        ]

    async def list_host_path_hashes(self) -> set[str]:
        pool = self._require_pool()
        rows = await pool.fetch(
            """
            SELECT DISTINCT content_hash
            FROM documents
            WHERE content_hash IS NOT NULL
              AND (source IS NULL OR source NOT LIKE 'langflow:%')
            """
        )
        return {row["content_hash"] for row in rows}

    async def list_fallback_fingerprints(self) -> list[tuple[UUID, str]]:
        pool = self._require_pool()
        rows = await pool.fetch(
            """
            SELECT document_id, content_hash
            FROM documents
            WHERE content_hash IS NOT NULL
              AND source LIKE 'langflow:%'
            """
        )
        return [(row["document_id"], row["content_hash"]) for row in rows]

    async def delete_by_document_id(self, document_id: UUID) -> int:
        pool = self._require_pool()
        result = await pool.execute(
            "DELETE FROM documents WHERE document_id = $1::uuid",
            str(document_id),
        )
        return int(result.split()[-1])

    async def upsert_document(
        self,
        *,
        title: str,
        content: str,
        source: str | None,
        embedding: list[float],
        document_id: UUID | None = None,
        chunk_index: int = 0,
        metadata: dict | None = None,
        content_hash: str | None = None,
        embedding_model: str | None = None,
    ) -> str:
        pool = self._require_pool()
        parent_id = document_id or parent_document_id(source)
        row = await pool.fetchrow(
            """
            INSERT INTO documents (
                document_id, chunk_index, title, content, source, metadata,
                content_hash, embedding_model, embedding
            )
            VALUES ($1::uuid, $2, $3, $4, $5, $6::jsonb, $7, $8, $9::vector)
            ON CONFLICT (document_id, chunk_index) DO UPDATE
            SET title = EXCLUDED.title,
                content = EXCLUDED.content,
                source = EXCLUDED.source,
                metadata = EXCLUDED.metadata,
                content_hash = EXCLUDED.content_hash,
                embedding_model = EXCLUDED.embedding_model,
                ingested_at = now(),
                embedding = EXCLUDED.embedding
            RETURNING id::text
            """,
            str(parent_id),
            chunk_index,
            title,
            content,
            source,
            json.dumps(metadata or {}),
            content_hash,
            embedding_model,
            embedding,
        )
        return row["id"]

    def _require_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise DatabaseError("Database pool is not connected.")
        return self._pool
