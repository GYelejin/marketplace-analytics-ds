import csv
from collections.abc import Iterable
from pathlib import Path

from config import AppConfig
from models import Event, Product, ProductStats, parse_positive_int


def load_valid_events(
    path: Path,
    catalog: dict[int, Product],
    valid_event_types: frozenset[str],
) -> list[Event]:
    seen: set[Event] = set()
    events: list[Event] = []
    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            event_id = parse_positive_int(row.get("event_id"))
            product_id = parse_positive_int(row.get("product_id"))
            raw_type = row.get("event_type")
            event_type = raw_type.strip() if isinstance(raw_type, str) else ""

            if event_id is None or product_id is None:
                continue
            if event_type not in valid_event_types:
                continue
            if product_id not in catalog:
                continue

            event = Event(event_id=event_id, product_id=product_id, event_type=event_type)
            if event in seen:
                continue
            seen.add(event)
            events.append(event)
    return events


def aggregate_events(
    events: Iterable[Event],
    catalog: dict[int, Product],
) -> dict[int, ProductStats]:
    stats_by_product: dict[int, ProductStats] = {}
    for event in events:
        stats = stats_by_product.get(event.product_id)
        if stats is None:
            stats = ProductStats(product=catalog[event.product_id])
            stats_by_product[event.product_id] = stats

        if event.event_type == "view":
            stats.views = stats.views + 1
        elif event.event_type == "favorite":
            stats.favorites = stats.favorites + 1
        elif event.event_type == "order":
            stats.orders = stats.orders + 1
    return stats_by_product


def build_report_items(
    events: Iterable[Event],
    catalog: dict[int, Product],
    config: AppConfig,
) -> list[ProductStats]:
    stats_map = aggregate_events(events, catalog)
    filtered = list(filter(lambda item: item.has_min_views(config.min_views), stats_map.values()))
    filtered.sort()
    return filtered[: config.top_n]
