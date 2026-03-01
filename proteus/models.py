from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ToolRecord:
    vendor: str
    source_url: str
    part_number: str | None = None
    manufacturer_part_number: str | None = None
    name: str | None = None
    loc: str | None = None
    oal: str | None = None
    flute_count: str | None = None
    angle: str | None = None
    diameter: str | None = None
    shank_diameter: str | None = None
    coating: str | None = None
    material: str | None = None
    specs: dict[str, str] = field(default_factory=dict)

    def inventory_key(self) -> str:
        vendor_key = self.vendor.strip().lower()
        part_key = (self.part_number or self.manufacturer_part_number or "").strip().lower()
        if part_key:
            return f"{vendor_key}::{part_key}"
        return f"{vendor_key}::url::{self.source_url.strip().lower()}"

    def to_dict(self) -> dict[str, str | dict[str, str] | None]:
        return {
            "vendor": self.vendor,
            "source_url": self.source_url,
            "part_number": self.part_number,
            "manufacturer_part_number": self.manufacturer_part_number,
            "name": self.name,
            "loc": self.loc,
            "oal": self.oal,
            "flute_count": self.flute_count,
            "angle": self.angle,
            "diameter": self.diameter,
            "shank_diameter": self.shank_diameter,
            "coating": self.coating,
            "material": self.material,
            "specs": self.specs,
        }
