from cnc_tool_manager.models import ToolRecord
from cnc_tool_manager.sheets import find_matching_row_index, tool_row_from_record


def test_find_matching_row_index_matches_vendor_and_part_number() -> None:
    rows = [
        {"vendor": "haas", "part_number": "03-0056", "manufacturer_part_number": "", "source_url": ""},
        {"vendor": "msc", "part_number": "09137639", "manufacturer_part_number": "", "source_url": ""},
    ]
    tool = ToolRecord(vendor="msc", source_url="https://example.com", part_number="09137639")
    assert find_matching_row_index(rows, tool) == 1


def test_tool_row_from_record_sets_tool_count() -> None:
    tool = ToolRecord(
        vendor="haas",
        source_url="https://www.haastooling.com/p/03-0056",
        part_number="03-0056",
        loc="0.01",
    )
    row = tool_row_from_record(tool, tool_count=7, timestamp="2026-03-01T10:00:00+00:00")
    assert row["tool_count"] == "7"
    assert row["part_number"] == "03-0056"
    assert row["last_updated_utc"] == "2026-03-01T10:00:00+00:00"
