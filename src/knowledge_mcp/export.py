from __future__ import annotations

from datetime import datetime
from io import BytesIO

import xlsxwriter

from knowledge_mcp.models import ExportedHit

XLSX_MIME_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
EXCEL_CELL_LIMIT = 32_767
_TRUNCATED = "…（切り詰め）"
_HEADERS = ("順位", "類似度", "タイトル", "出典", "document_id", "本文")


def _cell(text: str) -> str:
    if len(text) <= EXCEL_CELL_LIMIT:
        return text
    return text[: EXCEL_CELL_LIMIT - len(_TRUNCATED)] + _TRUNCATED


def build_workbook(query: str, hits: list[ExportedHit], generated_at: datetime) -> bytes:
    """Return an .xlsx of every hit; strings stay literal so cells never become formulas."""
    output = BytesIO()
    workbook = xlsxwriter.Workbook(
        output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False}
    )
    sheet = workbook.add_worksheet("検索結果")
    bold = workbook.add_format({"bold": True})
    wrap = workbook.add_format({"text_wrap": True, "valign": "top"})
    sheet.write_string(0, 0, "検索語", bold)
    sheet.write_string(0, 1, _cell(query))
    sheet.write_string(1, 0, "出力日時", bold)
    sheet.write_string(1, 1, generated_at.strftime("%Y-%m-%d %H:%M:%S UTC"))
    header_row = 3
    for column, header in enumerate(_HEADERS):
        sheet.write_string(header_row, column, header, bold)
    for index, hit in enumerate(hits, start=1):
        row = header_row + index
        sheet.write_number(row, 0, index)
        sheet.write_number(row, 1, round(hit.similarity, 4))
        sheet.write_string(row, 2, _cell(hit.title))
        sheet.write_string(row, 3, _cell(hit.source or ""))
        sheet.write_string(row, 4, hit.document_id)
        sheet.write_string(row, 5, _cell(hit.content), wrap)
    sheet.set_column(0, 1, 8)
    sheet.set_column(2, 4, 30)
    sheet.set_column(5, 5, 80)
    sheet.freeze_panes(header_row + 1, 0)
    sheet.autofilter(header_row, 0, header_row + len(hits), len(_HEADERS) - 1)
    workbook.close()
    return output.getvalue()
