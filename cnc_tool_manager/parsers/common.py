from __future__ import annotations

from collections import Counter

from bs4 import BeautifulSoup

from cnc_tool_manager.utils import clean_text


NOISE_KEYS = {
    "technical specifications",
    "reviews",
    "related products",
    "in stock",
    "description",
    "shipping dimensions",
    "proposition 65 warnings",
}


def extract_key_value_specs(soup: BeautifulSoup) -> dict[str, str]:
    specs: dict[str, str] = {}
    _extract_from_tables(soup, specs)
    _extract_from_definition_lists(soup, specs)
    _extract_from_lines(soup, specs)
    return specs


def _extract_from_tables(soup: BeautifulSoup, specs: dict[str, str]) -> None:
    for row in soup.select("table tr"):
        cells = [clean_text(cell.get_text(" ", strip=True)) for cell in row.find_all(["th", "td"])]
        if len(cells) < 2:
            continue
        key, value = cells[0], cells[1]
        _insert_spec(specs, key, value)


def _extract_from_definition_lists(soup: BeautifulSoup, specs: dict[str, str]) -> None:
    for dl in soup.select("dl"):
        terms = dl.find_all("dt")
        defs = dl.find_all("dd")
        for term, definition in zip(terms, defs):
            key = clean_text(term.get_text(" ", strip=True))
            value = clean_text(definition.get_text(" ", strip=True))
            _insert_spec(specs, key, value)


def _extract_from_lines(soup: BeautifulSoup, specs: dict[str, str]) -> None:
    lines = [clean_text(line) for line in soup.get_text("\n").splitlines()]
    lines = [line for line in lines if line]

    start_index = -1
    for idx, line in enumerate(lines):
        if "technical specification" in line.lower() or line.lower() == "specifications":
            start_index = idx + 1
            break
    if start_index == -1:
        return

    section = lines[start_index : min(len(lines), start_index + 200)]
    counter = Counter(section)
    idx = 0
    while idx + 1 < len(section):
        key = section[idx]
        value = section[idx + 1]
        idx += 2

        if counter[key] > 4:
            continue
        if counter[value] > 6:
            continue
        _insert_spec(specs, key, value)


def _insert_spec(specs: dict[str, str], key: str, value: str) -> None:
    key = clean_text(key).strip(":")
    value = clean_text(value)
    if not key or not value:
        return

    key_l = key.lower()
    if key_l in NOISE_KEYS:
        return
    if len(key) > 70 or len(value) > 180:
        return
    if key_l.startswith("http"):
        return

    specs.setdefault(key, value)
