# CNC Tool Manager (CLI)

Command-line tool for CNC shops that:
- Parses tool product links from supported vendors (`haastooling.com`, `mscdirect.com`)
- Extracts normalized fields like `LOC`, `OAL`, `flute_count`, `part_number`, `angles`, and raw specs
- Upserts records into a Google Sheet
- Increments `tool_count` when the tool already exists

## Current Vendor Support
- Haas Tooling (`https://www.haastooling.com/p/...`)
- MSC Direct (`https://www.mscdirect.com/product/details/...`)

## Install
```bash
cd /Users/chris/devel/proteus
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional dev dependencies:
```bash
pip install -e ".[dev]"
```

## Google Sheets Setup
1. Create a Google Cloud service account.
2. Enable Google Sheets API for the project.
3. Download service-account JSON credentials.
4. Share your target Google Sheet with the service account email.
5. Set env vars:
```bash
export GOOGLE_SHEET_ID="your_sheet_id"
export GOOGLE_APPLICATION_CREDENTIALS="/absolute/path/service-account.json"
```

## Usage

Parse URL(s) only (no write):
```bash
cnc-tool-manager parse https://www.haastooling.com/p/03-0056
cnc-tool-manager parse https://www.mscdirect.com/product/details/09137639
```

Sync URL(s) into Google Sheets:
```bash
cnc-tool-manager sync \
  --sheet-id "$GOOGLE_SHEET_ID" \
  --credentials "$GOOGLE_APPLICATION_CREDENTIALS" \
  --worksheet "Tools" \
  --qty 1 \
  https://www.haastooling.com/p/03-0056 \
  https://www.mscdirect.com/product/details/09137639
```

Read URLs from a file:
```bash
cnc-tool-manager sync --url-file urls.txt --qty 2
```

Dry run (parse but do not write):
```bash
cnc-tool-manager sync --dry-run https://www.haastooling.com/p/03-0056
```

## Spreadsheet Deduplication Rule
The upsert key is:
- `vendor + part_number` when part number exists
- otherwise `vendor + source_url`

If a matching row is found, `tool_count += qty`.
If no row matches, a new row is inserted.

## Notes
- MSC can sometimes respond with an anti-bot challenge page. In that case the tool returns a clear parser error for that URL.
- `specs_json` stores all captured key/value specs for traceability.
