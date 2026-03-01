from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cnc-tool-manager",
        description="Parse CNC tooling links (Haas/MSC) and sync to Google Sheets.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_cmd = subparsers.add_parser("parse", help="Parse URL(s) and print normalized JSON.")
    parse_cmd.add_argument("urls", nargs="*", help="Tool product URLs to parse.")
    parse_cmd.add_argument("--url-file", help="Optional file with one URL per line.")

    sync_cmd = subparsers.add_parser("sync", help="Parse URL(s) and upsert into Google Sheets.")
    sync_cmd.add_argument("urls", nargs="*", help="Tool product URLs to parse and sync.")
    sync_cmd.add_argument("--url-file", help="Optional file with one URL per line.")
    sync_cmd.add_argument(
        "--sheet-id",
        default=os.getenv("GOOGLE_SHEET_ID"),
        help="Google Sheet ID (defaults to GOOGLE_SHEET_ID env var).",
    )
    sync_cmd.add_argument(
        "--credentials",
        default=os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("GOOGLE_SHEETS_CREDENTIALS"),
        help="Path to service account credentials JSON.",
    )
    sync_cmd.add_argument("--worksheet", default="Tools", help="Worksheet/tab name.")
    sync_cmd.add_argument("--qty", type=int, default=1, help="Quantity to add for each URL.")
    sync_cmd.add_argument("--dry-run", action="store_true", help="Parse only; do not write to Sheets.")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        from cnc_tool_manager.fetcher import FetchError
        from cnc_tool_manager.parser_router import parse_tool_url
        from cnc_tool_manager.parsers import ParserBlockedError, ParserError
        from cnc_tool_manager.sheets import SheetError, ToolSheetManager
    except ModuleNotFoundError as exc:
        print(
            f"[error] Missing dependency: {exc}. Install with `pip install -e .`",
            file=sys.stderr,
        )
        raise SystemExit(1)

    urls = _collect_urls(args.urls, args.url_file)
    if not urls:
        parser.error("Provide at least one URL or --url-file.")

    parsed_tools = []
    failures = 0

    for url in urls:
        try:
            tool = parse_tool_url(url)
        except (FetchError, ParserError, ParserBlockedError) as exc:
            print(f"[error] {url} -> {exc}", file=sys.stderr)
            failures += 1
            continue

        parsed_tools.append(tool)
        if args.command == "parse":
            print(json.dumps(tool.to_dict(), indent=2))

    if args.command == "parse":
        raise SystemExit(0 if parsed_tools else 1)

    if args.command == "sync":
        if not args.sheet_id:
            parser.error("--sheet-id is required (or set GOOGLE_SHEET_ID).")
        if not args.credentials:
            parser.error(
                "--credentials is required (or set GOOGLE_APPLICATION_CREDENTIALS/GOOGLE_SHEETS_CREDENTIALS)."
            )
        if args.qty < 1:
            parser.error("--qty must be >= 1.")

        if args.dry_run:
            for tool in parsed_tools:
                print(
                    f"[dry-run] {tool.vendor}:{tool.part_number or tool.manufacturer_part_number or 'unknown'} "
                    f"qty+={args.qty}"
                )
            raise SystemExit(0 if parsed_tools else 1)

        try:
            sheet = ToolSheetManager(
                sheet_id=args.sheet_id,
                credentials_path=args.credentials,
                worksheet_name=args.worksheet,
            )
        except SheetError as exc:
            print(f"[error] Sheets setup failed: {exc}", file=sys.stderr)
            raise SystemExit(1)

        for tool in parsed_tools:
            result = sheet.upsert_tool(tool, qty=args.qty)
            action = result.get("action", "updated")
            count = result.get("tool_count")
            print(
                f"[{action}] {tool.vendor}:{tool.part_number or tool.manufacturer_part_number or 'unknown'} "
                f"tool_count={count}"
            )

        raise SystemExit(0 if parsed_tools else 1)

    raise SystemExit(1)


def _collect_urls(direct_urls: list[str], url_file: str | None) -> list[str]:
    urls = [url.strip() for url in direct_urls if url.strip()]
    if url_file:
        lines = Path(url_file).read_text(encoding="utf-8").splitlines()
        urls.extend(line.strip() for line in lines if line.strip() and not line.strip().startswith("#"))
    deduped = list(dict.fromkeys(urls))
    return deduped


if __name__ == "__main__":
    main()
