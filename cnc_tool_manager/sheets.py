from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timezone

from cnc_tool_manager.models import ToolRecord

TOOL_HEADERS = [
    "vendor",
    "part_number",
    "manufacturer_part_number",
    "name",
    "source_url",
    "loc",
    "oal",
    "flute_count",
    "angle",
    "diameter",
    "shank_diameter",
    "coating",
    "material",
    "tool_count",
    "specs_json",
    "last_updated_utc",
]


class SheetError(RuntimeError):
    pass


def tool_key_from_row(row: Mapping[str, str]) -> str:
    vendor = (row.get("vendor") or "").strip().lower()
    part_number = (row.get("part_number") or row.get("manufacturer_part_number") or "").strip().lower()
    if part_number:
        return f"{vendor}::{part_number}"
    source_url = (row.get("source_url") or "").strip().lower()
    return f"{vendor}::url::{source_url}"


def find_matching_row_index(rows: list[Mapping[str, str]], tool: ToolRecord) -> int | None:
    target = tool.inventory_key()
    for idx, row in enumerate(rows):
        if tool_key_from_row(row) == target:
            return idx
    return None


def tool_row_from_record(
    tool: ToolRecord, tool_count: int, timestamp: str | None = None
) -> dict[str, str]:
    ts = timestamp or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    return {
        "vendor": tool.vendor or "",
        "part_number": tool.part_number or "",
        "manufacturer_part_number": tool.manufacturer_part_number or "",
        "name": tool.name or "",
        "source_url": tool.source_url or "",
        "loc": tool.loc or "",
        "oal": tool.oal or "",
        "flute_count": tool.flute_count or "",
        "angle": tool.angle or "",
        "diameter": tool.diameter or "",
        "shank_diameter": tool.shank_diameter or "",
        "coating": tool.coating or "",
        "material": tool.material or "",
        "tool_count": str(tool_count),
        "specs_json": json.dumps(tool.specs, sort_keys=True),
        "last_updated_utc": ts,
    }


def row_dict_to_values(row: Mapping[str, str]) -> list[str]:
    return [str(row.get(header, "")) for header in TOOL_HEADERS]


def values_to_row_dict(values: list[str]) -> dict[str, str]:
    return {
        header: values[idx] if idx < len(values) else ""
        for idx, header in enumerate(TOOL_HEADERS)
    }


class ToolSheetManager:
    def __init__(self, sheet_id: str, credentials_path: str, worksheet_name: str = "Tools") -> None:
        try:
            import gspread
            from gspread.exceptions import WorksheetNotFound
        except ImportError as exc:
            raise SheetError(
                "gspread is required for sync mode. Install dependencies from pyproject.toml."
            ) from exc

        self._sheet_id = sheet_id
        self._worksheet_name = worksheet_name
        self._gspread = gspread
        self._worksheet_not_found = WorksheetNotFound

        client = gspread.service_account(filename=credentials_path)
        workbook = client.open_by_key(sheet_id)
        try:
            self._worksheet = workbook.worksheet(worksheet_name)
        except WorksheetNotFound:
            self._worksheet = workbook.add_worksheet(
                title=worksheet_name,
                rows=1000,
                cols=max(len(TOOL_HEADERS), 16),
            )
        self._ensure_headers()

    def upsert_tool(self, tool: ToolRecord, qty: int = 1) -> dict[str, str | int]:
        rows = self._read_data_rows()
        match_index = find_matching_row_index(rows, tool)

        if match_index is None:
            row_dict = tool_row_from_record(tool=tool, tool_count=max(qty, 1))
            self._worksheet.append_row(row_dict_to_values(row_dict), value_input_option="RAW")
            return {"action": "inserted", "tool_count": int(row_dict["tool_count"])}

        row_number = match_index + 2
        existing_count = _safe_int(rows[match_index].get("tool_count"))
        new_count = max(existing_count + qty, 1)
        row_dict = tool_row_from_record(tool=tool, tool_count=new_count)
        self._worksheet.update(f"A{row_number}", [row_dict_to_values(row_dict)], value_input_option="RAW")
        return {"action": "incremented", "row": row_number, "tool_count": new_count}

    def _ensure_headers(self) -> None:
        current = self._worksheet.row_values(1)
        if current == TOOL_HEADERS:
            return
        self._worksheet.update("A1", [TOOL_HEADERS], value_input_option="RAW")

    def _read_data_rows(self) -> list[dict[str, str]]:
        values = self._worksheet.get_all_values()
        if len(values) <= 1:
            return []

        rows: list[dict[str, str]] = []
        for raw in values[1:]:
            row = values_to_row_dict(raw)
            if any(value.strip() for value in row.values()):
                rows.append(row)
        return rows


def _safe_int(raw: str | None) -> int:
    if not raw:
        return 0
    try:
        return int(str(raw).strip())
    except ValueError:
        try:
            return int(float(str(raw).strip()))
        except ValueError:
            return 0
