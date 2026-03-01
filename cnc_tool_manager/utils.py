from __future__ import annotations

import json
import re
from collections.abc import Iterable

from bs4 import BeautifulSoup


_WS_RE = re.compile(r"\s+")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return _WS_RE.sub(" ", value).strip()


def load_json_ld_objects(soup: BeautifulSoup) -> list[dict]:
    objects: list[dict] = []
    for node in soup.select('script[type="application/ld+json"]'):
        if not node.string:
            continue
        try:
            parsed = json.loads(node.string)
        except json.JSONDecodeError:
            continue
        objects.extend(_flatten_json_ld(parsed))
    return objects


def _flatten_json_ld(data: object) -> list[dict]:
    result: list[dict] = []
    if isinstance(data, dict):
        if "@graph" in data and isinstance(data["@graph"], list):
            for item in data["@graph"]:
                result.extend(_flatten_json_ld(item))
        else:
            result.append(data)
    elif isinstance(data, list):
        for item in data:
            result.extend(_flatten_json_ld(item))
    return result


def first_non_empty(*values: str | None) -> str | None:
    for value in values:
        cleaned = clean_text(value)
        if cleaned:
            return cleaned
    return None


def pick_spec(specs: dict[str, str], keywords: Iterable[str]) -> str | None:
    lowered = [k.lower() for k in keywords]
    for key, value in specs.items():
        key_l = key.lower()
        if any(term in key_l for term in lowered):
            return value
    return None


def part_number_from_url(url: str) -> str | None:
    match = re.search(r"/details/([A-Za-z0-9-]+)", url)
    if match:
        return match.group(1)
    match = re.search(r"/p/([A-Za-z0-9-]+)", url)
    if match:
        return match.group(1)
    return None
