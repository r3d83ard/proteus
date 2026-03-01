from __future__ import annotations

import re

from bs4 import BeautifulSoup

from cnc_tool_manager.models import ToolRecord
from cnc_tool_manager.parsers.common import extract_key_value_specs
from cnc_tool_manager.parsers.haas import _first_product_object
from cnc_tool_manager.parsers.parser_base import ParserBlockedError, ToolParser
from cnc_tool_manager.utils import clean_text, first_non_empty, load_json_ld_objects, part_number_from_url, pick_spec


class MscParser(ToolParser):
    vendor = "msc"
    domains = ("mscdirect.com",)

    def parse(self, html: str, url: str) -> ToolRecord:
        if _looks_blocked(html):
            raise ParserBlockedError(
                "MSC returned an anti-bot page. Retry from a normal network or use --parse-only until access is available."
            )

        soup = BeautifulSoup(html, "html.parser")
        specs = extract_key_value_specs(soup)
        json_ld = load_json_ld_objects(soup)
        product = _first_product_object(json_ld)
        text = soup.get_text("\n")

        manufacturer_part = first_non_empty(
            _str_or_none(product.get("mpn") if product else None),
            _extract_labeled_part(text, "Mfr Part #"),
            _extract_labeled_part(text, "Manufacturer Part Number"),
        )
        part_number = first_non_empty(
            _str_or_none(product.get("sku") if product else None),
            _extract_labeled_part(text, "MSC Part #"),
            part_number_from_url(url),
        )

        angle = _collect_angles(specs)
        flute_count = first_non_empty(
            pick_spec(specs, ("number of flutes", "flutes", "flute count")),
            _extract_flute_count(text),
        )

        return ToolRecord(
            vendor=self.vendor,
            source_url=url,
            part_number=part_number,
            manufacturer_part_number=manufacturer_part,
            name=first_non_empty(
                _str_or_none(product.get("name") if product else None),
                _extract_heading(soup),
                _extract_title(soup),
            ),
            loc=pick_spec(specs, ("length of cut", "loc")),
            oal=pick_spec(specs, ("overall length", "oal")),
            flute_count=flute_count,
            angle=angle,
            diameter=pick_spec(specs, ("cutting diameter", "diameter", "tool diameter")),
            shank_diameter=pick_spec(specs, ("shank diameter",)),
            coating=pick_spec(specs, ("coating", "finish")),
            material=pick_spec(specs, ("material", "substrate", "tool material")),
            specs=specs,
        )


def _looks_blocked(html: str) -> bool:
    lowered = html.lower()
    return "incapsula incident id" in lowered or "request unsuccessful" in lowered


def _extract_labeled_part(text: str, label: str) -> str | None:
    pattern = rf"{re.escape(label)}\s*[:#]?\s*([A-Za-z0-9-]+)"
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return clean_text(match.group(1))
    return None


def _extract_flute_count(text: str) -> str | None:
    match = re.search(r"(\d+)\s*Flutes?", text, re.IGNORECASE)
    if match:
        return clean_text(match.group(1))
    match = re.search(r"Flute Count\s*[:#]?\s*(\d+)", text, re.IGNORECASE)
    if match:
        return clean_text(match.group(1))
    return None


def _extract_heading(soup: BeautifulSoup) -> str | None:
    h1 = soup.find("h1")
    if not h1:
        return None
    return clean_text(h1.get_text(" ", strip=True))


def _extract_title(soup: BeautifulSoup) -> str | None:
    if not soup.title:
        return None
    return clean_text(soup.title.get_text(" ", strip=True))


def _collect_angles(specs: dict[str, str]) -> str | None:
    found = [f"{key}: {value}" for key, value in specs.items() if "angle" in key.lower()]
    if not found:
        return None
    deduped = list(dict.fromkeys(found))
    return ", ".join(deduped)


def _str_or_none(value: object) -> str | None:
    if value is None:
        return None
    return str(value)
