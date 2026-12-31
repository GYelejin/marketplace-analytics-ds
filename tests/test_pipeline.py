from pathlib import Path

import pytest

from catalog import parse_catalog_payload
from config import AppConfig, load_config
from models import Event, Product, ProductStats
from pipeline import aggregate_events, build_report_items, load_valid_events
from reporting import save_report


def _sample_catalog() -> dict[int, Product]:
    return {
        1: Product(id=1, title="Mascara", category="beauty"),
        2: Product(id=2, title="Palette", category="beauty"),
        3: Product(id=3, title="Perfume", category="fragrances"),
    }


def test_event_equality_and_hash() -> None:
    e1 = Event(event_id=10, product_id=1, event_type="view")
    e2 = Event(event_id=10, product_id=2, event_type="order")
    e3 = Event(event_id=11, product_id=1, event_type="view")
    assert e1 == e2
    assert e1 != e3
    assert len({e1, e2, e3}) == 2
    assert e1 != "not-an-event"


def test_stats_setter_decorator_validation() -> None:
    stats = ProductStats(product=Product(id=1, title="Item", category="cat"))
    stats.views = 5
    stats.favorites = 2
    stats.orders = 1
    assert stats.views == 5
    assert stats.favorites == 2
    assert stats.orders == 1

    with pytest.raises(ValueError, match="non-negative"):
        stats.views = -1
    with pytest.raises(ValueError, match="non-negative"):
        stats.favorites = -3
    with pytest.raises(ValueError, match="non-negative"):
        stats.orders = -2
    with pytest.raises(TypeError, match="integer"):
        stats.views = True
    with pytest.raises(TypeError, match="integer"):
        stats.orders = "5"  # type: ignore[assignment]


def test_stats_metrics_sorting_and_repr() -> None:
    zero = ProductStats(product=Product(id=1, title="A", category="c"))
    assert zero.favorite_rate == 0.0
    assert zero.order_rate == 0.0

    p1 = ProductStats(product=Product(id=1, title="A", category="c"), _views=10, _orders=2)
    p2 = ProductStats(product=Product(id=2, title="B", category="c"), _views=10, _orders=5)
    p3 = ProductStats(product=Product(id=3, title="C", category="c"), _views=10, _orders=5)
    ordered = sorted([p1, p3, p2])
    assert [s.product.id for s in ordered] == [2, 3, 1]
    assert "id=2" in repr(p2)
    assert "order_rate=0.5000" in repr(p2)

    row = p2.to_row()
    assert row["product_id"] == 2
    assert row["order_rate"] == 0.5


def test_load_valid_events_filters_and_deduplicates(tmp_path: Path) -> None:
    csv_file = tmp_path / "events.csv"
    csv_file.write_text(
        "event_id,product_id,event_type\n"
        "1,1,view\n"
        "1,1,order\n"
        ",1,view\n"
        "2,abc,view\n"
        "-3,1,view\n"
        "4,0,view\n"
        "5,1,click\n"
        "6,999,view\n"
        "7,2,favorite\n",
        encoding="utf-8",
    )
    valid = load_valid_events(csv_file, _sample_catalog(), frozenset({"view", "favorite", "order"}))
    assert [(e.event_id, e.product_id, e.event_type) for e in valid] == [
        (1, 1, "view"),
        (7, 2, "favorite"),
    ]


def test_pipeline_filter_sort_top_n_and_save(tmp_path: Path) -> None:
    catalog = _sample_catalog()
    events = [
        Event(1, 1, "view"),
        Event(2, 1, "view"),
        Event(3, 1, "order"),  # rate 0.5
        Event(4, 2, "view"),
        Event(5, 2, "view"),
        Event(6, 2, "favorite"),
        Event(7, 2, "order"),  # rate 0.5 (tie-break: id 1 before id 2)
        Event(8, 3, "view"),  # below min_views=2
        Event(9, 3, "order"),
    ]
    config = AppConfig(
        valid_event_types=frozenset({"view", "favorite", "order"}),
        min_views=2,
        top_n=2,
    )
    stats_map = aggregate_events(events, catalog)
    assert stats_map[2].favorites == 1
    items = build_report_items(events, catalog, config)
    assert [i.product.id for i in items] == [1, 2]

    out_path = tmp_path / "report.csv"
    save_report(items, out_path)
    lines = out_path.read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "product_id,title,category,views,favorites,orders,favorite_rate,order_rate"
    assert len(lines) == 3


def test_parse_catalog_payload_and_config(tmp_path: Path) -> None:
    payload = {
        "products": [
            {"id": 1, "title": "Mascara", "category": "beauty"},
            {"id": -2, "title": "Bad", "category": "x"},
            {"id": True, "title": "BoolId", "category": "x"},
            "not-a-dict",
        ]
    }
    catalog = parse_catalog_payload(payload)
    assert list(catalog.keys()) == [1]

    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text("valid_event_types:\n  - view\nmin_views: 3\ntop_n: 5\n", encoding="utf-8")
    cfg = load_config(cfg_path)
    assert cfg.valid_event_types == frozenset({"view"})
    assert cfg.min_views == 3
    assert cfg.top_n == 5
