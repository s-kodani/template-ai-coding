import base64
import importlib
import io
import re
import zipfile
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from knowledge_mcp import tracing
from knowledge_mcp.export import EXCEL_CELL_LIMIT, XLSX_MIME_TYPE, build_workbook
from knowledge_mcp.models import ExportedHit

GENERATED_AT = datetime(2026, 12, 6, 1, 2, 3, tzinfo=UTC)


def _hit(index: int, content: str = "本文", **overrides) -> ExportedHit:
    values = {
        "document_id": f"doc-{index}",
        "title": f"タイトル{index}",
        "content": content,
        "source": f"docs/{index}.md",
        "similarity": 0.9 - index / 100,
    }
    return ExportedHit(**(values | overrides))


def _sheet(data: bytes) -> tuple[str, str]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode()
        strings = archive.read("xl/sharedStrings.xml").decode()
    return sheet, strings


def test_workbook_contains_query_and_every_hit_with_full_content() -> None:
    hits = [_hit(index, content=f"本文{index} " * 200) for index in range(1, 31)]

    sheet, strings = _sheet(build_workbook("トレース", hits, GENERATED_AT))

    assert "トレース" in strings
    assert "2026-12-06 01:02:03 UTC" in strings
    for header in ("順位", "類似度", "タイトル", "出典", "document_id", "本文"):
        assert header in strings
    for hit in hits:
        assert hit.document_id in strings
        assert hit.content.strip() in strings
    # Header row 4 plus 30 data rows; similarity is numeric.
    assert '<row r="34"' in sheet
    assert '<row r="35"' not in sheet
    assert re.search(r'<c r="B5"[^>]*><v>0\.89</v>', sheet)


def test_workbook_does_not_turn_strings_into_formulas_or_links() -> None:
    hit = _hit(1, content="=HYPERLINK(\"https://evil.example\")", title="+cmd", source="https://x.example")

    sheet, strings = _sheet(build_workbook("=1+1", [hit], GENERATED_AT))

    assert "<f>" not in sheet
    assert "hyperlink" not in sheet.lower()
    assert "=HYPERLINK" in strings


def test_workbook_truncates_content_over_excel_cell_limit() -> None:
    hit = _hit(1, content="あ" * (EXCEL_CELL_LIMIT + 10))

    _, strings = _sheet(build_workbook("q", [hit], GENERATED_AT))

    cell = re.search(r"<t[^>]*>(あ+[^<]*)</t>", strings).group(1)
    assert len(cell) == EXCEL_CELL_LIMIT
    assert cell.endswith("…（切り詰め）")


def test_workbook_with_no_hits_still_has_headers() -> None:
    sheet, strings = _sheet(build_workbook("q", [], GENERATED_AT))

    assert "document_id" in strings
    assert '<row r="5"' not in sheet


def _client_patches(server):
    return (
        patch.object(server.repository, "connect", AsyncMock()),
        patch.object(server.repository, "close", AsyncMock()),
        patch.object(server.embedding_client, "aclose", AsyncMock()),
    )


@pytest.mark.asyncio
async def test_export_tool_is_app_only_and_read_only() -> None:
    from fastmcp import Client

    server = importlib.import_module("knowledge_mcp.server")
    first, second, third = _client_patches(server)
    with first, second, third:
        async with Client(server.mcp) as client:
            tools = {tool.name: tool for tool in await client.list_tools()}

    export = tools["export_search_results"]
    assert export.meta["ui"]["visibility"] == ["app"]
    assert export.annotations.readOnlyHint is True
    assert set(export.inputSchema["properties"]) == {"query"}


@pytest.mark.asyncio
async def test_export_tool_returns_xlsx_blob_and_traces_only_a_summary() -> None:
    from fastmcp import Client

    server = importlib.import_module("knowledge_mcp.server")
    hits = [_hit(1, content="秘密の本文")]
    tracing._langfuse_enabled = True
    mock_client = MagicMock()
    first, second, third = _client_patches(server)
    try:
        with first, second, third, patch.object(
            server.search_service, "export_knowledge", AsyncMock(return_value=hits)
        ) as export, patch.object(tracing, "get_client", return_value=mock_client):
            async with Client(server.mcp) as client:
                result = await client.call_tool("export_search_results", {"query": "トレース"})
    finally:
        tracing._langfuse_enabled = False

    export.assert_awaited_once_with("トレース")
    block = result.content[0]
    assert block.type == "resource"
    assert block.resource.mimeType == XLSX_MIME_TYPE
    assert re.fullmatch(r"file:///knowledge-search-\d{8}-\d{6}\.xlsx", str(block.resource.uri))
    _, strings = _sheet(base64.b64decode(block.resource.blob))
    assert "秘密の本文" in strings

    outputs = [
        call.kwargs["output"]
        for call in mock_client.update_current_span.call_args_list
        if call.kwargs.get("output") is not None
    ]
    assert outputs[-1]["row_count"] == 1
    assert outputs[-1]["size_bytes"] > 0
    assert outputs[-1]["filename"].endswith(".xlsx")
    recorded = repr(mock_client.update_current_span.call_args_list)
    assert block.resource.blob[:40] not in recorded
    assert "秘密の本文" not in recorded


@pytest.mark.asyncio
async def test_export_tool_returns_error_for_invalid_query() -> None:
    server = importlib.import_module("knowledge_mcp.server")

    result = await server.export_search_results(query="  ")

    assert result == {"error": "query must not be empty"}
