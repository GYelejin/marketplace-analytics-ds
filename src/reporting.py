import csv
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

_REPORT_FIELDS = (
    "product_id",
    "title",
    "category",
    "views",
    "favorites",
    "orders",
    "favorite_rate",
    "order_rate",
)

ReportRow = dict[str, str | int | float]


class ReportItem(Protocol):
    def to_row(self) -> ReportRow: ...


def save_report(items: Iterable[ReportItem], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=_REPORT_FIELDS)
        writer.writeheader()
        for item in items:
            writer.writerow(item.to_row())
