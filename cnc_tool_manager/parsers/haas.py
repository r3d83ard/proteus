from __future__ import annotations

import re

from bs4 import BeautifulSoup

from cnc_tool_manager.models import ToolRecord
from cnc_tool_manager.parsers.common import extract_key_value_specs
from cnc_tool_manager.parsers.parser_base import ToolParser
from cnc_tool_manager.utils import clean_text, first_non_empty, load_json_ld_objects, part_number_from_url, pick_spec


class HaasParser(ToolParser):
    vendor = "haas"
    domains = ("haastooling.com",)

    def parse(self, html: str, url: str) -> ToolRecord:
        soup = BeautifulSoup(html, "html.parser")
        specs = extract_key_value_specs(soup)
        json_ld = load_json_ld_objects(soup)
        product = _first_product_object(json_ld)
        text = soup.get_text("\n")

        part_number = first_non_empty(
            _str_or_none(product.get("sku") if product else None),
            _extract_part_number_from_text(text),
            part_number_from_url(url),
        )

        name = first_non_empty(
            _str_or_none(product.get("name") if product else None),
            _extract_heading(soup),
            _extract_title(soup),
        )

        angle = _collect_angles(specs)
        flute_count = first_non_empty(
            pick_spec(specs, ("flutes", "number of flutes")),
            _extract_flute_count(text),
        )

        return ToolRecord(
            vendor=self.vendor,
            source_url=url,
            part_number=part_number,
            name=name,
            loc=pick_spec(specs, ("length of cut [loc]", "length of cut", "[loc]", " loc")),
            oal=pick_spec(specs, ("overall length [oal]", "overall length", "[oal]", " oal")),
            flute_count=flute_count,
            angle=angle,
            diameter=pick_spec(
                specs,
                ("cutting diameter", "diameter", "dc", "tool diameter"),
            ),
            shank_diameter=pick_spec(specs, ("shank diameter",)),
            coating=pick_spec(specs, ("coating",)),
            material=pick_spec(specs, ("material", "substrate")),
            specs=specs,
        )


def _first_product_object(objects: list[dict]) -> dict | None:
    for item in objects:
        raw_type = item.get("@type")
        if isinstance(raw_type, str) and raw_type.lower() == "product":
            return item
        if isinstance(raw_type, list) and any(str(t).lower() == "product" for t in raw_type):
            return item
    return None


def _extract_part_number_from_text(text: str) -> str | None:
    match = re.search(r"Part\s*#\s*([A-Za-z0-9-]+)", text, re.IGNORECASE)
    if match:
        return clean_text(match.group(1))
    return None


def _extract_flute_count(text: str) -> str | None:
    match = re.search(r"(\d+)\s*Flutes?", text, re.IGNORECASE)
    if match:
        return match.group(1)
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
