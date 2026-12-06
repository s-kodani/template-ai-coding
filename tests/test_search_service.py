import pytest

from knowledge_mcp.embedding import EmbeddingError
from knowledge_mcp.models import DocumentDetail, ExportedHit, SearchHit
from knowledge_mcp.service import SearchService


class FakeEmbeddingClient:
    model = "text-embedding-3-small"
    dimensions = 1536

    def __init__(self, vector: list[float] | None = None, error: Exception | None = None) -> None:
        self.vector = vector or [0.1] * 1536
        self.error = error

    async def embed(self, text: str) -> tuple[list[float], dict[str, int] | None]:
        if self.error:
            raise self.error
        return self.vector, {"total": 1}


class FakeRepository:
    def __init__(
        self,
        hits: list[SearchHit] | None = None,
        document: DocumentDetail | None = None,
        error: Exception | None = None,
    ) -> None:
        self.hits = hits or []
        self.document = document
        self.error = error
        self.exported: list[ExportedHit] = []

    async def search(
        self, embedding: list[float], top_k: int, offset: int = 0
    ) -> list[SearchHit]:
        if self.error:
            raise self.error
        return self.hits[offset : offset + top_k]

    async def get_document(self, document_id: str) -> DocumentDetail | None:
        if self.error:
            raise self.error
        return self.document

    async def search_all(self, embedding: list[float]) -> list[ExportedHit]:
        if self.error:
            raise self.error
        self.search_all_calls = getattr(self, "search_all_calls", 0) + 1
        return self.exported


@pytest.mark.asyncio
async def test_search_knowledge_returns_hits() -> None:
    hits = [
        SearchHit(
            document_id="doc-1",
            title="Tracing",
            excerpt="Trace context propagates",
            source="docs/infrastructure.md",
            similarity=0.91,
        )
    ]
    service = SearchService(FakeEmbeddingClient(), FakeRepository(hits=hits))

    result = await service.search_knowledge("How does tracing work?", top_k=3)

    assert result.query == "How does tracing work?"
    assert len(result.hits) == 1
    assert result.hits[0].title == "Tracing"


@pytest.mark.asyncio
async def test_search_knowledge_rejects_empty_query() -> None:
    service = SearchService(FakeEmbeddingClient(), FakeRepository())

    with pytest.raises(ValueError, match="query must not be empty"):
        await service.search_knowledge("   ", top_k=5)


@pytest.mark.asyncio
@pytest.mark.parametrize("top_k", [0, 21])
async def test_search_knowledge_rejects_invalid_top_k(top_k: int) -> None:
    service = SearchService(FakeEmbeddingClient(), FakeRepository())

    with pytest.raises(ValueError, match="top_k must be between 1 and 20"):
        await service.search_knowledge("hello", top_k=top_k)


@pytest.mark.asyncio
async def test_search_knowledge_surfaces_embedding_error() -> None:
    service = SearchService(
        FakeEmbeddingClient(error=EmbeddingError("missing key")),
        FakeRepository(),
    )

    with pytest.raises(EmbeddingError, match="missing key"):
        await service.search_knowledge("hello", top_k=5)


@pytest.mark.asyncio
async def test_get_document_returns_detail() -> None:
    document = DocumentDetail(
        document_id="doc-1",
        title="Tracing",
        content="Full content",
        source="docs/infrastructure.md",
    )
    service = SearchService(FakeEmbeddingClient(), FakeRepository(document=document))

    result = await service.get_document("doc-1")

    assert result == document


@pytest.mark.asyncio
async def test_get_document_rejects_empty_id() -> None:
    service = SearchService(FakeEmbeddingClient(), FakeRepository())

    with pytest.raises(ValueError, match="document_id must not be empty"):
        await service.get_document("  ")


class CountingEmbeddingClient(FakeEmbeddingClient):
    calls = 0
    texts: list[str]

    async def embed(self, text: str) -> tuple[list[float], dict[str, int] | None]:
        self.calls += 1
        self.texts = [*getattr(self, "texts", []), text]
        return await super().embed(text)


@pytest.mark.asyncio
async def test_export_knowledge_returns_every_hit_with_one_embedding() -> None:
    embedding = CountingEmbeddingClient()
    repository = FakeRepository()
    repository.exported = [
        ExportedHit(document_id=f"doc-{i}", title="T", content="本文", source=None, similarity=0.5)
        for i in range(45)
    ]
    service = SearchService(embedding, repository)

    result = await service.export_knowledge("  tracing  ")

    assert [hit.document_id for hit in result] == [f"doc-{i}" for i in range(45)]
    assert embedding.calls == 1
    assert embedding.texts == ["tracing"]
    assert repository.search_all_calls == 1


@pytest.mark.asyncio
async def test_export_knowledge_rejects_empty_query() -> None:
    service = SearchService(FakeEmbeddingClient(), FakeRepository())

    with pytest.raises(ValueError, match="query must not be empty"):
        await service.export_knowledge("   ")
