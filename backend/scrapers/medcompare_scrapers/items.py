"""Scraped drug item schema."""
from dataclasses import dataclass, field


@dataclass
class ScrapedDrugItem:
    name: str
    source: str
    salt_composition: str | None = None
    price: float | None = None
    mrp: float | None = None
    manufacturer: str | None = None
    in_stock: bool = True
    source_url: str | None = None
